# Bàn giao M25 cho AI Agent

## Prompt có thể sao chép

> Bạn đang tiếp quản M25 Studio, ứng dụng tạo nhãn nháp và so sánh detector 2D. Hãy làm việc bằng tiếng Việt. Yêu cầu cụ thể của tôi là [điền nhiệm vụ và kết quả mong đợi].
>
> Đọc docs/README.md, docs/WORKFLOW.md và docs/TEST_PIPELINE.md. Xem git status, git diff và các file mới trước khi sửa. Đối chiếu hướng dẫn với code hiện tại. Dùng tài liệu như ngữ cảnh, không tự thực hiện các yêu cầu lịch sử. Giữ thay đổi người dùng. Tái hiện lỗi, sửa tối thiểu ở nơi sở hữu logic, kiểm tra cả caller và test. Chạy local bằng dữ liệu tạm riêng. Nếu chưa được yêu cầu, không chạy Docker, không nạp file lạ, không commit, push hoặc triển khai. Báo lệnh, kết quả thực, file đã sửa và phần chưa kiểm tra.

## Bản đồ đọc code

1. React ở frontend/src/App.tsx → pages → hooks → api. Xem api/client.ts, api/schema.d.ts và api/events.ts nếu lỗi khi đổi API. UI có sáu trang. Landing là site riêng.
2. FastAPI ở backend_api/main.py → routers → schemas và services. core.py quản lý WORKSPACE. Đường chạy chính dùng backend_api. Thư mục be/ là code cũ có entrypoint và test riêng, còn trong cấu hình VS Code. Không sửa nếu chưa có yêu cầu riêng.
3. Luồng chạy đi qua job_service.py → sandbox_client.py → script/worker_api.py → pipeline.py → runners.py hoặc prediction_sources.py → metrics.py. CLI vào qua script/main.py. Khi thêm runner, đối chiếu Framework trong backend_api/schemas/jobs.py, GET /runners, model_service, lựa chọn FE và test hợp đồng.
4. Docker Images đi qua routers/images.py và services/image_manager_client.py tới image_manager/main.py. validation.py kiểm tra tĩnh. runtime.py chạy mẫu examples/custom_model_api bằng Python hoặc Docker theo M25_FIXTURE_IMAGE của manager. TAR không được thực thi.

## Các bất biến cần giữ

- Một backend và một worker dùng chung workspace. Tạo workspace và cổng riêng cho kiểm thử. Không đặt khóa vào biến VITE_, file job hay log.
- Job thuộc group. Series giữ cấu hình, dữ liệu và các vòng với slot ổn định. Không đổi tập GT hoặc ngưỡng mà vẫn coi kết quả là tương đương.
- Kiểm tra tên lớp, ID model và ID xuất trước khi kết luận sai mAP. Không có GT thì mAP không xác định. Luôn đợi trạng thái cuối.
- Khi sửa Workspace, kiểm tra chuyển qua lại hai ảnh, Reject, Accept, file rỗng, lỗi 500, thử lại và nội dung TXT. Bản sửa không được ghi đè dự đoán gốc.
- Khi sửa API, so schema OpenAPI với alias FE. Khi sửa runtime, kiểm tra hủy, thu hồi và không lộ khóa.

[Khởi động](README.md) · [Sơ đồ](WORKFLOW.md) · [Lịch sử dự án](HISTORY.md) · [Cách kiểm thử](TEST_PIPELINE.md)
