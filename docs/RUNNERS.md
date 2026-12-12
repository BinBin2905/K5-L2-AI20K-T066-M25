# Chạy detector 2D trong M25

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

## Từ Library đến Workspace

1. Upload ảnh rồi liên kết GT hoặc gửi hai ZIP cùng lúc. Dùng `classes.txt` theo thứ tự ID từ 0, mỗi dòng một lớp. Với YOLO thiếu tên, bộ chuyển đổi có thể sinh `class_0`, `class_1`… Khi đó phải kiểm tra lại ý nghĩa lớp.
2. Tải model ở Library, chọn một hoặc hai file khác tên tại Benchmark. Chọn runner dưới danh sách cho từng file. Với .onnx giao diện chỉ đưa ra profile ONNX. API kiểm tra model khi đọc lớp hoặc khi worker chuẩn bị job.
3. Chọn phạm vi GT chung. Tên khớp duy nhất được tự điền. Với lớp chưa khớp, chọn ID model hoặc bỏ lớp khỏi phạm vi cho cả benchmark. Series giữ phạm vi cố định. Nếu cần thay đổi, tạo series khác. Kiểm tra bảng trước khi bấm chạy.
4. Worker đọc lại GT và tên model, kiểm tra mapping một-một và ghi `class_resolution.json` trước ảnh đầu. Ví dụ GT gồm helmet, pedestrian, car. Chọn pedestrian và car, map pedestrian sang person ID 0. Prediction person xuất YOLO ID 1. Car tự khớp và xuất ID 2. Lớp ngoài phạm vi bị loại, danh sách GT vẫn giữ đủ ba dòng.
5. Workspace hiển thị tên lớp đầu ra, runner, thiết bị và việc dùng lại model. Kiểm tra `summary` và preview trước khi dùng nhãn để train. Không có GT thì dùng hệ lớp model và không có mAP.

## API

Đọc lớp qua `GET /models/{name}/classes?framework=custom`. Gửi `POST /jobs` với ID thật thay hai giá trị minh họa.

```json
{
  "images_upload_id": "<images_id>",
  "gt_upload_id": "<gt_id>",
  "classes": ["pedestrian", "car"],
  "device": "cpu",
  "models": [
    {"model":"detector.pt","framework":"custom","class_map":{"pedestrian":0}},
    {"model":"yolo26x.onnx","framework":"onnx","class_map":{"pedestrian":0}}
  ]
}
```

`models[].framework` ưu tiên hơn framework chung. Chỉ Ultralytics hỗ trợ tự tải tên trong whitelist. Với GT có metadata lớp, API kiểm tra mapping cả nhóm trước khi xếp hàng và trả 422 nếu sai. HTTP 202 xác nhận xếp hàng. Xem `GET /jobs/{id}` để kiểm tra lỗi và `GET /jobs/{id}/result` khi hoàn tất. Mapping sai, file hỏng hoặc tensor không hợp lệ làm job failed. Worker không tự đổi sang model khác.

Backend giữ hàng đợi. Sandbox chạy tuần tự từng job qua HTTP nội bộ. Mỗi workspace dùng một backend và một sandbox. Cache giữ một model theo runner, đường dẫn, thiết bị thực tế và thông tin file. A → A dùng lại, A → B → A tải lại. Lỗi job xóa cache. CLI load riêng. Sandbox lưu tên lớp theo phiên bản checkpoint và runner trong models/.metadata. Khi chưa có metadata, worker có thể tiếp nhận model Ultralytics đã nạp lúc kiểm tra lớp. Custom đọc tên lớp từ extra/names.json trong TorchScript.

Đối chiếu `runner`, `requested_device`, `actual_device`, `fallback`, `cache_hit`, `runner_load_ms` và `latency_ms` trong summary. CUDA không khả dụng hoặc sai index chuyển về CPU. OOM khi đang chạy vẫn báo lỗi. Đối chiếu scope và mapping từng model trước khi kết luận về metrics.

## Chọn thiết bị

Trong Benchmark điền `cuda` hoặc `cuda:0` vào device, hoặc truyền cùng giá trị vào `--device`. Chọn `cpu` để ép chạy CPU. CUDA ở đây dành cho GPU NVIDIA. Kiểm tra `actual_device` sau khi chạy, kể cả khi máy nhận GPU.

**ONNX Runtime.** Bản cài mặc định dùng torch cu124 và onnxruntime-gpu 1.22.0. Nếu nâng cấp từ môi trường CPU, gỡ gói cũ trước vì hai bản cùng cung cấp module onnxruntime. Chỉ chạy các lệnh sau trong .venv của M25.

```powershell
python -m pip uninstall -y onnxruntime
python -m pip install onnxruntime-gpu==1.22.0
python -c "import torch, onnxruntime as ort; print(torch.cuda.is_available(), ort.get_available_providers())"
python script/check_yolo26.py yolo26x.pt cuda
```

Runner ưu tiên CUDAExecutionProvider theo index, có CPUExecutionProvider dự phòng. Torch được import trước để nạp thư viện CUDA. Nếu PyTorch thiếu CUDA hoặc session chỉ có CPU, job ghi lý do và chạy CPU. Tiền xử lý ảnh và NMS vẫn chạy trên CPU. Lệnh đối chứng có chủ ý dừng nếu thực tế dùng sai thiết bị, tránh báo nhầm hiệu năng.

## Chuẩn bị model

Từ thư mục gốc, kích hoạt .venv và thay đường dẫn mẫu. Mỗi lệnh dùng output riêng để tránh ghi đè model trùng stem.

```powershell
. .\.venv\Scripts\Activate.ps1
python script/main.py --model workspace/models/yolo26m.pt --input images --output workspace/pt --device cpu
python script/main.py --framework torchvision --model detector.pt --input images --output workspace/rcnn --device cpu
python script/main.py --framework custom --model custom.pt --input images --output workspace/custom --device cpu
```

Thêm `--gt workspace/uploads/<gt_id>/gt_yolo --classes pedestrian car --class-map map.json` để đánh giá. Nội dung map.json là `{"pedestrian":0}`. Khi có GT, số trong --classes là ID GT. Không có GT, số là ID model.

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

```powershell
python -m pip install onnx
python -c "from ultralytics import YOLO; YOLO('yolo26x.pt').export(format='onnx', imgsz=640, dynamic=False, simplify=False, opset=17, end2end=False, device='cpu')"
python script/main.py --framework onnx --model yolo26x.onnx --input images --output workspace/onnx --device cpu
python script/check_yolo26.py yolo26x.pt
```

Lệnh cuối cần 5 ảnh JPG đầu tiên trong images với GT DatasetNinja tương ứng trong gt, có lớp car. [Kịch bản và kết quả](TEST_PIPELINE.md) phân biệt PT mặc định với PT dùng cùng padding.

**Docker YOLO26x độc lập** đóng gói toàn bộ CLI. Mỗi lần docker run sẽ nạp lại trọng số.

```powershell
docker build --build-arg TORCH_VARIANT=cu124 -f docker/yolo26x/Dockerfile -t m25-yolo26x:cuda .
$mounts = @("-v", "${PWD}/images:/data/images:ro", "-v", "${PWD}/workspace/docker-output:/output")
docker run --rm --gpus all @mounts m25-yolo26x:cuda
if ($LASTEXITCODE -eq 125) { docker run --rm @mounts m25-yolo26x:cuda }
```

Để đối chứng sau khi build, dùng `python script/check_yolo26.py yolo26x.pt docker`. Script chạy hai lần cùng checkpoint và cùng bộ GT mẫu, có GPU rồi không có GPU. Xem [kết quả](TEST_PIPELINE.md).

Khi Docker không thể cấp GPU, lệnh thứ hai chạy cùng image không cấp GPU. Pipeline tự chọn CPU. Có thể chỉ build bản CPU nhẹ hơn trên máy không dùng NVIDIA.

```powershell
docker build -f docker/yolo26x/Dockerfile -t m25-yolo26x:cpu .
docker run --rm -v "${PWD}/images:/data/images:ro" -v "${PWD}/workspace/docker-output:/output" m25-yolo26x:cpu
```
