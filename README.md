# M25 Prelabel Bench

[Bàn giao cho lần chat tiếp theo](docs/AGENT.md) · [Workflow](docs/WORKFLOW.md) · [Kết quả chạy thật](docs/TEST_PIPELINE.md#live)

**Demo local** · Mở **Tài liệu** tại `/docs`. Để bật quyền thêm, sửa, xóa và duyệt không cần khóa vai trò, thêm `--demo` vào lệnh `m25.py up -p <tên-dự-án>` của đúng stack hoặc đặt `M25_DEMO_MODE=1` cho backend. Lệnh up có thể build và tạo lại container. Chỉ dùng trên máy tin cậy, không công khai. Người dùng cùng sửa thư viện chung. Tắt cờ khi kết thúc và khởi động lại backend. Xem [Docker Registry](docs/IMAGE_INTAKE.md).

M25 tạo nhãn nháp cho ảnh, so sánh tối đa tám mô hình phát hiện đối tượng trong một lượt và xuất nhãn YOLO để người duyệt sử dụng. Khi có nhãn chuẩn (GT), bạn có thể đo số đối tượng bị bỏ sót, khung dư, sai lớp và công sửa ước tính.

**Thư viện → Benchmark → Duyệt nhãn → Báo cáo**. So sánh chất lượng, tốc độ và số thao tác sửa nhãn ước tính của các model trên cùng bộ ảnh và GT. Tải nhãn YOLO và báo cáo CSV.

| Nguồn trong Thư viện | Cách quản lý |
|---|---|
| [Custom API](docs/HUONG_DAN_SU_DUNG.md#custom-api) | Thêm URL, kiểm tra lớp, sửa tên hoặc URL, xóa kết nối. Worker kiểm tra trước khi lưu. |
| [Docker Images](docs/IMAGE_INTAKE.md) | Thêm hoặc sửa reference Docker Hub và GHCR, kiểm thử, duyệt, thu hồi hoặc gỡ đăng ký. Cần Image Manager ở chế độ Docker để pull. |
| Checkpoint và ZIP | Tải lên trong Mô hình. Chọn nguồn ở Benchmark, đối chiếu lớp với GT. |

Xem [quyền từng vai trò](docs/WORKFLOW.md#quan-ly-nguon) và [kết quả kiểm tra](docs/TEST_PIPELINE.md#crud).

## Tải mã nguồn

Dùng Git và PowerShell trên Windows. Nếu đã có repo, mở thư mục gốc và giữ nguyên `.env` cùng `workspace`.

```powershell
git clone https://github.com/BinBin2905/K5-L2-AI20K-T066-M25.git
cd K5-L2-AI20K-T066-M25
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Bạn cũng có thể chọn **Code → Download ZIP** trên GitHub, giải nén, mở PowerShell trong thư mục chứa `compose.yaml` và chạy dòng cuối.

## Chạy local với Docker Desktop

Dùng Docker Compose v2 với BuildKit và Linux containers. Khi khởi động, dịch vụ Qwen tải [Qwen3-1.7B-Q8_0.gguf](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/blob/main/Qwen3-1.7B-Q8_0.gguf) khoảng 1,83 GB nếu thiếu `/models/qwen.gguf`. Compose mặc định không kiểm tra SHA-256 của bản tải này. Nếu đã có GGUF, xem [cách dùng file có sẵn](docs/README.md#qwen-local).

Chọn **một** trong hai cách bên dưới. Dùng cùng tên dự án nếu cập nhật bản đã cài. Các ví dụ dùng tên `m25` cho lần cài mới.

### CPU để dùng thử

```powershell
docker compose -p m25 up -d --build --wait
```

Bản này có giao diện, API, worker CPU và Qwen. Custom API cần [cấu hình URL](docs/WORKFLOW.md#custom-api-host). Image Manager tắt.

### GPU NVIDIA và Docker Images

Cần Docker truy cập được GPU NVIDIA và Python 3.13 trên máy chủ. Nếu dùng Custom API, cấu hình URL trước khi chạy.

```powershell
if (!(Test-Path .venv)) { py -3.13 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install httpx python-dotenv
.\.venv\Scripts\python.exe m25.py up -p m25
```

Lệnh tạo các khóa còn thiếu trong `.env`, build mẫu nội bộ, bật Image Manager và kiểm tra CUDA. Xem [quyền gửi và duyệt mẫu](docs/WORKFLOW.md#docker-images-host). TAR tải lên chỉ được kiểm tra và cách ly.

### Kiểm tra và sử dụng

1. Mở [M25](http://127.0.0.1:3000/) và [trạng thái API](http://127.0.0.1:3000/api/health). Nếu đã đặt `M25_WEB_PORT`, thay 3000 bằng cổng đó.
2. Làm theo [hướng dẫn sử dụng](docs/HUONG_DAN_SU_DUNG.md) để tải ảnh, chọn model và chạy benchmark đầu tiên.
3. Khi cần dừng, dùng `docker compose -p m25 stop` cho CPU hoặc `docker compose -p m25 -f compose.yaml -f compose.gpu.yaml -f compose.dynamic.yaml stop` cho GPU.

**Dành cho nhóm tin cậy.** M25 dùng chung dữ liệu và chưa phân quyền riêng theo tài khoản. Đọc [điều kiện trước khi host](docs/WORKFLOW.md#hosting) trước khi chia sẻ. Để chạy trực tiếp bằng Python và Node, xem [cài đặt cho lập trình viên](docs/README.md).

## Tài liệu dự án

- [Kiến trúc toàn hệ thống và từng module](docs/WORKFLOW.md)
- [Pipeline và runner](docs/RUNNERS.md) · [API](docs/BACKEND.md) · [Frontend](docs/FRONTEND.md)
- [Runtime mẫu](docs/DYNAMIC_CONTAINER.md) · [Đăng ký và cập nhật Docker Registry](docs/IMAGE_INTAKE.md)
- [Bản đồ mã nguồn](docs/AGENT.md)
