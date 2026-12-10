# PreLabel Eval API — đã làm và chú thích

Bọc FastAPI quanh script refactor (`script/`). Không thêm dependency, không DB, không Celery, không endpoint gộp upload+chạy+so sánh.

`sys.path` trỏ `script/` đúng một lần trong `api/core.py`. Script được import ở đầu service, không import lười.

## Đã làm

- Tách `api/` thành router (chỉ nhận request) và service (nghiệp vụ).
- GT chuyển sang YOLO ngay khi upload (`convert_to_yolo`). Job luôn nhận GT YOLO, không gửi `ann_format` / `gt_geometry`.
- Lọc class trên job: `classes` (tên hoặc id) và `class_map`.
- Upload / xóa file `.pt` (`POST` / `DELETE /models`).
- Một request tạo 1 hoặc 2 job, cùng `group_id`, một worker GPU chạy lần lượt.
- So sánh fairness: lệch dataset hoặc ngưỡng thì `409`, không so bừa.
- Schema theo từng router. Doc endpoint nằm ở các file cùng thư mục.
- Gộp helper trùng: id, json, path, stream, phân trang, NaN.

## Cây

```
api/
  main.py            app, CORS, handler lỗi, khởi tạo service
  core.py            Settings, ApiError, helper dùng chung
  logging_conf.py    console + workspace/api.log, log mỗi request
  schemas/           pydantic theo router
  routers/           HTTP, không nghiệp vụ
  services/          upload, model, job, compare, preview
script/              pipeline thật (không sửa hành vi)
api_docs/            mô tả cho frontend
workspace/           uploads, uploads_meta, jobs, models, api.log
```

## Luồng

1. `POST /uploads` hoặc `POST /uploads/pair` — GT không phải YOLO thì convert trước khi trả response.
2. Tuỳ chọn `POST /models` nếu chạy file `.pt` của mình.
3. `POST /jobs` — 1 hoặc 2 model. Không gửi `gt_upload_id` thì chạy không GT, kể cả khi ảnh đang được link.
4. Poll `GET /jobs/{id}` đến `done`.
5. `GET /compare?job_ids=` khi mọi job `done` và cùng cấu hình.

Link ảnh ↔ GT chỉ để frontend quản lý. Tạo job không tự điền GT theo link.

- **Tình huống A**: Hai job đã `done` thì gọi `/compare` ngay.
- **Tình huống B**: Gửi lại `config` của job cũ (đổi `model` thành mảng `models`) để tạo job mới, đợi `done`, rồi so.

## `main.py`

- CORS: `localhost` và `127.0.0.1`, cổng `8501` và `3000`.
- `ApiError` → JSON gốc của exception (status do service chọn).
- Body sai kiểu → `422 invalid_params`: `missing`, `invalid[{field,reason}]`, `message`.
- `HTTPException` detail là dict thì trải ra gốc; detail là chuỗi thì `{error:http_error,message}`.
- Exception khác → `500 {error:internal_error,message:"Lỗi server"}`. Riêng preview lỗi subprocess là `500 preview_failed` (đoạn stderr), không dùng câu này.
- Thứ tự router: health, models, uploads, jobs, compare.

## `core.py`

| Thành phần                 | Chức năng                                                                     |
| -------------------------- | ----------------------------------------------------------------------------- |
| `Settings`                 | `WORKSPACE` (mặc định `./workspace`), `SCRIPT_DIR` (mặc định `<repo>/script`) |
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
| `GET /health` | Cache khởi động   | `{status, cuda_available, gpu_name, version}` |

### `routers/models.py`

Quản lý file mô hình (weights `.pt`).

| Endpoint                | Tham số / Ghi chú                                                | Chi tiết / Trả về                                                                                                                  |
| ----------------------- | ---------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `GET /models`           | —                                                                | Danh sách file `.pt` trong `workspace/models`, kèm metadata sidecar JSON (`sha256`, `size`, `type`, `uploaded_at`, `display_name`) |
| `POST /models`          | `201`, multipart field `file` (đúng 1 file), Form `display_name` | Upload file `.pt` kèm tên hiển thị thân thiện (`display_name`)                                                                     |
| `DELETE /models/{name}` | —                                                                | Xóa model; trả `409 model_in_use` + `job_ids` nếu job `queued`/`running` đang dùng                                                 |

Tên file: `^[\w.\-]+\.pt$`. `.pt` là pickle, có thể chạy mã tùy ý.

### `routers/uploads.py`

Quản lý upload ảnh và GT. `POST /uploads/pair` khai báo trước `/{upload_id}`.

| Endpoint                         | Tham số / Ghi chú                                                                       | Chi tiết / Trả về                                                                       |
| -------------------------------- | --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `POST /uploads`                  | multipart: `kind`, `files`, `name?`, `linked_upload_id?`, `ann_format?`, `gt_geometry?` | Tạo upload mới, trả về meta (gồm `content_hash`, `revision`)                            |
| `POST /uploads/pair`             | multipart: `images`, `gt`, `name?`, `ann_format?`, `gt_geometry?`                       | Tạo cặp upload ảnh + GT song song và link với nhau                                      |
| `POST /uploads/from-path`        | đường dẫn local (giới hạn bởi `ALLOWED_IMPORT_ROOTS`)                                   | Import trực tiếp từ ổ đĩa local, tự động copy và tính hash                              |
| `GET /uploads`                   | query: `kind?`, `unlinked?`                                                             | Danh sách uploads                                                                       |
| `GET /uploads/{id}`              | —                                                                                       | Meta (gồm `content_hash`, `revision`) + `classes` + `sample_files`                      |
| `GET /uploads/{id}/files`        | query: `offset`, `limit` (tối đa 500)                                                   | Danh sách file trong upload (phân trang)                                                |
| `GET /uploads/{id}/files/{path}` | —                                                                                       | File gốc, chặn thoát thư mục                                                            |
| `PUT /uploads/{id}`              | multipart                                                                               | Thay nội dung, giữ `id` / `kind` / link; tự động tăng `revision` lên 1 và tính lại hash |
| `DELETE /uploads/{id}`           | query: `cascade` (mặc định `true`)                                                      | Xóa upload (xóa cả phía link nếu `cascade=true`)                                        |

`gt_geometry` là một chuỗi cách bởi dấu phẩy (`rectangle,polygon`), không phải JSON list. Giá trị: `rectangle`, `polygon`, `line`. Mặc định `rectangle`.

### `routers/jobs.py`

Tạo và quản lý các job chạy mô hình.

| Endpoint                          | Tham số / Ghi chú                                                                                                                                | Chi tiết / Trả về                                                 |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------- |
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
- Một file `.zip` thì giải nén bằng stream, không `extractall`. Nhiều file thì giữ nguyên, tên có `/` được coi là đường dẫn tương đối.
- Bỏ file ẩn, `__MACOSX`, `..`, đường tuyệt đối. Trùng tên thêm `_1`. Đếm vào `skipped`.
- Meta nằm ngoài data: `workspace/uploads_meta/<id>.json`.
- Link 1-1, khác kind, đích chưa link. Validate trước khi ghi. Ghi hai meta trong lock.
- `kind=gt`:
  - `ann_format` mặc định `yolo`: không convert. Notice nói rõ là coi như YOLO. Thiếu `classes.txt` thì notice nói thêm.
  - `coco`: đúng 1 file `.json`, không cần ảnh.
  - `voc` / `supervisely` / `datasetninja`: bắt buộc đã link ảnh, nếu không `400 images_required`.
  - Convert xong thì đổi thư mục atomically, xóa bản gốc. `converted=true`, `classes` đọc từ `classes.txt`.
- `save_pair`: lưu ảnh và GT song song, convert GT bằng thư mục ảnh vừa lưu, rồi link. Lỗi thì xóa cả hai.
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
- `PipelineConfig` chỉ truyền: `model_path`, `input_path`, `output_dir` (thư mục job), `gt_path`, `gt_skip_missing`, `class_map` (dict), `classes`, `framework`, `ann_format="yolo"`, `correction_iou`, `conf_threshold`, `eval_conf`, `iou_threshold`, `device`.
- Không truyền `gt_geometry`, `categories`, `map_backend`, `batch_size` — dataclass giữ default.
- Sau khi tạo pipeline, lưu path thật: `prelabel`, `preview`, `output_subdir` (`<stem>_output`), `log`, `report_dir`.
- `prepare()` rồi `run(progress_cb, cancel_event)`. Counter copy từ `pipe.counters`.
- Xin `cuda*` mà `pipe.device=="cpu"` → warning `cuda_unavailable_fallback_cpu`.
- `summary.missing_classes_in_model` không rỗng → warning `classes_not_in_model`.
- Mọi class đều không có trong model: `prepare()` ném lỗi, job `failed`. Không bịa kết quả rỗng.
- Không GT → warning `no_gt`. `mAP` / `correction_rate` là `null`, không phải 0.
- Báo cáo: `summary.json`, `report.json`, `error_report.json` đọc thư mục job trước (đúng chỗ `_write_reports` ghi), rồi fallback `<stem>_output`. `class_resolution.json` đọc `<stem>_output` trước, rồi thư mục job.
- Result bỏ khối `report` lồng nhau. `per_image` = `report.per_image`, `errors` = `error_report.errors`.
- `classes` trên body: mảng string hoặc int (không bool), bỏ rỗng, trùng không phân biệt hoa thường thì giữ lần đầu, tối đa 64 ký tự và 100 phần tử. Rỗng hoặc null → `None` (mọi class). Backend không tự đối chiếu `model.names`.
- Xử lý logic gắn job vào series (tự cấp phát round, check `slot_conflict`, check hash dataset). Snapshot metadata vào `job.json`.

### `CompareService`

- So các job `done`. Phải giống: `images_upload_id`, `gt_upload_id`, `classes` (set, không hoa thường, không thứ tự; `null` và `[]` như nhau), `class_map` (`{}` khác `null`), `skip_missing_gt`, `conf_threshold`, `eval_conf`, `iou_threshold`, `correction_iou`. Lệch → `409 unfair_compare`.
- `precision` / `recall` / `f1` từ `summary.detection_counts`.
- `fps` từ `summary.latency.fps`, không tự tính.
- `correction_ops` từ `summary.correction.ops`.
- `per_class`: union, sort tên, class thiếu là `null`.
- `delta` = job sau trừ job đầu. Vế `null` thì delta `null`. Chỉ delta đi qua `finite_or_none`.
- Warning không chặn: `device_mismatch`, `class_set_mismatch`.
- Duyệt timeline của series, tính delta so với round trước, xuất CSV.

### `PreviewService`

- Không nhận body. Job phải xem được result, có `gt_upload_id`, cả hai thư mục upload còn. Thiếu `class_resolution.model_classes` → `409`.
- Ghi `class_names.json` rồi gọi:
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

`api_docs/README.md`, `health.md`, `models.md`, `uploads.md`, `jobs.md`, `compare.md`.

Collection Bruno: `artifacts/prelabel-eval-api-bruno.zip`.

## Cần xác nhận

1. `summary` / `report` / `error_report` được script ghi vào `cfg.output_dir` (thư mục job). `class_resolution.json` ghi vào `<stem>_output`. API đọc chỗ chính rồi fallback.
2. Mọi class trong `classes` đều vắng mặt trong model → job `failed`, không chạy tiếp.
3. Ảnh preview là `{stem}_compare{đuôi gốc}`, không luôn `.jpg`.
4. `confusion_matrix` đang bị comment trong summary. `AP50` / `AP75` từng class trong metrics đang là `null`.
5. `convert_to_yolo` bắt `images_dir` cả với COCO. COCO không link ảnh thì API truyền `Path(".")`.
6. Không truyền `gt_geometry` vào pipeline, nên `summary.gt_geometry` là default `["rectangle"]` dù lúc upload đã lọc polygon/line.
7. `map_backend` và `batch_size` còn trên dataclass, API cố ý không truyền.
8. `preview_failed` dùng stderr, không dùng câu `Lỗi server` của 500 chung.

## Kiểm toán hiện trạng 2026-12-10

Tên thư mục thực là `backend_api/`. OpenAPI xuất ở `audit/openapi.json` cho thấy `POST /jobs` hiện nhận `models: string[]`, `images_upload_id` bắt buộc và các ngưỡng, `device`, `framework`; schema không có `series_id`, `from_job_id`, `round_label`, `note`, hoặc `models[]` object. Vì `JobService.create` đọc `body.series_id`, ngay cả payload string đúng schema cũng không chạy được (F-01). Vì thế request/response hứa hẹn ở phần trên chưa phải hợp đồng hoạt động. `POST /jobs` khai báo 202 và service dự định trả 200 khi toàn reuse, nhưng nhánh reuse không thể tới qua schema hiện tại. `POST /series` nhận `name`, `description`, `images_upload_id`, `gt_upload_id` bắt buộc, `classes`, `skip_missing_gt`, bốn ngưỡng và `device`; route khai báo 201, không phải 200/202. `GET /series` trả `total/items` với mỗi item có `id`; `GET /series/{id}` trả `id`, `config`, `dataset`, `rounds`.

`series_id` là ID series lưu tại `workspace/series/<id>.json`; `SeriesService.begin_round` tăng `last_round`, sau đó `commit_round` thêm bản ghi lượt (`backend_api/services/series_service.py:143-170`). `slot` mặc định A/B, còn `class_map` theo từng model được service định xử lý (`backend_api/services/job_service.py:128-205`). `from_job_id` được service định dùng kế thừa config, `{job_id}` trong `models[]` định tái sử dụng job đã done; hiện schema chặn cả hai (F-01). `/compare` nhận đúng một trong `job_ids`, `group_id`, `series_id`; `format=csv` hoặc JSON. So sánh theo `job_ids`/`group_id` kiểm tra fairness trong `CompareService`, còn `baseline` truyền qua route nhưng bị bỏ khi vào nhánh series (F-13). Các định nghĩa delta/round phía trên cần xem cùng finding này.

**Workflow W1–W4:** W1 có route upload. W2/W4 hiện bị F-01/F-02 chặn; W3 còn bị thiếu giao diện tạo series (F-04) và baseline series (F-13). Các trang Reports/Workspace bị F-03 và F-05. Không coi đây là quy trình đã triển khai xong.

## Vấn đề đã biết

Xem F-01 đến F-05, F-13 trong `audit/AUDIT_REPORT.md`. `api_docs/` được nhắc ở trên nhưng không tồn tại; tài liệu này và OpenAPI là nguồn tham chiếu trong lần kiểm toán này.

## Changelog

- 2026-12-10: Thêm phần hiện trạng request/response, series/round/slot, compare và workflow để tách các cam kết cũ khỏi hợp đồng runtime đã xuất.

## Cập nhật sau sửa 2026-12-10

Các nhận định F-01, F-02 và F-13 phía trên mô tả trạng thái trước sửa. Schema và router job hiện hỗ trợ request series/reuse, detail/result/logs/images/files/cancel; compare theo group và series trả 200 với baseline `first`/`previous`. Kiểm thử ASGI cô lập đã chạy một job không GT, hai lượt A/B với hai model thật và xác nhận model sai không làm tăng `last_round`.
