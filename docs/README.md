# M25 Studio · Bắt đầu

M25 tạo khung gợi ý trên ảnh, giúp người duyệt sửa nhãn và so sánh mô hình phát hiện đối tượng. Nếu có nhãn chuẩn (GT), bạn còn xem được số khung đúng, bỏ sót và số thao tác sửa ước tính.

**Muốn xem trước?** Chạy `python landing/serve_landing.py` sau khi cài môi trường. Mở [trang trải nghiệm](http://127.0.0.1:4100/), thử đổi ngưỡng và tải nhãn. Ba ảnh này dùng dự đoán có sẵn. [Hướng dẫn minh họa](../landing/M25.pdf).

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

## Thử một lượt

1. **Thư viện → Ảnh và nhãn.** Chọn ảnh và bấm Tải lên. Có GT thì bật Kèm GT, chọn ZIP ảnh và ZIP GT. Ví dụ ảnh `a.jpg` đi với `a.txt` và `classes.txt` liệt kê tên lớp từ ID 0. Giữ bản gốc vì GT được chuẩn hóa.
2. **Thư viện → Mô hình.** Tải checkpoint tin cậy hoặc ZIP dự đoán. [Chọn đúng định dạng](RUNNERS.md).
3. **Benchmark.** Chọn bộ ảnh, một hoặc hai model và thiết bị. Kiểm tra lớp chưa khớp. Ví dụ GT gọi xe đạp là bike còn model gọi bicycle, hãy ghép đúng ID. Bấm Chạy benchmark rồi chờ Hoàn tất.
4. **Duyệt nhãn.** Chọn job và ảnh, bấm Chỉnh nhãn. Kéo khung, đổi kích thước hoặc Reject khung sai. Tải YOLO .txt từng ảnh trước khi đổi job hoặc rời trang.
5. **Báo cáo.** Trong Lịch sử job, chọn hai job tương thích. Muốn theo dõi nhiều vòng, tạo Series trong Benchmark, giữ vị trí A/B nhất quán rồi mở Series → Xem → Tải CSV.

Thiếu GT thì chỉ đánh giá được kết quả trực quan và tốc độ nếu nguồn có đo. Dấu gạch ngang nghĩa là thiếu số liệu. [Cách đọc kết quả](INTRO.md).

## Tìm đúng tài liệu

- [Sơ đồ hệ thống và từng module](WORKFLOW.md) · [Prompt bàn giao](AGENT.md) · [Lịch sử quyết định](M25_CHAT_MEMORY.md)
- [CLI và runner](RUNNERS.md) · [API và cấu hình](BACKEND.md) · [Giao diện](FRONTEND.md)
- [Kiểm thử và giới hạn](TEST_PIPELINE.md) · [Mô phỏng runtime](DYNAMIC_CONTAINER.md) · [Thiết kế cho image thật](IMAGE_INTAKE.md)

Chỉ dùng trong môi trường tin cậy. Các API thông thường chưa có cơ chế phân quyền từng người dùng. Không đưa khóa, dữ liệu riêng hay checkpoint không rõ nguồn vào bản demo.
