# M25 Prelabel Metrics

M25 tạo nhãn nháp cho ảnh, so sánh tối đa tám mô hình phát hiện đối tượng trong một lượt và xuất nhãn YOLO để người duyệt sử dụng. Khi có nhãn chuẩn (GT), bạn có thể đo số đối tượng bị bỏ sót, khung dư, sai lớp và công sửa ước tính.

| Bạn cần làm gì? | Bắt đầu tại đây |
|---|---|
| Dùng website lần đầu | [Hướng dẫn sử dụng](docs/HUONG_DAN_SU_DUNG.md) và [bộ thực hành một ảnh](docs/demo/m25-practice.zip) |
| Kết nối dịch vụ dự đoán | [Custom API trên web](docs/HUONG_DAN_SU_DUNG.md#custom-api) và [hợp đồng API](docs/RUNNERS.md) |
| Dùng mẫu đã duyệt hoặc kiểm tra TAR | [Docker Images trên web](docs/HUONG_DAN_SU_DUNG.md#docker-images) |
| Cài đặt hoặc vận hành | [Chọn môi trường](docs/README.md) và [workflow GPU, API, Image Manager](docs/WORKFLOW.md) |
| Tiếp quản mã nguồn | [AGENTS.md](AGENTS.md), [bản đồ mã nguồn](docs/AGENT.md) và [kiểm thử](docs/TEST_PIPELINE.md) |

[![M25 Prelabel Metrics, tạo và duyệt nhãn ảnh](docs/demo/thumbnail.png)](docs/README.md)

[Hồ sơ Demo Day](docs/demo/README.md) · **[Chạy local](docs/README.md)** · [Hướng dẫn minh họa](landing/M25.pdf)

Trang giới thiệu trong landing dùng dự đoán có sẵn. Ứng dụng đầy đủ có menu Thư viện, Benchmark, Duyệt nhãn và Báo cáo. Không dùng dữ liệu nhạy cảm trên máy chủ dùng chung vì bản hiện tại chưa phân quyền riêng từng tài khoản.

## Hệ thống hoạt động thế nào?

```mermaid
flowchart LR
  FE[React] -->|HTTP| API[FastAPI]
  API -->|ID job| W[Worker Python]
  API -->|Phân tích lỗi| Q[Qwen3-1.7B]
  API <--> D[(Workspace)]
  W <--> D
  W --> P[Pipeline và runner]
  P -->|Ảnh đã được phép gửi| X[Custom API]
  API -. Cấp và thu hồi .-> M[Image Manager]
  M -. Mẫu nội bộ .-> T[Container theo job]
  API -->|SSE| FE
```

Với bản CPU không có Image Manager, chạy `docker compose up` sau khi [chuẩn bị file model Qwen](docs/README.md). Chọn **Thư viện → Benchmark → Duyệt nhãn → Báo cáo**. M25 hỗ trợ checkpoint, ZIP dự đoán và dịch vụ model do quản trị viên cấu hình. Docker Images hỗ trợ mô phỏng Python hoặc container cho mẫu nội bộ đã ghim ID. File TAR người dùng chỉ được kiểm tra sơ bộ và cách ly.

## Kết quả đã ghi nhận

Trên 5.000 ảnh và 8 lớp, YOLO26x đạt precision 79,73%, recall 48,98% và mAP 50–95 là 25,54%. Trong 43.334 thao tác sửa ước tính, 33.915 lần là thêm đối tượng còn thiếu. Đây là kết quả của một cấu hình cụ thể. [Cách đọc](docs/INTRO.md) · [Điều kiện đo và kiểm thử](docs/TEST_PIPELINE.md).

## Tài liệu dự án

- [Kiến trúc toàn hệ thống và từng module](docs/WORKFLOW.md)
- [Pipeline và runner](docs/RUNNERS.md) · [API](docs/BACKEND.md) · [Frontend](docs/FRONTEND.md)
- [Runtime mẫu](docs/DYNAMIC_CONTAINER.md) · [Thiết kế triển khai sau này](docs/IMAGE_INTAKE.md)
- [Lịch sử dự án và 20 nhóm tính năng](docs/HISTORY.md)
- [Nhật ký tuần](docs/WEEKLY_LOG.md) · [Quyết định kỹ thuật](docs/M25_CHAT_MEMORY.md) · [Bàn giao cho AI](docs/AGENT.md)
