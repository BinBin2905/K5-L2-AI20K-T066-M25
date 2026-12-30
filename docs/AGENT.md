# Bàn giao M25 Prelabel Bench · 23/12/2026

AI đọc nhanh: xem [AI_CONTEXT.md](AI_CONTEXT.md) trước, sau đó dùng tài liệu này để tra cứu chi tiết và bằng chứng.

M25 giúp nhóm gán nhãn so sánh chất lượng, thời gian xử lý và công sửa ước tính của nhiều detector 2D trên cùng dữ liệu. Chọn model theo nhu cầu của bộ ảnh. Số thao tác sửa do pipeline tính chưa phải thời gian lao động đo được.

## Dán vào cuộc trò chuyện tiếp theo

> Tiếp tục M25 trong `D:\aithucchien\K5-AI20K-M25`. Đọc `AGENTS.md`, `docs/AGENT.md` và phần liên quan của `docs/WORKFLOW.md`. Kiểm tra branch, diff, file chưa theo dõi và trạng thái thực tế trước khi sửa. Bảo toàn dữ liệu, model, kết nối và thay đổi cũ. Không sửa `be/`, không push GitHub. Trả lời tiếng Việt. Việc cần làm lần này là …

## Trạng thái đã xác minh

- Nhánh `build-phase-main`. Mốc code gần nhất trước đợt dọn tài liệu là `097660c`. Kiểm tra lại bằng `git status -sb`, `git diff --stat`, `git diff --cached --stat`, `git ls-files --others --exclude-standard` và `git log -6 --oneline`. Lịch sử local chưa được push.
- Máy Windows chạy [web m25dev](http://127.0.0.1:13831), backend loopback cổng 13832 và Registry 15000. Chrome 159 đã kiểm tra web qua Nginx `/api`. Tám dịch vụ gồm frontend, backend, sandbox, sandbox2, image_manager, yolo_api, registry và qwen. Hai worker dùng chung RTX 3050 Laptop. Qwen qua healthcheck, chưa chạy lại phân tích AI ở lần cuối.
- Cấu hình đang dùng là `compose.yaml`, `compose.gpu.yaml`, `compose.dynamic.yaml`, `compose.dynamic-parallel.yaml` và `compose.yolo.yaml`. Registry chạy riêng theo profile. Qwen giữ mount cũ. Lệnh `m25.py up` có thể tự thêm `compose.qwen-local.yaml` nếu phát hiện GGUF. Đối chiếu cấu hình thực trước khi tạo lại container.
- Giữ chế độ demo trong phạm vi loopback. Bất kỳ người dùng truy cập được demo đều dùng chung thư viện và quyền duyệt. Không công khai dịch vụ. Không in nội dung .env hoặc token. Lần triển khai trước đã được yêu cầu riêng, không tự chạy lại chỉ để đọc trạng thái.
- Dữ liệu ở `workspace/compose-qwen`, kho manager ở volume `m25dev_image_store`. API YOLO đọc `workspace/manual-kit/yolo26n.pt` bên ngoài thư mục upload. Không xóa manual-kit vì tên thư mục trông như bộ mẫu. Checkpoint API, file trong Thư viện và bản đóng gói có cùng SHA-256 `9b09cc8bf347f0fc8a5f7657480587f25db09b34bf33b0652110fb03a8ad4fef`.
- Image thật `127.0.0.1:15000/m25/yolo26n:v1` đã duyệt, ID `sha256:ef4c61f54d720808189843c8a027d9554c87c837319fb80035fae9112f32f680`. Build khác có thể cho ID khác. Xác minh lại trước khi duyệt. Dùng danh sách tin cậy của manager cho YOLO, giữ `M25_FIXTURE_IMAGE` cho kiểm thử cố định.

## Dòng công việc và quyết định chính

| Giai đoạn | Kết quả cần giữ | Mốc Git |
|---|---|---|
| Pipeline đầu tiên | YOLO, RT-DETR, prelabel và đánh giá BDD100K. CLI và worker hiện dùng chung pipeline. | `882f7b0`, `4b5eb7c`, `fac956d` |
| Web và điều phối | Từ thiết kế FE/BE ban đầu đến FastAPI, React, hàng đợi và tối đa tám slot A–H. Series dùng slot ổn định giữa các vòng. | `84c390b`, `dd93559`, `da37f1b` |
| So sánh và xuất dữ liệu | Đối chiếu điều kiện chạy, đổi mốc, giải thích lỗi, CSV theo phạm vi và Qwen tùy chọn. | `6b4a9af`, `908f8ce`, `b19dc69` |
| Quản lý nguồn | Kiểm tra URL, lưu và sửa Custom API, pull và kiểm tra Registry, phân quyền, duyệt và thu hồi. | `cd1c322`, `cd79910`, `840dcbf` |
| Thao tác trên web | SystemMap bốn tab, link tới từng bước, chọn sẵn model và phân biệt dataset theo tên file cùng ID. | `74d6940`, `0f03012`, `4adee53` |
| Detector Docker thật | Dùng chung predictor person với API, kiểm tra cả ảnh đen và ảnh đường phố, chạy hai lượt độc lập trên 50 ảnh thật. | `9bdf08f`, `fa6e956`, `befd99a`, `d44c373` |
| Cập nhật m25dev | Sao lưu, build và thay sáu dịch vụ. Chrome thử upload, duyệt, chạy, so sánh, TXT, CSV. Sửa sai số trừ thập phân rồi cập nhật lại riêng backend. | `19c4c16`, `636b149`, `097660c` |

## Tái kiểm tra mà không tạo thêm job

1. Xem [workflow](WORKFLOW.md) và [nhóm 3573317f1f06](http://127.0.0.1:13831/benchmark?group=3573317f1f06). A là Docker `ff4b8eb59c87`, B là CUDA `11d0a0250f91`, C là Custom API `ab0d886cf9cb`. Đây là ba job độc lập trong cùng group, không thuộc Series.
2. Chọn B làm mốc. Tải CSV tất cả chỉ số và đối chiếu [kết quả thực nghiệm](TEST_PIPELINE.md#live). Duyệt nhãn từng job, xuất TXT trước khi rời trang. Bằng chứng cục bộ nằm trong `audit/tmp/m25-live-23/`, gồm `cuda-baseline.csv`, JSON theo job và ảnh chụp Chrome. Không commit các file này.
3. Muốn chạy lại bằng dữ liệu mới, đọc [quy trình YOLO](IMAGE_INTAKE.md#yolo26n). `audit/yolo_compare.py` dùng dịch vụ tạm. `audit/chrome_yolo.py` ghi dữ liệu vào stack thật. Với cùng thư mục đầu ra đã có pair.json và group.json, Chrome dùng lại lần chạy đó. Playwright Python của phiên này nằm trong `audit/tmp/m25-check/deps`.

## Dữ liệu sau khi dọn

- Còn 13 job, 1 Series `89a90c2ec381`, hai bộ 50 ảnh có GT. Giữ bộ cũ `42d9054fa8e6` cho Series và bộ `b17911fcf3b3` cho nhóm ba nguồn. Không gộp hai ID vì job tham chiếu riêng. Nguồn gốc ở `images/` và `gt/`.
- Đã gỡ hai cặp ảnh tổng hợp, ảnh bus của Ultralytics, năm job thử và đăng ký M25 Person đã thu hồi. Giữ TuanVu-Upload cách ly và TuanVu-Person đã thu hồi. Không chạy TAR. Các image kiểm thử và ảnh dùng bởi landing, probe được giữ để không làm gãy kiểm thử.
- Bản sao trước nâng cấp ở `workspace/backup-m25dev-20261223-1845/` chứa cấu hình riêng, dữ liệu và kho manager. Thư mục con `retired/` lưu tài liệu và dữ liệu thực hành đã đưa ra khỏi luồng chính. Không đưa bản sao lên Git. Bản sao có trước ba job mới, không khôi phục đè toàn bộ.
- Các thay đổi ngoài phạm vi còn ở .gitignore, .vscode, landing, Dockerfile mẫu, rtdetr_prelabel, bài thuyết trình, script kiểm tra landing và output. Kiểm tra lại Git trước khi stage. Không tự hoàn tác hay gộp vào commit khác.

## Giới hạn cần nhớ

Recall person còn thấp trên 50 ảnh. Chỉ so sánh cùng GT, phạm vi lớp, cấu hình và ngưỡng. Nếu đánh giá thêm, phân tầng ảnh theo điều kiện đường phố và dùng tập kiểm tra độc lập. Hàng đợi `queue.Queue` và lịch sử sự kiện `deque` còn trong bộ nhớ của một backend. SSE chuyển thông báo cho web. RabbitMQ là đề xuất chưa triển khai. Các file job đã lưu vẫn tồn tại sau khởi động lại.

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
