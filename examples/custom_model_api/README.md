# Mẫu API local

Chọn [tự chạy API trên Windows](../../docs/THUC_HANH_LOCAL.md#custom-api) hoặc [mẫu Docker trong M25](../../docs/WORKFLOW.md). Khi gọi model_api(token), ứng dụng dùng HTTP và Bearer. Khi chạy server.py làm entrypoint Docker, chương trình đọc stdin và ghi stdout qua manager. Không trỏ trình duyệt tới container mẫu để tìm /predict.

- **HTTP**. [server.py](server.py) cung cấp `model_api(token)`. `GET /health` trả trạng thái ok, `GET /classes` trả lớp person ID 0. `POST /predict` nhận multipart image, conf, iou và trả predictions dạng xyxy pixel. Cả ba route yêu cầu Bearer. Khai báo token ở worker. Trong [Custom API](../../docs/RUNNERS.md#đăng-ký-qua-giao-diện), thêm hoặc sửa URL gốc và xác minh lớp trước khi chạy.
- **Docker**. [Dockerfile](Dockerfile) đóng gói mẫu stdin/stdout. [Dockerfile.invalid](Dockerfile.invalid) dùng để thử từ chối. Đọc [điều kiện Registry](../../docs/IMAGE_INTAKE.md) trước khi đăng ký. Sau khi sửa reference, cần kiểm thử và duyệt lại Image ID.

Trên ảnh trắng 100 × 100 với conf ≤ 0.99, mẫu trả box [10, 20, 90, 80], confidence 0.99. Ảnh đen trả danh sách rỗng. Đây là phép thử giao thức. [yolo.py](yolo.py) cung cấp dịch vụ YOLO tùy chọn theo [workflow](../../docs/WORKFLOW.md).

Chạy từ gốc repo bằng `python -X utf8 audit/dynamic_smoke.py`. Khi ghim ID của image build từ [Dockerfile](Dockerfile), phần infer chạy trong container qua stdin và stdout. API HTTP vẫn nằm trong manager. Server mẫu chỉ sống trong thời gian kiểm thử hoặc job. Xem [hướng dẫn mở giao diện](../../docs/DYNAMIC_CONTAINER.md).
