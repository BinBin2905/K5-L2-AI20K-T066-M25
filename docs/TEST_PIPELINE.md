# Kiểm thử M25 Prelabel Metrics

## Chọn kiểm thử theo phần đã sửa

| Phạm vi | Cách xác minh | Điều không thể suy ra |
|---|---|---|
| FE | Vitest, lint, build và hành trình trên trình duyệt | Build thành công không xác nhận thao tác trên web |
| Lớp, runner, GT | pytest, bật CHECK_CUDA nếu có GPU, thử bộ một ảnh | CUDA trên host không chứng minh CUDA trong container |
| URL và dự đoán ngoài | audit/sources_smoke.py với dịch vụ loopback, token giả và workspace tạm | Không xác nhận URL bên thứ ba có thể truy cập từ máy chủ |
| Manager | image_manager/test_simulation.py và audit/dynamic_smoke.py | Chỉ khi ghim ID và có mode docker mới kết luận đã thử container |
| So sánh và Qwen | backend_api/test_qwen.py và frontend/src/lib/explainComparison.test.ts | Muốn kiểm chứng phản hồi thật cần chạy Qwen riêng |
| Compose đầy đủ | Kiểm tra config, sau đó khi được phép chạy [workflow](WORKFLOW.md) và xác nhận CUDA, mode, một job cho từng nguồn | Config hợp lệ không chứng minh image build được hoặc dịch vụ đã khởi động |

## Kết quả kiểm tra gần nhất trên mã nguồn ngày 13/12/2026

- Windows, Python trong .venv, CHECK_CUDA=1, workspace tạm. 96 kiểm thử pytest đạt. Starlette có cảnh báo về httpx trong TestClient.
- Frontend có 21 kiểm thử đạt trên 6 file. Lint và build đạt. Vite cảnh báo có chunk sau minify vượt 500 kB.
- Đã có kiểm chứng riêng luồng API và mẫu Docker ghim ID với backend Python. Chưa xác nhận toàn bộ năm dịch vụ chạy cùng nhau qua m25.py. Phiên thử nghiệm riêng đã dừng. Không dùng các cổng cũ để xác nhận trạng thái hiện tại.

## Kiểm tra thủ công trước khi kết luận

| Ca thử | Kết quả cần quan sát |
|---|---|
| [Upload](RUNNERS.md) ở Thư viện và hộp thoại Benchmark | Cùng hướng dẫn, chọn một file, kiểm tra tên trong danh sách. Tải trùng phải báo lỗi và giữ bản cũ. |
| [API mẫu](RUNNERS.md#2-thử-api-local) | Đọc lớp person, ảnh trắng một box, ảnh đen rỗng. Sai token phải bị từ chối. |
| [Docker Images](DYNAMIC_CONTAINER.md) | Mẫu chờ duyệt chưa chạy được, mẫu đã duyệt xuất hiện, thu hồi xong không tạo được job mới. TAR luôn cách ly hoặc bị từ chối. |
| So sánh | Đổi mốc không tạo job. Khi Qwen không sẵn sàng, bảng vẫn đọc được. |

Các mục trên là tiêu chí kiểm tra. Phần dưới ghi lại những lần chạy trước, không xác nhận stack mới nhất.

Phạm vi là working tree trên Windows, Python 3.13, Chrome headless, worker và API local. Dữ liệu tổng hợp nằm trong thư mục tạm. Mỗi bài HTTP dùng cổng và workspace riêng. Các lượt Compose CPU và Docker mẫu chạy riêng, kết quả ở dưới.

## Cách chạy lại

Từ gốc dự án sau khi [cài môi trường](README.md), dùng một terminal PowerShell riêng. Bỏ dòng CHECK_CUDA nếu không có GPU tương thích. Chạy từng phần. Các lệnh audit phía dưới mở dịch vụ. Đọc điều kiện ở trên và xác nhận quyền trước khi thử Docker.

```powershell
$env:WORKSPACE = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
$env:CHECK_CUDA = "1"
.\.venv\Scripts\python.exe -X utf8 -m pytest -q --tb=short
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

Các bài tích hợp tùy chọn dưới đây tạo dịch vụ thật. Nếu M25_FIXTURE_IMAGE đã ghim ID, dynamic_smoke sẽ dùng Docker.

```powershell
.\.venv\Scripts\python.exe -X utf8 audit/sources_smoke.py
.\.venv\Scripts\python.exe -X utf8 audit/dynamic_smoke.py
.\.venv\Scripts\python.exe -X utf8 audit/ui_smoke.py
```

Các lệnh audit có thể mở dịch vụ cục bộ. Trước khi chạy dynamic_smoke, kiểm tra M25_FIXTURE_IMAGE trong môi trường và .env. Nếu có ID, script có thể gọi Docker thật. Chỉ chạy khi được phép. Bài UI cần Chrome và Python Playwright trong môi trường kiểm thử. Xác minh phụ thuộc trước khi chạy. Bài này tự mở rồi dừng Vite, API, worker và manager. [sandbox_smoke.py](../audit/sandbox_smoke.py) nhận --port của API thử nghiệm sạch và tạo dữ liệu, không trỏ vào API đang dùng.

## Kết quả lịch sử của bài kiểm tra tích hợp

| Phạm vi | Kịch bản và bằng chứng | Kết quả |
|---|---|---|
| Python | script/test, backend_api và image_manager. Metrics, mapping, cache, định dạng, upload, giới hạn quyền, vòng đời | 83 đạt với CHECK_CUDA=1 |
| React | 5 file Vitest. Định dạng, YOLO, trạng thái, glossary và robot | 17 đạt. Lint, TypeScript và build thành công |
| CLI | main.py với ZIP dự đoán một ảnh, có và thiếu GT | mAP 1,0 và null theo thứ tự |
| Worker | TorchScript CPU hai lượt cùng checkpoint, preview, hủy khi predict | Cache miss rồi hit. Hủy sau 63/250 ảnh ở lần đo này |
| Dữ liệu | Nhập từ đường dẫn cho phép, thay ảnh, PATCH ghi chú, sửa/xóa Series, xóa job và model, xóa liên kết | Đạt. Xác nhận 404 sau xóa |
| Nguồn ngoài | ZIP, API mẫu có token và consent, đối chiếu preview và so sánh | Đạt trên ảnh giả |
| Runtime | TAR sai, trùng, cách ly, quyền duyệt, sai digest, chạy mẫu, hủy, thu hồi và kiểm tra khóa | Đạt trên dịch vụ mô phỏng |
| Browser có thể chạy lại | [ui_smoke.py](../audit/ui_smoke.py) tải hai ZIP, duyệt mẫu, chạy, chuyển qua lại hai ảnh, Reject xuất rỗng, Accept xuất một dòng, lỗi tải và thử lại | Đạt |
| Browser mở rộng | Tải ảnh và ZIP model riêng, chuyển preview, đổi sáng/tối và 4 vị trí điều hướng, hướng dẫn, mở cài đặt, so hai job, mở 6 nhóm số liệu có dữ liệu, tải CSV Series, tìm log theo ID | Đạt. Tạo thêm Series và job so sánh bằng API |
| Bố cục | /, /library và 3 tab, /benchmark, /workspace, /reports, /logs ở 1366×844 và 390×844. Thao tác ở 1280×880 | Không thấy trang trắng hay lỗi JS chưa xử lý. Trường chọn file ẩn nằm ngoài phép đo hiển thị |
| Landing | Ba ảnh, ẩn/hiện, ngưỡng, tải TXT, bốn bước, guide | Đạt. Kiểm tra chiều rộng ví dụ tại 320, 390, 768 và 1366 px |

## Kiểm chứng bổ sung ngày 13/12

- **Hồi quy**. Chạy lại pytest với CHECK_CUDA=1, 83 đạt. Ba test mới kiểm tra chặn tag thay đổi, thu hồi phê duyệt khi đổi ID và chỉ dọn đúng tên cùng nhãn lease. Vitest 17/17, lint và build thành công. Chrome qua ba nhóm upload và worker offline, duyệt mẫu đến thu hồi, sửa từng ảnh và thử lại tải TXT.
- **Compose CPU**. Build lại [ba dịch vụ](README.md) với thư mục sạch. Sandbox và backend báo healthy, FE trả 200, health báo ok và cuda_available=false. Chạy `python audit/sandbox_smoke.py --port 13832`. Job 46baababd0c7 chưa dùng cache, 00c03c88e389 dùng cache, cả hai mAP 1 trên ảnh tổng hợp. Có sample_compare.png. Hủy 2df8a8547c96 sau 16/250 ảnh. Đã dừng stack thử.
- **Docker mẫu**. [Lệnh tái hiện](DYNAMIC_CONTAINER.md). Image ID `sha256:1f17306faf9c2079af33d9266e258e1544a6bade6a2794ea35133584b0730968` thuộc lần build đã kiểm tra. Inspect container f6dea5d05da5 cho thấy user 65532:65532, mạng none, rootfs chỉ đọc, bỏ ALL capabilities, không mount, 1 CPU, 256 MiB và 64 PID. Smoke TorchScript và Docker qua duyệt, mAP 1 trên dữ liệu giả, preview, so sánh, hủy, thu hồi và kiểm tra khóa trong job.
- **Demo web**. Kiểm tra trên bản đóng gói ở 1440 và 390 px. Loại một khung, tệp YOLO từ 15 còn 14 dòng, khôi phục về 15. Truy cập ẩn danh trang công khai và thumbnail.png nhận HTTP 200.
- **Kiểm thử với ba ảnh mẫu**. CLI xử lý 3 ảnh, 0 lỗi, xuất 38 khung. Hai ZIP lọc từ cùng bộ dự đoán ở 0,25 và 0,70 cho mAP 0,433 và 0,3732 (8082f4d6218b và 4d9aed0602ed). Ảnh street-31 còn 14 dòng sau khi loại một khung. Đây là minh họa tác động lọc trước, không phải hai model khác nhau. Job Docker ebcade325620 hoàn tất và thu hồi, mAP 0 trên ảnh đường phố vì mẫu trả khung cố định.
- **Nhật ký kiểm thử**. Kịch bản đầu tìm sai tên có đuôi ZIP. Kịch bản sau chưa giới hạn lớp person cho mẫu một lớp. Đã sửa hai bước và chạy lại. Chrome tự hỏi favicon.ico khi mở JSON trực tiếp và nhận 404, hai endpoint health và runners đều trả 200.

Bằng chứng local trong workspace gồm final-py.log, final-test.log, final-lint.log, final-build.log, final-ui.log, compose-final.log, final-compose-smoke.log, test-docker.log, runtime-proof.log, publish-check.log, film/first.log và film.log. Các log có thể chứa đường dẫn máy và không đưa vào Git.

## Lỗi đã sửa và cách kiểm tra

| Trước | Sau |
|---|---|
| URL sai để trống phần nội dung | Chuyển về Tổng quan |
| 503 sandbox_unavailable chỉ hiện Mất kết nối | Báo riêng Sandbox ngoại tuyến. Giữ HTTP 503 để cảnh báo vận hành |
| Đọc nhãn lỗi 500 vẫn xuất được file. Reject không cảnh báo bản sửa | Nút tải bị khóa, có Thử lại. Bản sửa tách theo ảnh trong job đang mở |
| Ảnh vuông bị cắt trên Tổng quan, tên model dài bị rút gọn khi chạy | Xem được toàn ảnh, tên model xuống dòng. Tăng tương phản chữ trên canvas |
| rounds có chữ gây lỗi chuyển số | Trả 400, có test hồi quy |
| Landing thiếu favicon trang hướng dẫn và thẻ ví dụ tràn | Kiểm tra lại bốn chiều rộng, không còn lỗi tải favicon |
| Hai file test FE bị Git bỏ qua | Điều chỉnh .gitignore để đưa được vào Git |

Hai lỗi console 503 và 500 trong bài Chrome được chủ động tạo để kiểm tra phục hồi. Lượt phát triển từng timeout do script đóng menu theme quá sớm và tìm sai aria-label của hướng dẫn. Đã sửa kịch bản và chạy lại. Log cục bộ trong workspace gồm review-exercise.log, review-landing.log, review-ui-smoke.log, review-cli.log, review-crud.log, sandbox-pytest.log, dynamic-smoke.log và qa-source-*.log. Các file này không theo Git.

## Giới hạn

- Có cảnh báo Starlette về httpx. Vite cảnh báo phần biểu đồ dùng chung 596,14 kB. Sau tách trang và thu hẹp import ECharts, JS đầu vào giảm từ 1.914,28 xuống 364,46 kB trước gzip. Đây là kích thước file, chưa đo thời gian tải trên mạng thật.
- Chưa kiểm thử mọi tổ hợp thiết bị, model, định dạng và trình duyệt. Chưa kiểm chứng kéo giãn khung bằng cảm ứng, mất mạng dài, tải đồng thời lớn, train lại, triển khai production, Compose GPU hay VM. Bộ pytest hiện không bao gồm be/ cũ.
- mAP 1 trên dữ liệu giả chỉ chứng minh đường xử lý nhận đúng đáp án đã dựng.

## Dữ liệu lịch sử

Đã đọc lại workspace/qa5000/jobs/7bb4898039c2/summary.json. Job YOLO26x CUDA có 5.000 ảnh, 0 lỗi, 0 thiếu GT. Precision 79,73%, recall 48,98%, mAP 25,54%. Đây là lần chạy trước, chưa chạy lại trong đợt này.

### Cách đối chiếu trên 5.000 ảnh

1. Tạo workspace riêng. POST /uploads/pair với images.zip và gt.zip YOLO chứa classes.txt. Kiểm tra đủ 5.000 cặp và 93.452 box trước lọc. POST /models với yolo26x.pt, SHA-256 `9fdd44a31c504547ffb81d2c6d9e6dac3493c8eaa8b0398d3f43bae6c7003e92`.
2. POST /series với hai upload ID, device cuda và classes gồm bike, bus, car, motor, person, traffic light, train, truck. Loại rider và traffic sign vì không có lớp COCO tương ứng. Dùng eval_conf 0,001, conf_threshold 0,25, iou_threshold 0,7 và correction_iou 0,5.
3. POST /jobs với series_id và `models=[{"model":"yolo26x.pt","framework":"ultralytics","class_map":{"bike":1,"motor":3}}]`. Sáu lớp còn lại tự khớp. Đợi status done sau khi progress đạt 100% để tính xong metrics. Đọc /jobs/{id}/result, kiểm tra từng file YOLO theo per_image và classes.txt, đối chiếu round và /compare?series_id=…
4. TorchMetrics cảnh báo một số ảnh có trên 100 dự đoán. Giới hạn maxDets có thể loại dự đoán điểm thấp khi tính mAP. Số box xuất dùng ngưỡng pre-label riêng.
