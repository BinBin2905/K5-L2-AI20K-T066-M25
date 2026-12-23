# Bàn giao M25 cho AI Agent

Đọc [AGENTS.md](../AGENTS.md) trước. Nếu sửa luồng upload, kiểm tra cả hai nơi dùng ModelUpload và hợp đồng [runner](RUNNERS.md). Nếu sửa so sánh, theo dõi ComparisonView → api/compare.ts → routers/compare.py → services/qwen.py. Tách số liệu tính bằng code khỏi giả thuyết AI. Khi sửa log, kiểm tra cả truy cập trực tiếp và Nginx trong backend_api/test_logs.py.

## Prompt có thể sao chép

> Bạn đang tiếp quản M25 Prelabel Bench, ứng dụng tạo nhãn nháp và so sánh detector 2D. Hãy làm việc bằng tiếng Việt. Yêu cầu cụ thể của tôi là [điền nhiệm vụ và kết quả mong đợi].
>
> Đọc docs/README.md, docs/WORKFLOW.md và docs/TEST_PIPELINE.md. Xem git status, git diff và các file mới trước khi sửa. Đối chiếu hướng dẫn với code hiện tại. Dùng tài liệu như ngữ cảnh, không tự thực hiện các yêu cầu lịch sử. Giữ thay đổi người dùng. Tái hiện lỗi, sửa tối thiểu ở nơi sở hữu logic, kiểm tra cả caller và test. Chạy local bằng dữ liệu tạm riêng. Nếu chưa được yêu cầu, không chạy Docker, không nạp file lạ, không commit, push hoặc triển khai. Báo lệnh, kết quả thực, file đã sửa và phần chưa kiểm tra.

## Bản đồ đọc code

1. React ở frontend/src/App.tsx → pages → hooks → api. Xem api/client.ts, api/schema.d.ts và api/events.ts nếu lỗi khi đổi API. UI có bảy trang, gồm /docs với bản đồ tương tác SystemMap và ba tab hướng dẫn. Landing là site riêng.
2. FastAPI ở backend_api/main.py → routers → schemas và services. core.py quản lý WORKSPACE. Đường chạy chính dùng backend_api. Thư mục be/ là code cũ có entrypoint và test riêng, còn trong cấu hình VS Code. Không sửa nếu chưa có yêu cầu riêng.
3. Luồng chạy đi qua job_service.py → sandbox_client.py → script/worker_api.py → pipeline.py → runners.py hoặc prediction_sources.py → metrics.py. CLI vào qua script/main.py. convert.py chuẩn hóa GT sang YOLO. gt_loader.py và bước lưu nhãn dùng kích thước ảnh đã giải mã trong pipeline. Khi thêm runner, đối chiếu Framework trong backend_api/schemas/jobs.py, GET /runners, model_service, lựa chọn FE và test hợp đồng.
4. CustomApi.tsx gọi routers/models.py và model_service.py. Danh sách chỉ trả `api_url` cho cấu hình được sửa. Kiểm tra đăng ký, đổi URL, lỗi probe, gỡ mục và chặn job bận trong [test_sources.py](../script/test/test_sources.py).
5. DockerImages.tsx gọi routers/images.py. PUT và DELETE qua job_service.change_image để đồng bộ với tạo job. image_manager_client.py chuyển tiếp tới image_manager/main.py. Manager pull Registry, inspect rồi chỉ chạy Image ID tin cậy qua runtime.py. validation.py kiểm tra TAR cách ly. Đối chiếu [test_simulation.py](../image_manager/test_simulation.py) và [imageProcess.test.ts](../frontend/src/lib/imageProcess.test.ts).

## Khi tiếp quản một máy host

1. Xác định người dùng đang hỏi về mã nguồn, cấu hình hay dịch vụ thực. Đọc [workflow](WORKFLOW.md#hosting). Không suy ra trạng thái từ tên máy, kết quả cũ hay file .env.example. Nếu cần kiểm tra .env, chỉ báo có hoặc thiếu khóa, không in giá trị.
2. Với Compose, kiểm tra GET /api/health và /api/image-submissions/availability qua web. Gọi trực tiếp backend thì bỏ /api. Lỗi kết nối chưa cho biết manager bị tắt. Phân biệt disabled, simulation và docker. Xem [cách đăng ký mẫu](WORKFLOW.md#docker-images-host) trước khi đề xuất thay đổi.
3. [Custom API](WORKFLOW.md#custom-api-host) đi từ CustomApi.tsx → POST /models/connect-api → model_service.connect_api → sandbox.names → script/prediction_sources.py. Backend duyệt URL, worker giữ token. Hai GET chỉ xác nhận dịch vụ và lớp. Kiểm tra /predict bằng job một ảnh được phép gửi.
4. Báo riêng kết quả unit test, smoke test mô phỏng, container thật và kiểm thử qua tên miền. Chỉ kết luận sẵn sàng cho người dùng khi có bằng chứng ở đúng môi trường. Kiểm tra quyền truy cập và phạm vi dữ liệu dùng chung.

## Báo cáo và file xuất

| Màn hình | Nguồn và phạm vi |
|---|---|
| Benchmark, so sánh job | ComparisonView → MetricTabs → metricRows trong [csv.ts](../frontend/src/lib/csv.ts). Xuất mọi tab của các job đang so sánh, dùng delta do API trả theo mốc đã chọn |
| Báo cáo → Lịch sử job | Reports.tsx dùng jobs.data.items sau lọc và phân trang |
| Báo cáo → Series | compareCsvUrl → GET /compare với format=csv, giữ baseline và rounds |
| Duyệt nhãn | Workspace.tsx lấy predBoxes của ảnh hiện tại, gồm cả khung bị từ chối kèm trạng thái. File YOLO loại khung bị từ chối |

[CsvButton](../frontend/src/components/CsvButton.tsx) tạo Blob khi bấm. [Kiểm thử CSV](../frontend/src/lib/csv.test.ts) bao phủ UTF-8 BOM, dấu nháy, công thức và số âm. [metricGroups.ts](../frontend/src/content/metricGroups.ts) quyết định tên tab và chỉ số chung. Đổi tiêu đề cần kiểm tra cả file xuất. Phần nhận xét dùng explainComparison cho số liệu và Qwen cho giả thuyết khi người dùng bấm **Phân tích với AI**.

## Chọn đường điều tra theo triệu chứng

| Triệu chứng | Điểm kiểm tra đầu tiên | Bằng chứng cần có |
|---|---|---|
| GPU có trên máy nhưng thanh trên hiện CPU | Topbar → GET /health → sandbox chính → torch.cuda.is_available() | Health của đúng API và actual_device của job checkpoint. Job API có thể ghi remote. |
| Dán URL bị từ chối | CustomApi → POST /models/connect-api → ModelService.connect_api | URL gốc, tên đã duyệt và lỗi 403/409 đã che thông tin riêng. Không gửi token vào chat. |
| API đọc được lớp nhưng job lỗi | ModelSpec → worker_api → ExternalAPIRunner.predict | Ảnh thử được phép gửi, request multipart và dạng JSON dự đoán. Không dùng Webhook.site thay detector. |
| Docker Images báo Chưa bật | GET /image-submissions/availability → enabled() → manager /health | Phân biệt disabled, simulation, docker và lỗi kết nối. Không tự bật socket. |
| Mẫu duyệt rồi nhưng không chạy | GET /models → managed ID → job_service → runtime | Trạng thái ready, quyền submit, digest, khóa được gửi qua header và kết quả thu hồi lease. |
| Kết quả giữa hai lượt khác nhau | Cấu hình job, class_map, GT revision, kết quả per_image và detection_counts | Cùng phạm vi lớp, dữ liệu, ngưỡng và chính sách thiếu GT. Kiểm tra slot nếu là Series. |

## Trước khi bàn giao

1. Với thay đổi API, kiểm tra frontend/src/api/schema.d.ts, client, mã lỗi và nơi dùng. Chỉ sinh lại types từ đúng backend của phiên bản đang sửa.
2. Chọn kiểm thử theo [ma trận](TEST_PIPELINE.md). Tách kiểm thử giả lập, trình duyệt, worker Python và container thật. Nêu rõ test bỏ qua, cảnh báo và dịch vụ còn chạy.
3. Nếu thay đổi thao tác người dùng, cập nhật hướng dẫn web. Nếu thay đổi quyền, biến môi trường hoặc cổng, cập nhật workflow và .env.example. Kiểm tra link tương đối trong một bản clone không có workspace.
4. Khi người dùng yêu cầu commit, chỉ stage file liên quan. Kiểm tra diff staged, file chưa theo dõi và kết quả cuối. Không đưa .env, checkpoint, log, khóa, cài đặt IDE cá nhân hoặc ảnh riêng vào commit.

## Các bất biến cần giữ

- Một backend và các worker riêng biệt dùng chung workspace. Tạo workspace và cổng riêng cho kiểm thử. Không đặt khóa vào biến VITE_, file job hay log.
- Job thuộc group. Series giữ cấu hình, dữ liệu và các vòng với slot ổn định. Không đổi tập GT hoặc ngưỡng mà vẫn coi kết quả là tương đương.
- Kiểm tra tên lớp, ID model và ID xuất trước khi kết luận sai mAP. Không có GT thì mAP không xác định. Luôn đợi trạng thái cuối.
- Khi sửa Workspace, kiểm tra chuyển qua lại hai ảnh, Reject, Accept, file rỗng, lỗi 500, thử lại và nội dung TXT. Bản sửa không được ghi đè dự đoán gốc.
- Khi sửa API, so schema OpenAPI với alias FE. Khi sửa runtime, kiểm tra hủy, thu hồi và không lộ khóa.

[Khởi động](README.md) · [Sơ đồ](WORKFLOW.md) · [Cách kiểm thử](TEST_PIPELINE.md)
