# M25 Prelabel Bench · AI context

> Cập nhật lần cuối: 23/12/2026. Đây là bản tóm tắt để AI tiếp quản dự án nhanh. Khi thông tin trong file này khác máy đang chạy, ưu tiên trạng thái thực tế và Git.

## 1. Mục tiêu sản phẩm

M25 là ứng dụng tạo nhãn nháp và so sánh detector 2D trên cùng bộ ảnh. Người dùng đi theo luồng **Thư viện → Benchmark → Duyệt nhãn → Báo cáo**. Ba tiêu chí chính là chất lượng theo GT, thời gian xử lý và số thao tác sửa ước tính.

## 2. Quy tắc bắt buộc

- Trả lời bằng tiếng Việt.
- Đọc `AGENTS.md`, file này, `docs/AGENT.md` và tài liệu đúng module trước khi sửa.
- Không sửa `be/` nếu chưa có yêu cầu riêng.
- Giữ dữ liệu, model, workspace và thay đổi cũ. Không reset hoặc xóa hàng loạt.
- Không push GitHub. Commit local sau mỗi chặng hoàn chỉnh trước khi test.
- Không tự bật Docker, deploy hoặc tạo job mới chỉ để đọc trạng thái. Chỉ vận hành khi người dùng yêu cầu rõ.
- Không đưa token, `.env`, dữ liệu riêng hoặc backup vào log hay Git.

## 3. Trạng thái Git và dịch vụ

- Repo: `D:\aithucchien\K5-AI20K-M25`
- Branch: `build-phase-main`
- Commit bàn giao gần nhất: `93c11ae`
- Commit sửa metric gần nhất trước tài liệu: `097660c`
- Chưa push remote.
- Web dự kiến `http://127.0.0.1:13831`, backend `13832`, Registry `15000`. Khi tiếp quản phải kiểm tra lại, vì lần kiểm tra cuối web đã tắt.
- Compose chính gồm `compose.yaml`, `compose.gpu.yaml`, `compose.dynamic.yaml`, `compose.dynamic-parallel.yaml`, `compose.yolo.yaml`.

## 4. Kiến trúc đường đi dữ liệu

Frontend nằm ở `frontend/src`. API chính nằm ở `backend_api`. Luồng job là `job_service.py → sandbox_client.py → script/worker_api.py → pipeline.py → runners.py` hoặc `prediction_sources.py → metrics.py`. Custom API đi qua `routers/models.py` và `model_service.py`. Docker Images đi qua `routers/images.py → image_manager_client.py → image_manager/main.py → runtime.py`.

`be/` là code cũ, không phải backend chính. `workspace/manual-kit/yolo26n.pt` là checkpoint YOLO26n đang được API dùng, không được xóa theo tên thư mục.

## 5. Dữ liệu hiện tại

- Còn 13 job hoàn tất và một Series `89a90c2ec381`.
- Có hai bộ 50 ảnh có GT. Giữ `42d9054fa8e6` cho Series và `b17911fcf3b3` cho benchmark ba nguồn. Không gộp ID.
- Nhóm ba nguồn `3573317f1f06` gồm Docker `ff4b8eb59c87`, CUDA `11d0a0250f91` và Custom API `ab0d886cf9cb`.
- Docker image thật đã duyệt là `127.0.0.1:15000/m25/yolo26n:v1`. Phải inspect lại digest trước khi dùng.
- Đã dọn các cặp ảnh tổng hợp, `bus.jpg` mẫu Ultralytics, năm job thử và đăng ký `M25 Person` đã thu hồi.
- Giữ model, fixture test, ảnh landing/probe và dữ liệu TuanVu vì có thể còn tham chiếu.
- Backup trước nâng cấp ở `workspace/backup-m25dev-20261223-1845/`. Thư mục `retired/` chứa artefact đã loại khỏi luồng chính. Không khôi phục đè toàn bộ.

## 6. Bằng chứng đã có

Chrome đã chạy luồng upload, duyệt, benchmark, so sánh, TXT và CSV trên stack thật. Ba nguồn dùng cùng 50 ảnh và 64 nhãn GT. Kết quả gần nhất có thời gian khoảng 6.5–9.5 giây, precision khoảng 13.2% theo bộ ảnh đó. Recall person còn thấp, vì vậy không được tuyên bố chất lượng sản phẩm từ benchmark này.

Đã kiểm tra liên kết tài liệu, anchor, hash file không liên quan và 13 job còn lại. Kiểm tra frontend, lint, build và bộ test Python trước các thay đổi gần đây đều đạt. Khi sửa code phải chạy lại test liên quan theo `docs/TEST_PIPELINE.md`.

## 7. Cách tiếp quản phiên chat mới

1. Chạy `git status -sb`, `git diff --stat`, `git ls-files --others --exclude-standard`, `git log -6 --oneline`.
2. Đọc `AGENTS.md`, `docs/AI_CONTEXT.md`, `docs/AGENT.md` và tài liệu module cần sửa.
3. Kiểm tra health và cổng thực tế nếu người dùng yêu cầu làm việc với stack.
4. Lập kế hoạch nhỏ, sửa code sạch, chạy kiểm thử liên quan và commit local.
5. Báo rõ file đổi, commit, lệnh đã chạy, kết quả, dữ liệu đã giữ và phần chưa xác minh.

## 8. Tài liệu gốc

- [Bàn giao chi tiết](AGENT.md)
- [Workflow và kiến trúc](WORKFLOW.md)
- [Pipeline kiểm thử](TEST_PIPELINE.md)
- [Runner và hợp đồng model](RUNNERS.md)
- [Docker Images](IMAGE_INTAKE.md)
- [Hướng dẫn người dùng](HUONG_DAN_SU_DUNG.md)

