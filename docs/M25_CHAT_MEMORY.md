# M25 | Bàn giao ngữ cảnh chat · 12/12/2026

Đây là bản tóm tắt để tiếp tục ở chat mới, không phải bản sao nguyên văn cuộc trò chuyện hay bản sao mã nguồn. Các yêu cầu cũ bên dưới là bối cảnh. Ưu tiên yêu cầu mới nhất của người dùng. Chưa có đầu việc mới nào được chốt sau khi xuất tài liệu 8 trang.

## 1. Bắt đầu ở đâu

- Repo Windows `D:\aithucchien\K5-AI20K-M25`, PowerShell, Python trong `.venv`, frontend dùng npm.cmd. Nhánh lúc bàn giao `phoebin-fullstack`, HEAD `7340b93`. Có nhiều thay đổi chưa commit và file mới chưa được Git theo dõi, gồm landing/, script/runners.py, script/test/, tài liệu và các file requirements. Chỉ checkout HEAD sẽ thiếu công việc trong chat.
- Chạy `git status --short` và kiểm tra file thực tế trước khi sửa. Giữ thay đổi hiện có. Không tự reset, xóa dữ liệu, commit, push hay public website. Nếu mở trên máy khác, cần mang theo cả bản làm việc. File này không chứa model, ảnh, video hoặc log.
- Ngôn ngữ làm việc là tiếng Việt. Người dùng thích giải pháp gọn, code dễ sửa, tự thực hiện và kiểm thử. Ưu tiên báo cáo có bằng chứng, đường dẫn và giới hạn rõ ràng. Không suy diễn test đã pass, chi phí, token hoặc mức tiết kiệm. Tài liệu sản phẩm phải đủ cho người mới, có tình huống và ví dụ thật, tránh chỉ liệt kê tính năng.
- Các skill đã dùng gồm Ponytail, frontend-app-builder, frontend-testing-debugging và prompt-engineering. Nếu cần, tìm phiên bản hiện có trong phiên mới. Đừng phụ thuộc đường dẫn cache cũ.

## 2. Việc gần nhất — tài liệu và landing page

Người dùng thấy bản giới thiệu ban đầu quá ngắn và thiếu lời giải thích sản phẩm giải quyết bài toán gì. Đã viết lại theo tình huống nhóm thị giác máy tính nhận ảnh đường phố, cần tạo nhãn, kiểm tra chất lượng và chọn mô hình.

| File | Vai trò |
|---|---|
| INTRO.md | Tài liệu tiếng Việt 8 chương. Bắt đầu đọc ở đây. |
| landing/index.html, style.css, app.js, boxes.js | Landing page tĩnh có tương tác, chạy riêng, không cần API cho demo. |
| landing/guide.html, guide.css | Bản đọc web 8 chương, mục lục, hình minh họa khung GT và dự đoán. |
| landing/M25.pdf | Bản in A4 8 trang từ Chrome. Trang 4 đối chiếu cùng một ảnh. |
| landing/intro.mp4 | Video 43,2 giây, 1920×1080, 30 fps, H.264/AAC, dựng từ ảnh chụp Chrome với chữ tiếng Việt, chuyển động và nhạc tự phối. Không có giọng đọc. Video làm trước lần mở rộng tài liệu cuối. |
| workspace/intro/M25-site.zip | Bản nén nội dung landing tại thời điểm bàn giao. |
| workspace/intro/guide.py, capture.py, edit.py | Script QA và dựng nội dung cục bộ. Xem đường dẫn trước khi chạy lại. Có thể ghi đè ảnh, PDF hay video trung gian. |

Tám chương gồm tổng quan, có hoặc chưa có GT, runner và mapping, ví dụ một ảnh thật, duyệt và xuất, cách đọc báo cáo, phân tích 5.000 ảnh và hướng dẫn thực hành. Landing có mục #solution, #results, #flow. Tài liệu ở /guide.html và ví dụ ở /guide.html#p4. Đã thử Chrome desktop, mobile 390 px, điều hướng, tải PDF, phát video và tải nhãn demo ở các lượt khác nhau.

Điểm dễ quên khi chỉnh tiếp
- INTRO.md và guide.html là hai đầu ra riêng. Không có quy trình tự đồng bộ trong repo. Cập nhật cả hai, xuất lại PDF và ZIP nếu sửa nội dung. Kiểm tra số trang và tràn chữ khi in. Video không tự cập nhật khi đổi HTML.
- Ba ảnh 31.jpg, 16.jpg, 7.jpg có dự đoán YOLO26x tính sẵn. Trang demo cho đổi ảnh, bật/tắt nhãn, lọc điểm và tải YOLO theo ID COCO. Ảnh minh họa trong tài liệu dùng kết quả job có GT, theo ID của GT. Hai hệ ID khác nhau.
- Host riêng hiện là localhost. Chưa public Internet. Nút Mở ứng dụng trỏ tới 127.0.0.1:3000 trên máy người xem. Nếu triển khai công khai, xác nhận quyền dùng ảnh, đổi FRONTEND_URL trong .env, chạy python landing/serve_landing.py --build và chỉ đưa tài nguyên tĩnh trong landing lên host, bỏ qua file Python. Các URL trong tài liệu là mặc định.

## 3. Chạy cục bộ

Từ gốc repo, dùng các terminal riêng. Kiểm tra cổng đang dùng trước khi chạy, không giả định server từ chat cũ còn sống.

```powershell
# Trang giới thiệu
.\.venv\Scripts\python.exe landing/serve_landing.py

# API
.\.venv\Scripts\python.exe -X utf8 -m backend_api

# React/Vite
Set-Location frontend
npm.cmd run dev
```

- Trang giới thiệu http://127.0.0.1:4100/ · Tài liệu http://127.0.0.1:4100/guide.html · Ứng dụng http://127.0.0.1:3000/benchmark · API /health, /docs, /runners trên cổng 8000.
- Đọc README.md để cài môi trường. requirements.txt gốc cho CUDA 12.4 và ONNX Runtime GPU. Dùng một file duy nhất tại gốc, phân nhóm Shared, backend_api, script và Tests bằng comment. Chọn đúng một bản ONNX Runtime CPU hoặc GPU. Docker build xem RUNNERS.md.
- WORKSPACE mặc định là workspace/. Mỗi tiến trình API có hàng đợi riêng. Không chạy nhiều API trên cùng workspace. Startup có thể đánh dấu job dang dở là failed. Khi test dùng WORKSPACE tạm riêng, thiết lập trước khi import backend. Kiểm tra job running/queued trước khi restart.
- Lần trước UI không thấy hint vì API localhost cũ dù test trên API tạm đã đạt. Khi xác minh giao diện, kiểm tra đúng API đang phục vụ, dữ liệu trả về và trang thực trên Chrome.

## 4. Sản phẩm và quyết định nghiệp vụ

M25 là công cụ pre-label bounding box 2D và đánh giá detector. AI tạo bản nháp. Người dùng chịu trách nhiệm rà soát, đặc biệt vùng thiếu khung. Ứng dụng React/Vite + TypeScript gọi FastAPI, worker chạy pipeline Python. Đọc thêm FRONTEND.md, BACKEND.md, PIPELINE_SCRIPTS_v2.md, RUNNERS.md, TEST_PIPELINE.md, REFACTOR_SCRIPT_CHANGES.md và TRAIN_GUIDE.md.

- Library — tải ảnh, model và GT. Có thể gửi hai ZIP qua /uploads/pair hoặc upload GT liên kết với bộ ảnh đã có. Mặc định YOLO. Chuẩn hóa vào gt_<format>, tránh giữ bản GT cũ dư thừa. Khi chọn ảnh, Benchmark tự lấy GT đã liên kết. Xác minh code hiện hành nếu thay đổi luồng upload.
- Benchmark — chọn một hoặc hai model, runner riêng từng model, thiết bị, phạm vi lớp và ngưỡng. Chạy riêng hoặc theo chuỗi so sánh. Một model tương ứng một job. Giữ slot A/B nhất quán giữa các lượt. API gọi tập cấu hình là series, mỗi lượt là round với group_id. Phạm vi lớp cố định cho series.
- Mapping — khi có GT, lấy thứ tự classes.txt làm chuẩn. Backend tự khớp tên duy nhất sau strip/casefold, cho phép ghi đè thủ công. Mỗi ID model chỉ dùng một lần. Bỏ lớp áp dụng cho cả benchmark, giữ nguyên ID GT. Request class_map có chiều tên GT → ID model. Pipeline đổi ngược model ID → GT ID trước export, preview và metrics. Ví dụ person model 0 → GT 4, bicycle 1 → bike 0. Không có GT dùng lớp model, vẫn đếm box và latency, không có mAP.
- API GET /runners cung cấp id, suffix, label, hint, benefit, limitation. POST /models/{name}/mapping?framework=...&gt_id=... nhận mảng lớp, [] chọn tất cả. FE dùng dropdown và JSON thủ công. API kiểm tra revision dataset và SHA-256 model trước tạo job. Cần 0 ≤ eval_conf ≤ conf_threshold ≤ 1.
- Tiến trình — queued → prepare → predict → report → done. Trạng thái cuối còn failed/cancelled. progress.stage và SSE cập nhật robot hoặc toast. Số ảnh đạt 100% vẫn có thể đang tính metrics. UI polling có thể bỏ qua bước ngắn. Có log theo nguồn, lọc và tìm kiếm.
- Workspace — xem ảnh, tên lớp, điểm, kéo và resize khung, loại khung, xuất YOLO TXT cho ảnh hiện tại. Đừng hứa tự lưu thay đổi vào GT hoặc thêm đối tượng mới nếu chưa kiểm tra code.
- Reports — giải thích precision, recall, F1, mAP, correction, latency, so sánh job và xuất CSV. Cùng checkpoint khác mapping có cảnh báo class_map_mismatch. Cần cùng phạm vi GT để so sánh công bằng.

## 5. Các file sửa chính và kiến trúc

- frontend/src/pages/{Library,Benchmark,Workspace,Reports}.tsx, components/SeriesResults.tsx, hooks/useJobPolling.ts, api/events.ts, components/ui/Toast.tsx.
- backend_api/routers/models.py, schemas/jobs.py, services/{model_service,job_service,series_service,compare_service,upload_service}.py, events.py.
- script/{main,config,runners,custom_worker,pipeline,gt_loader,metrics,check_yolo26}.py, script/test/. Bản đồ runner dùng chung cho CLI, API và UI.
- Ultralytics mặc định cho YOLO, RT-DETR. ONNX hỗ trợ YOLO26 detect FP32 raw tĩnh 640, batch 1, end2end=False. Torchvision hỗ trợ Faster R-CNN ResNet50 FPN v1. Custom và Docker dùng TorchScript với names.json, đầu ra Nx6 theo pixel ảnh gốc. Không coi mọi .pt hoặc .onnx là tương thích.
- Worker tuần tự giữ một runner. Cache dựa vào model, phiên bản file, runner, thiết bị. CUDA không khả dụng có thể fallback CPU. Xem actual_device, fallback, cache_hit. Không mặc định mọi lỗi GPU đều fallback. Timeout Docker bao gồm ghi và đọc.
- Đã xử lý nhóm lỗi 01–15 về thiếu GT, preflight, metadata, ngưỡng, fairness, trạng thái round hỗn hợp, bảo toàn GT ID, cache, Docker timeout, P95 nearest rank, đo thời gian predict, rollback khi ghi nhóm, mapping và registry. Rollback khi lỗi ghi không bảo đảm phục hồi sau mất điện.

## 6. Bằng chứng kiểm thử lịch sử

Các số dưới đây thuộc những lượt khác nhau. Không tuyên bố chúng là test mới của phiên sau.

- Job 7bb4898039c2, series 36ad07c536e7, nhóm d7f0914f8dac, thư mục workspace/qa5000/jobs/7bb4898039c2/. Xem job.json, summary.json, report.json, class_map.json, yolo26x_prelabel/, yolo26x_preview_label/. Dữ liệu trong workspace có thể không được Git theo dõi.
- YOLO26x.pt, RTX 3050 Laptop CUDA. 5.000 ảnh xử lý, 0 lỗi, 0 thiếu GT. 93.452 box GT trước lọc, còn 75.624 trong 8 lớp bike, bus, car, motor, person, traffic light, train, truck. Loại rider và traffic sign. conf 0,25, eval_conf 0,001, NMS IoU 0,7, correction IoU 0,5.
- 46.462 prediction, 37.043 đúng. Precision 79,73%, recall 48,98%, F1 60,68%, mAP50–95 25,54%. Predict trung bình 64,68 ms và P95 79,02 ms sau 3 ảnh warmup. Thời gian job 674,82 giây. Có cảnh báo TorchMetrics maxDets 100. Số liệu không áp dụng cho mọi mô hình.
- Correction 43.334 thao tác ước tính gồm 33.915 thêm, 4.753 xóa, 3.588 sửa khung, 1.078 sửa lớp. 4.914 ảnh cần ít nhất một thao tác. Đây không phải số giờ hay tiền tiết kiệm.
- Ảnh minh họa b1d22ed6-f1cac061.jpg là landing/31.jpg. Báo cáo có 27 đối tượng GT, 15 dự đoán, 13 đúng, 2 thừa, 14 thiếu. GT trong workspace/qa5000/uploads/4377f53ef2ce/gt_yolo/. Ở demo, ngưỡng 0,85 hiện 6 khung và 0,25 hiện 15.
- Lượt sau chỉnh workflow đạt 50 pytest có CUDA/Docker và 17 Vitest. Lượt chỉnh hint đạt 47 pytest, 3 bỏ qua và 17 Vitest. Chrome kiểm tra 390 và 1440 px, reload tiến trình. Xem workspace/qa5000/reg3.log, test2.log, record.log, hints.log. Đối chứng 20 ảnh thật chỉ lớp car qua API, PT CUDA 130 box mAP 0,4473, ONNX CUDA 134 box mAP 0,4443. Xem api_real.log. Không chạy lại 5.000 ảnh sau mọi thay đổi.
- Chưa xác minh đầy đủ cài từ môi trường trắng, tải nhiều worker, mất điện, hủy đúng lúc ghi báo cáo. Chưa triển khai host công khai.

## 7. Lệnh kiểm tra khi sửa tiếp

```powershell
# Từ gốc repo
$env:PYTHONPATH="script;."
.\.venv\Scripts\python.exe -X utf8 -m pytest -q script/test backend_api
git -c core.whitespace=cr-at-eol diff --check
Set-Location frontend
npm.cmd run lint
npm.cmd test
npm.cmd run build
```

Muốn test GPU và Docker thật, kiểm tra tài nguyên, Docker engine và hai image m25-custom:local, m25-custom:cuda, rồi đặt CHECK_CUDA=1 và CHECK_DOCKER=1 trước pytest. Không chạy lại job lớn nếu công việc chỉ là tài liệu.

## 8. Gợi ý mở chat mới

“Đọc M25_CHAT_MEMORY.md để nắm bối cảnh. Kiểm tra trạng thái repo và file liên quan trước khi làm. Giữ các thay đổi chưa commit, báo cáo bằng tiếng Việt, phân biệt bằng chứng lịch sử và test vừa chạy. Yêu cầu tiếp theo của tôi là …”
