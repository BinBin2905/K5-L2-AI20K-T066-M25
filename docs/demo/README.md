# Hồ sơ Demo Day · AI20K Build Phase

Hạn theo thông báo đã cung cấp là **23 giờ ngày 13/12/2026**. Đây là checklist chuẩn bị local. Chưa gửi hồ sơ.

## Nội dung có thể điền

**Tên dự án**  M25 Studio

**Mô tả**  M25 Studio hỗ trợ tạo nhãn nháp cho ảnh, so sánh hai mô hình phát hiện đối tượng và xác định những khung người duyệt cần sửa. Nhóm có thể kiểm tra trên ảnh, tải nhãn YOLO và xuất báo cáo CSV.

| Yêu cầu | Tài sản đã có | Việc còn lại |
|---|---|---|
| MVP live | [Ứng dụng local](http://127.0.0.1:3000/) | Chưa có URL công khai được xác minh. Không dùng localhost để nộp. |
| Video tối đa 3 phút | [intro.mp4](../../landing/intro.mp4), 1920×1080, 43,2 giây | Chưa có link chia sẻ công khai đã kiểm tra quyền xem. |
| Slide | [5 slide PowerPoint](M25.pptx) | Có bài toán, giải pháp, kết quả, hướng phát triển. |
| Thumbnail | [PNG 1280×720](thumbnail.png) | Cần link ảnh mà ban tổ chức truy cập được. |
| Source code | [GitHub cấu hình trong origin](https://github.com/BinBin2905/K5-L2-AI20K-T066-M25) | Nhánh làm việc phoebin-fullstack. Danh sách ref local có master, chưa thấy main. Chưa đồng bộ bản này lên GitHub. |
| README, kiến trúc | [README](../../README.md) và [sơ đồ](../WORKFLOW.md) | Đã chuẩn bị local. |
| Đặc tả, thiết kế | [Runner](../RUNNERS.md), [BE](../BACKEND.md), [FE](../FRONTEND.md), [image](../IMAGE_INTAKE.md) | Đã tách phạm vi mô phỏng khỏi đề xuất tương lai. |
| Kiểm thử, nhật ký | [Kiểm thử](../TEST_PIPELINE.md), [nhật ký tuần](../WEEKLY_LOG.md) | Tổng hợp từ test, lịch sử Git và dữ liệu đã lưu. |

## Gợi ý trình bày trong 3 phút

- **0–35 giây**. Cho xem ảnh có 27 đối tượng. Mô hình đưa ra 15 khung, 13 đúng. Người duyệt vẫn cần tìm thêm 14 đối tượng.
- **35–100 giây**. Minh họa nhập dữ liệu, ghép tên lớp, chạy Benchmark, duyệt và xuất TXT. Có thể dùng video 43 giây có sẵn.
- **100–145 giây**. Giải thích vì sao precision 79,73% vẫn đi cùng recall 48,98% trên 5.000 ảnh. Đối tượng bỏ sót là phần lớn công sửa ước tính.
- **145–175 giây**. Đề xuất đo thời gian gán nhãn thực tế. Nếu nói về Docker Images, ghi rõ chỉ mô phỏng bằng mẫu đi kèm.
