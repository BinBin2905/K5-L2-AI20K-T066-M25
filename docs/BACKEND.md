# PreLabel Eval API — đã làm và chú thích

> [Runner 2D](RUNNERS.md) · ONNX nhận device cuda, cuda:N hoặc cpu. Đọc summary.actual_device và fallback để phân biệt thiết bị thực tế với cấu hình job. GET /models/{name}/classes?framework=… dùng cùng adapter với worker. POST /jobs ưu tiên models[].framework. Nếu GT có metadata lớp, server kiểm tra cả nhóm trước khi enqueue và trả 422 khi mapping sai. Worker kiểm tra lại trước inference.


Backend FastAPI quản lý dữ liệu, hàng đợi, SSE và báo cáo. [SandboxClient](../backend_api/services/sandbox_client.py) gọi [worker](../script/worker_api.py) qua HTTP để đọc lớp model, xử lý mapping, convert GT, suy luận và tạo preview. API không import script. Xem [cách chạy](README.md).

## Đã làm

- Tách `backend_api/` thành router (chỉ nhận request) và service (nghiệp vụ).
- GT chuyển sang YOLO ngay khi upload (`convert_to_yolo`). Job luôn nhận GT YOLO, không gửi `ann_format` / `gt_geometry`.
- Lọc class trên job: `classes` (tên hoặc id) và `class_map`.
- Upload / xóa file `.pt`, `.onnx` hoặc ZIP dự đoán (`POST` / `DELETE /models`).
- Một request tạo 1 hoặc 2 job, cùng `group_id`, một worker GPU chạy lần lượt.
- So sánh fairness: lệch dataset hoặc ngưỡng thì `409`, không so bừa.
- Schema theo từng router. Xem hợp đồng đang chạy qua `/docs` hoặc `/openapi.json`.
- Gộp helper trùng: id, json, path, stream, phân trang, NaN.

## Cây

```
backend_api/
  main.py            app, CORS, handler lỗi, khởi tạo service
  core.py            Settings, ApiError, helper dùng chung
  logging_conf.py    console + workspace/api.log, log mỗi request
  schemas/           pydantic theo router
  routers/           HTTP, không nghiệp vụ
  services/          upload, model, job, compare, preview, series, sandbox_client
script/              pipeline suy luận, chuyển đổi GT và đo chất lượng
workspace/           uploads, uploads_meta, jobs, models, series, api.log
```

## Luồng

1. `POST /uploads` hoặc `POST /uploads/pair` — GT phải liên kết với ảnh. Server chuyển đổi và kiểm tra nhãn khớp với bộ ảnh trước khi trả response.
2. Tuỳ chọn `POST /models` nếu chạy file `.pt`, `.onnx` hoặc ZIP dự đoán của mình.
3. `POST /jobs` — 1 hoặc 2 model. Với job chạy riêng không kế thừa cấu hình, bỏ `gt_upload_id` sẽ chạy không GT. Với lượt thuộc backend series, job lấy bộ dữ liệu từ cấu hình của series.
4. Poll `GET /jobs/{id}` đến `done`.
5. `GET /compare?job_ids=` khi mọi job `done` và cùng cấu hình.

Frontend dùng link ảnh ↔ GT để điền lựa chọn. Khi có `gt_upload_id`, backend kiểm tra GT thuộc bộ ảnh của job. Sai liên kết trả `409 dataset_mismatch`.

- **Tình huống A**: Hai job đã `done` thì gọi `/compare` ngay.
- **Tình huống B**: Gửi lại `config` của job cũ (đổi `model` thành mảng `models`) để tạo job mới, đợi `done`, rồi so.

## `main.py`

- CORS lấy origin từ `FRONTEND_URL` và danh sách `CORS_EXTRA_ORIGINS` trong `.env` gốc. Nếu FE dùng localhost hoặc 127.0.0.1, cho phép cả hai tên tại cùng cổng. Lệnh `python -m backend_api` đọc `VITE_API_URL` để khởi động.
- `ApiError` → JSON gốc của exception (status do service chọn).
- Body sai kiểu → `422 invalid_params`: `missing`, `invalid[{field,reason}]`, `message`.
- `HTTPException` detail là dict thì trải ra gốc; detail là chuỗi thì `{error:http_error,message}`.
- Exception khác → `500 {error:internal_error,message:"Lỗi server"}`. Riêng preview lỗi subprocess là `500 preview_failed` (đoạn stderr), không dùng câu này.
- Các router: health, models, uploads, jobs, compare, series.

## `core.py`

| Thành phần                 | Chức năng                                                                     |
| -------------------------- | ----------------------------------------------------------------------------- |
| `Settings`                 | `WORKSPACE` (mặc định `./workspace`), `SANDBOX_URL` do SandboxClient đọc từ môi trường |
| `ApiError`                 | `status`, `error`, `message`, field thêm nằm cùng gốc JSON                    |
| `require_id`               | Một factory cho path id. Sai `^[0-9a-f]{12}$` → `404`                         |
| `check_id`                 | Cùng luật, dùng cho id trong body                                             |
| `read_json` / `write_json` | Ghi tmp rồi `replace`. `allow_nan=False`                                      |
| `safe_join`                | Chặn path thoát thư mục. Không phải file → `404`                              |
| `stream_to_disk`           | Đọc từng chunk, cắt theo byte đã ghi                                          |
| `swap_dir`                 | Thay thư mục, lỗi thì khôi phục bản cũ                                        |
| `paginate`                 | `{total, items}`                                                              |
| `finite_or_none`           | Chỉ số backend tự tính (delta compare). JSON của script không sanitize lại    |
| `warning`                  | `{code, message}`                                                             |
| `health`                   | Thăm CUDA một lần lúc import, không thăm mỗi request                          |

Giới hạn: 5000 file / upload, 2GB / upload, 1GB / model, 100 class. `API_VERSION` = `1.0.0`.

## Routers

Router chỉ validate khung HTTP rồi gọi service. Không đọc field private, không bọc `KeyError`.

### `routers/health.py`

Kiểm tra trạng thái hệ thống và GPU.

| Endpoint      | Tham số / Ghi chú | Chi tiết / Trả về                             |
| ------------- | ----------------- | --------------------------------------------- |
| `GET /health` | Hỏi sandbox, lỗi kết nối trả 503   | `{status, cuda_available, gpu_name, version}` |

### `routers/models.py`

Xem [quy ước nguồn dự đoán](RUNNERS.md). GET /models còn liệt kê .api do quản trị viên cấu hình. POST và DELETE không nhận .api.

| Endpoint                | Tham số / Ghi chú                                                | Chi tiết / Trả về                                                                                                                  |
| ----------------------- | ---------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `GET /models`           | —                                                                | Danh sách file `.pt`, `.onnx` hoặc ZIP dự đoán trong `workspace/models`, kèm metadata sidecar JSON (`sha256`, `size`, `type`, `uploaded_at`, `display_name`) |
| `POST /models`          | `201`, multipart field `file` (đúng 1 file), Form `display_name` | Upload file `.pt`, `.onnx` hoặc ZIP dự đoán kèm tên hiển thị thân thiện (`display_name`)                                                                     |
| `DELETE /models/{name}` | —                                                                | Xóa model; trả `409 model_in_use` + `job_ids` nếu job `queued`/`running` đang dùng                                                 |

Tên file: `^[\w.\-]+\.(pt|onnx)$`. `.pt` là pickle, có thể chạy mã tùy ý.

### `routers/uploads.py`

Quản lý upload ảnh và GT. `POST /uploads/pair` khai báo trước `/{upload_id}`.

| Endpoint                         | Tham số / Ghi chú                                                                       | Chi tiết / Trả về                                                                       |
| -------------------------------- | --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `POST /uploads`                  | multipart: `kind`, `files`, `name?`, `linked_upload_id?`, `ann_format?`, `gt_geometry?` | Tạo upload mới, trả về meta (gồm `content_hash`, `revision`)                            |
| `POST /uploads/pair`             | multipart: `images`, `gt`, `name?`, `ann_format?`, `gt_geometry?`                       | Trả về cặp ảnh + GT đã chuyển đổi và liên kết                                      |
| `POST /uploads/from-path`        | đường dẫn local (giới hạn bởi `ALLOWED_IMPORT_ROOTS`)                                   | Import trực tiếp từ ổ đĩa local, tự động copy và tính hash                              |
| `GET /uploads`                   | query: `kind?`, `unlinked?`                                                             | Danh sách uploads                                                                       |
| `GET /uploads/{id}`              | —                                                                                       | Meta (gồm `content_hash`, `revision`) + `classes` + `sample_files`                      |
| `GET /uploads/{id}/files`        | query: `offset`, `limit` (tối đa 500)                                                   | Danh sách file trong upload (phân trang)                                                |
| `GET /uploads/{id}/files/{path}` | —                                                                                       | File đã lưu trong upload, chặn thoát thư mục                                                            |
| `PUT /uploads/{id}`              | multipart                                                                               | Thay nội dung, giữ `id` / `kind` / link; tự động tăng `revision` lên 1 và tính lại hash |
| `DELETE /uploads/{id}`           | query: `cascade` (mặc định `true`)                                                      | Xóa upload (xóa cả phía link nếu `cascade=true`)                                        |

`gt_geometry` là một chuỗi cách bởi dấu phẩy (`rectangle,polygon`), không phải JSON list. Giá trị: `rectangle`, `polygon`, `line`. Mặc định `rectangle`.

### `routers/jobs.py`

Tạo và quản lý các job chạy mô hình.

| Endpoint                          | Tham số / Ghi chú                                                                                                                                | Chi tiết / Trả về                                                 |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------- |
| `GET /runners` | Danh sách id, label và suffix | Dùng cùng registry với CLI |
| `POST /models/{name}/mapping?gt_id=…&framework=…` | Mảng tên lớp GT, [] chọn toàn bộ | names, rows và revision. ID null cần xác nhận |
| `POST /jobs`                      | `202` (có job mới) / `200` (tái sử dụng toàn bộ), body JSON: `series_id`, `from_job_id`, `models[]` (`{model, slot, class_map}` hoặc `{job_id}`) | Trả `group_id` + danh sách job `queued` (hoặc tái sử dụng job cũ) |
| `GET /jobs`                       | query: `series_id`, `group_id`, `status`, `model`, `images_upload_id`, `gt_upload_id`, `offset`, `limit`                                         | Đọc RAM (không đọc đĩa mỗi request), hỗ trợ lọc và phân trang     |
| `GET /jobs/{id}`                  | —                                                                                                                                                | Shape công khai, không lộ `model_path`                            |
| `PATCH /jobs/{id}`                | body JSON                                                                                                                                        | Sửa `label`, `note`, hoặc gỡ khỏi series (`series_id: null`)      |
| `DELETE /jobs/{id}`               | —                                                                                                                                                | Xóa thư mục và giải phóng RAM (bắt buộc job phải dừng)            |
| `POST /jobs/{id}/cancel`          | —                                                                                                                                                | `queued` hủy ngay; `running` chỉ đặt cờ                           |
| `GET /jobs/{id}/result`           | —                                                                                                                                                | `summary`, `per_image`, `errors`, `class_resolution`              |
| `GET /jobs/{id}/logs`             | query: `tail` (1–5000, mặc định 200)                                                                                                             | Đọc log của job                                                   |
| `GET /jobs/{id}/images`           | query: `kind=preview\|prelabel\|compare`                                                                                                         | Danh sách ảnh theo `kind`                                         |
| `GET /jobs/{id}/files/{path}`     | —                                                                                                                                                | File trong thư mục job                                            |
| `POST /jobs/{id}/preview-compare` | không body                                                                                                                                       | Tạo ảnh so sánh preview vs prelabel                               |

### `routers/compare.py`

So sánh kết quả giữa các job/series.

| Endpoint       | Tham số / Ghi chú                                                                                                                                                       | Chi tiết / Trả về                                                                                                          |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `GET /compare` | query: chọn 1 trong `job_ids` (chuỗi id cách bởi dấu phẩy, tối thiểu 2), `group_id`, hoặc `series_id`; kèm `baseline=first\|previous`, `rounds=1,2`, `format=json\|csv` | So sánh công bằng các job; tự động tính `common_summary` và cảnh báo `class_set_mismatch` nếu tập class đánh giá khác nhau |

### `routers/series.py`

Quản lý "Series" — một tập hợp các lượt chạy (rounds) có chung cấu hình dataset/threshold để so sánh công bằng.

| Endpoint              | Tham số / Ghi chú             | Chi tiết / Trả về                               |
| --------------------- | ----------------------------- | ----------------------------------------------- |
| `POST /series`        | body JSON                     | Tạo series mới, khóa snapshot dataset và config |
| `GET /series`         | query phân trang              | Danh sách series (phân trang)                   |
| `GET /series/{id}`    | —                             | Chi tiết series kèm danh sách các rounds        |
| `PATCH /series/{id}`  | body JSON                     | Sửa tên/mô tả                                   |
| `DELETE /series/{id}` | query (tùy chọn xóa kèm jobs) | Xóa series (có tùy chọn xóa kèm jobs)           |

## Services

### `UploadService`

- Ảnh: `jpg jpeg png bmp tif tiff webp`. GT: `json txt xml`.
- ZIP được giải nén theo luồng trực tiếp từ file tạm của multipart, bỏ lượt ghi một ZIP nữa vào workspace. Với file lẻ, tên có `/` được coi là đường dẫn tương đối. Multipart dùng giới hạn số file từ thiết lập (mặc định 5.000 mỗi bộ ảnh hoặc GT).
- Bỏ file ẩn, `__MACOSX`, `..`, đường tuyệt đối. Trùng tên thêm `_1`. Đếm vào `skipped`.
- Meta nằm ngoài data: `workspace/uploads_meta/<id>.json`.
- Link 1-1, khác kind, đích chưa link. Validate trước khi ghi. Ghi hai meta trong lock.
- `kind=gt`:
  - Mọi GT phải có `linked_upload_id` của bộ ảnh, hoặc gửi cùng ảnh qua `POST /uploads/pair`. Thiếu liên kết ở luồng riêng trả `400 images_required`.
  - `ann_format=yolo` (mặc định) nhận diện định dạng đầu vào từ tập tin. Nếu chọn `coco`, `voc`, `supervisely` hoặc `datasetninja`, converter đọc theo định dạng đó. COCO yêu cầu đúng một file JSON.
  - Sau khi thành công, upload chỉ giữ `workspace/uploads/<gt_id>/gt_yolo/`, gồm nhãn TXT và `classes.txt`. Staging nguồn bị xóa. `ann_format` trong metadata vẫn là lựa chọn đầu vào, `converted=true` và `notice` ghi định dạng đã đọc.
- `save_pair`: giải nén ảnh và GT, chuẩn hóa GT theo thư mục ảnh, rồi ghi metadata của cả cặp với liên kết hai chiều. Danh sách upload chỉ thấy cặp đã hoàn tất. Nếu lỗi trước khi hoàn tất, service dọn dữ liệu tạm của cả cặp.
- `replace`: giữ id. Thiếu `ann_format` thì dùng giá trị trong meta. Lỗi thì dữ liệu cũ còn.
- Xóa: job `queued`/`running` đang trỏ upload → `409 upload_in_use`. `cascade=true` xóa cả phía link; `false` chỉ gỡ link.

### `ModelService`

- Local `workspace/models/<tên>` nếu có file.
- Không có file: whitelist `yolov8|yolo11|yolo12|yolo26` × `n|s|m|l|x`, cộng `rtdetr-l.pt`, `rtdetr-x.pt`. Trả về đúng tên để ultralytics tải.
- `ALLOW_ANY_MODEL=1` tắt whitelist.
- Ngoài ra `400 model_not_found` + `available`.
- `type`: tên chứa `rtdetr` thì `rtdetr`, không thì `yolo`.
- Xóa kiểm tra job đang chạy trước, không giữ lock model trong lúc giữ lock job.

### `JobService`

- Hàng đợi + một thread daemon. Một job tại một thời điểm.
- RAM + `workspace/jobs/<id>/job.json`. Progress ghi đĩa tối đa mỗi 1 giây, hoặc khi `done==total`.
- Restart: job `queued`/`running` → `failed`, message đúng `Server khởi động lại làm gián đoạn job`.
- Backend ghi job.json rồi gửi ID qua `POST /jobs/{id}` nội bộ. Sandbox dựng PipelineConfig từ job.json và dữ liệu dùng chung, trả về tên thư mục kết quả.
- Backend đọc tiến độ từ `GET /jobs/{id}` nội bộ mỗi 0,2 giây và chuyển yêu cầu hủy qua `POST /jobs/{id}/cancel`. Nếu quá 60 giây không được hỏi trạng thái, worker yêu cầu dừng ở lần cập nhật tiến độ tiếp theo.
- Sandbox ưu tiên `gt_yolo/` khi có và gọi `prepare()` rồi `run(progress_cb, cancel_event)`.
- Xin `cuda*` mà `pipe.device=="cpu"` → warning `cuda_unavailable_fallback_cpu`.
- `summary.missing_classes_in_model` không rỗng → warning `classes_not_in_model`.
- Mọi class đều không có trong model: `prepare()` ném lỗi, job `failed`. Không bịa kết quả rỗng.
- Không GT → warning `no_gt`. `mAP` / `correction_rate` là `null`, không phải 0.
- Báo cáo: `summary.json`, `report.json`, `error_report.json` đọc thư mục job trước (đúng chỗ `_write_reports` ghi), rồi fallback `<stem>_output`. `class_resolution.json` đọc `<stem>_output` trước, rồi thư mục job.
- Result bỏ khối `report` lồng nhau. `per_image` = `report.per_image`, `errors` = `error_report.errors`.
- `classes` trên body: mảng string hoặc int (không bool), bỏ rỗng, trùng không phân biệt hoa thường thì giữ lần đầu, tối đa 64 ký tự và 100 phần tử. Rỗng hoặc null → `None` (mọi class). Khi có GT, tên và ID trong classes thuộc hệ lớp GT.
- Xử lý logic gắn job vào series (tự cấp phát round, check `slot_conflict`, check hash dataset). Snapshot metadata vào `job.json`.

### `CompareService`

- Với `job_ids` hoặc `group_id`, các job phải `done`. API đối chiếu ID/hash ảnh và GT, `classes`, `skip_missing_gt` và bốn ngưỡng `conf_threshold`, `eval_conf`, `iou_threshold`, `correction_iou`. Lệch thì trả `409 unfair_compare` kèm `diff`. Cùng SHA-256 nhưng khác mapping sinh cảnh báo `class_map_mismatch`. Với checkpoint khác nhau, so phạm vi GT vì ID model có thể khác.
- `precision` / `recall` / `f1` từ `summary.detection_counts`.
- `fps` từ `summary.latency.fps`, không tự tính.
- `correction_ops` từ `summary.correction.ops`.
- `per_class`: union, sort tên, class thiếu là `null`.
- `delta` = giá trị job trừ giá trị mốc (`first` hoặc `previous`). Vế thiếu dữ liệu thì Δ là `null`. API trả Δ cho mAP, mAP50, mAP75, precision, recall, F1, latency, FPS và correction rate. So hai lượt ở giao diện dùng một lời gọi `job_ids` cho mỗi cặp cùng slot.
- Warning không chặn: `device_mismatch`, `class_set_mismatch`.
- Duyệt timeline của series, tính delta so với round trước, xuất CSV.

### `PreviewService`

- Không nhận body. Job phải xem được result, có `gt_upload_id`, cả hai thư mục upload còn. Thiếu `class_resolution.model_classes` → `409`.
- Backend ghi `class_names.json`. Sandbox chạy lệnh sau.
  `preview_gt.py --gt --images --output <job>/preview_compare --preview-with-prelabel --prelabel <prelabel> --class-names class_names.json`
- Timeout 600s. Ảnh liệt kê là file có `_compare` trong stem, giữ đuôi gốc (không chỉ `.jpg`).

### `SeriesService`

- Quản lý file `workspace/series/<id>.json`. Cung cấp hàm lock và tăng `last_round`.

## Schema

| File                 | Nội dung                                             |
| -------------------- | ---------------------------------------------------- |
| `schemas/common.py`  | `Warning`, lỗi, trang file/ảnh                       |
| `schemas/health.py`  | health                                               |
| `schemas/models.py`  | item + list                                          |
| `schemas/uploads.py` | list, detail, create (kèm `skipped`, `notice`), pair |
| `schemas/jobs.py`    | `JobCreateRequest` và response list/detail/result    |
| `schemas/compare.py` | job, delta, response                                 |

`JobCreateRequest` không còn `ann_format`, `gt_geometry`, `batch_size`, `map_backend`, `include_missing_gt`.

## Mã lỗi hay gặp

| Mã                             | HTTP | Khi                                                    |
| ------------------------------ | ---- | ------------------------------------------------------ |
| `invalid_params`               | 422  | Thiếu / sai kiểu                                       |
| `not_found`                    | 404  | Không có, hoặc id sai regex                            |
| `invalid_kind`                 | 400  | `kind` không phải `images`/`gt`                        |
| `images_required`              | 400  | `voc`/`supervisely`/`datasetninja` chưa link ảnh       |
| `invalid_gt`                   | 400  | `coco` không đúng 1 json                               |
| `no_valid_files`               | 400  | Không còn file hợp lệ                                  |
| `invalid_archive`              | 400  | Zip hỏng                                               |
| `too_large` / `too_many_files` | 400  | Quá 2GB hoặc 5000 file                                 |
| `already_linked`               | 409  | Đích đã có link                                        |
| `upload_in_use`                | 409  | Job `queued`/`running` đang giữ upload                 |
| `model_exists`                 | 409  | Trùng tên `.pt`                                        |
| `model_in_use`                 | 409  | Job `queued`/`running` đang giữ model                  |
| `model_not_found`              | 400  | Không có file và không trong whitelist                 |
| `unfair_compare`               | 409  | Lệch cấu hình / hash / threshold (trả kèm mảng `diff`) |
| `conflict`                     | 409  | Sai trạng thái job                                     |
| `no_gt`                        | 400  | Preview mà job không có GT                             |
| `preview_failed`               | 500  | Subprocess preview lỗi                                 |
| `dataset_changed`              | 409  | Upload đã đổi hash so với snapshot của series          |
| `series_config_conflict`       | 409  | Body gửi lên trái với config series (kèm `diff`)       |
| `already_in_series`            | 409  | `job_id` muốn tái sử dụng đã thuộc series khác         |
| `slot_conflict`                | 409  | 2 model dùng chung 1 slot (A, B) trong cùng round      |
| `job_not_done`                 | 409  | Compare/attach với job chưa `done`                     |
| `upload_missing`               | 409  | Preview mà upload nguồn đã bị xóa                      |
| `import_not_allowed`           | 403  | `from-path` ngoài whitelist hoặc feature bị tắt        |

## Đã xóa / gộp

- `api/schemas.py` monolith (job còn `ann_format`, `include_missing_gt`, `batch_size`, `map_backend`).
- Hai hàm parse id riêng → một `require_id`.
- Helper stem tự viết → `Path.stem` / `pipe.model_name`.
- Một chỗ tính NaN, một `safe_join`, một `paginate`, một `stream_to_disk`, một `swap_dir`, một cặp json.
- Compare không đọc `class_map` từ đĩa, không tự tính fps, không đoán device từ log.
- Preview không nhận `class_names` trong body.
- Result không bọc thêm object `report`.

## Doc endpoint

FastAPI phục vụ Swagger UI ở `/docs` và schema ở `/openapi.json`. Nguồn hợp đồng nằm trong `backend_api/routers/` và `backend_api/schemas/`.

### Nhật ký API

- Backend ghi vào console và `workspace/api.log`, với nguồn là tên module, ví dụ `backend_api.routers.uploads` hoặc `backend_api.services.upload_service`. Log request dùng module của router nhận request, mức `WARNING` cho 4xx và `ERROR` cho 5xx. Dòng log cũ vẫn giữ nguồn `prelabel_api`.
- `GET /logs/files` liệt kê `api.log` và các file xoay vòng hiện có từ `api.log.1` đến `api.log.5`. `GET /logs` nhận `file`, `level`, `source`, `q`, `offset` và `limit` (tối đa 200). Kết quả trả từ mới đến cũ, giữ nội dung nhiều dòng và hỗ trợ tìm từ khóa không phân biệt hoa thường.
- Hai endpoint chỉ mở các tên file trên. Ngoài loopback, cấu hình Compose cho phép IP gateway của bridge khi bật `M25_LOOPBACK_BRIDGE=1`. Chỉ dùng tùy chọn này khi publish API trên loopback và tắt proxy headers. Giữ chúng ở mạng nội bộ khi triển khai qua reverse proxy. Với file lớn hơn 5 MiB, API chỉ tìm trong 5 MiB cuối.

### Event thông báo

`GET /events` mở một luồng SSE cho dashboard. Trường SSE `id:` là con trỏ kết nối lại. JSON của từng sự kiện có `id` ổn định cho thao tác, `kind`, `state`, `label` và có thể kèm `group_id`, `progress` (0–100), `eta_seconds`. Mỗi lần cập nhật ghi tiếp vào cùng thông báo theo ID trong giao diện.

| Luồng | ID | Trạng thái |
| --- | --- | --- |
| Upload ảnh, GT, model, thay upload và nhập từ đường dẫn | `upload:<id>`. Frontend gửi `X-Event-Id` gồm 32 ký tự hex; backend tạo ID nếu client không gửi ID hợp lệ. | `uploading` → `processing` → `done` / `failed`; `cancelled` nếu ngắt kết nối trong lúc nhận file. |
| Job Benchmark | `job:<job_id>` | `queued` → `running` → `done` / `failed` / `cancelled`. Job đang chờ có thể hủy trực tiếp. |

Middleware đo byte của multipart khi có Content-Length. Job tính % theo số ảnh và ước tính thời gian còn lại từ tốc độ trung bình đo được. Trạng thái mới ghi vào `api.log` với nguồn `backend_api.events`. Kho replay trong RAM giới hạn 256 bản cập nhật và 128 thao tác kết thúc, dành cho một Uvicorn worker. Khởi động lại sẽ mất lịch sử thông báo trong RAM; tình trạng job vẫn đọc từ `job.json`. Hủy request sau khi server đã bắt đầu convert không bảo đảm hoàn tác dữ liệu.

Collection Bruno: `artifacts/prelabel-eval-api-bruno.zip`.

## Giới hạn đã biết

- Bộ lọc `gt_geometry` áp dụng lúc convert upload. Job chạy trên GT đã chuẩn hóa thành box YOLO, vì vậy `summary.gt_geometry` dùng thiết lập pipeline và không phản ánh lựa chọn lọc ban đầu.
- Bổ sung Δ cho các chỉ số còn thiếu đang chờ quyết định. Xem [API_PROPOSALS.md](../audit/API_PROPOSALS.md).

## Kiểm thử và lịch sử

- 2026-12-10: Khôi phục schema job cho lượt chạy, slot, reuse và route job detail/result/logs/preview. Kiểm thử ASGI đã xác nhận một job không GT và hai lượt A/B chạy nối tiếp.
- 2026-12-11: Cập nhật multipart, bỏ bản ZIP trung gian và chỉ giữ GT chuẩn hóa sau chuyển đổi. `api.log` ghi thời gian nhận và phân tích multipart (gồm cả việc ghi file tạm), ghi/giải nén, chuyển GT, tính hash và ghi metadata ở các luồng đã đo.
- Kiểm thử lần gần nhất: 2.000 file lẻ được chấp nhận, bốn ca kiểm thử upload GT/ZIP và chín ca metrics đạt. Xem [chẩn đoán upload](../audit/UPLOAD_DIAGNOSIS.md), [bảng nghiệm thu](../audit/CHANGES.md) và [đề xuất API](../audit/API_PROPOSALS.md). Báo cáo cũ trong `audit/AUDIT_REPORT.md` mô tả trạng thái trước các bản sửa.

## Cập nhật workflow 12/12/2026

Khi tạo job, gửi images_revision, gt_revision và models[].expected_sha256 nếu có. API đối chiếu lại dataset và phiên bản file sau khi đọc mapping. Xung đột trả 409. Job lưu model_meta kèm SHA-256 khi có checkpoint cục bộ. Chỉ đưa nhóm vào hàng đợi sau khi ghi job và series thành công. Nếu ghi lỗi, dọn job mới và khôi phục job tái sử dụng. Cơ chế này không bảo đảm khôi phục sau mất điện. Round có cả done và failed được báo failed.

## Mapping và quy trình benchmark

GET /runners trả thêm hint. POST /models/{name}/mapping kiểm tra phạm vi GT trước khi đọc checkpoint. Tên GT trùng sau khi bỏ khoảng trắng và chuẩn hóa hoa thường hoặc danh sách lớp GT rỗng bị từ chối. Có thể chạy không GT bằng cách không gửi gt_upload_id.

GET /jobs/{id} có progress.stage (prepare, predict, report). SSE job gửi stage cùng event ID. Dùng status cho queued, failed, cancelled và done. Report gồm tổng hợp và ghi file. Không suy ra done từ phần trăm ảnh.
