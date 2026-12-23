# M25 Prelabel Bench · Chọn cách sử dụng

[Tải image từ Registry và đối chiếu ID](IMAGE_INTAKE.md) · [Bật quyền demo local](../README.md) · [Hướng dẫn web](HUONG_DAN_SU_DUNG.md)

Đã có địa chỉ website? Mở [hướng dẫn thao tác](HUONG_DAN_SU_DUNG.md) hoặc [bảng quyền thêm, sửa, xóa nguồn dự đoán](WORKFLOW.md#quan-ly-nguon). Người dùng web không cần cài Python, Docker hay sửa .env.

[Tải repo và chạy local](../README.md) · [Trước khi host](WORKFLOW.md#hosting) · [Duyệt Custom API](WORKFLOW.md#custom-api-host) · [Cấp quyền Docker Images](WORKFLOW.md#docker-images-host)

## Chọn đúng môi trường

| Nhu cầu | Cách chạy | Điều cần kiểm tra |
|---|---|---|
| Vận hành bản GPU đầy đủ trên Windows | [Workflow chính](WORKFLOW.md) với m25.py, Compose GPU và dynamic | Cần NVIDIA, Docker Linux, một worker chính, năm dịch vụ |
| Máy CPU, chưa cần Docker Images | [Compose cơ bản](#chạy-bằng-docker-desktop) | Bốn dịch vụ gồm Qwen, không có Image Manager |
| Phát triển, sửa code từng module | [Python và Vite](#chạy-ứng-dụng-trên-windows) | Ba terminal, Qwen và manager tùy chọn |
| So sánh YOLO26n qua ba nguồn | [Registry và kiểm thử Chrome](IMAGE_INTAKE.md#yolo26n) | Chọn chạy tạm hoặc trên stack đã được phép ghi dữ liệu |
| Chỉ xem giao diện giới thiệu | Chạy `python landing/serve_landing.py`, mở [trang minh họa](http://127.0.0.1:4100/) | Ba ảnh có kết quả dựng sẵn |

**Trước khi cập nhật máy đang chạy**, kiểm tra tên dự án bằng `docker compose ls`. Ghi lại M25_DATA và cổng hiện hành, đợi job hoàn tất. Giữ một backend trên mỗi thư mục dữ liệu. Tên m25dev, cổng 13831 và 13832 trong tài liệu là ví dụ của máy phát triển. Một bản clone mới không có sẵn .env, khóa, GGUF hay lịch sử job của máy đó.

## Chạy ứng dụng trên Windows

Từ thư mục gốc, dùng Python 3.13 và Node 22.12+ theo cấu hình dự án. Cài một lần bằng PowerShell. Bộ Python mặc định ghim PyTorch cu124. Khi chạy có thể chọn CPU.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu124
npm.cmd --prefix frontend ci
```

Mỗi lần dùng, mở **ba terminal** tại gốc dự án. Chạy lần lượt, chờ mỗi dịch vụ sẵn sàng. Dừng bằng Ctrl+C trong từng terminal.

| Thứ tự | Lệnh | Kiểm tra |
|---|---|---|
| 1. Worker | `.\.venv\Scripts\python.exe -X utf8 script/worker_api.py` | [GPU hoặc CPU](http://127.0.0.1:9000/health) |
| 2. API | `.\.venv\Scripts\python.exe -X utf8 -m backend_api` | [Trạng thái hệ thống](http://127.0.0.1:8000/health) |
| 3. Giao diện | `npm.cmd --prefix frontend run dev` | [Mở M25](http://127.0.0.1:3000/) |

**Gặp 503 với sandbox_unavailable?** Kiểm tra bước 1 trước. Nếu worker trả 200, kiểm tra SANDBOX_URL trong môi trường của API. Khi đổi .env hãy khởi động lại dịch vụ. Image Manager chỉ cần khi [thử Docker Images](DYNAMIC_CONTAINER.md).

## Chạy bằng Docker Desktop

Đây là bản CPU cơ bản. Nếu cần cả GPU và Docker Images, dùng [workflow đầy đủ](WORKFLOW.md) thay cho lệnh bên dưới. Trong Docker Desktop chọn Linux containers, mở terminal ở thư mục gốc và chạy

```sh
docker compose up --build
```

[Compose](../compose.yaml) build frontend, backend, sandbox và target `runtime` của [Qwen](../qwen/Dockerfile). Khi khởi động, Qwen dùng `/models/qwen.gguf` trong thư mục `qwen` dưới M25_DATA, mặc định là `workspace/qwen`. Nếu thiếu, container tải khoảng 1,83 GB từ Hugging Face vào file tạm rồi đổi tên. Máy cần mạng và quyền ghi vào thư mục này. Chỉ target `bundled` của Dockerfile kiểm tra SHA-256 khi build. Compose mặc định không dùng target đó.

<a id="qwen-local"></a>
### Dùng file GGUF có sẵn

Với Compose trực tiếp, thêm [compose.qwen-local.yaml](../compose.qwen-local.yaml) để chỉ build runtime và gắn file ở chế độ chỉ đọc. File mặc định là `workspace/qwen/Qwen3-1.7B-Q8_0.gguf`. Nếu lưu ở nơi khác, đặt `M25_QWEN_MODEL` trong .env trỏ tới file trên máy chủ Docker. Chỉ đặt biến này không thay đổi lệnh Compose cơ bản.

```sh
docker compose -f compose.yaml -f compose.qwen-local.yaml up -d --build --wait
```

Với `m25.py up`, script tự thêm cấu hình này khi tìm thấy file mặc định hoặc khi bạn đặt M25_QWEN_MODEL. Nếu khai báo đường dẫn riêng, hãy kiểm tra file tồn tại. Bỏ biến sai để quay lại chế độ tự động.

Một cấu hình từng dùng trong thử nghiệm đặt cổng 13831/13832 và `M25_DATA=./workspace/compose-qwen`. Nếu không cấu hình, Compose dùng cổng 3000/8000 và `./workspace`. Biến trong terminal được ưu tiên hơn .env. Không chạy hai backend trên cùng thư mục dữ liệu.

Nếu workspace còn dữ liệu thử lịch sử, mở [Báo cáo → Lịch sử job](http://127.0.0.1:13831/reports?tab=jobs). Chọn `6c54cb773280`, `42adc266ceb6`, `cddaeaec09a2` cùng confidence 0.25. Chọn YOLO26n làm mốc, mở **Vì sao kết quả khác nhau?** và bấm **Phân tích với AI**. Job `d28aa6457581` dùng confidence 0.4, xem riêng. Nếu cổng đang bận, chọn cổng khác trước khi chạy và đổi URL tương ứng.

Backend gọi `qwen:8080` nội bộ. Compose giới hạn Qwen ở 2 CPU và 4 GiB RAM. Không công khai cổng của Qwen. [Health ứng dụng ở cổng mặc định](http://127.0.0.1:3000/api/health) kiểm tra kết nối worker. Nếu phân tích lỗi, xem `docker compose logs --tail 50 qwen backend`.

Kiểm tra trong terminal khác bằng `docker compose ps`. Dừng bằng Ctrl+C hoặc `docker compose down`. Khi đổi mã nguồn và cần build lại image, dùng `docker compose up --build`. Để thử Docker Images theo job, xem [hướng dẫn riêng](DYNAMIC_CONTAINER.md).

## Chạy nhiều model

Mỗi lượt tạo một nhóm 1–8 job. Chọn các model theo thứ tự A–H. Khi nhóm hoàn tất, chọn **Model làm mốc** (mặc định model đầu), rồi mở **Vì sao kết quả khác nhau?** để xem từng model so với mốc. Đổi mốc chỉ tính lại so sánh trên kết quả có sẵn. Để đối chiếu riêng B và C hoặc bỏ qua job lỗi, chọn các job đã hoàn tất trong Báo cáo → Lịch sử job. Giữ nguyên bộ ảnh, GT, lớp và ngưỡng.

Bảng xếp các loại lỗi theo số thao tác tăng thêm so với mốc. Mỗi lần nhầm lớp, lệch khung, báo dư hoặc bỏ sót tính một thao tác. Ba ô thay đổi lớn nhất trong ma trận đọc theo chiều lớp thật → dự đoán. Lệch khung có thể xuất hiện ở cả hàng và cột nền. Nếu báo dư tăng, hệ thống chỉ gợi ý giá trị confidence cụ thể khi quét ngưỡng cho thấy ít khung hơn, tỷ lệ sửa thấp hơn và recall không giảm. Hãy chạy lại để kiểm chứng. Ma trận tại một ngưỡng không đủ để suy ra nguyên nhân thay đổi mAP. So sánh hai lượt Series vẫn giữ mốc theo từng slot.

Mặc định một worker chạy tuần tự. Muốn thử hai job CPU song song, dùng cùng thư mục và tên project Compose, khi không có job đang chạy.

```sh
docker compose -f compose.yaml -f compose.parallel.yaml up -d --build --wait
docker compose -f compose.yaml -f compose.parallel.yaml stats --no-stream
```

Dừng bằng `docker compose -f compose.yaml -f compose.parallel.yaml down`. Cấu hình này dành cho CPU, giới hạn một luồng OpenMP/BLAS mỗi worker. Với 2 OCPU và 12 GB RAM, thử một worker trước, theo dõi RAM và thời gian hoàn thành rồi mới tăng. Đo tốc độ từng model với một worker để tránh cạnh tranh CPU.

Khi chạy trực tiếp, mở thêm terminal cùng môi trường và WORKSPACE, chạy `python script/worker_api.py --port 9001`. Đặt `SANDBOX_URL_2=http://127.0.0.1:9001` cho backend và khởi động lại backend. Có thể khai báo thêm đến SANDBOX_URL_8. Mỗi URL phải trỏ đến tiến trình riêng cùng cấu hình. Chỉ chạy một tiến trình backend. Health và kiểm tra model dùng worker chính. Worker phụ mất kết nối có thể làm job nhận bởi nó thất bại. Image Manager mặc định cấp một runtime. Dùng [workflow chính](WORKFLOW.md) với M25_RUNTIME_SLOTS=2 để cấp hai runtime cùng lúc trên hai worker chung mạng.

## Phân tích bằng Qwen trên CPU (tùy chọn)

Dùng [llama.cpp b8250](https://github.com/ggml-org/llama.cpp/releases/tag/b8250) bản Windows CPU x64 và [Qwen3-1.7B Q8_0](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/tree/main). Giải nén runtime vào `workspace/qwen/bin`, lưu GGUF ở `workspace/qwen`. Các file này chỉ có trên máy local, không đưa vào Git. Từ thư mục gốc, mở thêm PowerShell bên cạnh ba dịch vụ local.

```powershell
.\workspace\qwen\bin\llama-server.exe -m .\workspace\qwen\Qwen3-1.7B-Q8_0.gguf -a qwen3-1.7b --host 127.0.0.1 --port 18089 -t 2 -c 2048 -np 1 --reasoning-budget 0 --no-webui
```

Trong **Benchmark** hoặc **Báo cáo → Lịch sử job**, chọn mốc và mở **Vì sao kết quả khác nhau?**. Bấm **Phân tích với AI** trên model muốn đối chiếu. Chờ từng cặp. Đổi mốc sẽ xóa câu trả lời cũ trên màn hình. Dừng Qwen bằng Ctrl+C, bảng thống kê vẫn hoạt động.

Backend kiểm tra hai job cùng cấu hình, số GT theo lớp và ảnh lỗi. Nó chọn nhóm lỗi tăng nhiều nhất theo số lần, hoặc nhóm còn nhiều nhất nếu không nhóm nào tăng. Qwen chỉ nhận tên nhóm lỗi chuẩn và hai số đếm. Qwen chọn một giả thuyết trong danh sách cho phép và viết cách kiểm chứng. Không gửi ảnh, tên lớp hoặc đường dẫn. Số liệu và mức confidence do code tính. Khi báo dư là ưu tiên, bảng AI có thể gợi ý ngưỡng thử giúp giảm tỷ lệ sửa dù recall giảm. Đây là ước lượng từ dự đoán đã lọc, cần chạy lại. Nếu thiếu GT, Qwen bận, tắt hoặc trả nội dung không hợp lệ, dùng phân tích thống kê.

Muốn xem lại lần thử trên máy này, đặt `$env:WORKSPACE = "$PWD\workspace\qwen\data"` ở cả terminal worker và backend trước khi chạy. Chọn ba job cùng ngưỡng 0.25. Job RT-DETR-L ngưỡng 0.4 là lần kiểm chứng riêng, API chặn so sánh trực tiếp khi khác ngưỡng. Chỉ chạy một backend cho mỗi workspace.

## Thử một lượt

1. **Thư viện → Ảnh và nhãn.** Chọn ảnh và bấm Tải lên. Có GT thì bật Kèm GT, chọn ZIP ảnh và ZIP GT. Ví dụ ảnh `a.jpg` đi với `a.txt` và `classes.txt` liệt kê tên lớp từ ID 0. Giữ bản gốc vì GT được chuẩn hóa.
2. **Thư viện → Mô hình.** Tải checkpoint tin cậy hoặc ZIP dự đoán. [Chọn đúng định dạng](RUNNERS.md).
3. **Benchmark.** Chọn bộ ảnh, từ một đến tám model và thiết bị. Kiểm tra lớp chưa khớp. Ví dụ GT gọi xe đạp là bike còn model gọi bicycle, hãy ghép đúng ID. Bấm Chạy benchmark rồi chờ Hoàn tất.
4. **Duyệt nhãn.** Chọn job và ảnh, bấm Chỉnh nhãn. Kéo khung, đổi kích thước hoặc Reject khung sai. Tải YOLO .txt từng ảnh trước khi đổi job hoặc rời trang.
5. **Báo cáo.** Trong Lịch sử job, chọn từ hai job tương thích. Muốn theo dõi nhiều vòng, tạo Series trong Benchmark, giữ vị trí A–H nhất quán rồi mở Series → Xem → Tải CSV.

Thiếu GT thì chỉ đánh giá được kết quả trực quan và tốc độ nếu nguồn có đo. Dấu gạch ngang nghĩa là thiếu số liệu. [Cách đọc kết quả](INTRO.md).

## Tìm đúng tài liệu

- [Sơ đồ hệ thống và từng module](WORKFLOW.md) · [Bàn giao, lịch sử và trạng thái m25dev](AGENT.md)
- [CLI và runner](RUNNERS.md) · [API và cấu hình](BACKEND.md) · [Giao diện](FRONTEND.md)
- [Kiểm thử và giới hạn](TEST_PIPELINE.md) · [Runtime mẫu](DYNAMIC_CONTAINER.md) · [Docker Registry và ví dụ image](IMAGE_INTAKE.md)

Chỉ dùng trong môi trường tin cậy. Các API thông thường chưa có cơ chế phân quyền từng người dùng. Không đưa khóa, dữ liệu riêng hay checkpoint không rõ nguồn vào bản demo.
