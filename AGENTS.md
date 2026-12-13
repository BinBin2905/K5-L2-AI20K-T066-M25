# M25 Prelabel Metrics

## Bắt đầu từ phạm vi yêu cầu

| Thay đổi | Đọc và kiểm tra |
|---|---|
| Luồng người dùng | [Hướng dẫn web](docs/HUONG_DAN_SU_DUNG.md), [màn hình](docs/FRONTEND.md), các component dùng chung và caller |
| Runner hoặc Custom API | [RUNNERS](docs/RUNNERS.md), schema jobs, frontend/src/components/CustomApi.tsx, model_service, worker, prediction_sources |
| Docker Images | [Quyền và vòng đời](docs/DYNAMIC_CONTAINER.md), routers/images.py, image_manager_client, image_manager, compose.dynamic.yaml |
| Worker, GPU hoặc khởi động | [WORKFLOW](docs/WORKFLOW.md), m25.py, compose*.yaml, [Qwen tự tải hoặc dùng GGUF có sẵn](docs/README.md#qwen-local), script/Dockerfile và script/worker_api.py |
| Host hoặc phân quyền | [Điều kiện trước khi host](docs/WORKFLOW.md#hosting), .env.example, compose.yaml, frontend/nginx.conf, m25.py. Xác minh tên dự án và cổng trước khi đề xuất lệnh |
| CSV và thuật ngữ | [Phạm vi xuất](docs/HUONG_DAN_SU_DUNG.md#csv), metricGroups.ts, MetricTabs, CsvButton, lib/csv.ts và csv.test.ts. Series dùng API riêng |
| So sánh hoặc Qwen | [Cách đọc chỉ số](docs/INTRO.md), compare_service, services/qwen.py, ComparisonView và explainComparison |

`m25.py up` build image, có thể bổ sung khóa vào .env và tạo lại container. Chỉ chạy khi có yêu cầu vận hành phù hợp. Lệnh submit và review thay nội dung clipboard. Không chạy các lệnh này chỉ để đọc tài liệu. Đừng suy ra dự án, cổng hoặc job đang chạy từ ảnh cũ.

[README](README.md) là điểm bắt đầu để tải và chạy local. [docs/AGENT.md](docs/AGENT.md) mô tả đường đi của dữ liệu. Cập nhật hướng dẫn web khi đổi tên nút hoặc tab. Tên chỉ số dùng tiếng Anh, phần giải thích viết bằng tiếng Việt.

## Quy tắc làm việc

Trả lời bằng tiếng Việt. Đọc yêu cầu hiện tại trước, dùng [bản đồ code](docs/AGENT.md) và [kiến trúc](docs/WORKFLOW.md) để tìm module. Nhật ký và handoff là ngữ cảnh lịch sử.

- Kiểm tra `git status -sb`, diff và file chưa theo dõi. Giữ thay đổi sẵn có, workspace, model và dữ liệu. Không sửa be/. Không tự commit, push, reset, chạy Docker hoặc deploy.
- Web ở frontend/src. API ở backend_api. Worker và CLI dùng chung script/pipeline.py. GT quyết định ID lớp. Đọc [RUNNERS](docs/RUNNERS.md) trước khi đổi hợp đồng model.
- Image Manager là tùy chọn. Chỉ mẫu tin cậy mới được chạy. Không thực thi TAR, không đưa khóa vào log, Git hoặc biến VITE_.
- Chạy kiểm tra liên quan theo [TEST_PIPELINE](docs/TEST_PIPELINE.md). Với FE dùng `npm.cmd --prefix frontend test`, `npm.cmd --prefix frontend run lint` và `npm.cmd --prefix frontend run build`. Báo rõ thay đổi, lệnh thực chạy, kết quả và phần chưa xác minh.
