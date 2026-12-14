"""Start the main Compose project with its CUDA worker and trusted Image Manager."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import subprocess

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"
KEYS = ("M25_MANAGER_KEY", "M25_SUBMIT_KEY", "M25_REVIEW_KEY")
YOLO_URL = "http://127.0.0.1:19100"


def configure_yolo():
    path = (ROOT / os.environ["M25_YOLO_WEIGHTS"]).resolve(strict=True)
    if not path.is_file() or path.suffix.lower() != ".pt":
        raise SystemExit("Cần checkpoint .pt tin cậy")
    uploads = (ROOT / (os.getenv("M25_DATA") or "workspace") / "models").resolve()
    if path.is_relative_to(uploads):
        raise SystemExit("Hãy đặt checkpoint API tin cậy ngoài thư mục upload models")
    entries = os.getenv("M25_APPROVED_APIS", "").split()
    tokens = json.loads(os.getenv("M25_API_TOKENS") or "{}")
    if not isinstance(tokens, dict):
        raise SystemExit("M25_API_TOKENS phải là JSON object")
    entry = "yolo-person=" + YOLO_URL
    if any(e != entry and (e.startswith("yolo-person=") or e.endswith("=" + YOLO_URL)) for e in entries):
        raise SystemExit("Trùng tên yolo-person hoặc URL API nội bộ")
    if entry not in entries:
        entries.append(entry)
    token = tokens.setdefault(YOLO_URL, secrets.token_hex(32))
    if not isinstance(token, str) or len(token) < 32:
        raise SystemExit("Token API nội bộ cần ít nhất 32 ký tự")
    os.environ.update(M25_API_TOKENS=json.dumps(tokens), M25_DEMO_TOKEN=token,
                      M25_APPROVED_APIS=" ".join(entries), M25_YOLO_WEIGHTS=path.as_posix())


def prepare_keys():
    missing = [name for name in KEYS if name not in os.environ]
    values = {name: os.environ[name] if name in os.environ else secrets.token_hex(32) for name in KEYS}
    if len(set(values.values())) != 3 or any(len(key) < 32 for key in values.values()):
        raise SystemExit("Cần ba khóa khác nhau, mỗi khóa ít nhất 32 ký tự. Kiểm tra .env.")
    if missing:
        with ENV.open("a", encoding="utf-8") as file:
            file.write("\n" + "".join(f"{name}={values[name]}\n" for name in missing))
        os.environ.update(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("up", "submit", "review"))
    parser.add_argument("-p", "--project", help="Tên project Docker Compose đang dùng")
    parser.add_argument("--demo", action="store_true", help="Local only: shared API and image management")
    args = parser.parse_args()
    if args.demo:
        os.environ["M25_DEMO_MODE"] = "1"
    load_dotenv(ENV, encoding="utf-8-sig")
    if args.action != "up":
        key = os.getenv(f"M25_{args.action.upper()}_KEY")
        if not key:
            raise SystemExit("Chưa cấu hình khóa cho vai trò này.")
        subprocess.run(["clip.exe"], input=key.encode("utf-16le"), check=True)
        return

    if not args.project:
        parser.error("Chỉ định -p với tên project hiện tại để tránh chạy trùng backend.")
    compose = ["docker", "compose", "-p", args.project]
    for file in ("compose.yaml", "compose.gpu.yaml", "compose.dynamic.yaml"):
        compose.extend(["-f", file])
    slots = os.getenv("M25_RUNTIME_SLOTS", "1")
    if slots not in ("1", "2"):
        parser.error("M25_RUNTIME_SLOTS phải là 1 hoặc 2")
    if slots == "2":
        compose.extend(["-f", "compose.dynamic-parallel.yaml"])
    if os.getenv("M25_YOLO_WEIGHTS"):
        configure_yolo()
        compose.extend(["-f", "compose.yolo.yaml"])

    if os.getenv("M25_QWEN_MODEL") or (ROOT / "workspace/qwen/Qwen3-1.7B-Q8_0.gguf").is_file():
        compose.extend(["-f", "compose.qwen-local.yaml"])

    image = os.getenv("M25_FIXTURE_IMAGE") or subprocess.check_output(
        ["docker", "build", "--provenance=false", "-q", "examples/custom_model_api"],
        cwd=ROOT, text=True,
    ).strip()
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image):
        raise SystemExit("M25_FIXTURE_IMAGE phải là Image ID đầy đủ.")
    os.environ["M25_FIXTURE_IMAGE"] = image
    print(f"Image ID: {image}", flush=True)
    prepare_keys()
    subprocess.run([*compose, "config", "--quiet"], cwd=ROOT, check=True)
    subprocess.run([*compose, "up", "-d", "--build", "--wait"], cwd=ROOT, check=True)
    port = os.getenv("M25_API_PORT") or "8000"
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=10) as api:
        health = api.get("/health").raise_for_status().json()
        mode = api.get("/image-submissions/availability").raise_for_status().json()["mode"]
    print("GPU:", health["gpu_name"], "| Image Manager:", mode)
    if not health["cuda_available"] or mode != "docker":
        raise SystemExit("CUDA hoặc Docker Images chưa sẵn sàng.")
    if os.getenv("M25_YOLO_WEIGHTS"):
        print("Custom API:", YOLO_URL)


if __name__ == "__main__":
    main()
