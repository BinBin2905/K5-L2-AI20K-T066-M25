# M25 Studio · Hồ sơ Demo Day

**M25 Studio** giúp nhóm gán nhãn ảnh giao thông tạo nhãn nháp, so sánh hai nguồn dự đoán cùng điều kiện, tìm khung sai và xuất nhãn YOLO. Nếu có GT, nhóm xem được số đối tượng bỏ sót và lượng thao tác sửa ước tính.

Hạn theo thông báo là 23 giờ ngày 13/12/2026, giờ Việt Nam. Đây là bộ tài liệu để nộp. Chưa gửi biểu mẫu cho ban tổ chức.

| Hạng mục | Liên kết và phạm vi |
|---|---|
| Trải nghiệm trực tuyến | [Mở demo](https://m25-studio-ai20k.caringflare16.chatgpt.site/). Đổi ảnh, lọc điểm, loại hoặc khôi phục khung, tải YOLO từ ba ảnh mẫu. [Bản local](../README.md) mới có nhập dữ liệu riêng, chạy model và báo cáo. |
| Video thao tác | [Tải MP4 9 chương](https://raw.githubusercontent.com/BinBin2905/K5-L2-AI20K-T066-M25/main/docs/demo/M25-walkthrough.mp4) · [File trong repo](M25-walkthrough.mp4). Dài 2 phút 31 giây, có chú thích tiếng Việt, không có âm thanh. |
| Giới thiệu ngắn | [Video 43 giây](https://m25-studio-ai20k.caringflare16.chatgpt.site/intro.mp4) |
| Thuyết trình | [5 slide PowerPoint](https://m25-studio-ai20k.caringflare16.chatgpt.site/M25.pptx) · [Bản lưu](M25.pptx) |
| Ảnh đại diện | [PNG 1280 × 720](https://m25-studio-ai20k.caringflare16.chatgpt.site/thumbnail.png) · [Bản lưu](thumbnail.png) |
| Mã nguồn | [Nhánh main](https://github.com/BinBin2905/K5-L2-AI20K-T066-M25/tree/main) · [README](../../README.md) |
| Kiến trúc, đặc tả | [Sơ đồ](../WORKFLOW.md) · [Script](../RUNNERS.md) · [Backend](../BACKEND.md) · [Frontend](../FRONTEND.md) |
| Bằng chứng | [Kiểm thử](../TEST_PIPELINE.md) · [Nhật ký tuần](../WEEKLY_LOG.md) · [Lịch sử](../HISTORY.md) |

## Xem theo từng phần

Mốc dưới đây làm tròn đến giây. File MP4 có chương để chuyển nhanh bằng trình phát hỗ trợ. Phần 1–7 và 8–9 được quay trong hai phiên Chrome dùng dữ liệu thử riêng. Các thẻ lệnh trình bày cấu hình, kết quả CLI đã lưu và trợ giúp train.

| Mốc | Tài liệu | Thao tác |
|---|---|---|
| 00:00 | [README](../../README.md) | Mở M25, chuyển giữa các ảnh đường phố |
| 00:09 | [Cài đặt](../README.md) | Xem ba lệnh khởi động worker, API và FE sau khi cài thư viện |
| 00:13 | [INTRO](../INTRO.md) | Ẩn và hiện khung, đổi ngưỡng, loại một khung và tải TXT |
| 00:28 | [WORKFLOW](../WORKFLOW.md) | Tải ZIP ảnh cùng GT rồi thêm hai bộ dự đoán |
| 00:46 | [RUNNERS](../RUNNERS.md) | Xem kết quả CLI chạy 3 ảnh và tham số train, không huấn luyện lại |
| 00:55 | [BACKEND](../BACKEND.md) | Mở health và runners trực tiếp qua HTTP |
| 01:01 | [FRONTEND](../FRONTEND.md) | Chọn hai nguồn, xem mapping, chạy benchmark, duyệt, tải nhãn và so sánh |
| 01:40 | [DYNAMIC_CONTAINER](../DYNAMIC_CONTAINER.md) | Gửi mẫu, duyệt đúng ID, chọn lớp person, chạy Docker và kiểm tra thu hồi |
| 02:14 | [IMAGE_INTAKE](../IMAGE_INTAKE.md) | Gửi TAR mẫu vào vùng cách ly, mở báo cáo kiểm tra tĩnh |

Demo dùng ID COCO. Khi chạy với GT, ID xuất theo GT. Hai ZIP trong video lấy từ cùng nguồn YOLO26x với ngưỡng lọc trước khác nhau. Mẫu Docker chỉ kiểm tra giao thức. Không dùng điểm của mẫu để kết luận chất lượng detector.
