# Đề xuất API cần duyệt

> [Runner 2D](../docs/RUNNERS.md) · Đối chiếu đề xuất cũ với API đang chạy. Framework đã chọn được theo model và mapping được kiểm tra trước khi xếp hàng với GT có metadata.


| ID | Đề xuất cần duyệt | Mức | Duyệt (Y/N) |
| --- | --- | --- | --- |
| API-01 | Mở rộng Δ của GET /compare cho các trường còn thiếu trong bảy nhóm, gồm độ đo theo lớp và thống kê lỗi nếu cần. Tái dùng phép kiểm tra công bằng và khóa slot. UI đang hiển thị giá trị tuyệt đối và Δ do máy chủ trả. | Trung bình | |
| API-02 | Đã triển khai cảnh báo class_map_mismatch khi cùng checkpoint khác mapping. So phạm vi GT giữa các model. | Cao | 12/12/2026 |

Q4 dùng hai lời gọi `GET /compare?job_ids=...`, một lời gọi cho mỗi slot. Backend đã tính Δ cho mAP, mAP50, mAP75, precision, recall, F1, độ trễ, FPS và tỷ lệ sửa nhãn. Không cần endpoint mới để so sánh các chỉ số đó.

Q1 giữ HTTP upload đồng bộ với UI hai giai đoạn. Chỉ cân nhắc phản hồi 202 và poll nếu phép đo trên dữ liệu thật cho thấy thời gian xử lý sau khi gửi là vấn đề.
