# Chạy detector 2D trong M25

[Dynamic Container cho mẫu nội bộ](DYNAMIC_CONTAINER.md) dùng lại ExternalAPIRunner. Tên managed-{id}.api là mục ảo dành riêng cho mẫu đã duyệt. Worker xác minh lớp và digest khi kết nối. Chỉ số latency và FPS vẫn để trống như API bên ngoài.

Cài môi trường theo [README](README.md). Chỉ dùng model tin cậy. Tên file chỉ giúp lọc định dạng. Chọn runner theo kiến trúc và hợp đồng đầu ra.

| Runner | Khi dùng | Ưu điểm | Giới hạn |
|---|---|---|---|
| `ultralytics` mặc định | YOLO hoặc RT-DETR .pt | Giữ predict và tiền xử lý của bản cũ | Tên file RT-DETR cần chứa `rtdetr`. Không nhận state dict tùy ý |
| `onnx` | YOLO26 detect FP32 raw | Chạy qua ONNX Runtime CUDA hoặc CPU, kiểm tra metadata và shape | Chỉ profile 640 tĩnh, batch 1. Padding có thể đổi mAP so với PT |
| `torchvision` | Faster R-CNN ResNet50 FPN | Đọc state dict, điều chỉnh score và NMS | Phải khớp chính xác kiến trúc v1. Background có ID 0 nội bộ |
| `custom` | Detector TorchScript .pt | Chạy trực tiếp trong Python | Cần export đúng chữ ký và tự xử lý NMS |
| `predictions` | Dự đoán đã có trong .zip | Đánh giá không cần checkpoint | Cần đủ ảnh và confidence. Không đo tốc độ model |
| `external` | Dịch vụ .api được quản trị viên đăng ký | Dùng framework bên ngoài | Gửi ảnh ra dịch vụ, cần sự đồng ý |

## Nhập dự đoán và kết nối API

Trong **Thư viện → Mô hình** tải ZIP dự đoán hoặc chọn API đã đăng ký ở **Benchmark**. Chọn bộ ảnh và GT như với checkpoint. Cả hai nguồn dùng cùng mapping, lọc confidence, preview và đánh giá. M25 để trống latency và FPS cho hai nguồn này. Trường request_ms của từng ảnh API gồm cả mã hóa PNG và thời gian HTTP. Các box đã qua NMS do nguồn cung cấp. Nếu dữ liệu đã lọc ở ngưỡng cao, việc giảm eval_conf sẽ không khôi phục các box bị bỏ.

### Dự đoán ZIP

Giới hạn 32 MiB cho cả file tải và tổng nội dung sau giải nén. Dùng một định dạng duy nhất, không bọc thêm thư mục. Tên ảnh gồm cả đường dẫn tương đối và phân biệt hoa thường. Mỗi ảnh tối đa 10.000 box. Ảnh không có box vẫn phải có mục tương ứng. M25 kiểm tra cấu trúc khi upload và đối chiếu với bộ ảnh, box, confidence, ID khi chạy.

- **YOLO** gồm classes.txt ở gốc, mỗi dòng một lớp từ ID 0. Ảnh folder/a.jpg ứng với folder/a.txt. Mỗi dòng có sáu giá trị class_id cx cy w h confidence. Ví dụ `0 0.5 0.5 0.8 0.6 0.99`. Tọa độ chuẩn hóa theo kích thước ảnh. Để file rỗng cho ảnh không có dự đoán.
- **COCO** gồm instances.json với images (id, file_name) và categories (id, name), kèm results.json là mảng các mục image_id, category_id, bbox dạng [x,y,width,height] pixel và score. Ảnh có trong images nhưng không có kết quả được tính là không có box.
- **M25** chỉ gồm predictions.json như ví dụ dưới. Tọa độ pixel trên ảnh gốc, theo thứ tự x1, y1, x2, y2, confidence, class_id.

```json
{"classes":["person"],"predictions":{"a.png":[[10,20,90,80,0.99,0]],"b.png":[]}}
```

### API model

Quản trị viên tạo file UTF-8 `workspace/models/detector-v1.api` chỉ chứa URL gốc, ví dụ `http://127.0.0.1:9100` khi chạy local. Chỉ chấp nhận HTTPS hoặc HTTP tại 127.0.0.1 và ::1. Cấm redirect và thông tin đăng nhập trong URL. Thư mục cấu hình này phải do bên tin cậy kiểm soát. POST và DELETE /models không cho quản lý file .api. Đặt token riêng cho tiến trình worker qua M25_API_TOKENS, dạng đối tượng JSON ánh xạ URL gốc không có dấu / cuối sang Bearer token. Không đưa token vào VITE_ hoặc file .api.

| Endpoint | Hợp đồng |
|---|---|
| GET /health | `{"status":"ok"}` |
| GET /classes | `{"classes":{"0":"person"}}` |
| POST /predict | multipart image (PNG mã hóa lại), conf, iou. Trả `{"predictions":[{"bbox":[10,20,90,80],"confidence":0.99,"class_id":0}]}` |

Dịch vụ trả HTTP 200, JSON không nén tối đa 2 MiB. Timeout kết nối 3 giây, chờ đọc 30 giây mỗi lần. Chọn API để tra lớp có thể gọi health và classes. Chỉ gửi ảnh khi chạy. Mỗi job API cần model spec gồm model, framework=external, allow_external=true và expected_sha256 lấy từ GET /models. SHA này định danh file cấu hình. Đặt phiên bản model trong URL để có thể tái lập kết quả. Khi chạy CLI, việc chọn framework external trực tiếp cho phép gửi ảnh.

```powershell
python script/main.py --framework predictions --model workspace/models/demo.zip --input images --output out-import
python script/main.py --framework external --model workspace/models/detector-v1.api --input images --output out-api
```

### Chính sách worker

Để yêu cầu duyệt trước, đặt M25_TRUSTED_SHA256 thành danh sách các SHA-256 tin cậy cách nhau bằng khoảng trắng trong môi trường worker. Khi bật, worker từ chối tự tải checkpoint và chỉ đọc .pt, .onnx khớp danh sách khi inspect và chuẩn bị job. Mặc định biến rỗng giữ hành vi local cũ. Chính sách này không áp dụng cho CLI chạy trực tiếp. Chỉ nhận model tin cậy và giới hạn quyền ghi workspace. Xem [thiết kế tiếp nhận image](IMAGE_INTAKE.md).

**Torchvision** lưu bằng `torch.save({"names":["car"],"state_dict":model.state_dict()}, "detector.pt")`. Khởi tạo fasterrcnn_resnet50_fpn với num_classes bằng số lớp cộng một. Runner trừ 1 khỏi ID foreground trước khi map.

**Custom** nhận tensor RGB FP32 [1,3,H,W] trong [0,1]. Model trả [N,6] sau NMS, mỗi hàng là x1,y1,x2,y2 pixel ảnh gốc, score [0,1], ID lớp nguyên từ 0. Ảnh trống trả [0,6]. Khi dùng CUDA, tránh trace hằng số cố định trên CPU. Dùng register_buffer cho tensor hằng để model chuyển thiết bị đồng bộ. Gói tên lớp trong TorchScript.

```python
import json, torch
# detector là module đã huấn luyện và hỗ trợ torch.jit.script
torch.jit.script(detector.eval()).save("custom.pt", _extra_files={
    "names.json": json.dumps(["person", "car"])
})
```

Xem [fixture](../script/test/test_runners.py) để thử giao thức. Với kiến trúc khác, thêm adapter vào [RUNNERS](../script/runners.py), CLI lấy lựa chọn từ registry. Cập nhật enum tại backend_api/schemas/jobs.py đồng thời với registry. Test hợp đồng kiểm tra hai danh sách. Benchmark đọc GET /runners qua backend. Sinh lại kiểu TypeScript khi đổi schema. Không truyền mã Python hoặc tên image tùy ý qua HTTP.

**ONNX** dùng cùng checkpoint YOLO26x và giữ metadata Ultralytics. Runner letterbox 114, BGR sang RGB, chia 255, giải mã [1,4+C,8400] xywh + xác suất, NMS theo lớp và đưa box về ảnh gốc. Không hỗ trợ end2end=True hay NMS nhúng.


## Chạy CLI

Trong venv từ gốc repo, ví dụ có GT YOLO đã chuẩn hóa và checkpoint có sẵn.

```powershell
python script/main.py --framework ultralytics --model workspace/models/yolo26x.pt --input images --gt gt --ann-format yolo --output workspace/cli-demo --device cpu
```

Bỏ --gt nếu chưa có nhãn chuẩn. Dùng thư mục output mới cho từng lần. Tùy chọn --classes nhận tên hoặc ID theo GT nếu có, theo model nếu không. --class-map đọc JSON như `{"bike":1}`, nghĩa là lớp GT bike ứng với ID 1 của model. Kiểm tra class_resolution.json trước khi dùng nhãn.

| Ngưỡng mặc định | Ý nghĩa |
|---|---|
| eval_conf 0,001 | Giữ dự đoán phục vụ đánh giá |
| conf_threshold 0,25 | Lọc khung xuất ra cho người duyệt |
| iou_threshold 0,7 | Ngưỡng NMS cho nguồn hỗ trợ |
| correction_iou 0,5 | Mức chồng khớp để đối chiếu với GT |

Giữ 0 ≤ eval_conf ≤ conf_threshold ≤ 1. Kết quả nằm trong các thư mục kết thúc bằng _prelabel, _preview_label và _output. Worker có thể bố trí báo cáo ngay dưới job. Khi dùng CUDA, xem actual_device và fallback trong summary. Nếu thiếu CUDA có thể chuyển CPU. Hết VRAM khi đang chạy vẫn có thể làm job thất bại. Chỉ cài một trong onnxruntime và onnxruntime-gpu.

## Huấn luyện tùy chọn

[train.py](../script/train.py) chạy độc lập với web. Dùng model Ultralytics tin cậy và một data.yaml, hoặc dùng --images, --gt và --ann-format để chuẩn bị lại dữ liệu. Chia train và validation tách biệt. Giữ tập đánh giá độc lập.

```powershell
python script/train.py --model rtdetr-l.pt --data dataset/data.yaml --epochs 50 --batch 8
python script/train.py --model runs/train/exp/weights/last.pt --resume
```

Thay đường dẫn last.pt theo lượt thực tế. Dùng best.pt cho Benchmark, kiểm tra metadata lớp. Xem --help với [main.py](../script/main.py), [convert.py](../script/convert.py), [preview_gt.py](../script/preview_gt.py) và train.py để biết tùy chọn hiện hành.
