# M25 Prelabel Metrics · Hồ sơ Demo Day

## Bộ thực hành có thể dùng lại

Tải [m25-practice.zip](m25-practice.zip) và [làm theo năm bước](../HUONG_DAN_SU_DUNG.md#thử-ngay-với-một-ảnh). Giải nén gói ngoài một lần, giữ nguyên images.zip, gt.zip và hai ZIP dự đoán. Ảnh sample.png dùng khi kiểm tra gửi file. Kết quả mong đợi là A có một khung đúng, B có thêm một khung dư. Không cần dịch vụ API ngoài.

Các mục phía dưới là hồ sơ Demo Day tại thời điểm chuẩn bị. Khi chạy sản phẩm hiện tại, xem [workflow](../WORKFLOW.md).

**M25 Prelabel Metrics** giúp nhóm gán nhãn ảnh giao thông tạo nhãn nháp, so sánh nhiều nguồn dự đoán cùng điều kiện, tìm khung sai và xuất nhãn YOLO. Nếu có GT, nhóm xem được số đối tượng bỏ sót và lượng thao tác sửa ước tính.

Hạn theo thông báo là 23 giờ ngày 13/12/2026, giờ Việt Nam. Đây là bộ tài liệu để nộp. Chưa gửi biểu mẫu cho ban tổ chức.

| Hạng mục | Liên kết và phạm vi |
|---|---|
| Trải nghiệm trên máy | [Chạy demo local](../README.md). Đổi ảnh, lọc điểm, loại hoặc khôi phục khung, tải YOLO từ ba ảnh mẫu. [Bản local](../README.md) mới có nhập dữ liệu riêng, chạy model và báo cáo. |
| Ảnh đại diện | [PNG 1280 × 720](thumbnail.png) |
| Mã nguồn | [Nhánh main](https://github.com/BinBin2905/K5-L2-AI20K-T066-M25/tree/main) · [README](../../README.md) |
| Kiến trúc, đặc tả | [Sơ đồ](../WORKFLOW.md) · [Script](../RUNNERS.md) · [Backend](../BACKEND.md) · [Frontend](../FRONTEND.md) |
| Bằng chứng | [Kiểm thử](../TEST_PIPELINE.md) · [Nhật ký tuần](../WEEKLY_LOG.md) · [Lịch sử](../HISTORY.md) |

Demo dùng ID COCO. Khi chạy với GT, ID xuất theo GT.
