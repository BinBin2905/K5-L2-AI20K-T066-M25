# Docker Images · Mẫu tin cậy theo job

[Tải image từ Registry và đối chiếu ID](IMAGE_INTAKE.md) · [Bật quyền demo local](../README.md) · [Hướng dẫn web](HUONG_DAN_SU_DUNG.md)

## Chọn cách vận hành

| Hoàn cảnh | Hướng dẫn |
|---|---|
| Đã có stack M25 trên Windows với GPU | Dùng [m25.py và workflow chính](WORKFLOW.md). Không khởi động thêm stack thủ công trên cùng cổng. |
| Máy CPU hoặc cần tự quản lý các biến Compose | Dùng quy trình Docker Desktop bên dưới. Phần này không tự thêm compose.gpu.yaml. |
| Muốn kiểm tra UI bằng Python | Xem mục Dùng giao diện và bỏ M25_FIXTURE_IMAGE. Kết quả hiển thị Mô phỏng Python. |
| Đang dùng website do người khác vận hành | Dùng [hướng dẫn dành cho người gửi và duyệt](HUONG_DAN_SU_DUNG.md#docker-images). |

**Trạng thái trên giao diện** — Chưa bật xuất hiện trước khi xác thực nên nhập lại khóa không giải quyết được. Không kết nối được yêu cầu kiểm tra dịch vụ nội bộ. Khi manager đã trả đúng mode nhưng khóa bị từ chối, xác minh vai trò và ba khóa độc lập. Với m25.py, chạy `python m25.py submit` hoặc `python m25.py review` trên Windows để sao chép khóa tương ứng. Mỗi lần chỉ sao chép một khóa.

**Tài liệu dành cho người vận hành.** Nếu bạn dùng website, xem [cách xin quyền và chạy mẫu](HUONG_DAN_SU_DUNG.md#docker-images). M25_IMAGE_SIMULATION=1 là công tắc tích hợp phía máy chủ cho cả hai chế độ. Compose dynamic đã đặt biến này. M25_FIXTURE_IMAGE mới quyết định chạy Docker thật. Không cấp khóa nội bộ cho người dùng.

## Thử trên Windows với Docker Desktop

Nếu chỉ muốn thử giao diện bằng Python, chuyển đến **Dùng giao diện**, bắt đầu từ bước 1 và để trống M25_FIXTURE_IMAGE. Nếu muốn chạy container thật, dùng Linux containers và làm lần lượt như sau.

1. Chuẩn bị [GGUF cho Compose](README.md). Chọn một workspace riêng bằng M25_DATA và cổng web/API còn trống nếu đã có stack khác. Không ghép overlay parallel.
2. Tạo ba khóa theo bước 1 ở mục **Dùng giao diện**. Đặt M25_MANAGER_KEY, M25_SUBMIT_KEY và M25_REVIEW_KEY trong .env riêng của dự án, giữ nguyên nếu đã có. Overlay tự bật M25_IMAGE_SIMULATION. Không đưa khóa manager vào trình duyệt.
3. Tại gốc repo, giữ cùng phiên PowerShell cho mọi lệnh dưới đây. Chỉ chạy với mẫu đã kiểm tra vì manager có quyền dùng Docker socket.

```powershell
docker build -t m25-trusted-fixture:local examples/custom_model_api
if ($LASTEXITCODE -ne 0) { throw "Không build được mẫu" }
$env:M25_FIXTURE_IMAGE = docker image inspect --format '{{.Id}}' m25-trusted-fixture:local
if ($env:M25_FIXTURE_IMAGE -notmatch '^sha256:[0-9a-f]{64}$') { throw "Thiếu Image ID" }
docker compose -f compose.yaml -f compose.dynamic.yaml config --quiet
docker compose -f compose.yaml -f compose.dynamic.yaml up -d --build --wait
docker compose -f compose.yaml -f compose.dynamic.yaml ps
docker compose -f compose.yaml -f compose.dynamic.yaml exec -T image_manager python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:9010/health').read())"
```

4. Kiểm tra có **image_manager** và health trả mode **docker**. Nếu lỗi, xem `docker compose -f compose.yaml -f compose.dynamic.yaml logs --tail 50 image_manager sandbox backend`. Health API chung chưa chứng minh manager sẵn sàng.
5. Mở `/library?tab=docker` trên cổng M25_WEB_PORT thực tế rồi làm bước 4–6 ở mục **Dùng giao diện**. Thử thêm **Tệp TAR · chỉ kiểm tra** bằng khóa người gửi, chọn TAR Linux AMD64 hoặc ARM64 không nén, tối đa 16 MiB. Bấm **Gửi vào khu cách ly** và đọc báo cáo. Dù cấu trúc hợp lệ, TAR không được duyệt chạy và không xuất hiện như model.
6. Sau khi thử, thu hồi mẫu bằng khóa người duyệt. Nếu muốn dừng cả stack dùng `docker compose -f compose.yaml -f compose.dynamic.yaml down`. Giữ volume để xem lại lịch sử.

M25 hỗ trợ hai cách chạy cùng một mẫu kiểm thử. Mặc định Image Manager mở dịch vụ Python trong tiến trình của nó. Nếu người vận hành ghim Image ID, nó tạo một container Docker riêng khi kiểm tra và một container mới cho mỗi job. **File TAR người dùng không được thực thi ở cả hai chế độ.** Chọn chạy local hoặc thêm [Image Manager](../compose.dynamic.yaml) vào Compose.

## VPS Linux 2 OCPU, RAM 12 GB

Dùng một worker CPU, một runtime theo job. Chọn được 1–8 model trong Benchmark, các job xếp hàng. Không ghép với compose.parallel.yaml vì worker thứ hai không dùng chung địa chỉ loopback với manager.

Chỉ dùng máy riêng và model tin cậy. Image Manager có quyền điều khiển Docker daemon qua socket. Nếu daemon chạy quyền root, cần bảo vệ manager như tài khoản quản trị máy. API thường chưa phân quyền từng người dùng. Giữ cổng trên loopback, truy cập bằng SSH. Không mở 8000, 9000 hoặc 9010 ra Internet.

Từ thư mục gốc trên VPS, dùng Bash với Docker Compose v2 và OpenSSL. Kiểm tra `uname -m` trước khi build. Với aarch64, cần kiểm tra thêm các gói Python của worker trên ARM64. Việc nhận metadata ARM64 của TAR không xác nhận khả năng build.

```bash
docker build -t m25-trusted-fixture:local examples/custom_model_api
export M25_FIXTURE_IMAGE=$(docker image inspect --format '{{.Id}}' m25-trusted-fixture:local)
export M25_DATA=./workspace/vps
export M25_MANAGER_KEY=$(openssl rand -hex 32)
export M25_SUBMIT_KEY=$(openssl rand -hex 32)
export M25_REVIEW_KEY=$(openssl rand -hex 32)
m25() { docker compose -p m25-vps -f compose.yaml -f compose.dynamic.yaml "$@"; }
m25 config --quiet
m25 up -d --build --wait
m25 ps
curl -fsS http://127.0.0.1:3000/api/health
m25 exec -T image_manager python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:9010/health').read())"
```

Lệnh cuối cần trả về mode `docker`. Health của backend chỉ kiểm tra đường tới worker. Nếu lỗi, xem `m25 logs --tail 40 image_manager sandbox backend`. Kiểm tra đúng socket, Image ID và ba khóa khác nhau, mỗi khóa ít nhất 32 ký tự.

Ví dụ dùng cổng mặc định và biến tạm trong một terminal. Lưu các biến trên trong kho bí mật hoặc bổ sung vào .env riêng của VPS (quyền 600) để dùng lại sau khi đăng nhập. Không tạo khóa mới mỗi lần khởi động. Không gửi khóa manager cho người dùng. Lấy hai khóa giao diện từ kho bí mật hoặc xem riêng trong terminal bằng `printenv M25_SUBMIT_KEY` và `printenv M25_REVIEW_KEY`.

Trên máy cá nhân chạy `ssh -N -L 3000:127.0.0.1:3000 ubuntu@IP_VPS`, thay tài khoản và IP thực tế. Giữ terminal SSH mở. Vào [Docker Images](http://127.0.0.1:3000/library?tab=docker) rồi làm **bước 4–6** bên dưới. Bỏ qua các bước mở tiến trình Python thủ công.

Worker và manager dùng chung mạng để kết nối qua loopback. Chỉ manager gắn Docker socket. Container mẫu tắt mạng và nhận ảnh qua stdin. Worker giới hạn 4 GiB, backend 1 GiB, manager 512 MiB, frontend 256 MiB. Runtime mẫu mặc định 1 CPU và 256 MiB. Điều chỉnh bằng `M25_RUNTIME_CPUS` (0.25–2) và `M25_RUNTIME_MEMORY_MB` (128–3072) trước khi chạy Compose. Dùng `docker stats --no-stream` trong lúc chạy job để đo thực tế. Đây là giới hạn cấu hình, chưa phải kết quả đo trên Oracle.

Dừng bằng `m25 down` ở cùng terminal. Giữ volume image_store để bảo toàn hồ sơ duyệt. Nếu mở terminal khác, nạp lại biến và định nghĩa lại hàm m25.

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

Chỉ cấu hình Image ID ở Image Manager. Mẫu cục bộ dùng ID đầy đủ. Riêng luồng Registry thực hiện pull trước khi đối chiếu ID tin cậy. Khi đổi danh sách, mục đã duyệt có ID ngoài danh sách bị thu hồi khi manager khởi động lại.

```mermaid
flowchart LR
  W[Worker] -->|HTTP và token tạm| A[Adapter trong manager]
  A -->|PNG và hai ngưỡng qua stdin| C[Container mẫu]
  C -->|JSON stdout| A
  A -->|Predictions| W
  U[Docker Registry] --> Q[Pull và inspect]
  Q -->|ID tin cậy| C
```

Container không mở cổng, dùng network none, filesystem chỉ đọc, không mount workspace, UID/GID 65532, bỏ capabilities và bật no-new-privileges. Giới hạn 1 CPU, 256 MiB RAM, 64 PID và 1.800 giây cho tiến trình mẫu. Manager cần quyền Docker trên máy chủ. Worker chỉ gọi HTTP loopback. Health và classes do adapter trả về, hai ảnh thử đen và trắng phải đi qua container trước khi cấp quyền dùng. Nếu manager khởi động lại, nó tra tên và nhãn lease để dọn container đã ghi nhận còn dang dở. Không gắn Docker socket cho backend hay worker.

## Dùng giao diện (Compose bắt đầu từ bước 4)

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
6. Mở Benchmark, chọn bộ ảnh thử và mẫu đã duyệt. Với GT nhiều lớp, nhập `person` ở **Lớp cần đánh giá** và nhấn Enter vì mẫu chỉ trả lớp này. Chọn thêm checkpoint tin cậy để so sánh nếu muốn. Nhập khóa người gửi, xác nhận gửi ảnh rồi chạy. Xem trạng thái runtime trên tab tiến trình. Với [YOLO26n từ Registry](IMAGE_INTAKE.md#yolo26n), dùng ảnh đường phố có GT. Mẫu person:v1 trả một box cố định trên ảnh có pixel sáng và không trả box với ảnh đen. Không dùng kết quả mẫu để đánh giá chất lượng model thật.
7. Dùng khóa người duyệt để thu hồi. Để tắt tính năng, đặt M25_IMAGE_SIMULATION=0, dừng Image Manager và khởi động lại Backend cùng worker. Dữ liệu trạng thái vẫn còn trên đĩa.

## Cách ly và dữ liệu

TAR người dùng đi từ quarantined sang scanning rồi về quarantined hoặc rejected. Mẫu tích hợp đi qua kiểm tra HTTP, chờ người duyệt và chỉ được chọn khi ready. Mỗi job dùng một server mới cho toàn bộ ảnh.

Khi kiểm tra TAR, hệ thống chỉ nhận application/x-tar không nén, tối đa 16 MiB mỗi file và 128 MiB tổng TAR lưu trữ. Backend giữ tối đa 16 MiB nội dung mỗi lượt trong bộ nhớ. Manager dùng tên file sinh ngẫu nhiên và lưu SHA-256. Chỉ kiểm tra sơ bộ manifest.json, config Linux AMD64 hoặc ARM64, danh sách layer và các entry thông thường. Không kiểm tra nội dung layer, chữ ký, tính hợp lệ đầy đủ hoặc lỗ hổng. Có thể từ chối cả archive hợp lệ nằm ngoài tập con này. TAR bị từ chối vẫn tính dung lượng, quản trị viên quản lý dọn dữ liệu khi dừng dịch vụ.

Mặc định dữ liệu quản lý nằm tại thư mục cùng cấp với WORKSPACE, thêm hậu tố -image-store/simulation-v1. Backend và worker chưa có quyền quản lý Docker. Model mẫu nhận từng PNG qua HTTP, không nhận GT hay đường dẫn workspace. Trong chế độ mô phỏng, server mẫu chạy trong luồng thuộc tiến trình manager và có cùng quyền hệ điều hành. Thư mục riêng và token không tạo ra VM hay ranh giới bảo mật trước code lạ. Chỉ dùng local với dữ liệu thử.

## Quyền và vòng đời

Mỗi workspace có một khóa người gửi và một khóa người duyệt. Hai vai trò dùng `X-Image-Key` qua backend, cùng thấy lịch sử. Khóa dịch vụ chỉ dùng giữa các tiến trình. Demo local gộp hai vai trò khi không gửi khóa. Xem [bảng quyền](WORKFLOW.md#quan-ly-nguon).

- **Người gửi** thêm mẫu qua `POST /image-submissions/fixtures` hoặc [Registry](IMAGE_INTAKE.md) qua `POST /image-submissions/registry`. `PUT /image-submissions/{id}` sửa cùng nguồn và trả 202. Tên và phiên bản phải là cặp duy nhất.
- **Người duyệt** đọc `GET /image-submissions/{id}/report`, duyệt đúng digest, từ chối, thu hồi hoặc xóa đăng ký. Thu hồi có thể dừng job. Ở chế độ thường cần thu hồi bản ready trước khi sửa.
- **Khi lưu lại**, manager giữ ID và lịch sử trạng thái, tạo báo cáo mới. Với Registry, manager đọc lại nền tảng, digest và lớp trước khi xin duyệt. Chưa duyệt lại thì mẫu không có trong `GET /models`.
- Backend chặn sửa hoặc xóa nếu có job queued hoặc running. Manager chặn khi đang kiểm tra hoặc có runtime. `DELETE /image-submissions/{id}` gỡ mục và báo cáo, giữ image ở Registry và cache Docker. TAR không thể sửa hoặc chạy. Xóa TAR sẽ gỡ cả file cách ly.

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

API nội bộ dùng X-Manager-Key. Chỉ worker nhận port và token runtime trong bước connect của luồng job. Không ghi token hoặc địa chỉ vào job.json. TTL 60 giây, heartbeat khoảng 10 giây khi Backend poll worker, rà soát 2 giây một lần. Mặc định một runtime job. Với M25_RUNTIME_SLOTS=2, m25.py up thêm worker thứ hai cùng mạng và tăng giới hạn lên hai ở cả backend và manager. M25_RUNTIME_GPU là chỉ số GPU tùy chọn dùng chung, không chia VRAM. Xem [cấu hình](WORKFLOW.md). Cấp lặp cho cùng job đang chạy trả lại cùng lease. Thu hồi lặp không tạo runtime mới. Cleanup lỗi chuyển cleanup_failed và thử lại. Khi manager khởi động lại, phiên còn mở được đánh dấu expired rồi released sau khi dọn phiên cũ. Job gián đoạn không tự chạy lại.

## Trước khi nhận workload thật

Bước thử Docker đã chạy với mẫu nội bộ trên CPU. Chưa đo riêng chi phí khởi động, HTTP và inference. Để nhận image bên ngoài cần kiểm duyệt độc lập, máy ảo dùng một lần, registry, giới hạn theo khách hàng và theo dõi tài nguyên. Xem [thiết kế kiểm duyệt](IMAGE_INTAKE.md). Không chuyển TAR cách ly thành runtime bằng cách đổi trạng thái.
