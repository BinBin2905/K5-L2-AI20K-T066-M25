# Kiểm thử pipeline, API và giao diện Benchmark

## Kiểm tra nguồn dự đoán local

Chạy `python -X utf8 audit/sources_smoke.py` trong venv tại gốc repo. Script tạo ba server loopback tạm (backend, worker, API model giả), ảnh trắng 100 × 100 và GT tổng hợp. Nó kiểm tra từ chối ZIP hỏng, yêu cầu xác nhận gửi ảnh, Bearer token, hai job, preview và so sánh. Không cần Docker. Xem thêm `script/test/test_sources.py` cho ba định dạng, lỗi box và kiểm tra chính sách checkpoint.

## Kiểm tra bản tách sandbox

Chạy từ gốc repo bằng PowerShell sau khi cài dependencies. Smoke test tạo dữ liệu, job và model mẫu. Dùng thư mục kiểm thử riêng.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
$env:M25_WEB_PORT="13127"
$env:M25_API_PORT="18127"
$env:M25_DATA="./workspace/qa-sandbox-13127"
docker compose -p m25check up --build -d --wait
.\.venv\Scripts\python.exe -X utf8 audit/sandbox_smoke.py --port 18127
docker compose -p m25check down
```

Pytest dùng TestClient để gọi các route sandbox với thư mục tạm. Smoke test gọi backend thật qua HTTP, kiểm tra upload, mapping, chạy hai lần với GT, cache, preview và hủy job. Các kết quả trước khi tách sandbox bên dưới là lịch sử.


## Hồi quy 01–15 ngày 12/12/2026

Trong PowerShell tại thư mục gốc, dùng môi trường đã cài theo README. Chỉ bật CHECK_CUDA khi có CUDA. Các kết quả Docker TorchScript dưới đây là lịch sử trước khi gỡ runner này.

```powershell
$env:PYTHONPATH="script;."
$env:CHECK_CUDA="1"
.venv/Scripts/python -X utf8 -m pytest -q script/test backend_api
Set-Location frontend
npm.cmd run lint
npm.cmd test
npm.cmd run build
```

- Python đạt 47/47, gồm Docker CPU/CUDA với TorchScript fixture. Có cảnh báo Starlette về httpx. Frontend đạt 17/17, lint và build thành công, Vite cảnh báo chunk lớn hơn 500 kB.
- Chrome 390 và 1440 px, không tràn ngang. Chọn hai model custom, bỏ helmet, dùng bàn phím ghép pedestrian. POST /jobs trả 202. Cả hai trả model ID 0 → GT ID 1.
- ONNX YOLO26x CUDA không GT, 20 ảnh, 203 box, predict trung bình 96,57 ms sau ba ảnh warmup. mAP null, threshold_sweep rỗng. Thời gian này chỉ dùng kiểm tra ghi nhận latency.
- Xem [test workflow](../script/test/test_workflow.py) cho các ca lỗi ghi đĩa, thay dataset hoặc checkpoint giữa chừng, phiên bản cache, timeout, mapping, P95 và GT ID.

### Kết quả YOLO26x PT trên RTX 3050 Laptop

Series 36ad07c536e7, job 7bb4898039c2, UltralyticsRunner CUDA, không fallback. Kiểm thử qua FastAPI TestClient trong workspace/qa5000. Job bắt đầu trước khi hoàn tất cập nhật registry, cache metadata, UI và báo cáo không GT. Sau cập nhật, mở lại API và kiểm tra mapping, danh sách runner, result và compare đều trả 200. Thử nghiệm Chrome dùng fixture riêng.

| Chỉ số | Kết quả |
|---|---:|
| Ảnh đánh giá / lỗi / thiếu GT | 5.000 / 0 / 0 |
| Box GT trong phạm vi / box xuất | 75.624 / 46.462 |
| mAP 50–95 / AP50 / AP75 | 25,54% / 44,07% / 24,08% |
| Precision / recall / F1 | 79,73% / 48,98% / 60,68% |
| Correction rate | 57,30% |
| Predict trung bình / P95 sau 3 ảnh warmup | 64,68 / 79,02 ms |
| Vòng xử lý ảnh / từ started_at đến finished_at | 450,36 / 674,82 giây |

Đã đối chiếu 5.000 TXT với số box từng ảnh trong report.json, kiểm tra ID lớp và tọa độ trong [0,1]. Đủ 5.000 preview cùng tên gốc. P95 tính lại từ 4.997 mẫu khớp summary.json. Các kiểm tra này không xác nhận chất lượng từng box bằng mắt.

### Tái chạy YOLO26x trên 5.000 ảnh

1. Tạo workspace riêng. POST /uploads/pair với images.zip và gt.zip YOLO chứa classes.txt. Kiểm tra đủ 5.000 cặp và 93.452 box trước lọc. POST /models với yolo26x.pt, SHA-256 `9fdd44a31c504547ffb81d2c6d9e6dac3493c8eaa8b0398d3f43bae6c7003e92`.
2. POST /series với hai upload ID, device cuda và classes gồm bike, bus, car, motor, person, traffic light, train, truck. Loại rider và traffic sign vì không có lớp COCO tương ứng. Dùng eval_conf 0,001, conf_threshold 0,25, iou_threshold 0,7 và correction_iou 0,5.
3. POST /jobs với series_id và `models=[{"model":"yolo26x.pt","framework":"ultralytics","class_map":{"bike":1,"motor":3}}]`. Sáu lớp còn lại tự khớp. Đợi status done sau khi progress đạt 100% để tính xong metrics. Đọc /jobs/{id}/result, kiểm tra từng file YOLO theo per_image và classes.txt, đối chiếu round và /compare?series_id=…
4. TorchMetrics cảnh báo một số ảnh có trên 100 dự đoán. Giới hạn maxDets có thể loại dự đoán điểm thấp khi tính mAP. Số box xuất dùng ngưỡng pre-label riêng.


## CUDA và fallback CPU · 12/12/2026

**Đạt 30/30 test Python** với CHECK_CUDA và CHECK_DOCKER, gồm tái sử dụng TorchScript CPU và CUDA trong container. Frontend 17/17, lint và build đạt. Còn cảnh báo Starlette/httpx và kích thước bundle. Các kết quả 26 test và ONNX Runtime 1.32 bên dưới thuộc lượt trước khi bổ sung GPU.

RTX 3050 Laptop, driver 621.40, torch 2.6.0+cu124, ONNX Runtime GPU 1.22.0. Xem [cài đặt](RUNNERS.md). Dùng bộ 5 ảnh, checkpoint và ngưỡng của O1 bên dưới. Đặt biến `$pt` trỏ tới PT, để file ONNX cùng stem cạnh PT.

```powershell
$pt = "workspace/runner-check/yolo26x.pt"
python script/check_yolo26.py $pt cpu
python script/check_yolo26.py $pt cuda
python script/check_yolo26.py $pt docker
$env:CHECK_CUDA="1"
$env:PYTHONPATH="script;."
python -m pytest -q script/test backend_api
```

| Runner và thiết bị thực | mAP | mAP50 | latency_ms |
|---|---:|---:|---:|
| PT mặc định CPU | 0,4748 | 0,7674 | 715,30 |
| PT mặc định CUDA | 0,4748 | 0,7674 | 43,64 |
| ONNX CPU | 0,4745 | 0,7528 | 981,00 |
| ONNX CUDA | 0,4745 | 0,7528 | 91,07 |
| Docker PT CUDA | 0,4748 | 0,7674 | 45,41 |
| Docker PT yêu cầu CUDA, fallback CPU | 0,4748 | 0,7674 | 1187,44 |

Với rect=False, PT và ONNX có cùng mAP và mAP50 trên cả CPU lẫn CUDA. 39 detection khớp ID, sai số điểm ≤ 0,001 và box ≤ 0,1 px. Ảnh dọc và ảnh trống không có prediction. latency_ms lấy trung bình 2 ảnh sau 3 ảnh warmup. Một số phép đo diễn ra trong khi Docker build, không dùng làm cam kết hiệu năng.

### Đối chứng ONNX trên 20 ảnh

Chọn 20 JPG đầu tiên theo tên, không GT, dùng cùng checkpoint và các ngưỡng mặc định. Chạy hai lần với --device cuda và --device cpu, mỗi lần dùng một thư mục output khác nhau. Đọc per_image[].latency_ms từ report.json, bỏ 3 ảnh đầu và lấy 17 ảnh còn lại. Đây là thời gian predict có tiền xử lý và NMS, chưa tính đọc/ghi ảnh hoặc nạp model.

| Thiết bị | Thành công | Trung bình ms/ảnh | Trung vị ms/ảnh |
|---|---:|---:|---:|
| CPU | 20/20 | 1031,99 | 1036,16 |
| CUDA | 20/20 | 91,19 | 91,37 |

CUDA nhanh hơn khoảng 11,3 lần trong lượt này. Hai thư mục YOLO có cùng 203 dòng dự đoán, ID từng dòng khớp, chênh lệch lớn nhất ở tọa độ chuẩn hóa là 0,000001. Không dùng bộ này để kết luận mAP.

### Fallback

- Khi đặt CUDA_VISIBLE_DEVICES=-1 cho tiến trình CLI và yêu cầu cuda, ONNX hoàn tất 1/1 ảnh trên CPU, ghi CUDA unavailable. Test riêng mô phỏng session chỉ cấp CPU dù CUDA provider được liệt kê.
- Khi thiếu image m25-custom:cuda, Docker trả 125. Job TorchScript chuyển sang m25-custom:local và hoàn tất 1/1 ảnh trên CPU.
- Lệnh docker chạy cùng image YOLO26x CUDA hai lần với cùng PT mount read-only, lần đầu cấp GPU, lần sau không cấp GPU. Cả hai đều yêu cầu cuda. Cả hai hoàn tất 5/5 ảnh, correction_rate cùng bằng 0,473684. Lượt không cấp GPU ghi actual_device=cpu và fallback=CUDA unavailable. Script kiểm tra actual_device, fallback, số ảnh và sai lệch mAP, mAP50, correction_rate ≤ 0,001.

## Runner · 12/12/2026

[Xem lệnh chuẩn bị và hợp đồng từng model](RUNNERS.md). Chạy từ gốc repo.

```powershell
$env:PYTHONPATH="script;."
.\.venv\Scripts\python -X utf8 -m pytest -q script/test backend_api
.\.venv\Scripts\python -X utf8 script/check_yolo26.py workspace/runner-check/yolo26x.pt
Set-Location frontend
npm.cmd run build
npm.cmd run lint
npm.cmd test
```

| Ca | Kiểm tra và kết quả |
|---|---|
| Hồi quy | 26 test Python đạt với Docker. 17 test frontend đạt. Build và lint đạt. Còn cảnh báo Starlette/httpx và kích thước bundle. |
| Ultralytics | Đối chiếu trực tiếp với pipeline commit 7340b93, ảnh 0a05a47b-2342eda4.jpg và GT car, CPU. TXT và JPG giống từng byte. YOLO26m giữ mAP 0,2755 và correction 0,6. RT-DETR-L giữ mAP 0,2496 và correction 0,8. Box RT-DETR có thể vượt mép ảnh vài pixel, giữ nguyên khi còn giao với ảnh để duy trì IoU. |
| Custom | TorchScript fixture phản ứng theo kênh đỏ, kiểm tra RGB, ảnh không có box và ảnh có box. Worker nhận hai job cùng model, lần sau cache_hit=true. CUDA:99 về CPU, mAP fixture = 1. |
| Mapping | Sai ID bị chặn trước enqueue. GT pedestrian 1 nhận prediction person 0. Phạm vi con không xung đột với tên ngoài scope. ID lạ, NaN và tọa độ custom sai bị từ chối. |
| Torchvision | Khởi tạo Faster R-CNN ResNet50 FPN bằng trọng số ngẫu nhiên, lưu và nạp state dict rồi inference CPU. Chỉ kiểm tra adapter. |
| Docker custom | Build image CPU, gửi hai ảnh qua cùng process, xác nhận score và cache trước khi đóng worker. |
| Docker YOLO26x | Build và chạy không mạng với ảnh 0a05a47b-2342eda4.jpg và GT DatasetNinja mount read-only, scope car. 1/1 ảnh, mAP 0,3481. Đã kiểm tra summary, report, TXT, classes.txt và JPG trên host. |
| Chrome | Bản build React và FastAPI trong workspace tạm, hai checkpoint TorchScript fixture. Chọn custom cho từng file, bỏ helmet, dùng bàn phím map pedestrian. Nút chạy bị khóa khi chưa map. HTTP 202, hai job done, cả hai trả mapping 0 → 1. Chiều rộng tài liệu bằng viewport ở 390 và 1440 px. Chưa nghiệm thu đầy đủ focus, chuyển dataset lúc tải và Workspace sau submit. |

### O1 · YOLO26x cùng checkpoint

SHA256 PT `9fdd44a31c504547ffb81d2c6d9e6dac3493c8eaa8b0398d3f43bae6c7003e92`. Ultralytics 8.4.226, ONNX Runtime 1.32.0, CPU, opset 17. Năm JPG đầu theo thứ tự tên, 19 GT car. eval_conf=0,001, conf=0,25, iou=0,7.

| Cấu hình | mAP | mAP50 | Load ms | latency_ms |
|---|---:|---:|---:|---:|
| PT mặc định | 0,4748 | 0,7674 | 712,93 | 1105,92 |
| PT rect=False | 0,4745 | 0,7528 | dùng lại | — |
| ONNX 640 | 0,4745 | 0,7528 | 1317,56 | 1145,64 |

Với cùng padding vuông, 39 detection mọi lớp khớp ID, sai số box ≤ 0,1 pixel và score ≤ 0,001. Ảnh xoay dọc và ảnh đen đều trả 0 box ở cả hai phía. Dung sai mAP 0,001. Mẫu nhỏ chỉ kiểm tra pipeline, chưa đủ để xếp hạng hiệu năng. Không tự fallback từ PT sang ONNX.

## Kiểm tra lại working tree ngày 12/12/2026

| Phạm vi | Lệnh | Kết quả |
|---|---|---|
| Backend và pipeline | Từ gốc repo, đặt `$env:PYTHONPATH='script;.'`, chạy `./.venv/Scripts/python.exe -X utf8 -m pytest -q backend_api script/test` | 20 đạt trong 10,24 giây. Starlette cảnh báo deprecation của httpx trong TestClient. |
| Frontend | Từ frontend, chạy `npm.cmd test` | 17 đạt, 5 file. |
| Build frontend | Từ frontend, chạy `npm.cmd run build` | TypeScript và Vite thành công. Vite cảnh báo chunk vượt 500 kB. |

Lượt này kiểm tra hiện trạng trước triển khai. Kết quả P1 bên dưới thuộc lượt chạy checkpoint đã ghi trước đó. F1–F3 chờ nghiệm thu trên trình duyệt.

## Kết quả đã ghi nhận ngày 12/12/2026

| Phạm vi | Lệnh hoặc dữ liệu | Kết quả |
|---|---|---|
| Backend và pipeline | `$env:PYTHONPATH='script;.'` rồi `./.venv/Scripts/python.exe -X utf8 -m pytest -q backend_api script/test` | 20/20 đạt trong 16,50 giây |
| Frontend | `npm.cmd test` trong frontend | 17/17 đạt, 5 file |
| Build frontend | `npm.cmd run build` | TypeScript và Vite thành công |
| P1 qua FastAPI TestClient | YOLO26m CPU, ảnh bus.jpg của Ultralytics, job 88d5bbb3bb5a trong workspace tạm | Job hoàn tất, xuất 4 box cùng ID 1 và tạo ảnh preview |

P1 dùng GT tổng hợp với thứ tự helmet, pedestrian, car. Chọn pedestrian và car, gán pedestrian cho model ID 0 (person). Đã kiểm tra file YOLO chứa bốn ID 1 và classes.txt giữ nguyên ba dòng. GT tổng hợp chỉ dùng kiểm tra mapping. Các ca F1–F3 trên trình duyệt vẫn chưa xác nhận.

Cảnh báo khi chạy gồm Starlette TestClient dùng httpx sắp ngừng hỗ trợ và Vite báo chunk JavaScript vượt 500 kB.

## Kết quả nền ngày 11/12/2026

| Phạm vi | Lệnh PowerShell | Kết quả quan sát |
|---|---|---|
| Metrics và upload | Tại gốc repo, đặt `$env:PYTHONPATH='script;.'` rồi chạy `.\.venv\Scripts\python.exe -m pytest -q script/test backend_api/test_upload_flow.py` | 14 passed. Lượt đầu thiếu PYTHONPATH nên pytest dừng khi import metrics. |
| Frontend | Trong frontend chạy `npm.cmd test` | Vitest 17 passed trong 5 file. |

## Kịch bản nghiệm thu thiết kế

Dùng bộ GT theo thứ tự helmet=0, pedestrian=1, car=2. Model A có person=0, car=2. Model B dùng ID khác cho car. Dùng ảnh có người và xe, một ảnh trống, nhãn chuẩn và checkpoint cố định. Mỗi dòng dưới đây chờ thực thi khi chức năng tương ứng đã triển khai. Ghi ngày chạy, phiên bản hoặc checksum checkpoint, device, kết quả thực tế và bằng chứng ngay tại dòng test. Với F1–F4, chạy API và Vite theo README, mở /benchmark, ghi URL, viewport, ảnh chụp và lỗi console nếu có.

| Ca | Thao tác | Kết quả mong đợi | Kết quả thực tế |
|---|---|---|---|
| P1 | Map pedestrian vào person, xác nhận bỏ helmet | car vẫn tự khớp. File nhãn ghi 1 cho người, preview ghi pedestrian. classes.txt giữ đủ ba dòng. | Đạt ở pipeline và API ngày 12/12. Xem hai lượt chạy đã ghi nhận trong file này. |
| P2 | Đảo thứ tự lớp GT, chạy cùng ảnh trên hai model | Mỗi model dùng mapping riêng. Đọc file nhãn bằng classes.txt mới vẫn cho đúng tên. | Chưa chạy |
| P3 | Chạy ảnh trống, ảnh lỗi và job thiếu GT | Phân biệt dự đoán rỗng với lỗi ảnh. Pre-label không GT dùng lớp model, mAP null. | Chưa chạy |
| P4 | Chạy cùng checkpoint Ultralytics trước và sau refactor với mapping đồng nhất | Box, lớp, điểm, preview và metrics khớp với sai số số thực tối đa 1e-6 trên fixture prediction cố định. Đổi ngưỡng xuất nhãn không làm đổi tập prediction cho mAP. | Đạt đối chiếu TXT, JPG, mAP và correction trên một ảnh. Chưa quét ngưỡng. |
| A1 | Gửi job có lớp chưa map, model ID thiếu hoặc map một model ID cho hai GT ID | API báo lỗi từng dòng, không enqueue. Sau sửa chỉ tạo job hợp lệ. | Đã kiểm tra chặn ID sai trước enqueue và lỗi mapping trùng ở tầng helper. |
| A2 | Hai job cùng checkpoint/device, khác mapping rồi đổi phiên bản checkpoint | Load đúng một lần cho hai job đầu, mapping tách riêng. Đổi artifact kích hoạt load mới. | Hai job cùng model đã đạt. Chưa thử thay file khi đang chạy. |
| A3 | Giả lập CUDA không khả dụng và checkpoint hỏng | Fallback CPU khi CUDA không khả dụng, ghi device và lý do. Checkpoint hỏng báo lỗi và để cache rỗng. | Đã kiểm tra CUDA không khả dụng. Chưa bao phủ mọi checkpoint hỏng. |
| A4 | Compare hai job khác lớp bỏ qua hoặc mở job cũ thiếu snapshot | Chỉ so sánh khi cùng phạm vi. Job cũ vẫn đọc được và thể hiện giới hạn metadata. | Chưa chạy |
| F1 | Tại Benchmark, chọn hai model, ghép lớp bằng bàn phím, bỏ qua helmet rồi submit | Trạng thái nút chạy và lỗi theo từng model. Preview sau job dùng tên GT. | Hai job done. Chưa kiểm tra preview trong trình duyệt. |
| F2 | Đổi dataset khi đang tải preflight, gây lỗi mạng rồi thử lại | Bỏ response cũ, hiển thị lỗi và cho gửi lại đúng lựa chọn hiện tại. | Chưa chạy |
| F3 | Kiểm tra desktop và mobile trong trình duyệt | Bảng, dropdown, focus và nút chạy đọc được, không che nhau. Ghi viewport, ảnh chụp và lỗi console nếu có. | Đã kiểm tra chiều rộng. Chưa kiểm tra mọi trạng thái focus. |
| A5 | Preflight thành công, replace ảnh hoặc GT giữ nguyên upload ID hoặc đổi checkpoint rồi submit nhóm | Báo xung đột phiên bản, không tạo job nào. Sau preflight lại có thể submit. | Đã giả lập đổi revision GT và thay file model trong preflight. Kiểm tra hàng đợi, thư mục và round đều trống. Chưa mô phỏng thao tác retry trên UI. |
| A6 | Cancel job đang chạy, tải kết quả phần đã xử lý và đọc lại trạng thái sau khi khởi động API | Job kết thúc cancelled, báo cáo phần đã xử lý đọc được, trạng thái còn sau restart. | Chưa chạy |
| F4 | Chạy pre-label chỉ có ảnh, mở preview và kết quả | Không cần bảng mapping GT. Preview dùng lớp model. Chỉ số cần GT hiện không có dữ liệu. | Chưa chạy |

## Kịch bản backlog

| Ca | Thao tác | Kỳ vọng | Kết quả |
|---|---|---|---|
| O1 | Chạy YOLO26x PT và bản ONNX cùng checkpoint trên ảnh ngang, dọc, trống | Đối chiếu lớp, box trên ảnh gốc, score và mAP với dung sai chốt trước. Ghi riêng thời gian load và inference. Chỉ bật profile khi đạt. | Đạt, xem kết quả runner ở đầu file |
| D1 | Đóng gói Docker và chạy một job với dữ liệu mount | Container đọc đúng ảnh/GT/checkpoint, ghi artifact vào volume, báo device thực tế. | Đạt, xem kết quả runner ở đầu file |

## Kết quả triển khai mapping ngày 11/12/2026

P1 đạt ở tầng pipeline với model giả lập, scope pedestrian và car. Kiểm tra mapping thủ công, giữ lớp car tự khớp, ID prediction và target cho metrics, file YOLO và thứ tự classes.txt. Lệnh pytest nền ở trên hiện chạy 15 test đạt. Bước chọn lớp trên giao diện và chạy checkpoint thực tế còn chờ kiểm thử.

Benchmark đã có bảng mapping riêng theo model và GT. Sau cập nhật UI, npm.cmd test đạt 17/17, npm.cmd run build thành công. Các ca F1–F3 vẫn cần kiểm thử trình duyệt với backend đang chạy.

## Lượt kiểm thử với checkpoint thật 11/12/2026

pytest backend_api script/test đạt 20/20 (PYTHONPATH gồm script và thư mục gốc). Frontend Vitest đạt 17/17. FastAPI TestClient với workspace tạm, YOLO26m CPU và một ảnh thật: đọc classes HTTP 200, tạo job HTTP 202, job 79ec52c70b2b hoàn tất. File YOLO chứa 2 box car (GT ID 2), file preview có dữ liệu. GT tổng hợp chỉ dùng kiểm tra luồng. Chuyển person 0 thành pedestrian 1 được kiểm tra bằng test prediction cố định. F1–F3 chưa xác nhận: trình duyệt trả ERR_CONNECTION_TIMED_OUT khi mở /benchmark trên Vite localhost:15173.

## Mapping và quy trình benchmark

Kiểm thử ngày 12/12/2026 sau chỉnh mapping, runner và quy trình. Không gộp số liệu với benchmark 5.000 ảnh trước đó.

- pytest script/test backend_api với CHECK_DOCKER=1 và CHECK_CUDA=1 đạt 50/50. Hai ca Docker lỗi ban đầu do thiếu image. Lúc đó đã build lại hai image rồi kiểm tra lại. Torchvision dùng Faster R-CNN không tải pretrained. Docker và Custom dùng TorchScript fixture. Có cảnh báo Starlette TestClient về httpx.
- Thử GT thiếu file với gt_skip_missing=False và ảnh cuối hỏng. Mỗi ảnh chỉ có một dòng báo cáo. Tiến độ vẫn tới 5/5, gồm bốn ảnh đánh giá và một lỗi. Kiểm tra thứ tự prepare → predict → report khi ghi job, mapping mơ hồ, tên GT trùng và metadata ONNX end2end không đúng.
- Frontend build, lint và 17/17 Vitest đạt. Chrome headless qua Playwright tại http://127.0.0.1:8000/benchmark với API tạm và dist, 1440×950 và 390×900. Dùng hai TorchScript CPU trên cùng 150 ảnh fixture. Thử gán trùng ID, bỏ helmet rồi dùng bàn phím ghép pedestrian. Nút chạy bị chặn khi sai. POST /jobs trả 202, tải lại trang, hai job done, model 0 → GT 1, compare HTTP 200. Không có lỗi console hoặc ngoại lệ trang ở lần cuối. Kiểm tra chiều rộng vùng main. Không đánh giá độ chính xác model bằng fixture.
- FastAPI TestClient riêng, upload hai ZIP 20 ảnh thật kèm GT DatasetNinja chuyển YOLO. Chọn car, mỗi checkpoint tự khớp model ID 2. Chạy CUDA qua POST /jobs, đọc từng file nhãn theo classes.txt rồi GET /compare trả 200. PT 130 box, mAP 0,4473, AP50 0,7570. ONNX 134 box, mAP 0,4443, AP50 0,7536. TorchMetrics cảnh báo giới hạn 100 detection. Đây là test tích hợp phạm vi một lớp.
- Đối chứng riêng bằng script/check_yolo26.py trên 5 ảnh. Với padding vuông, PT và ONNX cùng mAP 0,4745 và AP50 0,7528. Kiểm tra box, score và class ID thêm ảnh xoay dọc và ảnh trống. Không suy rộng ra mọi checkpoint hoặc quy toàn bộ chênh lệch trên 20 ảnh cho padding.
- Video, log và script QA tạm nằm trong workspace/qa5000 và workspace/runner-check ở máy thử. Không commit dữ liệu. Chưa thử tải nhiều worker, mất điện, hủy trong lúc ghi báo cáo hoặc chạy lại 5.000 ảnh trên phiên bản này.
