# Đọc kết quả M25

## Đọc một ví dụ trước khi chọn model

Trong ví dụ với một ảnh, GT có một vật thể. A tìm đúng một khung. B tìm đúng khung đó và thêm một khung dư có điểm thấp hơn. Recall của cả hai là 100%. Precision của A là 100%, của B là 50%. Cả hai đạt mAP 1,0 trong ví dụ này. Nếu ưu tiên ít sửa nhãn, chọn A. Khi dùng dữ liệu thật, xem nhiều ảnh đại diện và so riêng từng lớp trước khi kết luận.

Khi đọc đồ thị, kiểm tra GT, phạm vi lớp, ngưỡng và thiết bị. Nếu một nguồn không đo FPS, để trống khi so tốc độ. Chỉ dùng tổng thao tác để ước tính khối lượng sửa, không quy đổi sang giờ nếu chưa đo thời gian của người duyệt.

Trong **Báo cáo → Lịch sử job**, chọn các job cùng dữ liệu, lớp và ngưỡng, đặt mốc rồi mở **Vì sao kết quả khác nhau?**. Đổi mốc không chạy lại model. Đọc số lần sửa theo detection_counts vì một khung lệch có thể xuất hiện ở hai ô nền. Một ma trận tại một ngưỡng không giải thích đầy đủ mAP. Dùng **Phân tích với AI** để chọn giả thuyết, sau đó kiểm tra trên ảnh. [Luồng dữ liệu](WORKFLOW.md).

**Prelabel** là bản nháp để con người duyệt. **GT** là nhãn chuẩn đã kiểm tra dùng làm đáp án. Dùng một tập GT đại diện để chọn model trước khi tạo nhãn cho ảnh chưa duyệt.

| Bạn muốn biết | Nên nhìn | Ý nghĩa |
|---|---|---|
| Có nhiều khung thừa không? | Precision | Tỷ lệ khung dự đoán đúng. |
| Có bỏ sót không? | Recall theo lớp | Tỷ lệ đối tượng chuẩn được tìm đúng. |
| Khung có sát không? | IoU và mAP 50–95 | IoU là diện tích giao chia diện tích hợp. mAP tổng hợp nhiều lớp và mức IoU. |
| Cần sửa gì? | Label Corrections | Đổi tên, chỉnh vị trí, xóa khung, thêm đối tượng. |
| Có đủ nhanh không? | Latency P50, Latency P95 và FPS | So cùng thiết bị và điều kiện. ZIP không có thời gian chạy model. |
| Gọi API mất bao lâu? | Request mean, Request P95, Request FPS | Thời gian trung bình, phân vị 95 và số ảnh mỗi giây khi worker gọi tuần tự. Bao gồm mã hóa, truyền dữ liệu và chờ phản hồi. |

Khi so sánh, giữ cùng ảnh, GT, lớp và ngưỡng. Đối chiếu job ID, tên phiên bản và SHA-256 đã lưu. Với Docker, kiểm tra Image ID đã duyệt. Với Custom API, mã băm nhận diện cấu hình kết nối. Dịch vụ có thể thay model sau cùng một URL. Ghi lại phiên bản do bên cung cấp xác nhận. Không so trực tiếp Request FPS với FPS suy luận cục bộ.

## Ví dụ từ một lần chạy đã lưu

YOLO26x trên 5.000 ảnh có 75.624 đối tượng chuẩn trong 8 lớp. Trong 46.462 khung đề xuất, 37.043 khung đúng. Precision đạt **79,73%**, recall **48,98%**, mAP 50–95 **25,54%**. Người duyệt nên tìm đối tượng còn thiếu trước khi chỉ tập trung vào các khung có sẵn.

| Thao tác ước tính | Số lượng |
|---|---:|
| Thêm đối tượng | 33.915 |
| Xóa khung | 4.753 |
| Chỉnh vị trí | 3.588 |
| Đổi lớp | 1.078 |

Tổng 43.334 thao tác, 4.914 ảnh cần sửa theo quy tắc đối chiếu. Muốn biết tiết kiệm bao nhiêu giờ phải đo thời gian duyệt thực tế. [Nguồn và điều kiện đo](TEST_PIPELINE.md).

## Thử cải thiện

Giữ nguyên bộ ảnh, GT và phạm vi lớp. Muốn tăng recall, thử giảm `conf_threshold` trên một tập nhỏ rồi kiểm tra số khung thừa. Khi so hai model, giữ chung ngưỡng. ID từ landing theo COCO, còn file của job có GT có thể đã đổi sang ID của bộ nhãn. Đối chiếu classes.txt trước khi nhập lại.

[Ví dụ bằng hình ảnh](../landing/M25.pdf) · [Tạo lượt chạy](README.md)
