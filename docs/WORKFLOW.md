# M25 · Từ ảnh đến quyết định chọn model

## 1. Toàn hệ thống

```mermaid
flowchart LR
  U[Người duyệt] --> F[React · 3000]
  F -->|HTTP và upload| B[FastAPI · 8000]
  B -->|SSE thông báo| F
  B -->|ID job và lệnh| W[Worker · 9000]
  B <--> D[(Workspace)]
  W <--> D
  W --> P[PreLabelPipeline]
  C[CLI] --> P
  P --> R[Runner]
  R --> L[Checkpoint hoặc ZIP]
  R -->|Khi đồng ý| X[API model]
  B -. cấp và thu hồi .-> M[Image Manager · 9010]
  M -. chỉ mẫu tin cậy .-> T[Runtime tạm]
  R -. HTTP nội bộ .-> T
  M --> Q[(Kho cách ly TAR)]
```

Đường liền là luồng thông thường. Đường đứt là [runtime tùy chọn](DYNAMIC_CONTAINER.md). Manager phục vụ mẫu bằng Python hoặc chuyển ảnh sang container Docker qua stdin và nhận JSON từ stdout. Landing ở 4100 dùng dữ liệu tính sẵn và dẫn sang ứng dụng. CLI có thể chạy trực tiếp, bỏ qua hàng đợi của API.

1. Người dùng tải ảnh, GT tùy chọn và model. Backend lưu metadata. Worker chuẩn hóa GT.
2. Backend kiểm tra phiên bản, phạm vi và mapping. Một lần bấm Chạy tạo một nhóm gồm một hoặc hai job, mỗi job ứng với một model.
3. Worker đọc cấu hình trên đĩa, xử lý tuần tự và ghi file kết quả. Backend theo dõi, cập nhật trạng thái, phát sự kiện.
4. FE lấy số liệu và ảnh qua API. Người duyệt tải nhãn đã chỉnh. Báo cáo vẫn dùng kết quả gốc của job.

**Ưu điểm** là có thể thay giao diện, chạy CLI và tái dùng cùng pipeline. **Giới hạn** là API và worker phải nhìn thấy cùng dữ liệu, mỗi workspace chỉ dùng một cặp tiến trình. Tách tiến trình giúp quản lý phụ thuộc, quyền truy cập vẫn phụ thuộc máy chủ.

## 2. Script · dữ liệu được xử lý thế nào?

```mermaid
flowchart TD
  A[main.py hoặc worker_api.py] --> B[PipelineConfig]
  B --> C[PreLabelPipeline]
  C --> D[Chọn runner theo framework]
  D --> E[Chuẩn hóa box theo pixel và lớp]
  G[GT và phạm vi lớp] --> H[Ghép ID]
  E --> H
  H --> I[Ngưỡng xuất nhãn]
  H --> J[Đánh giá nếu có GT]
  I --> K[YOLO và preview]
  J --> L[Metrics và báo cáo]
```

- [convert.py](../script/convert.py) và [gt_loader.py](../script/gt_loader.py) đọc định dạng GT, chuẩn hóa lớp. Có GT thì đối chiếu ID đầu ra với danh sách GT. Thiếu GT thì kiểm tra tên lớp model.
- [runners.py](../script/runners.py) và [prediction_sources.py](../script/prediction_sources.py) cung cấp sáu lựa chọn. Chọn theo framework vì cùng đuôi .pt có nhiều giao thức. [Hợp đồng từng loại](RUNNERS.md).
- [pipeline.py](../script/pipeline.py) chuẩn bị, dự đoán, lọc, ghi kết quả. [metrics.py](../script/metrics.py) đối chiếu dự đoán với GT. Đọc summary.json, report.json theo ảnh, class_resolution.json và error_report.json khi điều tra.

**Được** một cách tính chung và cache model gần nhất. **Đánh đổi** là chuyển A → B → A cần nạp lại. ZIP thiếu điểm thấp không thể phục hồi bằng cách giảm ngưỡng.

## 3. Backend · ai điều phối?

```mermaid
sequenceDiagram
  participant F as FE
  participant B as Backend
  participant W as Worker
  F->>B: Upload ảnh và GT
  B->>W: Chuẩn hóa GT nếu có
  F->>B: Xem lớp và xác nhận mapping
  F->>B: POST /jobs
  B-->>F: Nhóm và các ID job
  B->>W: Chạy theo ID
  loop Đến trạng thái cuối
    B->>W: Hỏi tiến độ
    B-->>F: SSE và phản hồi polling
  end
  F->>B: Đọc result, files, compare
```

[main.py](../backend_api/main.py) ghép router. Schema kiểm tra dữ liệu, service giữ quy tắc nghiệp vụ. [job_service.py](../backend_api/services/job_service.py) quản lý hàng đợi. [sandbox_client.py](../backend_api/services/sandbox_client.py) giao tiếp HTTP với worker. Với mẫu đã duyệt, backend xin runtime trước khi chạy và thu hồi khi kết thúc, kể cả lỗi hoặc hủy.

**Được** API nhẹ, có lịch sử và kiểm tra điều kiện so sánh. **Đánh đổi** là worker dừng khiến health trả 503. Job gián đoạn cần kiểm tra lại sau restart. [Mã lỗi và cấu hình](BACKEND.md).

## 4. Frontend · người dùng thấy gì?

```mermaid
flowchart LR
  A[Tổng quan] --> B[Thư viện]
  B --> C[Benchmark]
  C --> D[Tiến trình]
  D --> E[Duyệt nhãn]
  E --> Y[TXT từng ảnh]
  D --> F[Báo cáo]
  F --> Z[CSV Series]
  D -->|Có lỗi| G[Nhật ký]
```

[App.tsx](../frontend/src/App.tsx) chọn trang. Hook gọi HTTP qua api, dùng TanStack Query để quản lý dữ liệu. EventSource cập nhật thông báo. Canvas dùng tọa độ chuẩn hóa để sửa và xuất file.

**Được** đổi theme, vị trí điều hướng, theo dõi job khi chuyển trang. **Đánh đổi** là FE phụ thuộc schema, tên file và quy tắc trạng thái của BE. Bản sửa nhãn chỉ giữ trong phiên của job đang mở. [Chi tiết theo màn hình](FRONTEND.md).
