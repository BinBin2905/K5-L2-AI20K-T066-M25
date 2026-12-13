# Docker Images · Mẫu tin cậy theo job

M25 hỗ trợ hai cách chạy cùng một mẫu kiểm thử. Mặc định Image Manager mở dịch vụ Python trong tiến trình của nó. Nếu người vận hành ghim Image ID, nó tạo một container Docker riêng khi kiểm tra và một container mới cho mỗi job. **File TAR người dùng không được thực thi ở cả hai chế độ.** Tính năng này chạy local, độc lập với ba service trong Compose.

## Chạy nhanh với dữ liệu giả

Từ thư mục gốc trong môi trường Python đã cài [requirements.txt](../requirements.txt), chạy một lệnh sau. Script chọn cổng tạm, tạo khóa ngẫu nhiên, tạo ảnh và GT tổng hợp, chạy ba tiến trình rồi dọn môi trường.

```powershell
.\.venv\Scripts\python.exe -X utf8 audit/dynamic_smoke.py
```

## Thử với Docker trên máy phát triển

Cần Docker đang chạy ở chế độ Linux containers. Dùng đúng mã nguồn mẫu đã kiểm tra trong repo. Từ gốc, mở PowerShell và chạy các lệnh dưới đây. Script thử nghiệm tự đặt biến bật manager.

```powershell
New-Item -ItemType Directory -Force workspace | Out-Null
docker build -t m25-trusted-fixture:local --iidfile workspace/fixture-id.txt examples/custom_model_api
$env:M25_FIXTURE_IMAGE = (Get-Content workspace/fixture-id.txt).Trim()
.\.venv\Scripts\python.exe -X utf8 audit/dynamic_smoke.py
```

Với giao diện, giữ biến trên **chỉ ở terminal chạy Image Manager** tại bước 3. Dùng ID đầy đủ dạng sha256 và 64 ký tự hex. Manager đối chiếu với image local, từ chối tag và không tự pull. Khi đổi ID, các mẫu đang sẵn sàng hoặc chờ duyệt có digest cũ bị thu hồi khi khởi động lại. Tạo phiên bản mới rồi duyệt lại. Muốn quay về mô phỏng, mở terminal mới không đặt biến này.

```mermaid
flowchart LR
  W[Worker] -->|HTTP và token tạm| A[Adapter trong manager]
  A -->|PNG và hai ngưỡng qua stdin| C[Container mẫu]
  C -->|JSON stdout| A
  A -->|Predictions| W
  U[TAR người dùng] --> Q[Kho cách ly]
```

Container không mở cổng, dùng network none, filesystem chỉ đọc, không mount workspace, UID/GID 65532, bỏ capabilities và bật no-new-privileges. Giới hạn 1 CPU, 256 MiB RAM, 64 PID và 1.800 giây cho tiến trình mẫu. Manager cần quyền Docker trên máy chủ. Worker chỉ gọi HTTP loopback. Health và classes do adapter trả về, hai ảnh thử đen và trắng phải đi qua container trước khi cấp quyền dùng. Nếu manager khởi động lại, nó tra tên và nhãn lease để dọn container đã ghi nhận còn dang dở. Không gắn Docker socket cho backend hay worker.

## Dùng giao diện

1. Tạo ba khóa riêng bằng lệnh dưới đây. Chỉ lưu trong .env local ở gốc repo hoặc truyền qua môi trường của các tiến trình liên quan. Không đưa khóa vào biến VITE_, ảnh chụp màn hình hoặc Git.

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(*[secrets.token_hex(32) for _ in range(3)], sep=chr(10))"
```

2. Bổ sung các biến sau vào .env. Thay từng giá trị trong ngoặc bằng một khóa vừa tạo. Nếu chạy với workspace khác, dành riêng một thư mục ngoài workspace cho M25_IMAGE_STORE.

```dotenv
M25_IMAGE_SIMULATION=1
M25_MANAGER_PORT=9010
M25_MANAGER_KEY=<khóa nội bộ>
M25_SUBMIT_KEY=<khóa người gửi>
M25_REVIEW_KEY=<khóa người duyệt>
```

3. Mở bốn terminal ở gốc repo, chạy mỗi dòng trong một terminal. Một tiến trình mỗi dịch vụ. Nếu đang dùng bản local cũ, khởi động lại để đọc cấu hình mới.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m image_manager.main
.\.venv\Scripts\python.exe -X utf8 script/worker_api.py
.\.venv\Scripts\python.exe -X utf8 -m backend_api
npm.cmd --prefix frontend run dev
```

4. Mở [Thư viện → Docker Images](http://127.0.0.1:3000/library?tab=docker). Nhập khóa người gửi. Chọn **Mẫu M25 · person**, nhập tên và phiên bản, bấm **Kiểm thử mẫu**.
5. Chờ **Chờ duyệt**, bấm **Đổi khóa**, nhập khóa người duyệt và mở báo cáo. Bấm **Duyệt mẫu**. Chỉ trạng thái **Sẵn sàng** mới xuất hiện trong Benchmark.
6. Mở Benchmark, chọn bộ ảnh thử và mẫu đã duyệt. Với GT nhiều lớp, nhập `person` ở **Lớp cần đánh giá** và nhấn Enter vì mẫu chỉ trả lớp này. Chọn thêm checkpoint tin cậy để so sánh nếu muốn. Nhập khóa người gửi, xác nhận gửi ảnh rồi chạy. Xem trạng thái runtime trên tab tiến trình. Mẫu trả một box cố định trên ảnh có pixel sáng và không trả box với ảnh đen. Không dùng kết quả mẫu để đánh giá chất lượng model thật.
7. Dùng khóa người duyệt để thu hồi. Để tắt tính năng, đặt M25_IMAGE_SIMULATION=0, dừng Image Manager và khởi động lại Backend cùng worker. Dữ liệu trạng thái vẫn còn trên đĩa.

## Cách ly và dữ liệu

TAR người dùng đi từ quarantined sang scanning rồi về quarantined hoặc rejected. Mẫu tích hợp đi qua kiểm tra HTTP, chờ người duyệt và chỉ được chọn khi ready. Mỗi job dùng một server mới cho toàn bộ ảnh.

Khi kiểm tra TAR, hệ thống chỉ nhận application/x-tar không nén, tối đa 16 MiB mỗi file và 128 MiB tổng TAR lưu trữ. Backend giữ tối đa 16 MiB nội dung mỗi lượt trong bộ nhớ. Manager dùng tên file sinh ngẫu nhiên và lưu SHA-256. Chỉ kiểm tra sơ bộ manifest.json, config Linux AMD64, danh sách layer và các entry thông thường. Không kiểm tra nội dung layer, chữ ký, tính hợp lệ đầy đủ hoặc lỗ hổng. Có thể từ chối cả archive hợp lệ nằm ngoài tập con này. TAR bị từ chối vẫn tính dung lượng, quản trị viên quản lý dọn dữ liệu khi dừng dịch vụ.

Mặc định dữ liệu quản lý nằm tại thư mục cùng cấp với WORKSPACE, thêm hậu tố -image-store/simulation-v1. Backend và worker chưa có quyền quản lý Docker. Model mẫu nhận từng PNG qua HTTP, không nhận GT hay đường dẫn workspace. Trong chế độ mô phỏng, server mẫu chạy trong luồng thuộc tiến trình manager và có cùng quyền hệ điều hành. Thư mục riêng và token không tạo ra VM hay ranh giới bảo mật trước code lạ. Chỉ dùng local với dữ liệu thử.

## Quyền và vòng đời

Một workspace dùng một khóa người gửi, một khóa người duyệt và một khóa dịch vụ. Hai vai trò dùng X-Image-Key qua backend, cùng thấy lịch sử. Đây chưa phải tài khoản đa người dùng. Chỉ dùng localhost với dữ liệu thử. API /image-submissions nhận TAR, /fixtures tạo mẫu, /{id}/report xem kết quả. Duyệt cần đúng digest của mẫu.

```mermaid
sequenceDiagram
 participant B as Backend
 participant M as Image Manager
 participant W as Worker
 participant R as Runtime mẫu
 B->>M: POST /runtimes/{job} kèm image_id và digest
 M->>R: Mở server và kiểm tra health, classes
 B->>W: Chạy job
 W->>M: POST /runtimes/{job}/connect
 M-->>W: Port loopback và token tạm
 W->>R: Xác minh health và classes trước ảnh đầu
 loop Theo ảnh
 W->>R: POST /predict
 R-->>W: Predictions
 B->>M: Heartbeat định kỳ
 end
 W-->>B: Trạng thái cuối
 B->>M: DELETE /runtimes/{job} kèm reason
 M->>R: Dừng server và đóng socket
```

API nội bộ dùng X-Manager-Key. Chỉ worker nhận port và token runtime trong bước connect của luồng job. Không ghi token hoặc địa chỉ vào job.json. TTL 60 giây, heartbeat khoảng 10 giây khi Backend poll worker, rà soát 2 giây một lần. Giới hạn một runtime job hoạt động. Cấp lặp cho cùng job đang chạy trả lại cùng lease. Thu hồi lặp không tạo runtime mới. Cleanup lỗi chuyển cleanup_failed và thử lại. Khi manager khởi động lại, phiên còn mở được đánh dấu expired rồi released sau khi dọn phiên cũ. Job gián đoạn không tự chạy lại.

## Trước khi nhận workload thật

Bước thử Docker đã chạy với mẫu nội bộ trên CPU. Chưa đo riêng chi phí khởi động, HTTP và inference. Để nhận image bên ngoài cần kiểm duyệt độc lập, máy ảo dùng một lần, registry, giới hạn theo khách hàng và theo dõi tài nguyên. Xem [thiết kế kiểm duyệt](IMAGE_INTAKE.md). Không chuyển TAR cách ly thành runtime bằng cách đổi trạng thái.
