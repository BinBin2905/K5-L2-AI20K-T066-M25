# Chạy detector 2D trong M25

Người dùng website có thể [thử gửi ảnh bằng Bruno và Webhook.site](HUONG_DAN_SU_DUNG.md#custom-api). Người dùng nhập URL đã duyệt trên web. Quản trị viên quản lý danh sách URL, token và file .api ở máy chủ.

## 1. Tải model

1. [Khởi động M25](README.md). Trong **Thư viện → Ảnh và nhãn**, tải một bộ ảnh nhỏ. Bật **Kèm GT** và chọn hai ZIP tương ứng nếu cần đánh giá. Dùng cùng tên gốc và thư mục tương đối giữa ảnh và nhãn YOLO.
2. Vào **Thư viện → Mô hình** hoặc **Benchmark → + Tải mô hình lên**. Tên hiển thị có thể bỏ trống. Chọn một file tin cậy rồi bấm **Tải lên**. Dùng tên như `yolo26n-v1.pt`, không có khoảng trắng. Giới hạn mặc định 1 GiB cho checkpoint, 32 MiB cho ZIP dự đoán. Gặp `model_exists` thì dùng bản đã có hoặc đổi tên file trên đĩa.
3. Mở **Benchmark mới**, chọn bộ ảnh và đánh dấu model. Kiểm tra **Runner** theo bảng bên dưới. File .pt có thể thuộc ba kiến trúc. **Custom** dùng TorchScript, **external** gọi dịch vụ HTTP. File .api và .tar có luồng riêng.
4. Chờ đọc lớp. Nếu có GT, ghép từng lớp cần đánh giá với ID tương ứng của model. Ví dụ GT 4 và model 0 cùng là person thì nhãn xuất dùng 4. Kiểm tra lớp bị bỏ qua trước khi chạy vì phạm vi áp dụng cho cả nhóm.
5. Chạy một model trước. Đợi job hoàn tất rồi mở preview, kiểm tra khung, tên lớp và số ảnh. Nếu đã có GT, kiểm tra số GT trong báo cáo trước khi so sánh. Upload thành công chỉ xác nhận đã nhận file. Lỗi khi đọc lớp thường cần kiểm tra runner, định dạng và chính sách SHA của worker.

## Chọn nguồn theo dữ liệu đang có

| Bạn đã có | Cách đưa vào M25 | Kiểm tra trước khi chạy |
|---|---|---|
| Model lưu trên máy | Tải .pt hoặc .onnx | Đúng kiến trúc, chữ ký đầu ra, tên lớp và nguồn tin cậy |
| Dự đoán lưu sẵn | ZIP theo một định dạng | Đủ file, đúng đường dẫn ảnh, có confidence |
| Dịch vụ HTTP | Thêm URL đã duyệt ở Custom API | Worker gọi được health, classes và predict. Trình duyệt truy cập được chưa đủ |
| Mẫu do manager cấp | Docker Images → Sẵn sàng → Mở Benchmark | Đúng digest, lớp và khóa người gửi. Mục managed là tên ảo, không tạo bằng tay |

Với tên runner, **custom** luôn là TorchScript. Cả Custom API và mẫu Docker đã duyệt đều đi qua **external**. Giới hạn 8 model trong một lượt độc lập với số worker.

## Đăng ký qua giao diện

Đặt `M25_APPROVED_APIS` cho backend, ví dụ `M25_APPROVED_APIS="demo-local=http://127.0.0.1:19100 traffic-v1=https://model.example.org/v1"`. Thay bằng dịch vụ thực, phân tách bằng khoảng trắng, bỏ dấu / cuối URL. Tên gồm chữ ASCII, số, gạch ngang hay gạch dưới, bắt đầu bằng chữ hoặc số, tối đa 63 ký tự. Tiền tố managed- dành cho Docker. Chỉ duyệt dịch vụ tin cậy và không đặt token trong URL. Khởi động lại backend để nhận cấu hình. Compose truyền biến này vào backend, không dùng địa chỉ loopback của host cho worker trong container.

1. Trong **Thư viện → Custom API**, nhập URL gốc và tên hiển thị tùy chọn, bấm **Kiểm tra và thêm**. `POST /models/connect-api` nhận `url` và `display_name` tối đa 64 ký tự. Chế độ thường chỉ nhận URL trong danh sách. Worker gọi `GET /health` và `GET /classes` trước khi lưu.
2. `GET /models` trả `name` làm ID và `api_url` cho mục có thể quản lý. **Sửa API** rồi **Kiểm tra và lưu** gửi `PUT /models/{name}/api`. Ví dụ sửa `demo.api` qua `PUT /models/demo.api/api`. Gửi URL, tên hiển thị và `expected_sha256` bằng `sha256` vừa đọc. Mã băm chỉ phản ánh nội dung file kết nối. Đổi tên hiển thị không đổi mã băm.
3. Nếu kiểm tra lỗi, cấu hình cũ được giữ. Nếu URL trùng, đã bị thay bởi người khác hoặc model đang bận, backend trả 409. Tải lại danh sách để kiểm tra. ID file vẫn giữ nguyên sau khi đổi URL. Nếu thêm lại URL cũ khi alias đã có người dùng, ID mới có thêm hậu tố.
4. **Xóa API** gọi `DELETE /models/{name}`, chỉ gỡ kết nối trong M25. Cần hết job chờ và đang chạy. Chế độ thường yêu cầu file có metadata khớp và URL vẫn được duyệt. Bỏ URL khỏi danh sách sẽ khóa thao tác web nhưng file đang lưu vẫn có thể chạy. Để thu hồi hoàn toàn, gỡ kết nối trước, sau đó bỏ URL và thu hồi token.

**Demo local** cho phép thêm HTTPS công khai qua IPv4 cổng 443. URL ngoài danh sách dùng tiền tố nội bộ `public+`. Worker kiểm tra địa chỉ đích ở từng request, ghim IP khi kết nối TLS, bỏ token và không theo redirect. Dịch vụ nội bộ vẫn khai báo qua `M25_APPROVED_APIS`. Demo còn nhận mục cũ thiếu metadata nếu tên file trùng chính xác alias và nội dung trùng URL do ứng dụng tạo. Gỡ mục demo trước khi chia sẻ máy chủ. Tắt demo không tự xóa cấu hình.

## 2. Thử API local

[Chạy thử cả API và Docker Images](THUC_HANH_LOCAL.md) với mẫu cố định hoặc YOLO thật. Với job external, summary.request_latency dùng tất cả request thành công, kể cả ảnh đầu và ảnh thiếu GT. Request mean là trung bình request_ms. Request P95 lấy phần tử thứ ceil(0.95 × n) sau khi sắp tăng. Request FPS bằng 1000 chia trung bình mili giây cho các yêu cầu tuần tự, gồm mã hóa PNG, truyền, xử lý và đọc phản hồi. Không dùng số này để so với FPS suy luận thuần. Job cũ và ZIP dự đoán có thể thiếu nhóm này.

Ví dụ chạy trực tiếp bằng Python trên Windows với workspace mặc định. Chỉ dùng ảnh thử. [Server mẫu](../examples/custom_model_api/server.py) trả khung cố định để kiểm tra đường truyền. Chuỗi demo dưới đây chỉ dùng trên loopback.

**Terminal 1** tại gốc repo, giữ server mở.

```powershell
.\.venv\Scripts\python.exe -c "import uvicorn; from examples.custom_model_api.server import model_api; uvicorn.run(model_api('demo-local'), host='127.0.0.1', port=9100)"
```

**Terminal 2** tại gốc repo, kiểm tra token, tạo cấu hình mới và chạy worker thay cho worker cũ.

```powershell
$headers = @{Authorization='Bearer demo-local'}
Invoke-RestMethod http://127.0.0.1:9100/health -Headers $headers
Invoke-RestMethod http://127.0.0.1:9100/classes -Headers $headers
New-Item -ItemType Directory -Force workspace/models | Out-Null
New-Item -ItemType File workspace/models/demo-local.api -Value 'http://127.0.0.1:9100'
$env:M25_API_TOKENS = '{"http://127.0.0.1:9100":"demo-local"}'
.\.venv\Scripts\python.exe -X utf8 script/worker_api.py
```

Nếu file đã tồn tại, kiểm tra URL trước khi dùng lại. Nếu WORKSPACE đã đổi, tạo file trong thư mục models của workspace thực tế. Lệnh đặt token chỉ dành cho worker thử riêng, giữ lại các mục hiện có nếu đang dùng API khác.

Mở backend và FE theo [bước 2–3](README.md). Tải lại **Benchmark**, chọn demo-local.api và lớp person. Đặt confidence 0.25, xác nhận gửi ảnh khi chạy. Với hai ảnh PNG 100 × 100 trắng và đen, ảnh trắng phải có một khung [10,20,90,80] điểm 0.99, ảnh đen không có khung. Nếu gặp 401, kiểm tra URL trong bảng token và khởi động lại worker. Nếu không đọc được lớp, kiểm tra cả hai GET từ môi trường worker.

**Compose** dùng `M25_DATA/models` trên host (mặc định `workspace/models`). 127.0.0.1 trong sandbox trỏ tới chính container. Compose chuyển M25_API_TOKENS cho worker. Dùng URL HTTPS truy cập được từ sandbox. Xem [workflow chính](WORKFLOW.md).

## 3. Chọn runner

[Dynamic Container cho mẫu nội bộ](DYNAMIC_CONTAINER.md) dùng lại ExternalAPIRunner. Tên managed-{id}.api là mục ảo dành riêng cho mẫu đã duyệt. Worker xác minh lớp và digest khi kết nối. Chỉ số latency và FPS vẫn để trống như API bên ngoài.

Cài môi trường theo [README](README.md). Chỉ dùng model tin cậy. Tên file chỉ giúp lọc định dạng. Chọn runner theo kiến trúc và hợp đồng đầu ra.

| Runner | Khi dùng | Ưu điểm | Giới hạn |
|---|---|---|---|
| `ultralytics` mặc định | YOLO hoặc RT-DETR .pt | Giữ predict và tiền xử lý của bản cũ | Tên file RT-DETR cần chứa `rtdetr`. Không nhận state dict tùy ý |
| `onnx` | YOLO26 detect FP32 raw | Chạy qua ONNX Runtime CUDA hoặc CPU, kiểm tra metadata và shape | Chỉ profile 640 tĩnh, batch 1. Padding có thể đổi mAP so với PT |
| `torchvision` | Faster R-CNN ResNet50 FPN | Đọc state dict, điều chỉnh score và NMS | Phải khớp chính xác kiến trúc v1. Background có ID 0 nội bộ |
| `custom` | Detector TorchScript .pt | Chạy trực tiếp trong Python | Cần export đúng chữ ký và tự xử lý NMS |
| `predictions` | Dự đoán đã có trong .zip | Đánh giá không cần checkpoint | Cần đủ ảnh và confidence. Không đo tốc độ model |
| `external` | Dịch vụ .api hoặc image đã duyệt | Dùng framework bên ngoài | Gửi ảnh ra dịch vụ, cần sự đồng ý |

## Nhập dự đoán và kết nối API

Trong **Thư viện → Mô hình** tải ZIP dự đoán hoặc chọn API đã đăng ký ở **Benchmark**. Chọn bộ ảnh và GT như với checkpoint. Cả hai nguồn dùng cùng mapping, lọc confidence, preview và đánh giá. ZIP và API không có số đo inference cục bộ. Request mean, Request P95 và Request FPS của API lấy từ request_ms, gồm mã hóa PNG và thời gian HTTP. Các box đã qua NMS do nguồn cung cấp. Nếu dữ liệu đã lọc ở ngưỡng cao, việc giảm eval_conf sẽ không khôi phục các box bị bỏ.

### Dự đoán ZIP

Giới hạn 32 MiB cho cả file tải và tổng nội dung sau giải nén. Dùng một định dạng duy nhất, không bọc thêm thư mục. Tên ảnh gồm cả đường dẫn tương đối và phân biệt hoa thường. Mỗi ảnh tối đa 10.000 box. Ảnh không có box vẫn phải có mục tương ứng. M25 kiểm tra cấu trúc khi upload và đối chiếu với bộ ảnh, box, confidence, ID khi chạy.

- **YOLO** gồm classes.txt ở gốc, mỗi dòng một lớp từ ID 0. Ảnh folder/a.jpg ứng với folder/a.txt. Mỗi dòng có sáu giá trị class_id cx cy w h confidence. Ví dụ `0 0.5 0.5 0.8 0.6 0.99`. Tọa độ chuẩn hóa theo kích thước ảnh. Để file rỗng cho ảnh không có dự đoán.
- **COCO** gồm instances.json với images (id, file_name) và categories (id, name), kèm results.json là mảng các mục image_id, category_id, bbox dạng [x,y,width,height] pixel và score. Ảnh có trong images nhưng không có kết quả được tính là không có box.
- **M25** chỉ gồm predictions.json như ví dụ dưới. Tọa độ pixel trên ảnh gốc, theo thứ tự x1, y1, x2, y2, confidence, class_id.

```json
{"classes":["person"],"predictions":{"a.png":[[10,20,90,80,0.99,0]],"b.png":[]}}
```

### API model

Quản trị viên tạo file UTF-8 `workspace/models/detector-v1.api` chỉ chứa URL gốc, ví dụ `http://127.0.0.1:9100` khi chạy local. Chỉ chấp nhận HTTPS hoặc HTTP tại 127.0.0.1 và ::1. Cấm redirect và thông tin đăng nhập trong URL. Thư mục cấu hình này phải do bên tin cậy kiểm soát. POST /models không nhận file .api. Chế độ thường không cho sửa hoặc xóa file tạo tay bằng API web. Đặt token riêng cho tiến trình worker qua M25_API_TOKENS, dạng đối tượng JSON ánh xạ URL gốc không có dấu / cuối sang Bearer token. Không đưa token vào VITE_ hoặc file .api.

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

Để yêu cầu duyệt trước, đặt M25_TRUSTED_SHA256 thành danh sách các SHA-256 tin cậy cách nhau bằng khoảng trắng trong môi trường worker. Khi bật, worker từ chối tự tải checkpoint và chỉ đọc .pt, .onnx khớp danh sách khi inspect và chuẩn bị job. Mặc định biến rỗng giữ hành vi local cũ. Chính sách này không áp dụng cho CLI chạy trực tiếp. Chỉ nhận model tin cậy và giới hạn quyền ghi workspace. Xem [quy trình tiếp nhận image](IMAGE_INTAKE.md).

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


### Thử custom trong một phút

Từ gốc dự án, kích hoạt venv và chạy đoạn sau trong Python. Mẫu chỉ trả một khung cố định để kiểm tra giao thức. Dùng thư mục trống để tránh ghi đè ví dụ cũ.

```python
from pathlib import Path
import torch
from PIL import Image
from audit.sandbox_smoke import Detector

root = Path("workspace/custom-example")
(root / "images").mkdir(parents=True, exist_ok=True)
Image.new("RGB", (100, 100), "white").save(root / "images/sample.png")
torch.jit.script(Detector().eval()).save(
    str(root / "demo.pt"), _extra_files={"names.json": '["person"]'}
)
```

Thoát Python rồi chạy trong terminal.

```sh
python script/main.py --framework custom --model workspace/custom-example/demo.pt --input workspace/custom-example/images --device cpu --output workspace/custom-example/out
```

File `workspace/custom-example/out/demo_prelabel/sample.txt` cần có một dòng `0 0.500000 0.500000 0.800000 0.600000`. Không có GT nên mAP trống.

Để thử trên web, tải sample.png ở **Thư viện → Ảnh và nhãn**, tải demo.pt ở **Thư viện → Mô hình**. Mở **Benchmark**, chọn bộ ảnh, demo.pt, runner **custom** và CPU. Xem khung trong **Duyệt nhãn**. Khi dùng model thật, thay Detector bằng module đã bọc tiền xử lý, giải mã và NMS, sửa names.json theo thứ tự ID. Nếu chỉ có file Python hoặc model cần thư viện riêng, dùng dịch vụ external đã đăng ký hoặc nhập dự đoán ZIP.

## Chạy CLI

Trong venv từ gốc repo, ví dụ có GT YOLO đã chuẩn hóa và checkpoint có sẵn.

```powershell
python script/main.py --framework ultralytics --model workspace/models/yolo26x.pt --input images --gt gt --ann-format yolo --output workspace/cli-demo --device cpu
```

Bỏ --gt nếu chưa có nhãn chuẩn. Dùng thư mục output mới cho từng lần. Tùy chọn --classes nhận tên hoặc ID theo GT nếu có, theo model nếu không. --class-map đọc JSON như `{"bike":1}`, nghĩa là lớp GT bike ứng với ID 1 của model. Kiểm tra class_resolution.json trước khi dùng nhãn.

| Ngưỡng mặc định | Ý nghĩa |
|---|---|
| eval_conf 0,001 | Min Confidence (mAP) · Lọc điểm khi suy luận để tính mAP |
| conf_threshold 0,25 | Confidence Threshold · Lọc khung cho nhãn, Precision, Recall, F1 và Confusion Matrix |
| iou_threshold 0,7 | NMS IoU Threshold · Lọc dự đoán trùng nếu runner hỗ trợ NMS |
| correction_iou 0,5 | Matching IoU Threshold · Ghép dự đoán với GT để đếm lỗi và tính công sửa |

Giữ 0 ≤ eval_conf ≤ conf_threshold ≤ 1. Kết quả nằm trong các thư mục kết thúc bằng _prelabel, _preview_label và _output. Worker có thể bố trí báo cáo ngay dưới job. Khi dùng CUDA, xem actual_device và fallback trong summary. Nếu thiếu CUDA có thể chuyển CPU. Hết VRAM khi đang chạy vẫn có thể làm job thất bại. Chỉ cài một trong onnxruntime và onnxruntime-gpu.

## Huấn luyện tùy chọn

[train.py](../script/train.py) chạy độc lập với web. Dùng model Ultralytics tin cậy và một data.yaml, hoặc dùng --images, --gt và --ann-format để chuẩn bị lại dữ liệu. Chia train và validation tách biệt. Giữ tập đánh giá độc lập.

```powershell
python script/train.py --model rtdetr-l.pt --data dataset/data.yaml --epochs 50 --batch 8
python script/train.py --model runs/train/exp/weights/last.pt --resume
```

Thay đường dẫn last.pt theo lượt thực tế. Dùng best.pt cho Benchmark, kiểm tra metadata lớp. Xem --help với [main.py](../script/main.py), [convert.py](../script/convert.py), [preview_gt.py](../script/preview_gt.py) và train.py để biết tùy chọn hiện hành.
