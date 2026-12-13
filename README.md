# M25 Studio

M25 giúp nhóm gán nhãn ảnh giao thông chọn mô hình phát hiện đối tượng. Người dùng tải ảnh và nhãn chuẩn, chạy tối đa hai mô hình cùng điều kiện, kiểm tra khung sai rồi xuất nhãn YOLO. Nếu chưa có nhãn chuẩn, nhóm vẫn có thể tạo nhãn nháp và duyệt từng ảnh.

[![M25 Studio, tạo và duyệt nhãn ảnh](docs/demo/thumbnail.png)](https://m25-studio-ai20k.caringflare16.chatgpt.site/)

**[Thử ngay với ba ảnh mẫu](https://m25-studio-ai20k.caringflare16.chatgpt.site/)** · [Video 9 phần](docs/demo/README.md) · **[Chạy local](docs/README.md)** · [Video 43 giây](landing/intro.mp4) · [Slide Demo Day](docs/demo/M25.pptx) · [Hướng dẫn minh họa](landing/M25.pdf)

Bản web dùng kết quả có sẵn để lọc, loại khung và tải nhãn. Để nhập dữ liệu riêng, chạy model và xem báo cáo, dùng ứng dụng local.

## Hệ thống hoạt động thế nào?

```mermaid
flowchart LR
  FE[React] -->|HTTP| API[FastAPI]
  API -->|ID job| W[Worker Python]
  API <--> D[(Workspace)]
  W <--> D
  W --> P[Pipeline và runner]
  API -->|SSE| FE
```

Khởi động worker, API rồi giao diện. Chọn **Thư viện → Benchmark → Duyệt nhãn → Báo cáo**. M25 hỗ trợ checkpoint, ZIP dự đoán và dịch vụ model do quản trị viên cấu hình. Docker Images hỗ trợ mô phỏng Python hoặc container cho mẫu nội bộ đã ghim ID. File TAR người dùng chỉ được kiểm tra sơ bộ và cách ly.

## Kết quả đã ghi nhận

Trên 5.000 ảnh và 8 lớp, YOLO26x đạt precision 79,73%, recall 48,98% và mAP 50–95 là 25,54%. Trong 43.334 thao tác sửa ước tính, 33.915 lần là thêm đối tượng còn thiếu. Đây là kết quả của một cấu hình cụ thể. [Cách đọc](docs/INTRO.md) · [Điều kiện đo và kiểm thử](docs/TEST_PIPELINE.md).

## Tài liệu dự án

- [Kiến trúc toàn hệ thống và từng module](docs/WORKFLOW.md)
- [Pipeline và runner](docs/RUNNERS.md) · [API](docs/BACKEND.md) · [Frontend](docs/FRONTEND.md)
- [Runtime mẫu](docs/DYNAMIC_CONTAINER.md) · [Thiết kế triển khai sau này](docs/IMAGE_INTAKE.md)
- [Lịch sử dự án và 20 nhóm tính năng](docs/HISTORY.md)
- [Nhật ký tuần](docs/WEEKLY_LOG.md) · [Quyết định kỹ thuật](docs/M25_CHAT_MEMORY.md) · [Bàn giao cho AI](docs/AGENT.md)
