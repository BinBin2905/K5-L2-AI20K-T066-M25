# M25 Prelabel Metrics · Workflow tổng

## Luồng xử lý một bộ ảnh

```mermaid
flowchart TD
  A[Ảnh và GT tùy chọn] --> B[Thư viện]
  B --> C[Benchmark chọn model và phạm vi lớp]
  C --> D{Nguồn dự đoán}
  D -->|PT hoặc ONNX| E[Worker chạy checkpoint]
  D -->|ZIP| F[Đọc dự đoán theo tên ảnh]
  D -->|API đã duyệt| G[Worker gọi dịch vụ sau xác nhận]
  D -->|Mẫu đã duyệt| H[Manager cấp runtime theo job]
  E --> I[Chuẩn hóa khung và ID lớp]
  F --> I
  G --> I
  H --> I
  I --> J[Duyệt và xuất YOLO]
  I -->|Có GT| K[Đánh giá và so sánh]
  K --> L[Series và CSV]
  K --> M[Qwen gợi ý kiểm chứng]
```

Một lượt chạy có thể tạo nhiều job cùng group_id. Mỗi job xử lý một model. Một Series giữ cấu hình để theo dõi nhiều lượt theo vị trí A–H. Duyệt nhãn tạo file xuất riêng, báo cáo giữ điểm gốc. Nếu cần sửa GT, tạo bộ dữ liệu và lượt đánh giá mới để tránh trộn phiên bản.

<a id="hosting"></a>
## Trước khi mở quyền truy cập

Compose mặc định chỉ công bố web và backend trên loopback. Để dùng cho nhóm, giữ cổng nội bộ, đặt web sau VPN hoặc reverse proxy HTTPS có xác thực cho **cả giao diện và /api/**. Kiểm tra truy cập chưa đăng nhập bị chặn ở cả hai đường dẫn. Giữ đường dẫn /api/ khi chuyển tới Nginx của frontend. Kiểm tra upload và cập nhật tiến trình SSE qua proxy.

**Chưa phù hợp cho người lạ tự đăng ký.** Thư viện, job và thao tác xóa dùng chung. Khóa Image Manager chỉ kiểm soát các thao tác với mẫu. Chỉ cấp quyền cho người được phép xem dữ liệu, tải model tin cậy và gửi ảnh ra dịch vụ ngoài. Không công khai cổng backend, worker, manager, Qwen hoặc Docker socket. Dùng máy riêng cho manager nếu cần cách ly quyền Docker.

| Nhu cầu | Cấu hình trước khi chạy | Điều kiện xác nhận |
|---|---|---|
| Custom API trên CPU hoặc GPU | [Duyệt URL](#custom-api-host), thêm token nếu cần, cập nhật đúng stack | Đọc được lớp và chạy xong một ảnh thử qua /predict |
| Docker Images | [Stack GPU + dynamic](#docker-images-host), ba khóa khác nhau và mẫu tin cậy | mode docker, mẫu Sẵn sàng, job một ảnh hoàn tất |
| Không cần Docker Images | [Compose CPU](../README.md) cho cài mới | mode disabled là bình thường |

Đối chiếu tên dự án bằng `docker compose ls`, cổng và thư mục dữ liệu với cấu hình đang dùng. Sao lưu dữ liệu và đợi hết job trước khi tạo lại container. Máy mới có thể dùng tên `m25`. Các ví dụ dưới dùng `m25dev` và web 13831 để minh họa một bản cài khác. Luôn thay bằng tên và cổng thực tế.

## Chạy GPU, Custom API và Docker Images trên cùng hệ thống

[Hướng dẫn thao tác trên web](HUONG_DAN_SU_DUNG.md) · [Cài đặt](README.md) · [Hợp đồng model](RUNNERS.md) · [Image Manager](DYNAMIC_CONTAINER.md)

Dùng **một** dự án Compose cho frontend, backend, sandbox, Image Manager và Qwen. Mỗi dự án dùng một thư mục dữ liệu riêng. Không mở backend thứ hai trên cùng workspace.

### 1. Cập nhật stack chính

1. Chuẩn bị Docker Desktop Linux containers với GPU NVIDIA, [môi trường Python](README.md). Đợi job đang chạy kết thúc trước khi cập nhật. Compose có thể tạo lại container và làm gián đoạn dịch vụ.
2. Nếu cần dịch vụ dự đoán bên ngoài, khai báo URL được duyệt và token tùy chọn trong .env như mục 2. Có thể bỏ qua nếu chỉ dùng model tải lên hoặc Docker Images.
3. Mở PowerShell tại gốc repo. Chỉ bật trên máy tin cậy vì Image Manager có quyền điều khiển Docker qua socket.

```powershell
.\.venv\Scripts\python.exe m25.py up -p m25dev
```

[Lệnh này](../m25.py) ghép compose.yaml, compose.gpu.yaml và compose.dynamic.yaml. Nó dùng M25_FIXTURE_IMAGE đã ghim hoặc build mẫu nội bộ từ examples/custom_model_api. Giữ lại Image ID in ở đầu lệnh để đối chiếu khi duyệt. Ba khóa phân quyền chưa có sẽ được tạo trong .env, khóa đã cấu hình được giữ nguyên. Không đưa .env vào Git. Không ghép thêm compose.parallel.yaml.

Lệnh chạy Compose với `up -d --build --wait`, sau đó kiểm tra worker nhận CUDA và manager báo docker. Nếu bước kiểm tra cuối thất bại, hãy xem trạng thái bằng `docker compose -p m25dev ps` và log bằng `docker compose -p m25dev logs --tail 60`. Lệnh không tự dừng hệ thống khi kiểm tra thất bại.

| Địa chỉ ví dụ | Kết quả cần thấy sau khi cập nhật |
|---|---|
| [Web](http://127.0.0.1:13831/) | Thanh trên cùng hiển thị tên GPU của worker |
| [Health](http://127.0.0.1:13831/api/health) | cuda_available bằng true |
| [Image Manager](http://127.0.0.1:13831/api/image-submissions/availability) | mode bằng docker |

**Vì sao trước đây hiện CPU và Chưa bật?** Lệnh `docker compose up` với riêng compose.yaml chạy worker CPU và không khởi động Image Manager. Dùng lại lệnh m25.py ở trên sau khi thay đổi code để giữ đúng cấu hình. Có GPU trên Windows không đảm bảo worker Docker nhận GPU. compose.gpu.yaml chọn PyTorch cu124 và cấp GPU cho sandbox. Đổi ô Thiết bị trong Benchmark không thể thay đổi quyền của container.

### Kiểm tra sau khi thay đổi cấu hình

- **Lần đầu** cần Python có httpx và python-dotenv, Docker Desktop chạy Linux containers và kết nối tới Hugging Face khi build Qwen nếu chưa có [GGUF cục bộ](README.md#qwen-local). Chạy lệnh từ gốc repo. Nếu lỗi do trùng cổng, đối chiếu tên project trước khi làm gì khác.
- **Kiểm tra** mở /api/health qua cổng web và /health qua cổng backend. Nếu trạng thái khác nhau, kiểm tra đúng bản frontend và cấu hình proxy. Khi UI vẫn hiện Chưa bật, đọc /api/image-submissions/availability trên chính website đang dùng.
- **Đổi token hoặc danh sách URL** cần tạo lại dịch vụ với cấu hình mới. m25.py đọc biến của terminal trước .env. Đóng terminal thử nghiệm có giá trị cũ trước khi cập nhật.
- **Giữ dữ liệu** không thay M25_DATA giữa các lần cập nhật. Dữ liệu ứng dụng nằm ở bind mount, lịch sử duyệt mẫu nằm trong volume image_store theo project. Trước khi dừng hãy đợi job đang chạy, tránh xóa volume hoặc dọn cả Docker daemon.

<a id="custom-api-host"></a>
### 2. Custom API

**Người vận hành** cấu hình các biến dưới trong .env, thay ví dụ bằng URL HTTPS thật mà sandbox truy cập được. Bỏ dòng token nếu dịch vụ không yêu cầu xác thực. Không dùng URL có mật khẩu, đường dẫn /predict hoặc dấu / cuối.

```dotenv
M25_APPROVED_APIS=traffic-v1=https://model.example.org/v1
M25_API_TOKENS='{"https://model.example.org/v1":"THAY_BANG_TOKEN_THAT"}'
```

Tên traffic-v1 do quản trị viên đặt. Địa chỉ trên chỉ minh họa. Nếu có nhiều dịch vụ, xem [quy cách đăng ký](RUNNERS.md). 127.0.0.1 bên trong sandbox trỏ tới chính container. Không dùng URL của máy chủ thử nghiệm cũ. Sau khi sửa .env, chạy lại mục 1 nếu dùng GPU + dynamic. Với Compose CPU cơ bản, chạy `docker compose -p m25 up -d --build --wait` với đúng tên dự án. Chỉ restart container sẽ không nạp biến mới.

- `M25_APPROVED_APIS` thuộc backend. Tên bắt đầu bằng chữ hoặc số, tối đa 63 ký tự, có thể thêm dấu gạch ngang hoặc gạch dưới. Tránh tiền tố managed-. Mỗi mục cách nhau bằng khoảng trắng.
- `M25_API_TOKENS` thuộc worker. Khóa JSON phải khớp URL gốc. Không đưa token vào URL, VITE_, Git hoặc biểu mẫu web.
- Xóa URL khỏi danh sách duyệt sẽ chặn đăng ký mới. Để thu hồi dịch vụ đã đăng ký, kiểm tra model .api đã lưu trong thư viện, dừng sử dụng, gỡ model khi hết job phụ thuộc và thu hồi token ở nhà cung cấp.
- Nếu chưa có API thật, dùng [bài thực hành](THUC_HANH_LOCAL.md). Webhook.site mặc định chỉ nhận request thử.

**Người dùng** mở [Thư viện → Custom API](http://127.0.0.1:13831/library?tab=api), dán URL gốc đã duyệt và bấm **Kiểm tra và thêm**. Nếu dịch vụ đã có trong thư viện, bấm **Kiểm tra kết nối**. Khi tên và danh sách lớp đúng, chọn **Mở Benchmark**, chọn bộ ảnh và kiểm tra mapping. Xác nhận gửi ảnh khi bạn được phép.

1. Backend so khớp chính xác URL được phê duyệt. Worker kiểm tra GET /health và GET /classes. Sau khi thành công, backend lưu cấu hình .api vào thư viện chung.
2. Khi chạy, worker gửi từng ảnh PNG cùng conf, iou qua POST /predict. Dịch vụ trả khung, điểm và ID lớp. Worker ghép lớp theo GT và tính chỉ số.
3. Xem kết quả trong **Duyệt nhãn** và **Báo cáo**. Thiết bị của job là remote. M25 không kiểm soát GPU của API bên ngoài. Webhook.site chỉ giúp [kiểm tra định dạng gửi bằng Bruno](HUONG_DAN_SU_DUNG.md#custom-api).

<a id="docker-images-host"></a>
### 3. Docker Images

**Người vận hành** bật tính năng bằng cấu hình ở mục 1. compose.dynamic.yaml tự đặt M25_IMAGE_SIMULATION=1 cho backend, worker và manager. Đây là công tắc tích hợp dùng chung cho hai chế độ. M25_FIXTURE_IMAGE ghim ID mẫu Docker. Nếu chỉ bật công tắc khi chạy Python trực tiếp mà không ghim image thì manager chỉ mô phỏng. Nút **Kiểm tra lại** trên web chỉ đọc trạng thái.

Ba khóa phải khác nhau, mỗi khóa ít nhất 32 ký tự. `M25_MANAGER_KEY` chỉ dùng giữa dịch vụ. Cấp `M25_SUBMIT_KEY` cho người gửi và `M25_REVIEW_KEY` cho người duyệt qua kênh riêng. Lệnh bên dưới dùng clip.exe trên máy Windows có khóa. Người dùng web chỉ nhận khóa đúng vai trò. Không gửi cả file .env.

**Người gửi** — sao chép khóa gửi, dán vào [Docker Images](http://127.0.0.1:13831/library?tab=docker) và bấm **Mở danh sách**.

```powershell
.\.venv\Scripts\python.exe m25.py submit
```

- Nếu có mẫu **Sẵn sàng**, chọn **Mở Benchmark** và chuyển thẳng đến bước chạy.
- Nếu chưa có, chọn **Mẫu M25 · person**, nhập tên và phiên bản mới. Bấm **Kiểm thử mẫu**. Đợi **Chờ duyệt**.
- Nếu chọn **Tệp TAR · chỉ kiểm tra**, file được kiểm tra cấu trúc và cách ly. Không có bước chạy TAR. Để dùng model riêng, chọn Custom API, checkpoint hoặc ZIP dự đoán.

**Người duyệt** — mở danh sách bằng khóa duyệt. Nếu dùng cùng trình duyệt để kiểm thử, bấm **Đổi khóa** trước.

```powershell
.\.venv\Scripts\python.exe m25.py review
```

Đối chiếu báo cáo, lớp person và Image ID với giá trị in ở mục 1, bỏ tiền tố sha256: khi so sánh. Bấm **Duyệt mẫu** khi đúng mẫu tin cậy. Khi build cho ra Image ID mới, manager thu hồi mẫu gắn ID cũ. Hãy gửi và duyệt phiên bản mới.

**Chạy** — người gửi chọn **Mở Benchmark**, chọn bộ ảnh, kiểm tra runner API model bên ngoài, dán lại **khóa gửi** ở ô chạy mẫu và xác nhận. Sau khi dán khóa có thể thay nội dung clipboard bằng `Set-Clipboard -Value 'M25'`.

Backend cấp một runtime tạm qua manager. Worker gửi ảnh tới bộ chuyển tiếp HTTP. Manager chuyển PNG vào container không có mạng qua stdin, nhận dự đoán qua stdout rồi dọn runtime sau job. Mẫu person là chương trình kiểm tra đường truyền với khung cố định. Không dùng điểm của mẫu để kết luận chất lượng nhận diện.

### 4. Kiểm tra thiết bị của từng loại job

| Nguồn | Chọn trong Benchmark | Thiết bị |
|---|---|---|
| Checkpoint hỗ trợ GPU | Runner đúng kiến trúc, Thiết bị = cuda | Xem actual_device trong kết quả và cảnh báo chuyển CPU |
| Dịch vụ đã đăng ký | API model bên ngoài | remote |
| Mẫu nội bộ đã duyệt | API model bên ngoài, khóa người gửi | docker |
| ZIP dự đoán | Nhập dự đoán | Không chạy suy luận |

Thanh trên cùng cho biết khả năng của worker. Nếu chỉ chọn API, mẫu nội bộ hoặc ZIP, ô Thiết bị bị khóa. Dùng cùng bộ ảnh, GT, phạm vi lớp và ngưỡng khi so sánh. Không có GT thì vẫn tạo được nhãn nhưng không có mAP.

## Trách nhiệm từng module

| Module | Điểm vào | Đầu ra và ranh giới |
|---|---|---|
| [Web](FRONTEND.md) | frontend/src/App.tsx → pages → hooks → api | React Query giữ dữ liệu server. Vite dev gọi API theo cấu hình, Nginx trong Compose bỏ tiền tố /api. |
| [API](BACKEND.md) | backend_api/main.py → routers → schemas, services | Kiểm tra đầu vào, quản lý file, job và nhóm. job_service gọi sandbox_client qua HTTP. |
| Worker | script/worker_api.py → pipeline.py | Đọc model và dữ liệu từ workspace chung, ghi kết quả theo job. CLI script/main.py dùng cùng pipeline. |
| [Nguồn dự đoán](RUNNERS.md) | script/runners.py và prediction_sources.py | Chạy checkpoint, đọc ZIP hoặc gọi HTTP. Ghép lớp theo GT trước khi đánh giá trong metrics.py. |
| [So sánh](INTRO.md) | routers/compare.py → services/qwen.py | So sánh lại từ kết quả lưu sẵn. Backend tính số liệu, Qwen đề xuất giả thuyết theo yêu cầu. |
| [Image Manager](DYNAMIC_CONTAINER.md) | image_manager/main.py → validation.py, runtime.py | Kho riêng, kiểm tra TAR và cấp runtime cho mẫu nội bộ. Chỉ manager trong cấu hình dynamic gắn Docker socket. |
| Demo | landing/serve_landing.py | Phục vụ nội dung minh họa và dự đoán có sẵn, độc lập với job thật. |

Trong Compose mặc định có frontend, backend, sandbox và Qwen. Sơ đồ dưới dùng cổng dev mặc định và bao gồm cả nhánh tùy chọn. Các đường dẫn routers và services tính từ backend_api/.

## 1. Toàn hệ thống

```mermaid
flowchart LR
  U[Người duyệt] --> F[React · 3000]
  F -->|HTTP và upload| B[FastAPI · 8000]
  B -->|SSE thông báo| F
  B -->|Nhóm lỗi và hai số đếm| AI[Qwen3 · llama.cpp]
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
2. Backend kiểm tra phiên bản, phạm vi và mapping. Một lần bấm Chạy tạo một nhóm gồm từ một đến tám job, mỗi job ứng với một model.
3. Mỗi worker nhận một job tại một thời điểm, đọc cấu hình trên đĩa và ghi file kết quả. Backend theo dõi, cập nhật trạng thái, phát sự kiện.
4. FE lấy số liệu và ảnh qua API. Người duyệt tải nhãn đã chỉnh. Báo cáo vẫn dùng kết quả gốc của job.

**Ưu điểm** là có thể thay giao diện, chạy CLI và tái dùng cùng pipeline. **Giới hạn** là API và worker phải nhìn thấy cùng dữ liệu, mỗi workspace chỉ dùng một backend điều phối các worker. Tách tiến trình giúp quản lý phụ thuộc, quyền truy cập vẫn phụ thuộc máy chủ.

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
