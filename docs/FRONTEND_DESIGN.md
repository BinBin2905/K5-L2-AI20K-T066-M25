# Thiết kế Frontend PreLabel Eval

> [Runner 2D](RUNNERS.md) · Đặt selector runner dưới danh sách model. Khóa truy vấn lớp và bản nháp mapping chứa runner để tránh dùng lại lớp khi đổi adapter.


## 1. Mục tiêu

Giao diện để người dùng upload ảnh và ground truth (GT), chạy đánh giá model phát hiện đối tượng, theo dõi tiến độ, xem kết quả và so sánh nhiều model. Frontend chỉ gọi Backend qua HTTP; đặc tả API đầy đủ nằm trong `BACKEND_DESIGN.md`. Trong lúc Backend chưa xong, có thể mock response theo đặc tả đó.

## 2. Công nghệ và cấu trúc

Streamlit (multipage), `requests`, `pandas`, thư viện vẽ biểu đồ tùy chọn (plotly hoặc altair). Chạy riêng với Backend. URL Backend lấy từ biến môi trường `API_URL` (mặc định `http://localhost:8000`).

```
frontend/
  app.py                  # trang chủ + health check
  api.py                  # wrapper requests (1 hàm / endpoint, xử lý lỗi chung)
  pages/
    1_Uploads.py
    2_Run.py
    3_Jobs.py
    4_Results_Compare.py
```

## 3. Quy tắc gọi API

- Mọi lỗi từ Backend có dạng `{"error","message",...}`. `api.py` đọc JSON lỗi; nếu status không phải 2xx thì ném exception mang `error`, `message` và phần dữ liệu thêm. Giao diện hiển thị `message` bằng `st.error`.
- **422** (`invalid_params`): hiển thị theo từng trường dựa vào `missing` và `invalid`.
- **409 `upload_in_use`**: hiển thị danh sách `job_ids` kèm nút **Hủy job** (`POST /jobs/{id}/cancel`), sau đó cho thử lại thao tác.
- **409 `unfair_compare`**: hiển thị `message` (nêu trường lệch) để người dùng chọn lại job.
- Giá trị `null` (mAP, AP của class...) hiển thị là `-`.
- `st.file_uploader` chỉ cung cấp tên file, không có đường dẫn thư mục. **Khuyến nghị upload bằng 1 file `.zip`** để giữ cấu trúc thư mục.
- Giữ id đang chọn trong `st.session_state`.

## 4. Các trang

### 4.1 Uploads

- **Form upload** (chọn kind bằng tab Images / GT, `name` tùy chọn):
  - Có checkbox/nút **"Kèm GT"**. Bật: hiện 2 ô chọn file (Images và GT) và gọi `POST /uploads/pair` với field `images`, `gt`.
  - Tắt: upload images bình thường bằng `POST /uploads` với `kind=images`, không link.
  - **Upload GT riêng**: gọi `GET /uploads?kind=images&unlinked=true`, cho người dùng chọn 1 bộ images chưa có GT, rồi `POST /uploads` với `kind=gt` và `linked_upload_id=<id đã chọn>`.
- **Danh sách upload**: `GET /uploads`, bảng gồm name, kind, num_files, total_mb, created_at, linked_upload_id, id; có bộ lọc kind.
- **Chi tiết một upload**: `GET /uploads/{id}` và `GET /uploads/{id}/files?offset&limit` (phân trang). Ảnh gốc hiển thị bằng `st.image` qua `url`; file GT `json/txt/xml` hiển thị bằng `st.code`.
- **Thao tác**:
  - **Replace**: chọn file mới, gọi `PUT /uploads/{id}`.
  - **Xóa**: hỏi xóa cả cặp (`cascade=true`, mặc định) hay chỉ upload này (`cascade=false`), gọi `DELETE /uploads/{id}?cascade=...`.

### 4.2 Run

- Model: `GET /models` (multiselect; cho phép nhập thêm tên ultralytics như `yolo11m.pt`).
- Chọn `images_upload_id` (upload kind=images). Chọn `gt_upload_id` (tùy chọn): nếu bộ images đã link với GT thì gợi ý GT đó, người dùng vẫn có thể đổi hoặc bỏ. Không chọn GT thì cảnh báo trước rằng mAP sẽ bằng 0.
- Tham số, mặc định theo bảng ở mục 7 của `BACKEND_DESIGN.md`: `ann_format`, `gt_geometry`, `conf_threshold`, `iou_threshold`, `correction_iou` (slider 0-1), `device`, `skip_missing_gt`, `class_map` (tùy chọn, nhập JSON và kiểm tra hợp lệ trước khi gửi).
- Nút **Chạy** gọi `POST /jobs`. Nhận 202, lưu `group_id` và `job_ids` vào `st.session_state`, chuyển sang trang Jobs.

### 4.3 Jobs

- Bảng `GET /jobs` (id, model, status, created_at, mAP tóm tắt) với nút làm mới.
- Chọn 1 job: `GET /jobs/{id}`, hiển thị `status`, thanh tiến độ (`progress.percent`), `counters`, `warnings` (nổi bật `no_gt` và cảnh báo CPU fallback), `error` (nếu có), `config`.
- **Polling**: job `queued/running` thì gọi lại mỗi 2 giây (`time.sleep(2)` + `st.rerun()`), dừng khi status là `done/failed/cancelled`.
- Nút **Hủy job** (chỉ hiện khi `queued/running`) gọi `POST /jobs/{id}/cancel`.
- Khung log: `GET /jobs/{id}/logs?tail=200`, tự làm mới khi job đang chạy.

### 4.4 Results & Compare

**Kết quả một job** (`GET /jobs/{id}/result`, chỉ khi `done` hoặc `cancelled` có dữ liệu):

- Metric chính bằng `st.metric`: mAP, mAP_50, mAP_75, latency_ms, correction_rate, total_time_sec.
- Bảng và biểu đồ cột `AP_per_class`. Có thể mở rộng xem `gt_stats` và `per_image`.
- Ảnh: `GET /jobs/{id}/images?kind=preview|prelabel|compare&offset&limit` (phân trang), hiển thị bằng `url`.
- Nút **Preview side-by-side GT vs Prelabel** gọi `POST /jobs/{id}/preview-compare` (kèm `class_names` nếu người dùng nhập). Chỉ hiện khi `config.ann_format` là `supervisely/datasetninja`; sau đó hiển thị kết quả bằng `kind=compare`.

**So sánh nhiều model**:

- Chọn ≥ 2 job `done`, gọi `GET /compare?job_ids=a,b,...`.
- Bảng so sánh: model, mAP, mAP_50, mAP_75, latency_ms, fps, correction_rate, total_time_sec, kèm `delta` (mỗi job so với job đầu).
- Bảng và biểu đồ `AP_per_class` theo các class (class `null` hiển thị `-`).

## 5. Ví dụ rút gọn (upload, poll, compare)

```python
import time, requests, streamlit as st, pandas as pd
API = "http://localhost:8000"

z = st.file_uploader("Images (.zip)", type="zip")
if z and st.button("Upload"):
    r = requests.post(f"{API}/uploads", data={"kind": "images"},
                      files=[("files", (z.name, z.getvalue()))])
    st.session_state.up = r.json()["upload_id"]

if st.button("Chạy 2 model"):
    body = {"models": ["rtdetr-l.pt", "yolo11m.pt"],
            "images_upload_id": st.session_state.up}
    r = requests.post(f"{API}/jobs", json=body)
    st.session_state.jobs = [j["job_id"] for j in r.json()["jobs"]]

jobs = [requests.get(f"{API}/jobs/{x}").json() for x in st.session_state.get("jobs", [])]
for j in jobs:
    st.progress(int(j["progress"]["percent"]) / 100, f'{j["model"]}: {j["status"]}')

if jobs and all(j["status"] == "done" for j in jobs):
    c = requests.get(f"{API}/compare",
                     params={"job_ids": ",".join(j["job_id"] for j in jobs)}).json()
    st.dataframe(pd.DataFrame(c["jobs"]).drop(columns="AP_per_class"))
elif any(j["status"] in ("queued", "running") for j in jobs):
    time.sleep(2)
    st.rerun()
```

(Ví dụ bỏ qua xử lý lỗi; bản thật phải đi qua `api.py` theo mục 3.)
