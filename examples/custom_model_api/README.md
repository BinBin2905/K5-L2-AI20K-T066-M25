# Mẫu API local

Chọn [tự chạy API trên Windows](../../docs/THUC_HANH_LOCAL.md#custom-api) hoặc [mẫu Docker trong M25](../../docs/WORKFLOW.md). Khi gọi model_api(token), ứng dụng dùng HTTP và Bearer. Khi chạy server.py làm entrypoint Docker, chương trình đọc stdin và ghi stdout qua manager. Không trỏ trình duyệt tới container mẫu để tìm /predict.

Ảnh 100 × 100 có pixel sáng ở ngưỡng 0.25 trả một khung person [10,20,90,80], điểm 0.99. Ảnh đen không có khung. Đây là fixture kiểm thử đường truyền.

[server.py](server.py) cung cấp model_api(token) cho Image Manager. GET /health trả trạng thái ok, GET /classes trả lớp person ID 0. POST /predict nhận multipart image, conf, iou và trả predictions dạng xyxy pixel. Cả ba route đều kiểm tra Bearer token.

Ảnh đen trả danh sách rỗng. Trên ảnh trắng 100 × 100 với conf ≤ 0.99, mẫu trả box [10, 20, 90, 80], confidence 0.99. Mục đích là kiểm thử giao thức, không đo hiệu quả detector.

Chạy từ gốc repo bằng `python -X utf8 audit/dynamic_smoke.py`. Khi ghim ID của image build từ [Dockerfile](Dockerfile), phần infer chạy trong container qua stdin và stdout. API HTTP vẫn nằm trong manager. Server mẫu chỉ sống trong thời gian kiểm thử hoặc job. Xem [hướng dẫn mở giao diện](../../docs/DYNAMIC_CONTAINER.md).
