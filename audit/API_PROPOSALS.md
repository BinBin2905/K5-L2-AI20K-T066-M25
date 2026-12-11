# Đề xuất API cần duyệt

| ID | Đề xuất cần duyệt | Mức | Duyệt (Y/N) |
| --- | --- | --- | --- |
| API-01 | Mở rộng Δ của GET /compare cho các trường còn thiếu trong bảy nhóm, gồm độ đo theo lớp và thống kê lỗi nếu cần. Tái dùng phép kiểm tra công bằng và khóa slot. UI đang hiển thị giá trị tuyệt đối và Δ do máy chủ trả. | Trung bình | |
| API-02 | Thêm `class_map` vào kiểm tra công bằng cho các cặp cùng slot, trả 409 `unfair_compare` và `diff` theo shape hiện tại. `FAIRNESS_KEYS` và `fairness_view()` trong `backend_api/services/job_service.py` hiện bỏ qua trường này. Việc mọi so sánh dùng chung endpoint có cần so `class_map` hay chỉ khi so cùng slot cần chốt, vì hai model khác kiến trúc trong cùng Series có thể cần map khác nhau. | Cao | |

Q4 dùng hai lời gọi `GET /compare?job_ids=...`, một lời gọi cho mỗi slot. Backend đã tính Δ cho mAP, mAP50, mAP75, precision, recall, F1, độ trễ, FPS và tỷ lệ sửa nhãn. Không cần endpoint mới để so sánh các chỉ số đó.

Q1 giữ HTTP upload đồng bộ với UI hai giai đoạn. Chỉ cân nhắc phản hồi 202 và poll nếu phép đo trên dữ liệu thật cho thấy thời gian xử lý sau khi gửi là vấn đề.
