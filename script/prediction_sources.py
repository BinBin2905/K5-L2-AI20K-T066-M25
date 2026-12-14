"""Prediction sources that do not execute a local checkpoint."""
import hashlib
import ipaddress
import socket
from contextlib import contextmanager
import json
import math
import os
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

import cv2
import httpx
import torch


def rows_tensor(rows):
    if not isinstance(rows, list) or len(rows) > 10000:
        raise ValueError("Expected at most 10000 detections per image")
    for row in rows:
        if (not isinstance(row, list) or len(row) != 6
                or not all(type(v) in (int, float) and math.isfinite(v) for v in row)
                or not 0 <= row[4] <= 1 or not 0 <= row[5] < 2**24 or int(row[5]) != row[5]
                or row[0] >= row[2] or row[1] >= row[3]):
            raise ValueError("Invalid detection, expected x1 y1 x2 y2 confidence class_id")
    return torch.tensor(rows, dtype=torch.float32).reshape(-1, 6)


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON keys")
    return obj


class PredictionsRunner:
    suffix = ".zip"
    label = "Nhập dự đoán · YOLO / COCO / M25"
    hint = "Chọn ZIP dự đoán khớp tên và thư mục ảnh."
    benefit = "Đánh giá kết quả có sẵn mà không cần chạy model."
    limitation = "Không đo FPS, không chạy lại NMS. Cần điểm tin cậy của từng box."

    def __init__(self, path, device):
        with zipfile.ZipFile(path) as z:
            files = [f for f in z.infolist() if not f.is_dir()]
            if len(files) > 20002 or sum(f.file_size for f in files) > 32 * 1024**2:
                raise ValueError("ZIP vượt 32 MiB giải nén hoặc quá nhiều file")
            names = {f.filename for f in files}
            if len(names) != len(files) or any(
                    n.startswith("/") or "\\" in n or ":" in n or set(n.split("/")) & {"", ".", ".."}
                    for n in names):
                raise ValueError("Invalid or duplicate ZIP paths")
            self.yolo = "classes.txt" in names
            if self.yolo:
                if not all(n.endswith(".txt") for n in names):
                    raise ValueError("YOLO ZIP chỉ nhận file .txt")
                self.names = z.read("classes.txt").decode("utf-8-sig").splitlines()
                self.data = {n: z.read(n) for n in names - {"classes.txt"}}
            elif names == {"predictions.json"}:
                obj = json.loads(z.read("predictions.json"), object_pairs_hook=unique_keys)
                self.names, self.data = obj["classes"], obj["predictions"]
            elif names == {"instances.json", "results.json"}:
                meta = json.loads(z.read("instances.json"), object_pairs_hook=unique_keys)
                self.names = {c["id"]: c["name"] for c in meta["categories"]}
                images = {i["id"]: i["file_name"] for i in meta["images"]}
                self.data = {name: [] for name in images.values()}
                if (len(images) != len(meta["images"]) or len(images) != len(self.data)
                        or len(self.names) != len(meta["categories"])):
                    raise ValueError("Duplicate COCO image or category")
                for item in json.loads(z.read("results.json"), object_pairs_hook=unique_keys):
                    x, y, w, h = item["bbox"]
                    self.data[images[item["image_id"]]].append(
                        [x, y, x+w, y+h, item["score"], item["category_id"]])
            else:
                raise ValueError("ZIP cần classes.txt, predictions.json hoặc instances.json + results.json")
            if not isinstance(self.data, dict) or not self.data:
                raise ValueError("No image entries")

    def key(self, path):
        return Path(path).with_suffix(".txt").as_posix() if self.yolo else path

    def validate_images(self, paths):
        keys = [self.key(path) for path in paths]
        if len(set(keys)) != len(keys) or set(keys) != self.data.keys():
            raise ValueError("ZIP không khớp bộ ảnh. Mỗi ảnh cần một mục, kể cả ảnh không có box.")

    def predict_image(self, name, img):
        rows = self.data[self.key(name)]
        if self.yolo:
            h, w = img.shape[:2]
            parsed = []
            for line in rows.decode("utf-8-sig").splitlines():
                if not line.strip():
                    continue
                cls, x, y, bw, bh, score = map(float, line.split())
                if len(parsed) >= 10000 or not (0 <= x <= 1 and 0 <= y <= 1 and 0 < bw <= 1 and 0 < bh <= 1):
                    raise ValueError("Invalid normalized YOLO predictions")
                parsed.append([(x-bw/2)*w, (y-bh/2)*h, (x+bw/2)*w, (y+bh/2)*h, score, cls])
            rows = parsed
        return rows_tensor(rows), None


@contextmanager
def public_stream(method, url, **kwargs):
    # Pin the validated address for this request, preserving TLS hostname verification.
    target = httpx.URL(url)
    if target.scheme != "https" or target.port not in (None, 443) or target.userinfo:
        raise ValueError("Public API requires HTTPS")
    try:
        address = socket.getaddrinfo(target.host, 443, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
    except OSError:
        raise ValueError("Public API DNS lookup failed") from None
    ip = ipaddress.ip_address(address)
    if not ip.is_global or ip.is_multicast:
        raise ValueError("Expected a public IPv4 address")
    kwargs["headers"]["Host"] = target.raw_host.decode()
    with httpx.Client(trust_env=False) as client:
        kwargs.pop("trust_env", None)
        with client.stream(method, target.copy_with(host=address),
                           extensions={"sni_hostname": target.raw_host.decode()}, **kwargs) as response:
            yield response


class ExternalAPIRunner:
    suffix = ".api"
    label = "API model bên ngoài"
    hint = "Ảnh được gửi tới dịch vụ đã cấu hình cho model này."
    benefit = "Dùng model chạy trên máy khác."
    limitation = "Chỉ gửi ảnh được phép chia sẻ. Thời gian HTTP gồm cả truyền dữ liệu."

    def __init__(self, path, device, *, port=None, token=None):
        self.token = token
        config = f"http://127.0.0.1:{int(port)}".encode() if port else Path(path).read_bytes()
        self.endpoint_sha = hashlib.sha256(config).hexdigest()
        self.url = config.decode("utf-8-sig").strip().rstrip("/")
        self.public = self.url.startswith("public+")
        self.url = self.url.removeprefix("public+")
        url = urlsplit(self.url)
        local = url.hostname in ("127.0.0.1", "::1")
        if (not url.hostname or url.username is not None or url.query or url.fragment
                or "\\" in self.url or any(c.isspace() for c in self.url)
                or not (url.scheme == "https" or (local and url.scheme == "http"))):
            raise ValueError("API cần HTTPS hoặc HTTP loopback, không kèm thông tin đăng nhập")
        if self.request("/health").get("status") != "ok":
            raise ValueError("Model API unhealthy")
        self.names = self.request("/classes")["classes"]

    def request(self, route, **kwargs):
        token = self.token or json.loads(os.getenv("M25_API_TOKENS") or "{}").get(self.url)
        headers = {"Accept-Encoding": "identity"}
        if token and not self.public:
            headers["Authorization"] = f"Bearer {token}"
        try:
            stream = public_stream if self.public else httpx.stream
            with stream("POST" if kwargs else "GET", self.url + route, headers=headers,
                              timeout=httpx.Timeout(30, connect=3), trust_env=False,
                              follow_redirects=False, **kwargs) as response:
                if response.status_code != 200 or response.headers.get("content-encoding", "identity") != "identity":
                    raise ValueError(f"Model API {route} HTTP {response.status_code}")
                data = bytearray()
                for chunk in response.iter_raw():
                    data.extend(chunk)
                    if len(data) > 2 * 1024**2:
                        raise ValueError("Model API response exceeds 2 MiB")
                return json.loads(data, object_pairs_hook=unique_keys)
        except httpx.HTTPError:
            raise ValueError(f"Model API {route} unavailable") from None

    def predict(self, img, conf, iou):
        ok, png = cv2.imencode(".png", img)
        if not ok:
            raise ValueError("PNG encoding failed")
        result = self.request("/predict", files={"image": ("image.png", png.tobytes(), "image/png")},
                              data={"conf": str(conf), "iou": str(iou)})
        items = result["predictions"]
        if not isinstance(items, list) or len(items) > 10000:
            raise ValueError("Invalid predictions")
        return rows_tensor([[*p["bbox"], p["confidence"], p["class_id"]] for p in items]), None
