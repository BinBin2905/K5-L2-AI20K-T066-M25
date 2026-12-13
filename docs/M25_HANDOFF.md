# M25 Studio · Bàn giao chat ngày 13/12/2026

## Cập nhật sau lần bàn giao

Bắt đầu bằng [quy tắc repo](../AGENTS.md), [bản đồ code](AGENT.md) và [workflow hiện hành](WORKFLOW.md). Các thông tin nhánh, HEAD, trạng thái chạy và cổng trong bản ghi bên dưới là ảnh chụp của thời điểm trước khi cập nhật. Không dùng các ID job cũ làm điều kiện khởi động.

- Bản hiện tại hỗ trợ thêm URL do quản trị viên cho phép trong tab Custom API. Docker Images có trạng thái availability và vai trò tách biệt. TAR không phải nguồn dự đoán.
- Lệnh m25.py dùng chính project Compose được chỉ định. Launcher thử nghiệm riêng đã gỡ. Không tự tạo lại dịch vụ, không suy diễn trạng thái từ file cấu hình.
- Xem [phạm vi kiểm chứng](TEST_PIPELINE.md) trước khi mô tả khả năng chạy cả stack.

## Bản ghi nguyên thời điểm bàn giao

> Bản ghi lịch sử của M25 Prelabel Metrics. Khi tiếp tục công việc, đối chiếu [kiến trúc hiện tại](WORKFLOW.md), [hướng dẫn chạy](README.md) và [quy tắc cho agent](../AGENTS.md).

## Đọc trước khi tiếp tục

Dự án Windows tại `D:\aithucchien\K5-AI20K-M25`, PowerShell. Khi xuất file này, nhánh `main`, HEAD `8f265c8`. Nhiều thay đổi chưa commit và file mới chưa được Git theo dõi, gồm cả Qwen, Compose và logic so sánh. Đọc trực tiếp working tree, chạy `git status --short`, `git diff --stat` và xem cả file untracked. Không thể khôi phục đầy đủ bằng checkout HEAD.

Người dùng muốn trao đổi tiếng Việt, phong cách Ponytail ultra, giải pháp gọn, báo cáo có bằng chứng. Giữ mọi thay đổi sẵn có, dữ liệu và .vscode. Không tự commit, push, reset, xóa, deploy hay khởi động Docker. Người dùng muốn tự test local. Không sửa `be/` của thành viên khác, backend hiện hành là `backend_api/`. Không đưa khóa .env vào chat hoặc Git. Đây là ngữ cảnh lịch sử, yêu cầu mới nhất của người dùng quyết định việc tiếp theo.

## Đang ở bước nào?

Vừa hoàn tất yêu cầu đưa Qwen vào Compose mặc định để chỉ cần **docker compose up** từ gốc repo. Đã kiểm tra cấu hình, **chưa build hoặc chạy stack Docker bốn container mới**. Đang chờ người dùng tự chạy trên Docker Desktop Linux containers. Chưa triển khai Oracle VPS 2 OCPU, RAM 12 GB hoặc xác minh worker ARM64. Không tự làm lại slide, video hay đăng lên Sites. Người dùng đã yêu cầu gỡ bản host và giữ local, chưa xác minh độc lập trạng thái xóa trên Sites.

- `compose.yaml` khởi động frontend, backend, sandbox và qwen. Không cần `--profile qwen` nữa. `qwen/Dockerfile` dùng llama.cpp CPU ghim digest, alias qwen3-1.7b, 2 luồng, context 2048, 1 request, RAM giới hạn 4 GiB. GGUF gắn chỉ đọc từ `workspace/qwen/Qwen3-1.7B-Q8_0.gguf`. File có sẵn trên máy này, máy mới phải tải riêng.
- .env local đặt project m25-qwen, M25_DATA=./workspace/compose-qwen, web 13831, API 13832. Thiếu các biến đó thì cổng mặc định 3000/8000. Biến shell ưu tiên hơn .env. Không dùng chung thư mục dữ liệu giữa hai backend. Bản sao Docker đã đổi đường dẫn sang /workspace, dữ liệu thử Python gốc tại workspace/qwen/data.
- Mở [Lịch sử job](http://127.0.0.1:13831/reports?tab=jobs). Chọn ba job ở bảng dưới, đặt mốc YOLO26n → Vì sao kết quả khác nhau? → Phân tích với Qwen. Khi lỗi, xem `docker compose ps` và `docker compose logs --tail 80 qwen backend sandbox frontend`. 503 ở /api/health cần kiểm tra worker trước. Qwen có health riêng qua `docker compose exec qwen curl -fsS http://127.0.0.1:8080/health`. Dừng bằng Ctrl+C hoặc `docker compose down`. Nếu còn image cũ sau khi đổi code, dùng `docker compose up --build`.

## Từ đầu dự án đến hiện tại

1. Từ CLI YOLO/RT-DETR và đánh giá BDD100K, dự án phát triển thành hệ thống prelabel ảnh giao thông, đánh giá theo GT và ước tính công sửa nhãn. GT quyết định ID lớp. Đã refactor docs, workflow, lịch sử và tài liệu bàn giao.
2. React/Vite → Nginx /api → FastAPI backend_api (routers, schemas, services, core, main) → HTTP sandbox:9000 → script/worker_api.py → pipeline. Backend và worker dùng chung workspace. m25_env.py ở backend_api, serve_landing.py ở landing. UI tách upload ảnh/GT và model, giữ dark mode và bốn vị trí thanh điều hướng. Có preview, sửa/xuất nhãn, log, Series và CSV.
3. Bỏ DockerRunner cũ. Registry script/runners.py dùng chung CLI và worker. Sáu runner gồm ultralytics, onnx (YOLO26 raw FP32 tĩnh 640), torchvision (Faster R-CNN v1), custom (TorchScript Nx6), predictions (ZIP YOLO/COCO/M25), external (API đã đăng ký). Bộ thử local ở workspace/manual-kit/README.md, có Postman và launcher riêng. Không chạy launcher cùng stack trùng cổng.
4. Dynamic Container tách khỏi runner. compose.dynamic.yaml thêm Image Manager, chỉ chạy fixture nội bộ ghim image ID. TAR người dùng Linux AMD64/ARM64 tối đa 16 MiB chỉ kiểm tra cấu trúc và cách ly. Không chạy image lạ. Manager có Docker socket đặc quyền. Không ghép dynamic với compose.parallel.yaml. Compose mặc định không có manager. Chưa có phân quyền đa người dùng hoàn chỉnh.
5. Mỗi lượt chọn 1–8 model A–H, mặc định một worker tuần tự. compose.parallel.yaml thêm worker CPU, compose.gpu.yaml tùy chọn GPU. Đổi baseline gọi lại API so sánh, không inference lại. Series hai lượt vẫn đối chiếu theo slot. FE tại frontend/src/components/ComparisonView.tsx và lib/explainComparison.ts. Ma trận hàng GT, cột dự đoán. Lệch khung có thể xuất hiện ở hai ô nền nên đếm thao tác bằng detection_counts. Ma trận một ngưỡng không đủ giải thích mAP.
6. POST /compare/analysis nhận baseline_id và candidate_id. backend_api/services/qwen.py kiểm tra hai job, chọn nhóm lỗi tăng nhiều nhất hoặc còn nhiều nhất. Chỉ gửi tên nhóm lỗi chuẩn và hai số đếm cho Qwen. AI chọn giả thuyết cho phép và viết cách kiểm chứng. Code tính ngưỡng và số liệu vì AI từng gợi ý sai chiều. Khi AI tắt, bận hoặc trả sai, bảng thống kê vẫn dùng được. Python gọi 127.0.0.1:18089, Compose gọi qwen:8080 qua M25_QWEN_COMPOSE=1.

## Bằng chứng local đã có

50 ảnh, 668 GT, 5 lớp car, bus, truck, person, traffic light. CPU, confidence 0.25. Thao tác là ước tính, không phải thời gian người thật.

| Job | Model | mAP | Precision | Recall | Thao tác |
|---|---|---:|---:|---:|---:|
| 6c54cb773280 | YOLO26n | 0.1752 | 73.31% | 30.84% | 500 |
| 42adc266ceb6 | YOLO26m | 0.3149 | 80.48% | 50.00% | 379 |
| cddaeaec09a2 | RT-DETR-L | 0.3380 | 52.97% | 65.42% | 546 |

YOLO26m ít thao tác nhất trong mẫu này. Job d28aa6457581 chạy lại RT-DETR-L ở 0.4, còn 397 thao tác nhưng recall giảm còn 52.25%. Xem riêng vì khác ngưỡng. Qwen nghi trùng khung, kiểm tra IoU ≥ 0.8 cùng lớp thấy 13 cặp ở RT-DETR-L và 0 ở hai YOLO. Không kết luận đó là nguyên nhân chính.

Đã chạy Python local và Chrome với Qwen thật, đổi baseline và thử mất kết nối. Ba lượt AI khoảng 4.70–7.56 giây. Log trước thay đổi Dockerfile cuối ghi 96 pytest và 21 frontend test qua, lint/build qua. Chỉ xác minh config Compose sau khi bỏ profile. Không suy diễn Docker đã chạy thành công. Bằng chứng cục bộ ở workspace/qwen gồm RESULTS.md, proof.png, browser.log và compose-tests.log. Các file này nằm ngoài Git.

## Tài liệu liên quan

[Chạy local](README.md) · [Lịch sử](HISTORY.md) · [Memory cũ](M25_CHAT_MEMORY.md) · [Kiến trúc](WORKFLOW.md) · [Runner](RUNNERS.md) · [Dynamic](DYNAMIC_CONTAINER.md) · [Bàn giao AI](AGENT.md). Tài liệu cũ có thể còn mô tả A/B hoặc ba container. Ưu tiên code hiện tại. Các file workspace và .env nằm ngoài Git.
