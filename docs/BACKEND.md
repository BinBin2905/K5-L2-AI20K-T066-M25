# Backend · vận hành và hợp đồng

## Theo dấu một yêu cầu

- `services/model_service.py` quản lý file và metadata dưới WORKSPACE/models. Upload không nhận .api. Worker đọc lớp qua runner trước khi chạy. Xem [hợp đồng từng nguồn](RUNNERS.md).
- `services/job_service.py` điều phối job qua sandbox_client. Với mẫu managed, image_manager_client cấp runtime và thu hồi khi kết thúc. [Vòng đời và quyền](DYNAMIC_CONTAINER.md).
- `routers/compare.py` nhận POST /compare/analysis với baseline_id và candidate_id trên query string. `services/qwen.py` kiểm tra cặp job và chọn nhóm lỗi. Qwen nhận loại lỗi cùng hai số đếm, không nhận ảnh.
- `routers/logs.py` bảo vệ /logs và /logs/files. Nếu gặp 403 local_only qua /api, kiểm tra M25_LOOPBACK_BRIDGE, gateway, DNS frontend và địa chỉ cuối mà Nginx nối vào X-Forwarded-For. Giữ cổng host ràng buộc 127.0.0.1. Kiểm tra bằng backend_api/test_logs.py.

[Luồng xử lý](WORKFLOW.md) · [Chạy local](README.md) · [OpenAPI local](http://127.0.0.1:8000/openapi.json)

Dùng `python -m backend_api` từ gốc. [core.py](../backend_api/core.py) giữ cài đặt, lỗi và đường dẫn. [routers](../backend_api/routers/) nhận request, [schemas](../backend_api/schemas/) kiểm tra cấu trúc, [services](../backend_api/services/) điều phối. API gọi worker qua HTTP, không cần import pipeline hay PyTorch để khởi động.

## Hợp đồng cho hai luồng tích hợp

Đường dẫn trong bảng dùng với backend trực tiếp. Qua Nginx, thêm tiền tố /api. Ví dụ GET /models trở thành GET /api/models. Không thêm tiền tố này vào URL dịch vụ dự đoán nếu nhà cung cấp không quy định.

| Lệnh | Đầu vào và kết quả |
|---|---|
| GET /models/access | Trả demo để giao diện hiển thị quyền. Backend luôn tự kiểm tra lại. |
| GET /models | Trả name, display_name, sha256 và api_url. Chỉ có giá trị api_url khi được phép quản lý kết nối qua web. |
| POST /models/connect-api | Gửi url và display_name tùy chọn. Kiểm tra quyền, health và classes rồi trả 201 kèm name và classes. |
| PUT /models/{name}/api | Gửi url, display_name tùy chọn và expected_sha256 từ GET /models. Giữ tên file. Trả 409 nếu URL trùng, cấu hình URL đã đổi hoặc job đang sử dụng. |
| DELETE /models/{name} | Gỡ model không bận. Với .api chỉ gỡ mục web được phép. Dùng /image-submissions cho managed-*.api. |
| GET /models/{name}/classes?framework=external | Đọc lại lớp của API hiện có. Với tên managed, dùng metadata đã duyệt. |
| GET /image-submissions/availability | Không cần khóa. Trả mode disabled, simulation hoặc docker. Tách lỗi manager_unavailable khỏi trạng thái disabled. |
| GET /image-submissions | X-Image-Key xác định vai trò và danh sách chung. Không trả khóa trong kết quả. |
| POST /image-submissions/fixtures | Vai trò submit gửi JSON name và version. Đọc trạng thái sau khi kiểm thử nền hoàn tất. |
| POST /image-submissions/registry | Người gửi hoặc demo gửi name, version, reference. Trả 202, đọc trạng thái qua danh sách. |
| PUT /image-submissions/{id} | Cùng quyền gửi. Nhận name, version và reference nếu là Registry. Giữ ID và loại nguồn, trả 202 rồi kiểm thử và duyệt lại. Bản ready ở chế độ thường cần thu hồi trước. |
| DELETE /image-submissions/{id} | Người duyệt hoặc demo gỡ đăng ký không bận, giữ cache và Registry. |
| POST /image-submissions?name=...&version=... | Tương thích TAR cũ, chỉ cách ly. |
| GET /image-submissions/{id}/report | Đọc lịch sử, lớp, digest của mẫu hoặc mã băm TAR. |
| POST /image-submissions/{id}/approve?digest=... | Vai trò review. Chỉ mẫu đang chờ duyệt và đúng digest. Các thao tác reject và revoke có điều kiện theo trạng thái. |
| POST /jobs | Với nguồn external, đặt model và expected_sha256 theo name và sha256 từ GET /models trong từng ModelSpec, bật allow_external khi đã xác nhận. Ngoài demo, mẫu managed cần X-Image-Key của người gửi. |

**Vùng dữ liệu** — Backend tạo file tạm `.probe-*.api` trong models để worker kiểm tra. Khi đã có lớp, backend kiểm tra job, phiên bản và URL trùng rồi thay file. Nếu kết nối lỗi, cấu hình cũ vẫn dùng được. Tên hiển thị, thời điểm lưu và SHA-256 nằm trong `models/.metadata/{name}.json`. Tên managed-{id}.api là mục ảo. Thư mục cách ly của manager độc lập với workspace. Thay đổi allowlist không tự xóa API đã lưu.

**Giới hạn truy cập** — danh sách model thuộc workspace chung. Người truy cập có thể thêm, sửa hoặc gỡ API web còn được phép. File quản trị thiếu metadata, cấu hình đã đổi ngoài ứng dụng và tên managed không có nút sửa. Xem [quy tắc tương thích demo](RUNNERS.md#đăng-ký-qua-giao-diện). Cần kiểm soát truy cập ở tầng triển khai trước khi dùng dữ liệu riêng. Không gắn Docker socket cho frontend, backend hoặc worker.

## Dữ liệu và thao tác

| Mục đích | Đường dẫn và điều kiện |
|---|---|
| Kiểm tra | GET /health hỏi worker về CUDA. GET /runners lấy danh sách adapter. |
| Nhập | POST /uploads với kind images hoặc gt. POST /uploads/pair nhận đồng thời cả hai. GT liên kết 1–1 với bộ ảnh. POST /uploads/from-path chỉ đọc dưới ALLOWED_IMPORT_ROOTS. |
| Quản lý | GET /uploads/{id}/files phân trang. PUT /uploads/{id} thay dữ liệu. DELETE mặc định cascade=true có thể xóa cả bộ liên kết. Tải bản sao trước khi xóa. |
| Model | GET, POST /models, PUT /models/{name}/api và DELETE /models/{name}. GET /models/{name}/classes rồi POST /models/{name}/mapping với framework, gt_id và phạm vi. |
| Chạy | POST /jobs nhận 1–8 model khác nhau, mặc định slot A–H. Trả 202 khi có job mới, 200 khi chỉ dùng lại. GET /jobs/{id} theo dõi, POST /jobs/{id}/cancel yêu cầu dừng. |
| Kết quả | GET /jobs/{id}/result, /logs, /images hoặc /files/{path} dưới job. POST /jobs/{id}/preview-compare tạo đối chiếu. PATCH sửa ghi chú. DELETE xóa job. |
| So sánh | GET /compare chọn một trong job_ids, group_id, series_id. Thêm format=csv để tải. /series lưu dataset, cấu hình và các vòng chạy. |
| Quan sát | GET /events truyền SSE. GET /logs/files và /logs dành cho truy cập local được phép. |
| Docker Images | [/image-submissions và runtime](DYNAMIC_CONTAINER.md) tắt mặc định. |

Ví dụ body POST /jobs khi đã có bộ ảnh và model tin cậy trong thư viện. Thay ID và tên file thật trước khi gửi.

```json
{"images_upload_id":"0123456789ab","models":[{"model":"detector.pt","framework":"custom"}],"device":"cpu"}
```

Với GT, thêm gt_upload_id. Mapping nằm trong models[].class_map, khóa là tên GT, giá trị là ID model. Thêm expected_sha256 để khóa phiên bản. Giao diện còn gửi revision của bộ ảnh và GT. Với API ngoài cần xác nhận allow_external và SHA. [Quy tắc nguồn](RUNNERS.md).

## Khi điều tra lỗi

- **400/422** kiểm tra dữ liệu, loại tệp, lớp, ngưỡng và tham số. Trường rounds dùng các số cách nhau bằng dấu phẩy.
- **409** kiểm tra job còn chạy, liên kết, phiên bản, dữ liệu hoặc ngưỡng khác nhau. So sánh job cần cùng ID và hash ảnh/GT, phạm vi lớp, chính sách thiếu GT và bốn ngưỡng. Khi so tốc độ hãy tự kiểm tra thiết bị thực tế.
- **503** đọc trường error. Với sandbox_unavailable, kiểm tra worker ở cổng 9000 từ môi trường backend. Compose không công bố cổng worker ra host. Với manager_unavailable, kiểm tra dịch vụ 9010 và cấu hình [Image Manager](DYNAMIC_CONTAINER.md).
- Nếu job failed, lấy ID, đọc log và error_report.json. Sau restart, kiểm tra job bị gián đoạn trước khi tạo lại. Không coi tiến độ 100% là bằng chứng đã tổng hợp xong.

## Cấu hình

[.env.example](../.env.example) liệt kê URL và biến tùy chọn. Với backend, biến tiến trình ưu tiên hơn .env rồi .env.example. Chỉ đưa dữ liệu công khai vào VITE_*. FRONTEND_URL liên quan Vite và CORS, VITE_API_URL quyết định địa chỉ API, SANDBOX_URL nối worker. Đổi xong phải restart, build lại FE nếu dùng bản tĩnh. ALLOWED_IMPORT_ROOTS trên Windows phân cách bằng dấu chấm phẩy.

Upload file, giải nén ZIP và nhập từ đường dẫn được phép dùng chung hàm ghi dữ liệu có giới hạn dung lượng. Import từ đường dẫn yêu cầu ALLOWED_IMPORT_ROOTS và không nhận thư mục chứa kho upload.

WORKSPACE mặc định là workspace. Thư mục uploads và uploads_meta giữ dữ liệu nhập và metadata, models giữ model, jobs giữ kết quả theo ID, series giữ lịch sử. Không chia sẻ cùng thư mục cho hai stack đang chạy. Tránh sửa tay trong lúc có job.

[Compose](../compose.yaml) chạy frontend, backend, sandbox và Qwen. Backend kết nối Qwen qua http://qwen:8080. Backend gọi http://sandbox:9000 nội bộ. M25_DATA chọn thư mục dùng chung, M25_API_PORT và M25_WEB_PORT chọn cổng host. Ví dụ `${M25_API_PORT:-8000}` dùng 8000 khi biến trống hoặc chưa đặt. Tên project Compose có thể đặt với -p. Dùng cùng tên project khi dừng. [Cấu hình GPU](../compose.gpu.yaml) là phần bổ sung tùy chọn. Để chạy mẫu tin cậy theo job, thêm [compose.dynamic.yaml](../compose.dynamic.yaml) theo [hướng dẫn](DYNAMIC_CONTAINER.md).
