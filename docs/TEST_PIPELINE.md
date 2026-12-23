# Kiểm thử M25 Prelabel Bench

<a id="crud"></a>
## Kết quả trên Windows ngày 23/12/2026

Dùng Python 3.13, Chrome headless, API, worker và Image Manager cục bộ với dữ liệu tạm. Không dùng workspace chính.

| Kiểm tra | Kết quả |
|---|---|
| Python với CHECK_CUDA=1 | 110/110 đạt. Starlette cảnh báo về httpx trong TestClient. |
| Frontend | 30/30 đạt trong 9 file. Lint và build đạt. Vite cảnh báo SeriesResults 602,52 kB sau minify. |
| Nguồn dự đoán | Kiểm tra URL, token, quyền gửi ảnh, sửa và xóa API, ZIP dự đoán, so sánh theo nhóm và theo ID. |
| Worker | TorchScript nạp mới rồi dùng cache, tạo preview và hủy job trong lúc dự đoán. |
| Trình duyệt | Tải ảnh và GT, chọn model từ Thư viện, chạy YOLO26n trên CUDA và qua API riêng với bus.jpg. Có dự đoán và mAP trống vì không có GT. |
| Registry cục bộ | Từ chối ID lạ, sửa reference, đối chiếu ID tin cậy, duyệt và chạy Docker. Kiểm tra thu hồi runtime, CSV ba job, duyệt nhãn, TXT, thu hồi quyền và xóa. |
| Tài liệu | Kiểm tra 4 tab, phím Enter, bước trước, tải lại liên kết ở 1366 và 390 px. |

Mẫu Docker trả khung cố định. mAP 1 trên hai ảnh tổng hợp chỉ xác nhận giao thức. Không dùng kết quả này để xếp hạng model. Chưa đánh giá tải đồng thời lớn, production, Registry ngoài máy hoặc Qwen thật trong lần chạy này.

## Chạy lại

Mở PowerShell riêng ở gốc repo sau khi [cài môi trường](README.md). Dùng Chrome và Playwright Python cho bài UI. Các lệnh dưới đây tắt nạp .env của Python, cấp địa chỉ loopback và tạo thư mục riêng. Bỏ CHECK_CUDA trên máy không có GPU tương thích.

```powershell
$env:WORKSPACE = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
$env:PYTHON_DOTENV_DISABLED = "1"
$env:FRONTEND_URL = "http://127.0.0.1:13000"
$env:SANDBOX_URL = "http://127.0.0.1:18001"
$env:CORS_EXTRA_ORIGINS = " "
$env:CHECK_CUDA = "1"
Remove-Item Env:M25_FIXTURE_IMAGE, Env:M25_YOLO_WEIGHTS -ErrorAction SilentlyContinue
$py = ".\.venv\Scripts\python.exe"
& $py -X utf8 -m pytest -q --tb=short audit/test_stack.py image_manager/test_simulation.py script/test backend_api
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
& $py -X utf8 audit/sources_smoke.py
& $py -X utf8 audit/dynamic_smoke.py
& $py -X utf8 audit/ui_smoke.py
```

### YOLO và Registry thật

Chỉ chạy với checkpoint COCO tin cậy, lớp 0 là person, Docker Desktop Linux và [hai image mẫu trên Registry local](IMAGE_INTAKE.md#registry-demo-local). Chỉ cần chuẩn bị Registry và hai tag. Không cần chạy m25.py up. Dùng cùng mã nguồn để build mẫu person vì Image Manager kiểm tra Image ID. Không cho phép ID lạ để vượt qua bước kiểm tra.

```powershell
$env:M25_YOLO_WEIGHTS = "$PWD\workspace\compose-qwen\models\yolo26n.pt"
& $py -X utf8 audit/ui_smoke.py --demo --docker --registry
```

Bài kiểm tra chủ động tạo lỗi 503 của sandbox và lỗi 500 khi tải nhãn để thử phục hồi. Lịch sử job vẫn phải xuất được CSV sau khi xóa nguồn.

Script tự mở Vite, API YOLO có token, worker, backend và manager trên cổng tạm. Chạy từng phiên một. Tùy chọn `--docker` build mẫu nội bộ. Thêm `--demo --registry` để pull hai reference qua giao diện. Bỏ cả ba cờ để thử phân quyền bằng khóa và mô phỏng Docker. Xem [thực hành thủ công](THUC_HANH_LOCAL.md) để tự thao tác.

## Chọn kiểm thử theo phần đã sửa

| Phạm vi | Cách xác minh | Điều không thể suy ra |
|---|---|---|
| FE | Vitest, lint, build và hành trình trên trình duyệt | Build thành công không xác nhận thao tác trên web |
| Lớp, runner, GT | pytest, bật CHECK_CUDA nếu có GPU, thử bộ một ảnh | CUDA trên host không chứng minh CUDA trong container |
| URL và dự đoán ngoài | audit/sources_smoke.py với dịch vụ loopback, token giả và workspace tạm | Không xác nhận URL bên thứ ba có thể truy cập từ máy chủ |
| Manager | image_manager/test_simulation.py và audit/dynamic_smoke.py | Chỉ khi ghim ID và có mode docker mới kết luận đã thử container |
| So sánh và Qwen | backend_api/test_qwen.py và frontend/src/lib/explainComparison.test.ts | Muốn kiểm chứng phản hồi thật cần chạy Qwen riêng |
| Compose đầy đủ | Kiểm tra config, sau đó khi được phép chạy [workflow](WORKFLOW.md) và xác nhận CUDA, mode, một job cho từng nguồn | Config hợp lệ không chứng minh image build được hoặc dịch vụ đã khởi động |

## Kiểm tra thủ công trước khi kết luận

| Ca thử | Kết quả cần quan sát |
|---|---|
| [Upload](RUNNERS.md) ở Thư viện và hộp thoại Benchmark | Cùng hướng dẫn, chọn một file, kiểm tra tên trong danh sách. Tải trùng phải báo lỗi và giữ bản cũ. |
| [API mẫu](RUNNERS.md#2-thử-api-local) | Đọc lớp person, ảnh trắng một box, ảnh đen rỗng. Sai token phải bị từ chối. |
| [Docker Images](DYNAMIC_CONTAINER.md) | Mẫu chờ duyệt chưa chạy được, mẫu đã duyệt xuất hiện, thu hồi xong không tạo được job mới. TAR luôn cách ly hoặc bị từ chối. |
| So sánh | Đổi mốc không tạo job. Khi Qwen không sẵn sàng, bảng vẫn đọc được. |

## Dữ liệu lịch sử

Đã đọc lại workspace/qa5000/jobs/7bb4898039c2/summary.json. Job YOLO26x CUDA có 5.000 ảnh, 0 lỗi, 0 thiếu GT. Precision 79,73%, recall 48,98%, mAP 25,54%. Đây là lần chạy trước, chưa chạy lại trong đợt này.

### Cách đối chiếu trên 5.000 ảnh

1. Tạo workspace riêng. POST /uploads/pair với images.zip và gt.zip YOLO chứa classes.txt. Kiểm tra đủ 5.000 cặp và 93.452 box trước lọc. POST /models với yolo26x.pt, SHA-256 `9fdd44a31c504547ffb81d2c6d9e6dac3493c8eaa8b0398d3f43bae6c7003e92`.
2. POST /series với hai upload ID, device cuda và classes gồm bike, bus, car, motor, person, traffic light, train, truck. Loại rider và traffic sign vì không có lớp COCO tương ứng. Dùng eval_conf 0,001, conf_threshold 0,25, iou_threshold 0,7 và correction_iou 0,5.
3. POST /jobs với series_id và `models=[{"model":"yolo26x.pt","framework":"ultralytics","class_map":{"bike":1,"motor":3}}]`. Sáu lớp còn lại tự khớp. Đợi status done sau khi progress đạt 100% để tính xong metrics. Đọc /jobs/{id}/result, kiểm tra từng file YOLO theo per_image và classes.txt, đối chiếu round và /compare?series_id=…
4. TorchMetrics cảnh báo một số ảnh có trên 100 dự đoán. Giới hạn maxDets có thể loại dự đoán điểm thấp khi tính mAP. Số box xuất dùng ngưỡng pre-label riêng.
