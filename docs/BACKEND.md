# Backend · vận hành và hợp đồng

[Luồng xử lý](WORKFLOW.md) · [Chạy local](README.md) · [OpenAPI local](http://127.0.0.1:8000/openapi.json)

Dùng `python -m backend_api` từ gốc. [core.py](../backend_api/core.py) giữ cài đặt, lỗi và đường dẫn. [routers](../backend_api/routers/) nhận request, [schemas](../backend_api/schemas/) kiểm tra cấu trúc, [services](../backend_api/services/) điều phối. API gọi worker qua HTTP, không cần import pipeline hay PyTorch để khởi động.

## Dữ liệu và thao tác

| Mục đích | Đường dẫn và điều kiện |
|---|---|
| Kiểm tra | GET /health hỏi worker về CUDA. GET /runners lấy danh sách adapter. |
| Nhập | POST /uploads với kind images hoặc gt. POST /uploads/pair nhận đồng thời cả hai. GT liên kết 1–1 với bộ ảnh. POST /uploads/from-path chỉ đọc dưới ALLOWED_IMPORT_ROOTS. |
| Quản lý | GET /uploads/{id}/files phân trang. PUT /uploads/{id} thay dữ liệu. DELETE mặc định cascade=true có thể xóa cả bộ liên kết. Tải bản sao trước khi xóa. |
| Model | GET, POST /models và DELETE /models/{name}. GET /models/{name}/classes rồi POST /models/{name}/mapping với framework, gt_id và phạm vi. |
| Chạy | POST /jobs trả 202 khi có job mới, 200 khi chỉ dùng lại. GET /jobs/{id} theo dõi, POST /jobs/{id}/cancel yêu cầu dừng. |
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
- **503** đọc trường error. Với sandbox_unavailable, gọi trực tiếp cổng 9000. Với manager_unavailable, kiểm tra dịch vụ 9010 và cấu hình [Image Manager](DYNAMIC_CONTAINER.md).
- Nếu job failed, lấy ID, đọc log và error_report.json. Sau restart, kiểm tra job bị gián đoạn trước khi tạo lại. Không coi tiến độ 100% là bằng chứng đã tổng hợp xong.

## Cấu hình

[.env.example](../.env.example) liệt kê URL và biến tùy chọn. Với backend, biến tiến trình ưu tiên hơn .env rồi .env.example. Chỉ đưa dữ liệu công khai vào VITE_*. FRONTEND_URL liên quan Vite và CORS, VITE_API_URL quyết định địa chỉ API, SANDBOX_URL nối worker. Đổi xong phải restart, build lại FE nếu dùng bản tĩnh. ALLOWED_IMPORT_ROOTS trên Windows phân cách bằng dấu chấm phẩy.

WORKSPACE mặc định là workspace. Thư mục uploads và uploads_meta giữ dữ liệu nhập và metadata, models giữ model, jobs giữ kết quả theo ID, series giữ lịch sử. Không chia sẻ cùng thư mục cho hai stack đang chạy. Tránh sửa tay trong lúc có job.

[Compose](../compose.yaml) đóng gói ba service cố định. Backend gọi http://sandbox:9000 nội bộ. M25_DATA chọn thư mục dùng chung, M25_API_PORT và M25_WEB_PORT chọn cổng host. Ví dụ `${M25_API_PORT:-8000}` dùng 8000 khi biến trống hoặc chưa đặt. Tên project Compose có thể đặt với -p. Dùng cùng tên project khi dừng. [Cấu hình GPU](../compose.gpu.yaml) là phần bổ sung tùy chọn. Không có dịch vụ quản lý image động trong Compose hiện tại.
