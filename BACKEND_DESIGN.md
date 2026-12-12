# Thiết kế Backend: PreLabel Eval API

## 1. Mục tiêu

REST API (FastAPI) cho phép: upload ảnh và ground truth (GT), chạy model phát hiện đối tượng (YOLO, RT-DETR) trên ảnh BDD100K, đo mAP / AP theo class / latency / correction rate, rồi so sánh nhiều model. Frontend (Streamlit) chạy riêng và gọi qua HTTP.

## 2. Công nghệ

- Python 3.10+, FastAPI, uvicorn, python-multipart, pydantic. Không database, không Celery/Redis.
- 1 GPU, 1 worker process: `uvicorn api.main:app --host 0.0.0.0 --port 8000` (không dùng `--reload` khi chạy thật).
- Chạy được trên Windows và Linux. Bật CORS cho `localhost` (cổng 8501 và 3000).

## 3. Engine (module tách riêng, API chỉ gọi, không viết lại logic)

Engine nằm trong thư mục `script/`, do chủ dự án cung cấp. **Khi chưa có, hãy viết stub đúng interface dưới đây để dựng API trước**; khi có engine thật thì thay vào và đối chiếu lại tên trường.

Interface (tên dự kiến, cần khớp với engine thật):

- `config.py`: `PipelineConfig` chứa các tham số: model, thư mục ảnh đầu vào, output, đường dẫn GT, `ann_format`, `gt_geometry`, đường dẫn file class_map, `skip_missing_gt`, `framework`, `conf_threshold`, `iou_threshold`, `correction_iou`, `device`.
- `pipeline.py`: `PreLabelPipeline(config).run(progress_cb=None, cancel_event=None)` trả về dict summary.
  - `progress_cb(done:int, total:int)` được gọi sau mỗi ảnh.
  - `cancel_event` là `threading.Event`. Khi bị set, pipeline dừng nhưng vẫn ghi báo cáo.
- `preview_gt.py`: CLI tạo ảnh side-by-side GT vs Prelabel. Tham số: `--gt`, `--images`, `--output`, `--preview-with-prelabel`, `--prelabel`, `--class-names` (tùy chọn). Chỉ đọc GT dạng Supervisely.

Output của một lần chạy nằm trong `workspace/jobs/<job_id>/` (`<stem>` là tên model bỏ đuôi `.pt`):

- `<stem>_output/summary.json`: mAP, mAP_50, mAP_75, AP_per_class, latency_ms, correction_rate, total_time_sec, gt_stats
- `<stem>_output/report.json`: gồm per_image
- `<stem>_output/error_report.json`
- `<stem>_prelabel/*.txt`: nhãn dự đoán
- `<stem>_preview_label/`: ảnh preview
- `<stem>_pipeline.log`

Stub chỉ cần sinh các file trên với dữ liệu giả hợp lệ, gọi `progress_cb` và tôn trọng `cancel_event`.

Import trong API: thêm `SCRIPT_DIR` vào `sys.path`, rồi `from config import PipelineConfig` và `from pipeline import PreLabelPipeline` ở đầu `job_service.py`.

## 4. Cấu trúc dự án

```
api/
  main.py            # tạo app, middleware, exception handlers, include_router, khởi tạo service
  core.py            # Settings, check_id, ApiError, dependency
  schemas.py         # pydantic models
  logging_conf.py    # logging + middleware log request
  routers/           # health.py, models.py, uploads.py, jobs.py, compare.py (chỉ nhận request, gọi service)
  services/          # upload_service.py, job_service.py (có worker thread),
                     # compare_service.py, preview_service.py (toàn bộ logic)
script/              # engine: config.py, pipeline.py, preview_gt.py
workspace/           # env WORKSPACE, mặc định ./workspace (tạo nếu chưa có)
  models/            # file .pt đặt sẵn
  uploads/<upload_id>/          # nội dung upload, file trực tiếp, giữ thư mục con
  uploads_meta/<upload_id>.json # meta nằm NGOÀI thư mục upload
  jobs/<job_id>/                # output engine + job.json
  api.log
```

- `SCRIPT_DIR`: env, mặc định `<project_root>/script`.
- Meta nằm ngoài thư mục upload để không lẫn file lạ vào thư mục GT (định dạng coco yêu cầu đúng 1 file `.json`).
- Router chỉ nhận request, validate và gọi service. Service chứa toàn bộ logic và `raise ApiError(status, error, message, **extra)`. Một exception handler duy nhất chuyển `ApiError` thành JSON.
- Tránh import vòng: `UploadService` nhận callback `jobs_using(upload_id) -> list[str]` do `JobService` cung cấp, khởi tạo trong `main.py`.

## 5. Quy ước chung

- **ID**: 12 ký tự hex, regex `^[0-9a-f]{12}$`, kiểm tra bằng dependency dùng chung. ID sai trả 404 `not_found`.
- **Format lỗi**: luôn là `{"error":"<code>","message":"...", ...}` (kể cả `HTTPException`). Mã HTTP: 400 sai logic, 404 không tồn tại, 409 sai trạng thái hoặc xung đột, 422 sai/thiếu tham số, 500 lỗi server (message cố định `"Lỗi server"`, traceback chỉ ghi log).
- **422**: ghi đè handler `RequestValidationError`:

```json
{
  "error": "invalid_params",
  "missing": ["model"],
  "invalid": [{ "field": "conf_threshold", "reason": "phải trong [0,1]" }],
  "message": "Thiếu tham số bắt buộc: model"
}
```

- Thời gian ISO 8601. Số NaN/Inf chuyển thành `null`.
- **Logging** (`logging`): ghi console và `workspace/api.log` (RotatingFileHandler). Log mỗi request (method, path, status, thời gian), vòng đời job (queued/running/done/failed/cancelled), traceback đầy đủ khi lỗi.
- **Bảo mật file**: chống path traversal bằng `Path.is_relative_to`; không dùng `extractall`; loại `..`, đường dẫn tuyệt đối, `__MACOSX`, file ẩn.

## 6. Uploads

Mỗi upload có id riêng và đúng 1 `kind`: `images` hoặc `gt`. Một upload images và một upload gt có thể **liên kết 1-1** qua `linked_upload_id` (mỗi upload tối đa 1 liên kết). Liên kết chỉ để Frontend quản lý, **không ảnh hưởng việc chạy job**.

Meta (`uploads_meta/<id>.json`): `{upload_id, kind, name, created_at, num_files, total_mb, linked_upload_id}`.

**Quy tắc lưu**

- Nhận 1 file `.zip` hoặc nhiều file lẻ (tên có thể chứa đường dẫn tương đối).
- Đuôi hợp lệ: images `jpg/jpeg/png/bmp/tif/tiff/webp`; gt `json/txt/xml`.
- Giới hạn: tối đa 5000 file và 2GB (hằng số ở đầu file), tính trên entry hợp lệ sau lọc, đếm file không đếm thư mục.
- Zip: stream ra đĩa bằng `shutil.copyfileobj`, giải nén từng entry (chống zip bomb). I/O nặng chạy trong threadpool.
- Trùng tên thì thêm hậu tố `_1`, `_2` và log warning. Response có `skipped` (số file bị bỏ qua do sai đuôi/ẩn/traversal).

**Endpoints**

| Endpoint                                     | Mô tả                                                                                                                                                                                                          |
| -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /uploads`                              | multipart: `kind`, `files`, `name`?, `linked_upload_id`?. Link phải tồn tại (404), khác kind (400), chưa link với upload khác (409). Kiểm tra link trước khi lưu. Ghi link vào meta của cả hai upload          |
| `POST /uploads/pair`                         | multipart: `images`, `gt`, `name`?. Lưu song song 2 upload (`asyncio.gather` + threadpool) rồi link. Một bên lỗi thì rollback. Trả `{images:{...}, gt:{...}}`. Khai báo route này trước `/uploads/{upload_id}` |
| `PUT /uploads/{id}`                          | multipart `files`. Replace nội dung (giữ id, kind, link). Ghi vào thư mục tạm cùng cấp rồi swap                                                                                                                |
| `DELETE /uploads/{id}?cascade=true`          | `true` (mặc định) xóa cả upload được link; `false` chỉ xóa upload này và gỡ link ở bên kia. Xóa cả thư mục lẫn meta                                                                                            |
| `GET /uploads?kind=&unlinked=`               | Danh sách, mới nhất trước. `unlinked=true` chỉ trả upload chưa link                                                                                                                                            |
| `GET /uploads/{id}`                          | meta + `sample_files` (10 tên đầu)                                                                                                                                                                             |
| `GET /uploads/{id}/files?offset=0&limit=100` | `{total, items:[{name,size_kb,url}]}`                                                                                                                                                                          |
| `GET /uploads/{id}/files/{path}`             | Tải/xem file gốc (FileResponse, không tạo thumbnail)                                                                                                                                                           |

Response upload: `{upload_id, kind, name, num_files, total_mb, sample_files, skipped, linked_upload_id}`.

**Chặn khi đang dùng**: PUT/DELETE (kể cả phần cascade) mà upload đang được job `queued/running` tham chiếu thì trả `409 {"error":"upload_in_use","message":"...","job_ids":[...]}`. Frontend gọi `POST /jobs/{id}/cancel` rồi thử lại. Job `done/failed/cancelled` không chặn.

## 7. Jobs

`POST /jobs` (JSON) trả **202** `{group_id, jobs:[{job_id, model, status:"queued"}]}`. Mỗi model tạo 1 job. Các job chạy lần lượt trong **1 worker thread với hàng đợi** (GPU chỉ chạy 1 job một lúc); request trả về ngay.

| Tham số            | Bắt buộc | Mặc định        | Ghi chú                                                                                                                                                                                                                        |
| ------------------ | -------- | --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `models`           | có (≥1)  |                 | File trong `workspace/models` hoặc tên ultralytics hợp lệ (whitelist gồm yolo11, yolo12, yolo26 các cỡ n/s/m/l/x và rtdetr-l/x). Env `ALLOW_ANY_MODEL=1` bỏ whitelist. Không tìm thấy thì báo lỗi kèm danh sách model khả dụng |
| `images_upload_id` | có       |                 | Phải là upload `kind=images` (sai kind: 400; không tồn tại: 404)                                                                                                                                                               |
| `gt_upload_id`     | không    | null            | Phải là upload `kind=gt`. Không gửi thì chạy không GT, mAP=0 và cảnh báo `no_gt`. **Không tự lấy GT theo link**                                                                                                                |
| `ann_format`       | không    | `yolo`          | `yolo/coco/voc/supervisely/datasetninja`. `coco` cần GT chứa đúng 1 file `.json` (đường dẫn file truyền vào engine); các loại còn lại truyền thư mục. Có GT mà thiếu `ann_format` thì dùng `yolo` và log warning               |
| `gt_geometry`      | không    | `["rectangle"]` |                                                                                                                                                                                                                                |
| `class_map`        | không    | null            | dict `{classTitle: id}`; server ghi ra file json tạm trong thư mục job rồi truyền đường dẫn cho engine                                                                                                                         |
| `skip_missing_gt`  | không    | true            | Xung đột với `include_missing_gt` thì báo lỗi                                                                                                                                                                                  |
| `conf_threshold`   | không    | 0.25            | trong [0,1]                                                                                                                                                                                                                    |
| `iou_threshold`    | không    | 0.7             | trong [0,1]                                                                                                                                                                                                                    |
| `correction_iou`   | không    | 0.5             | trong [0,1]                                                                                                                                                                                                                    |
| `device`           | không    | `cuda`          | Không có CUDA thì engine tự fallback CPU; job có warning                                                                                                                                                                       |
| `framework`        | không    | `ultralytics`   |                                                                                                                                                                                                                                |

Thư mục `output` do server tự sinh (`workspace/jobs/<job_id>/`), client không gửi. `images_upload_id` và `gt_upload_id` được validate bằng regex ID.

**Trạng thái**: `queued → running → done | failed | cancelled`. Trạng thái giữ trong dict ở RAM và ghi `job.json` trong thư mục job để sống sót khi restart. `progress_cb` luôn cập nhật RAM, nhưng chỉ ghi đĩa khi cách lần ghi trước ≥ 1 giây hoặc `done == total`.

| Endpoint                                                                  | Mô tả                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /jobs`                                                               | Danh sách job (id, model, status, created_at, mAP tóm tắt)                                                                                                                                                                                                                                                                                                                                                                                                           |
| `GET /jobs/{id}`                                                          | `{job_id, group_id, model, status, progress:{done,total,percent}, counters:{processed,failed,missing_gt}, started_at, finished_at, config, warnings:[], error:null\|{message,traceback}}`                                                                                                                                                                                                                                                                            |
| `POST /jobs/{id}/cancel`                                                  | Job `queued` chuyển `cancelled` ngay; job `running` set `cancel_event`; job đã kết thúc thì 409. `upload_in_use` chỉ hết khi job thật sự chuyển sang trạng thái kết thúc                                                                                                                                                                                                                                                                                             |
| `GET /jobs/{id}/result`                                                   | Chỉ khi `done` (hoặc `cancelled` có dữ liệu), ngược lại 409. Trả `{summary, report, errors}` là nội dung 3 file JSON gộp lại, không cắt trường                                                                                                                                                                                                                                                                                                                       |
| `GET /jobs/{id}/logs?tail=200`                                            | `{lines:[...]}` từ `<stem>_pipeline.log`                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `GET /jobs/{id}/images?kind=preview\|prelabel\|compare&offset=0&limit=50` | `{total, items:[{name,url}]}`. preview: ảnh trong `<stem>_preview_label/`; prelabel: `*.txt` trong `<stem>_prelabel/`; compare: ảnh trong `preview_compare/`. Mỗi `kind` chỉ trỏ đúng 1 thư mục để không trùng ảnh                                                                                                                                                                                                                                                   |
| `GET /jobs/{id}/files/{path}`                                             | Tải file trong thư mục job (ảnh, txt, json, log); chặn traversal                                                                                                                                                                                                                                                                                                                                                                                                     |
| `POST /jobs/{id}/preview-compare`                                         | Body tùy chọn `class_names` (`{"0":"person",...}`, ghi ra `class_names.json` trong thư mục job). Chạy `preview_gt.py` bằng `subprocess` (`sys.executable`, timeout 600s) để tạo ảnh vào `jobs/<id>/preview_compare/`. Chỉ khi `ann_format` là `supervisely/datasetninja` và job có GT, ngược lại 400. Thư mục upload đã bị xóa: 409 `upload_missing`. Script lỗi: 500 `preview_failed` (message là 200 ký tự cuối của stderr). Trả danh sách ảnh như endpoint images |

## 8. So sánh: `GET /compare?job_ids=a,b,...`

- Cần ≥ 2 job. Job chưa `done` thì 409.
- Các job phải giống nhau ở: `images_upload_id`, `gt_upload_id`, `ann_format`, `conf_threshold`, `iou_threshold`, `correction_iou`, `gt_geometry`, `skip_missing_gt`, `class_map` (so nội dung nếu có). Khác thì 409 `unfair_compare`, message nêu tên các trường lệch.
- Response: `jobs[]` gồm `{job_id, model, mAP, mAP_50, mAP_75, latency_ms, fps (=1000/latency_ms), correction_rate, total_time_sec, AP_per_class}`. `AP_per_class` căn theo union các class (class thiếu = `null`). Kèm `delta` dạng dict theo `job_id` (mỗi job từ thứ hai trừ job đầu) cho mAP, mAP_50, mAP_75, latency_ms, correction_rate.

## 9. Khác

- `GET /health` trả `{status, cuda_available, gpu_name, version}`.
- `GET /models` trả `{models:[{name, size_mb, type:"rtdetr"|"yolo"}]}` (liệt kê `workspace/models/*.pt`, `type` suy ra từ tên file).

## 10. Việc cần xác nhận với chủ dự án

1. Tên trường `PipelineConfig` và tên thư mục output ở mục 3 là dự kiến; đối chiếu khi có engine thật.
2. Replace/xóa upload mà job `done` đã dùng vẫn được phép. Sau đó `preview-compare` của job đó trả 409 `upload_missing` và kết quả có thể không còn tái lập được.
3. Upload từ phiên bản cũ (nếu có) không có meta nên không hiện trong `GET /uploads`; xóa sạch workspace là cách đơn giản nhất.
