# Ngoài phạm vi Q1–Q6

> [Runner 2D](../docs/RUNNERS.md) · Khi phân tích chênh lệch mAP, kiểm tra padding, mapping và thiết bị thực tế. PT mặc định và ONNX tĩnh có thể khác kích thước suy luận.


- STATIC — `be/api/` có các route và service trùng tên với `backend_api/`. README khởi động `backend_api.main:app`; cần xác định nơi triển khai `be/api/` trước khi hợp nhất.
- STATIC — Trong `backend_api/services/compare_service.py`, trạng thái round không có job active/cancelled và có job lỗi rơi về `statuses[0]`. Nếu job đầu hoàn tất và job thứ hai thất bại, trạng thái nhóm có thể là `done`. UI mới đọc trạng thái từng slot.
