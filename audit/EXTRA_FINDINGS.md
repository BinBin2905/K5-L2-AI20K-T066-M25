# Ngoài phạm vi Q1–Q6

- STATIC — `be/api/` có các route và service trùng tên với `backend_api/`. README khởi động `backend_api.main:app`; cần xác định nơi triển khai `be/api/` trước khi hợp nhất.
- STATIC — Trong `backend_api/services/compare_service.py`, trạng thái round không có job active/cancelled và có job lỗi rơi về `statuses[0]`. Nếu job đầu hoàn tất và job thứ hai thất bại, trạng thái nhóm có thể là `done`. UI mới đọc trạng thái từng slot.
