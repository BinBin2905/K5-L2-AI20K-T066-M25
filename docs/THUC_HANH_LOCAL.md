# M25 Prelabel Bench · Phòng thực hành riêng trên Windows

Để mở quyền thêm, sửa, xóa và duyệt trong phiên tạm, thêm `--demo` vào lệnh bên dưới. Bỏ qua các bước nhập khóa. Dữ liệu chỉ tồn tại trong phiên.

## Thử Custom API và Docker Images trong một phiên

Mở PowerShell ở gốc repo. Cần Python trong .venv đã cài requirements, Node.js và frontend/node_modules như bước A2. Mở Docker Desktop ở chế độ Linux. Chỉ dùng máy tin cậy. Đóng phiên Vite khác của cùng thư mục frontend trước khi bắt đầu. Không cần dừng website Compose.

```powershell
.\.venv\Scripts\python.exe -X utf8 audit/ui_smoke.py --practice --docker
```

Lệnh build mẫu nội bộ từ mã nguồn, khởi động dịch vụ trên loopback và in đường dẫn **Dữ liệu tạm** cùng ba dòng **Web**, **API**, **Image**. Cổng và khóa đổi theo phiên. Mở URL **Web** vừa in, giữ terminal mở. Nếu chưa có Docker, bỏ `--docker` để thử mô phỏng. Chế độ thực hành không cần Playwright hoặc Qwen. Không nhập dữ liệu thật. Chờ job xong và tải kết quả trước khi gõ `quit` vì dữ liệu phiên nằm trong thư mục tạm.

### 1. Tải dữ liệu một lần

Trong **Thư viện → Ảnh và nhãn**, bật **Kèm GT**, lần lượt chọn `person-images.zip` và `person-gt.zip` trong thư mục **Dữ liệu tạm** rồi bấm **Tải lên**. Giữ nguyên ZIP. Hai ảnh sample.png và two.png kích thước 100 × 100 có nền trắng và cam. Mỗi GT ghi `0 .5 .5 .8 .6`. Tên lớp person dùng để thử giao thức. Dữ liệu này không đo khả năng phát hiện người.

### 2. Chạy Custom API

1. Vào **Thư viện → Custom API**, dán đúng URL **API** từ terminal, bỏ đuôi /predict. Bấm **Kiểm tra và thêm**. Mong đợi demo.api và lớp person.
2. Bấm **Mở Benchmark**, chọn bộ hai ảnh và kiểm tra demo.api đã được chọn. Giữ conf_threshold 0.25, bấm **Chạy benchmark** và xác nhận gửi ảnh.
3. Mở kết quả. Mẫu cố định trả một khung từ (10,20) đến (90,80) trên mỗi ảnh. Mong đợi TP 2, FP 0, FN 0 và mAP 1. Trong **Latency · FPS**, xem Request mean, Request P95 và Request FPS.

### 3. Chạy Docker Images

1. Trong terminal đang chạy, gõ `submit` rồi Enter. Lệnh chép khóa người gửi vào clipboard. Vào **Thư viện → Docker Images**, dán khóa và bấm **Mở danh sách**. Chọn **Mẫu M25 · person**, nhập person-demo và v1, bấm **Kiểm thử mẫu**. Bấm **Làm mới** nếu cần.
2. Khi thấy **Chờ duyệt**, bấm **Đổi khóa**. Gõ `review` trong terminal, dán khóa mới và mở danh sách. Kiểm tra lớp person, tên, phiên bản và 64 ký tự của Image ID trong **Báo cáo kiểm tra** với phần sau sha256: ở terminal. Trong chế độ mô phỏng chỉ có mã mẫu. Chỉ bấm **Duyệt mẫu** khi khớp.
3. Gõ lại `submit`, đổi về vai trò người gửi, mở danh sách. Ở dòng **Sẵn sàng**, chọn **Mở Benchmark**, chọn cùng dataset và dán lại khóa gửi vào **Khóa người gửi · chạy mẫu nội bộ**. Chạy và xác nhận. Chờ **Runtime · Đã thu hồi**. Kết quả dự kiến giống bước 2. Phiên thực hành dùng một worker. Stack chính có thể cấu hình hai worker theo [workflow](WORKFLOW.md).
4. Nếu có image đã phát hành, làm theo [hướng dẫn Registry](IMAGE_INTAKE.md). Cần chế độ Docker. Mô phỏng chỉ dùng mẫu nội bộ.

### Thử sửa và xóa trong phiên tạm

- **Custom API**. Bấm **Sửa API**, đổi tên rồi **Hủy sửa**. Tên phải giữ nguyên. Làm lại và bấm **Kiểm tra và lưu**. Kiểm tra lớp person và ID demo.api, sau đó **Xóa API**. API ở terminal vẫn hoạt động.
- **Docker Images**. Chờ job kết thúc. Dùng khóa duyệt để **Thu hồi**, đổi sang khóa gửi rồi **Sửa image**. Đổi phiên bản sang v2 và bấm **Lưu và kiểm tra lại**. Khi **Chờ duyệt**, kiểm tra báo cáo mới. Dùng khóa duyệt để duyệt lại hoặc **Xóa image**. Trong demo có thể sửa bản Sẵn sàng trực tiếp khi không bận.

Các lệnh submit và review ghi đè clipboard. Chỉ dùng khóa phiên này cho website tạm. Gõ `quit` sau khi đã lưu kết quả. Nếu gặp lỗi Vite đang chạy, thoát phiên thực hành cũ trước.

### 4. Thử YOLO thật thay cho API mẫu

Sau khi thoát phiên trước, chỉ định checkpoint COCO tin cậy có lớp 0 là person. Điều chỉnh đường dẫn theo máy.

```powershell
$env:M25_YOLO_WEIGHTS = "$PWD\workspace\compose-qwen\models\yolo26n.pt"
.\.venv\Scripts\python.exe -X utf8 audit/ui_smoke.py --practice --docker
Remove-Item Env:M25_YOLO_WEIGHTS
```

Trước khi mở web, chương trình gọi /predict trên ảnh bus.jpg của Ultralytics. Trong phiên mới, đăng ký lại URL API. Tắt **Kèm GT**, tải riêng `.venv\Lib\site-packages\ultralytics\assets\bus.jpg`, chạy demo.api và mở **Duyệt nhãn dự đoán**. Kiểm tra khung người bằng mắt. Không gắn GT hình chữ nhật cho ảnh này. Số khung có thể đổi theo checkpoint và ngưỡng. Mẫu Docker vẫn là mẫu cố định.

## Hai bài cài đặt thủ công độc lập

**Phạm vi bài thực hành** — A và B dành cho máy phát triển độc lập. Không dùng các cổng, khóa hoặc URL thử trong cấu hình máy chủ chính. Bài A tạo API thật chạy trên loopback và tắt Docker Images có chủ đích. Bài B khởi động một project Compose CPU có manager. Để dùng GPU, Qwen và manager trong cùng dự án, chọn workflow chính bên dưới thay vì ghép lệnh A và B.

[Chạy stack chính với GPU, Custom API và Docker Images](WORKFLOW.md) · `.\.venv\Scripts\python.exe m25.py up -p m25dev` (ví dụ trên Windows, thay m25dev bằng tên dự án thực tế)

Bạn đang dùng website do người khác vận hành? Hãy đọc [hướng dẫn trên web](HUONG_DAN_SU_DUNG.md). Các bước dưới đây chỉ dành cho người tự chạy máy chủ thử nghiệm trên máy mình.

Bạn sẽ đưa hai ảnh vào M25, chọn nơi tạo nhãn rồi mở kết quả để kiểm tra. Cả hai bài dùng một chương trình mẫu có sẵn trong dự án. Nó đánh dấu ảnh có điểm sáng bằng một khung cố định mang tên `person`. Vì vậy bạn không cần tìm ảnh người, tải trọng số YOLO hay tự viết model.

| Bạn muốn thử gì? | Đi theo các mục | Bạn sẽ thấy gì? |
|---|---|---|
| Kết nối một chương trình dự đoán đang chạy | [Chuẩn bị](#chuẩn-bị) → [A. Custom API](#custom-api) → [Chạy và xem kết quả](#chạy-và-xem-kết-quả) | Một model tên **demo-local** |
| Chạy mẫu đóng gói trong Docker | [Chuẩn bị](#chuẩn-bị) → [B. Docker Images](#docker-images) → [Chạy và xem kết quả](#chạy-và-xem-kết-quả) | Mẫu **person-demo · v1 (Docker)** sau khi duyệt |
| Tải image từ Registry | [Kiểm tra Image ID](IMAGE_INTAKE.md) | Báo cáo và kết quả xét duyệt |
| Đã có file `.pt`, `.onnx`, ZIP dự đoán hoặc nhãn chuẩn | [Chọn runner và tải file](#chọn-runner-và-tải-file) | Model trong Thư viện |

**Nếu chưa biết chọn gì, bắt đầu với A.** Hai bài độc lập, dùng hai trang web và hai thư mục dữ liệu riêng. Bạn cần tải lại ảnh khi đổi bài. Không cần làm A trước B.

## Chuẩn bị

### Mở đúng thư mục

1. Nhấn **Windows + E**. Mở thư mục dự án có `compose.yaml`, `requirements.txt` và các thư mục `frontend`, `backend_api`, `examples`. Trên máy này là `D:\aithucchien\K5-AI20K-M25`.
2. Bấm thanh địa chỉ trên cùng của Explorer, gõ `powershell` rồi nhấn **Enter**. Đây là một cửa sổ lệnh. Mỗi lần hướng dẫn nói **mở cửa sổ mới**, hãy lặp lại bước này từ cùng thư mục.
3. Sao chép phần bên trong từng khối lệnh, dán vào PowerShell rồi nhấn **Enter**. Không gõ dấu ba nháy. Kiểm tra vị trí bằng lệnh sau.

```powershell
Get-Location
Test-Path .\examples\custom_model_api\server.py
```

Dòng cuối phải là `True`. Nếu là `False`, quay lại bước 1. Khi một lệnh khởi động dịch vụ và cửa sổ không hiện lại dòng `PS ...>`, hãy để cửa sổ đó mở. Nếu có lỗi màu đỏ, dừng ở bước đó.

### Tạo hai ảnh để biết kết quả đúng hay sai

Chạy khối này một lần trong Windows PowerShell. Lệnh tạo ảnh PNG 100 × 100 trong thư mục tạm riêng và mở thư mục đó. Giữ cửa sổ Explorer này để lát nữa chọn ảnh.

```powershell
Add-Type -AssemblyName System.Drawing
$anh = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("m25-anh-" + [guid]::NewGuid()))
foreach ($mau in 'White','Black') {
    $bmp = [System.Drawing.Bitmap]::new(100,100)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.Clear([System.Drawing.Color]::FromName($mau))
    $bmp.Save((Join-Path $anh.FullName "$mau.png"), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
}
$anh.FullName
Invoke-Item $anh.FullName
```

**Kiểm tra** — bạn thấy `White.png` toàn trắng và `Black.png` toàn đen. Nếu Windows ẩn đuôi file, bạn chỉ thấy White và Black. Không cần nén ZIP. Bài đầu bỏ qua GT (nhãn chuẩn do người gán) vì ta chỉ cần nhìn xem ảnh có khung hay không.

## Custom API

### A1. Hiểu bốn cửa sổ sẽ mở

Bạn có thể hình dung M25 là người gửi ảnh, còn API mẫu là nơi nhận ảnh rồi trả về tọa độ khung. File `.api` chỉ lưu địa chỉ của nơi nhận. **Tạo file đó không tự khởi động dịch vụ.**

| Cửa sổ | Việc đang làm | Cổng |
|---|---|---|
| 1 | API mẫu trả khung | 19100 |
| 2 | Worker đọc file .api và gửi ảnh | 19000 |
| 3 | Backend nhận lệnh từ trang web | 18000 |
| 4 | Trang web bạn thao tác | 13000 |

Các cổng này được chọn riêng cho bài tập. Không cần sửa `.env`. Bài A chạy trực tiếp trên Windows, không mở Docker.

### A2. Kiểm tra công cụ và cài lần đầu

Dùng cửa sổ đã tạo ảnh. Chạy từng dòng.

```powershell
python --version
node --version
npm.cmd --version
Test-Path .\.venv\Scripts\python.exe
Test-Path .\frontend\node_modules\.bin\vite.cmd
```

Dự án dùng Python 3.13 và Node.js 22.12 trở lên. Nếu chưa có, cài [Python cho Windows](https://www.python.org/downloads/windows/) và [Node.js](https://nodejs.org/en/download), mở lại PowerShell rồi kiểm tra. Nếu hai dòng cuối đều trả `True` và bạn đã cài thư viện cho M25, chuyển sang A3.

Nếu chưa có môi trường Python, tạo bằng `python -m venv .venv`. Sau đó cài các phần còn thiếu. Lệnh Python có thể tải nhiều GB. Chỉ chạy npm ci khi cần cài lại các gói frontend vì lệnh này thay thế node_modules.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu124
npm.cmd --prefix frontend ci
```

### A3. Cửa sổ 1 — khởi động API mẫu

```powershell
.\.venv\Scripts\python.exe -X utf8 -c "import uvicorn; from examples.custom_model_api.server import model_api; uvicorn.run(model_api('demo-local'), host='127.0.0.1', port=19100)"
```

Đợi dòng `Uvicorn running on http://127.0.0.1:19100`. Để cửa sổ mở. `demo-local` là mật khẩu minh họa cho mẫu chạy trên máy này, không dùng cho dịch vụ thật.

### A4. Cửa sổ 2 — kiểm tra kết nối và chạy worker

Mở PowerShell mới từ thư mục dự án. Thử gọi dịch vụ trước khi đưa vào M25.

```powershell
$headers = @{ Authorization = 'Bearer demo-local' }
(Invoke-RestMethod http://127.0.0.1:19100/health -Headers $headers).status
(Invoke-RestMethod http://127.0.0.1:19100/classes -Headers $headers).classes.'0'
```

Bạn cần thấy **ok** và **person**. Mở URL này trực tiếp trên Chrome có thể thấy 401 vì trình duyệt không gửi mật khẩu. Dùng hai lệnh trên để kiểm tra.

Khởi động worker trong **cửa sổ 2**. Bạn sẽ thêm API bằng giao diện ở bước A6.

```powershell
$env:WORKSPACE = "$PWD\workspace\manual-api"
$env:M25_API_TOKENS = '{"http://127.0.0.1:19100":"demo-local"}'
$env:M25_IMAGE_SIMULATION = '0'
.\.venv\Scripts\python.exe -X utf8 script/worker_api.py --port 19000
```

Đợi worker khởi động. Mở [kiểm tra worker](http://127.0.0.1:19000/health). Nếu trình duyệt báo không thể kết nối, xem lỗi trong cửa sổ 2.

### A5. Cửa sổ 3 — khởi động backend

Mở PowerShell mới. Dòng WORKSPACE giống cửa sổ 2 để hai tiến trình cùng thấy model và ảnh.

```powershell
$env:WORKSPACE = "$PWD\workspace\manual-api"
$env:SANDBOX_URL = 'http://127.0.0.1:19000'
$env:M25_APPROVED_APIS = 'demo-local=http://127.0.0.1:19100'
$env:VITE_API_URL = 'http://127.0.0.1:18000'
$env:FRONTEND_URL = 'http://127.0.0.1:13000'
$env:M25_IMAGE_SIMULATION = '0'
.\.venv\Scripts\python.exe -X utf8 -m backend_api
```

Mở [danh sách model](http://127.0.0.1:18000/models). Lần đầu danh sách có thể trống. Biến M25_APPROVED_APIS chỉ cho phép đăng ký URL, chưa lưu model.

### A6. Cửa sổ 4 — mở giao diện

```powershell
$env:VITE_API_URL = 'http://127.0.0.1:18000'
$env:FRONTEND_URL = 'http://127.0.0.1:13000'
npm.cmd --prefix frontend run dev
```

Mở [Custom API của bài A](http://127.0.0.1:13000/library?tab=api). Nhập `http://127.0.0.1:19100`, bấm **Kiểm tra và thêm**. Nếu đã có demo-local, bấm **Kiểm tra kết nối**. Bạn cần thấy lớp person. Mở **Ảnh và nhãn** để [tiếp tục bài thử](#chạy-và-xem-kết-quả). Khi làm xong, nhấn **Ctrl + C** ở từng cửa sổ từ 4 về 1. Lần sau có thể bỏ qua cài đặt, nhưng cần chạy lại A3–A6 vì biến môi trường chỉ tồn tại trong cửa sổ đó.

### A7. Khi thay bằng API của bạn

Xin người cung cấp dịch vụ URL gốc, danh sách lớp và cách xác thực. Nếu đã có model chạy trong container riêng, bạn cũng có thể dùng cách này khi nó cung cấp đủ ba đường dẫn dưới đây. M25 không tự chuyển đổi API bất kỳ.

| Yêu cầu từ M25 | Ví dụ dữ liệu dịch vụ phải trả |
|---|---|
| GET `/health` | `{"status":"ok"}` |
| GET `/classes` | `{"classes":{"0":"person"}}` |
| POST `/predict` nhận multipart gồm `image` (PNG), `conf` và `iou` | `{"predictions":[{"bbox":[10,20,90,80],"confidence":0.99,"class_id":0}]}` |

Tọa độ là góc trái trên và phải dưới tính bằng pixel ảnh gốc. Ảnh không có vật thể trả `{"predictions":[]}`. Tạo file tên mới như `camera-v1.api` ở thư mục models của workspace đang dùng. Thay địa chỉ mẫu và token trong bước A4 bằng thông tin của dịch vụ, giữ các mục token khác nếu có. Khởi động lại worker rồi tải lại trang.

Với Compose, thư mục trên máy là `<M25_DATA>\models`. Địa chỉ 127.0.0.1 trong worker lúc này trỏ vào container. Compose chuyển M25_API_TOKENS cho worker. Dùng URL HTTPS truy cập được từ sandbox. Xem [workflow chính](WORKFLOW.md).

## Docker Images

### B1. Phân biệt hai lựa chọn trong tab Docker Images

- **Mẫu M25 · person** là chương trình đi kèm dự án. Bạn đóng gói nó thành một Docker image, tức gói chứa chương trình và môi trường chạy. Khi kiểm thử hoặc chạy job, Image Manager tạo container tạm từ đúng gói đã chọn.
- **Docker Registry** nhận địa chỉ image đã phát hành. Xem [hai ví dụ và hợp đồng](IMAGE_INTAKE.md).

Cần Docker Desktop chạy **Linux containers**, Docker Compose v2 và kết nối mạng cho lần build đầu. Chỉ làm trên máy cá nhân có quyền dùng Docker. Image Manager có quyền điều khiển Docker qua socket. Không thay mẫu trong bài bằng image lạ.

Mở Windows PowerShell tại thư mục dự án. **Giữ cùng một cửa sổ từ B1 đến khi dừng bài B.**

```powershell
docker info --format '{{.OSType}}'
docker compose version
```

Bạn cần thấy `linux` và phiên bản Compose. Nếu không kết nối được, mở Docker Desktop và chờ engine khởi động. Nếu thấy `windows`, chuyển sang Linux containers.

### B2. Đóng gói mẫu đi kèm

```powershell
docker build -t m25-person-manual:v1 examples/custom_model_api
```

Đợi build hoàn tất không có lỗi rồi chạy tiếp.

```powershell
$env:M25_FIXTURE_IMAGE = docker image inspect --format '{{.Id}}' m25-person-manual:v1
$env:M25_FIXTURE_IMAGE
```

Kết quả phải bắt đầu bằng `sha256:` và có 64 ký tự phía sau. Đây là **Image ID** dùng để đối chiếu lúc duyệt. Tên `m25-person-manual:v1` chỉ là tên dễ nhớ. Bạn không cần xuất mẫu này thành TAR.

### B3. Khởi động M25 có Image Manager

Lệnh `docker compose up` thông thường không bật Image Manager. Bài này dùng cấu hình bổ sung, tên dự án riêng `m25-manual` và cổng riêng. Chỉ khởi động web cùng các dịch vụ cần cho bài tập. Qwen không được khởi động, nên bạn không cần tải GGUF và không dùng được nút phân tích AI trong bài B.

Tạo ba khóa ngẫu nhiên cho lần thực hành. Các lệnh dưới đây không sửa file .env. Khóa nội bộ nối các dịch vụ với nhau. Hai khóa còn lại cho phép bạn lần lượt đóng vai người gửi và người duyệt trên máy cá nhân.

```powershell
$env:M25_DATA = './workspace/manual-docker'
$env:M25_WEB_PORT = '13001'
$env:M25_API_PORT = '18001'
$env:M25_MANAGER_KEY = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:M25_SUBMIT_KEY = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$env:M25_REVIEW_KEY = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$cfg = @('compose','-p','m25-manual','-f','compose.yaml','-f','compose.dynamic.yaml')
docker @cfg config --quiet
```

Nếu không xuất hiện lỗi, chạy khối tiếp theo. `@cfg` chỉ là cách PowerShell điền lại đúng tên dự án và hai file cấu hình.

```powershell
docker @cfg up -d --build --wait frontend
docker @cfg ps
docker @cfg exec -T image_manager python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:9010/health').read())"
```

**Chỉ tiếp tục khi** có `frontend`, `backend`, `sandbox`, `image_manager` đang chạy và lệnh cuối có `"mode":"docker"`. Nếu thấy `simulation`, bạn đang chạy mẫu bằng Python. Khi có lỗi, chạy `docker @cfg logs --tail 50 image_manager sandbox backend` và xem dịch vụ nào lỗi trước. Không ghép thêm compose.parallel.yaml vào bài này.

### B4. Đóng vai người gửi

1. Mở [Thư viện → Docker Images của bài B](http://127.0.0.1:13001/library?tab=docker).
2. Quay lại PowerShell và chạy dòng sau. Lệnh sao chép khóa vào bộ nhớ tạm, không in ra màn hình.

```powershell
Set-Clipboard -Value $env:M25_SUBMIT_KEY
```

3. Về web, bấm ô **Khóa người gửi hoặc người duyệt**, nhấn **Ctrl + V**, bấm **Mở danh sách**. Bạn phải thấy **Người gửi**.
4. Ở **Nguồn** chọn **Mẫu M25 · person**. Nhập **Tên image** là `person-demo`, **Phiên bản** là `v1`. Đây là tên hiển thị trong M25. Image thực tế đã được chọn ở B2.
5. Bấm **Kiểm thử mẫu**. Xem **Lịch sử kiểm tra** và bấm **Làm mới** nếu cần. Đợi **Chờ duyệt**. Nếu thấy **Lỗi**, mở **Báo cáo kiểm tra** trước khi thử lại.

### B5. Đóng vai người duyệt

1. Bấm **Đổi khóa**. Chạy lệnh sau trong PowerShell, dán vào ô khóa rồi bấm **Mở danh sách**.

```powershell
Set-Clipboard -Value $env:M25_REVIEW_KEY
```

2. Kiểm tra vai trò **Người duyệt**. Tìm `person-demo` phiên bản `v1`. Mở **Báo cáo kiểm tra**. Xác nhận có lớp `person`, nhãn **Docker · mạng tắt** và Image ID trùng với kết quả B2. Có thể gõ lại `$env:M25_FIXTURE_IMAGE` để xem ID. Nếu khác, dừng và kiểm tra lại gói.
3. Bấm **Duyệt mẫu**, đợi **Sẵn sàng**. Lúc này mới có **Mở Benchmark**. Nếu chưa có ảnh, làm bước tải ảnh bên dưới trước.
4. Khi chạy job bạn sẽ cần **khóa người gửi** một lần nữa. Không dùng khóa duyệt hoặc khóa manager. M25 tự đăng ký mẫu dưới tên nội bộ `managed-….api`. Bạn không phải tạo file này.

Tiếp tục đến [Chạy và xem kết quả](#chạy-và-xem-kết-quả).

## Chạy và xem kết quả

### 1. Đưa hai ảnh vào đúng trang web

1. Mở đúng tab [Thư viện A](http://127.0.0.1:13000/library) hoặc [Thư viện B](http://127.0.0.1:13001/library). Nếu thấy danh sách khác với bài đang làm, kiểm tra số cổng trên thanh địa chỉ.
2. Chọn **Ảnh và nhãn**, tắt **Kèm GT**, chọn **Ảnh**. Bấm **Chọn tệp**. Từ cửa sổ Explorer đã mở lúc chuẩn bị, sao chép đường dẫn thư mục ảnh, dán vào thanh địa chỉ của hộp chọn file rồi nhấn Enter.
3. Giữ **Ctrl** và bấm cả White.png lẫn Black.png. Bấm **Open / Mở**, rồi bấm **Tải lên** trong M25. Chọn tệp mới chỉ đưa tệp vào biểu mẫu.
4. Đợi thông báo thành công và kiểm tra có bộ **2 ảnh**. Ghi lại ID hoặc tên bộ ảnh để tránh chọn nhầm khi thử nhiều lần.

### 2. Chọn model và chạy

1. Bấm **Benchmark mới** trong Thư viện. Ở tab **Cấu hình**, bấm thẻ bộ **2 ảnh** vừa tải. Nếu không thấy, tìm trong **Tất cả bộ ảnh**. Thông báo **Chưa liên kết GT** là bình thường.
2. Để trống **Lớp cần đánh giá** cho bài hai ảnh này. Trong danh sách model chỉ đánh dấu **một** mục theo bảng.

| Bài | Tên cần chọn | Runner | Khóa |
|---|---|---|---|
| A | demo-local | API model bên ngoài | Không nhập khóa Docker |
| B | person-demo · v1 (Docker) | API model bên ngoài | Chạy lại dòng Set-Clipboard ở B4 và dán vào **Khóa người gửi · chạy mẫu nội bộ** |

3. Cả hai đều dùng **API model bên ngoài** vì worker nhận kết quả qua HTTP. **Custom · TorchScript Nx6** dành cho file .pt, không dùng ở đây. Ô **Thiết bị** bị khóa khi chỉ chọn API là đúng.
4. Đặt **Confidence Threshold** (`conf_threshold`) là `0.25`, giữ **Min Confidence (mAP)** (`eval_conf`) mặc định `0.001`. Để nguyên hai ô IoU. Chọn **Chạy riêng**. Bấm **Chạy benchmark**.
5. Hộp xác nhận sẽ hỏi có gửi toàn bộ ảnh đến nơi dự đoán hay không. Kiểm tra đúng bộ ảnh thử và đúng model. Chỉ đồng ý nếu bạn có quyền gửi ảnh. Theo dõi job (một lần chạy một model) đến khi hoàn tất.

### 3. Tự kiểm tra bằng mắt và Notepad

Bấm **Duyệt nhãn dự đoán ↗**. Chọn từng ảnh theo tên, chuyển sang **Chỉnh nhãn** và bấm **Tải YOLO .txt** trước khi chỉnh sửa. Mở file tải về bằng Notepad.

| Ảnh | Điều cần thấy | File nhãn |
|---|---|---|
| White.png | Một khung person từ (10, 20) đến (90, 80), điểm dự đoán 0.99 | Một dòng tương đương `0 0.500000 0.500000 0.800000 0.600000` |
| Black.png | Không có khung | File rỗng hợp lệ |

Số đầu tiên là ID lớp person. Hai số tiếp theo là tâm khung ở giữa ảnh. Hai số cuối cho biết khung rộng 80% và cao 60% ảnh. Không có điểm 0.99 trong file nhãn YOLO năm cột. Không có mAP vì bài này chưa nhập GT. Kết quả đúng chứng minh đường truyền hoạt động, chưa đánh giá khả năng nhận diện người thật.

Thử kéo khung trắng hoặc thay đổi kích thước, rồi tải lại để so sánh. **Reject** loại khung khỏi file xuất, **Accept** giữ khung, khung chưa duyệt vẫn được xuất. Tải từng ảnh trước khi đổi job, tải lại hoặc rời trang. Sửa nhãn không thay đổi điểm đánh giá gốc.

### 4. Dừng sau khi thử

- **Bài A** — nhấn Ctrl + C ở các cửa sổ 4, 3, 2, 1. Nếu npm hỏi xác nhận, gõ Y rồi Enter.
- **Bài B** — đợi job kết thúc. Nếu muốn bỏ quyền dùng mẫu, trở lại Docker Images với khóa duyệt và chọn **Thu hồi**. Thao tác này cũng dừng job liên quan. Để dừng các dịch vụ của bài tập, chạy lệnh dưới trong cửa sổ B3. Lệnh giữ dữ liệu và volume, không xóa image đã build.

```powershell
docker @cfg down
Set-Clipboard -Value 'M25'
```

Nếu đã đóng PowerShell bài B, mở lại tại gốc dự án và chạy lại phần đặt biến B2–B3, gồm dòng tạo `$cfg`, trước khi dùng lệnh Docker. Khi tạo khóa mới cần chạy lại lệnh `up` để dịch vụ nhận khóa mới. Không dán khóa vào chat, file dự án hay ảnh chụp màn hình.

## Chọn runner và tải file

### Khi dùng ảnh và nhãn chuẩn của bạn

Trong **Thư viện → Ảnh và nhãn**, chọn một cách nhập rồi bấm **Tải lên**.

| Bạn muốn | Cách nhập |
|---|---|
| Tạo nhãn nháp | Chọn ảnh hoặc ZIP ảnh. Để **Kèm GT** tắt. |
| Đánh giá với nhãn chuẩn (GT) | Bật **Kèm GT**, chọn một ZIP ảnh và một ZIP GT, chọn đúng định dạng nhãn. |
| Bổ sung GT sau | Chọn **Nhãn chuẩn**, liên kết với bộ ảnh đã tải rồi chọn file nhãn. |

Ví dụ với YOLO, `images.zip` chứa `cam/a.jpg`, `gt.zip` chứa `cam/a.txt` và `classes.txt` ở gốc. Mỗi dòng trong `classes.txt` là một tên lớp, bắt đầu từ ID 0. Kiểm tra số ảnh và bộ GT liên kết trước khi chạy. **Thiếu GT thì vẫn tạo được nhãn, nhưng không tính được mAP.**

### Bảng chọn runner

Runner là cách M25 đọc mô hình hoặc lấy dự đoán. Trong **Benchmark**, khi chọn một model, kiểm tra ô **Runner** ngay dưới danh sách. Đặc biệt, cùng đuôi `.pt` có thể cần ba runner khác nhau.

| Nguồn bạn có | Nơi thêm | Runner trong Benchmark |
|---|---|---|
| YOLO hoặc RT-DETR `.pt` | Mô hình | **Ultralytics · YOLO / RT-DETR**. Giữ `rtdetr` trong tên file RT-DETR. |
| YOLO26 `.onnx` FP32 raw, batch 1, cố định 640 × 640 | Mô hình | **ONNX Runtime · YOLO26** |
| Faster R-CNN ResNet50 FPN v1 `.pt` | Mô hình | **Torchvision · Faster R-CNN** |
| TorchScript `.pt` trả về N × 6 sau NMS | Mô hình | **Custom · TorchScript Nx6** |
| Dự đoán có sẵn `.zip` | Mô hình | **Nhập dự đoán · YOLO / COCO / M25** |
| Dịch vụ HTTP đã đăng ký bằng `.api` | Custom API hoặc quản trị viên cấu hình | **API model bên ngoài** (`external`) |
| Mẫu Docker nội bộ đã duyệt | Docker Images | **API model bên ngoài** (`external`), thêm khóa người gửi |
| Docker Registry | Docker Images | external sau khi kiểm thử và duyệt |

### File model hoặc ZIP dự đoán

1. Vào **Thư viện → Mô hình** hoặc **Benchmark → + Tải mô hình lên**. Chỉ chọn file từ nguồn tin cậy.
2. Tên hiển thị có thể bỏ trống. Chọn **một file** rồi bấm **Tải lên**. Ví dụ `yolo26n-v1.pt`. Giới hạn mặc định là 1 GiB cho model và 32 MiB cho ZIP dự đoán.
3. Kiểm tra tên file trong danh sách. Nếu trùng tên, dùng lại bản đã có hoặc đổi tên file trên máy trước khi tải. Đổi tên hiển thị không thay đổi tên file.
4. Mở **Benchmark mới**, chọn model và đối chiếu runner theo bảng. Chờ đọc lớp thành công. Tải file thành công chưa đảm bảo model chạy được.

ZIP dự đoán phải khớp tên và đường dẫn của từng ảnh, kể cả ảnh không có khung. Với YOLO, mỗi dòng dự đoán có **6 giá trị** gồm `class_id cx cy w h confidence`. Xem [mẫu ZIP và quy cách xuất TorchScript](RUNNERS.md).

### Khi so sánh các model

Trong **Benchmark**, chọn cùng bộ ảnh có GT và từ 1 đến 8 model. Chờ đọc lớp. Nếu GT dùng ID 4 cho person và model dùng ID 0, ghép hai lớp person với nhau. M25 xuất theo ID 4. Nếu chỉ muốn đánh giá mẫu Docker một lớp trên GT nhiều lớp, nhập `person` vào **Lớp cần đánh giá** và nhấn Enter. Phạm vi này áp dụng cho mọi model trong lượt chạy.

Giữ cùng dữ liệu, lớp và ngưỡng. Chọn thiết bị nếu ô cho phép, ví dụ `cpu` cho lần đầu chạy checkpoint. Mặc định mỗi worker xử lý lần lượt, các job còn lại có thể đang chờ.

**Báo cáo → Lịch sử job** → chọn các job cùng điều kiện → đặt model làm mốc. Xem mAP, Precision, Recall và số thao tác sửa ước tính. Mở **Vì sao kết quả khác nhau?** để xem nhóm lỗi, chọn **Phân tích với AI** nếu cần gợi ý kiểm chứng. Có thể tải CSV để lưu kết quả.

## Khi gặp lỗi

| Hiện tượng | Kiểm tra trước |
|---|---|
| Không thấy demo-local | Kiểm tra đang mở web cổng 13000, tìm tên trong [danh sách model](http://127.0.0.1:18000/models) và kiểm tra file không bị đổi thành .api.txt. |
| Không thấy Docker Images hoạt động | Dùng web cổng 13001, kiểm tra lại B3. Trang báo đã kết nối chỉ xác nhận backend và worker. |
| Không có nút Duyệt mẫu | Cần khóa người duyệt hoặc demo. Mẫu M25 hoặc Registry phải ở trạng thái Chờ duyệt. |
| Lỗi 409 khi gửi image | Dùng phiên bản mới hoặc kiểm tra manager đã bật Docker. |
| Cổng đã được sử dụng | Kiểm tra cửa sổ đã mở ở bước trước. Không tắt tiến trình lạ. Nếu đổi cổng, thay cả địa chỉ bên gọi và bên nhận. |
| Nút chạy bị khóa | Đã chọn ảnh và model, ghép đủ lớp, nhập khóa người gửi nếu dùng mẫu nội bộ chưa? |
| Không thấy API | Kiểm tra đúng workspace, đuôi `.api` và tải lại trang. Nếu lỗi 401, kiểm tra token của worker. |
| Không thấy image | Kiểm tra Image Manager và trạng thái **Sẵn sàng**. |
| Không đọc được lớp | Kiểm tra runner của .pt, cấu hình ONNX hoặc kết nối đến `/health` và `/classes` của API. |
| Job lỗi hoặc API báo 503 | Mở log job trong Benchmark, ghi lại job ID và kiểm tra worker. Dùng **Nhật ký hệ thống** trên máy local để tra thêm. |
| ZIP dự đoán hoặc API thiếu FPS | M25 không đo tốc độ suy luận của hai nguồn này. Vẫn có thể đánh giá độ chính xác nếu có GT. |
