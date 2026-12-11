# M25 — Prelabel và đánh giá model

M25 dùng YOLO và RT-DETR để sinh nhãn dự đoán cho ảnh, đối chiếu với nhãn chuẩn (ground truth, **GT**) và so sánh các lượt chạy. Giao diện chạy bằng React/Vite, API bằng FastAPI, pipeline Python dùng Ultralytics. Có thể chạy từ giao diện để theo dõi tiến trình hoặc gọi pipeline CLI trực tiếp.

## Workflow nhanh

**Library → Benchmark → Workspace → Reports**

1. **Library — chuẩn bị dữ liệu và model.** Bật **Kèm GT** để tải một ZIP ảnh và một ZIP GT trong cùng lần. Hoặc tải ảnh trước, sau đó tải GT riêng và chọn bộ ảnh cần liên kết. Ảnh và GT tải riêng cũng có thể chọn theo file lẻ hoặc thư mục. Chọn model có sẵn hoặc tải trọng số `.pt` từ nguồn tin cậy.
2. **Benchmark — cấu hình và chạy.** Chọn bộ ảnh. Giao diện tự điền GT đã liên kết. Chọn một hoặc hai model, thiết bị (`cpu` hoặc `cuda`), lớp cần đánh giá và các ngưỡng nếu cần. Bấm **Chạy** để mở tab **Tiến trình**. Có thể rời trang rồi quay lại để tiếp tục theo dõi nhóm gần nhất.
3. **Workspace — kiểm tra và sửa nhãn.** Mở job đã hoàn tất và chọn ảnh. Xem preview có tên lớp và điểm tin cậy hoặc vào **Chỉnh nhãn** để di chuyển, đổi kích thước hay loại khung dự đoán. Bấm **Tải YOLO .txt** để xuất kết quả chỉnh sửa.
4. **Reports — đọc và so sánh kết quả.** Xem các nhóm thông số mAP, precision/recall/F1, thao tác sửa nhãn, lỗi, độ trễ/FPS và kết quả theo lớp. Có thể đối chiếu hai job trong một lượt hoặc so A với A, B với B qua hai lượt cùng Benchmark. Reports có lịch sử job và xuất CSV.

## Chạy localhost

Các lệnh dưới đây dành cho **PowerShell trên Windows**, chạy từ thư mục gốc repo trừ khi có ghi chú. Môi trường kiểm tra dùng Python 3.13. Frontend yêu cầu Node.js 20.19 trở lên trong nhánh 20, hoặc từ 22.12 trở lên. Repo ghim nhánh Node 22 trong `frontend/.nvmrc`.

### 1. Backend

Mở terminal thứ nhất:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu124
.\.venv\Scripts\python.exe -X utf8 -m uvicorn backend_api.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Bỏ qua hai lệnh đầu nếu `.venv` đã có đủ thư viện. Package PyTorch trong `requirements.txt` được ghim ở bản CUDA 12.4. Nếu cần cài **bản chỉ CPU**, thay lệnh cài thư viện ở trên bằng:

```powershell
$cpuRequirements = Join-Path $env:TEMP 'm25-requirements-no-torch.txt'
Get-Content requirements.txt | Where-Object { $_ -notmatch '^(torch|torchvision|torchaudio)==' } |
  Set-Content -Encoding utf8NoBOM $cpuRequirements
.\.venv\Scripts\python.exe -m pip install torch==2.6.0 torchvision==0.21.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r $cpuRequirements
```

Kiểm tra API tại [`/health`](http://127.0.0.1:8000/health) và tài liệu endpoint tại [`/docs`](http://127.0.0.1:8000/docs). Dữ liệu mặc định nằm trong `workspace/` ở gốc repo. Đặt biến môi trường `WORKSPACE` trước khi chạy Uvicorn nếu cần thư mục riêng.

### 2. Frontend

Mở terminal thứ hai:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Mở [http://127.0.0.1:3000](http://127.0.0.1:3000). Frontend mặc định gọi `http://127.0.0.1:8000`. Nếu đổi địa chỉ API, đặt `$env:VITE_API_URL` trước khi khởi động Vite. Nếu đổi origin của frontend, kiểm tra cấu hình CORS trong [`backend_api/main.py`](backend_api/main.py).

## Cách sử dụng

| Mục | Dùng khi nào |
| --- | --- |
| **Library** | Tải ảnh, GT và model; xem danh sách, metadata và liên kết ảnh–GT. Một bộ GT được liên kết với một bộ ảnh. |
| **Benchmark** | Dùng **Chạy riêng** để thử nhanh. Để theo dõi các phiên bản model, tạo một Benchmark từ ảnh và GT, chạy các lượt theo slot A/B, rồi giữ cách gán slot nhất quán khi thay model. |
| **Tiến trình** | Theo dõi hàng đợi, số ảnh đã xử lý, log từng job và hủy khi cần. Mở lại URL có `?group=<id>` để xem một nhóm cụ thể. |
| **Workspace** | Các job cùng Series hiển thị cùng màu. Trong canvas, bấm vào khung dự đoán rồi kéo cạnh hoặc góc để resize. GT dùng để đối chiếu. Thay đổi được xuất ra TXT trên máy. |
| **Reports** | Chọn lượt chạy để nạp kết quả theo slot. Chọn thêm một lượt tương thích trong cùng Benchmark để đối chiếu. Δ lấy từ API ở các chỉ số backend hỗ trợ. |
| **Nhật ký** | Chọn `api.log` hoặc bản xoay vòng; lọc mức, nguồn router/service và tìm từ khóa. Bấm **Làm mới** để đọc các dòng mới. |
| **Thông báo** | Robot hoặc toast hiển thị trạng thái upload và job. Khi có dữ liệu đo được, thông báo hiện phần trăm hoặc thời gian ước tính. Nút chuông mở cài đặt robot, kích thước và chế độ toast. |

Trong giao diện, **Benchmark** là tập các lượt chạy dùng chung dữ liệu và cấu hình (backend gọi là `series`). **Series** là một lượt chạy trong tập đó (backend gọi là `round`, có `group_id`).

### Chạy pipeline từ terminal

Ví dụ với model, ảnh và GT YOLO đã có trên máy:

```powershell
.\.venv\Scripts\python.exe -X utf8 script/main.py --model ./workspace/models/yolo26m.pt --input ./workspace/uploads/<images_id> --gt ./workspace/uploads/<gt_id>/gt_yolo --ann-format yolo --output ./workspace/cli-run --device cpu
```

Thay `<images_id>` và `<gt_id>` bằng ID trong Library. Bỏ `--gt` nếu chỉ cần sinh nhãn dự đoán. Xem [tài liệu pipeline](PIPELINE_SCRIPTS_v2.md) để biết tham số chuyển đổi, ngưỡng và các file đầu ra.

## Lưu ý

- **Định dạng GT.** Mặc định `ann_format=yolo` cho phép server nhận diện đầu vào. Có thể chọn COCO, VOC, Supervisely hoặc DatasetNinja nếu biết định dạng thực tế. GT được chuẩn hóa và chỉ lưu trong `workspace/uploads/<gt_id>/gt_yolo/`. Khi tải GT riêng, cần chọn đúng bộ ảnh đã tải trước.
- **Dung lượng.** Giao diện giới hạn 5.000 file và 2 GiB mỗi bộ ảnh hoặc GT, 1 GiB mỗi model. Backend mặc định 20.000 file và 4 GiB mỗi bộ ảnh hoặc GT, có thể cấu hình bằng `MAX_FILES_PER_UPLOAD` và `MAX_UPLOAD_BYTES` (tính theo byte). ZIP còn bị kiểm tra theo dung lượng sau giải nén. Sau khi gửi xong, server vẫn có thể mất thời gian giải nén, chuẩn hóa GT và tính hash.
- **Điều kiện đánh giá.** Chạy không có GT vẫn có prelabel và preview, còn mAP và tỷ lệ sửa nhãn không có dữ liệu. So sánh nên dùng cùng tập ảnh, GT, lớp và ngưỡng, với dữ liệu đánh giá tách khỏi tập train. API hiện chưa kiểm tra `class_map` khi so sánh.
- **Model và thiết bị.** Dùng `.pt` từ nguồn tin cậy. Chọn `cpu` nếu máy không có CUDA; nếu yêu cầu CUDA nhưng không dùng được, job có thể rơi về CPU và ghi cảnh báo. Lần đầu dùng một tên model được hỗ trợ mà chưa có trọng số cục bộ, Ultralytics có thể cần mạng để tải.
- **Phạm vi localhost.** Chạy một worker Uvicorn để hàng đợi và luồng sự kiện hoạt động nhất quán. Job lưu trạng thái trên đĩa; khởi động lại backend có thể gián đoạn job chưa xong. Lịch sử thông báo ngắn lưu trong RAM. API đọc nhật ký chỉ phục vụ kết nối cục bộ.
- **Import từ đường dẫn.** Đường dẫn phải nằm trên máy chạy backend và dưới một thư mục được khai báo bằng `ALLOWED_IMPORT_ROOTS`. Tách các thư mục cho phép bằng dấu chấm phẩy trên Windows.

## Tài liệu

- [Frontend](FRONTEND.md) · [Backend/API](BACKEND.md) · [Pipeline CLI và đầu ra](PIPELINE_SCRIPTS_v2.md)
- [Lịch sử refactor](REFACTOR_SCRIPT_CHANGES.md) · [Bảng nghiệm thu](audit/CHANGES.md)
