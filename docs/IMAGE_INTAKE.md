# M25 Prelabel Bench · Docker Registry

## Cách đưa image vào M25

Người cung cấp build và push image lên Docker Hub (`docker.io`) hoặc GitHub Container Registry (`ghcr.io`) bằng quy trình phát hành của họ. Trong **Thư viện → Docker Images**, chọn **Docker Registry**, nhập tên, phiên bản hiển thị và địa chỉ thật. Bấm **Tải và kiểm tra**. M25 không nhận Dockerfile qua giao diện. Docker Engine trên máy chủ phải đọc được repository.

- Ví dụ cú pháp `ghcr.io/nhom/detector:v1` hoặc `docker.io/nhom/detector:v1`. Thay bằng repository đã phát hành. Chấp nhận cả `@sha256:` kèm 64 ký tự hex thường thay cho tag. Ưu tiên digest để cố định bản phát hành.
- Không nhập URL có giao thức, token, mật khẩu hoặc lệnh Docker. Giao diện không hỗ trợ đăng nhập private registry.
- Phiên bản hiển thị của M25 độc lập với tag. Tên và phiên bản phải duy nhất trong thư viện.

## Hai ví dụ để demo

| Bản | Tệp nguồn | Kết quả mong đợi |
|---|---|---|
| Đúng hợp đồng | [Dockerfile](../examples/custom_model_api/Dockerfile) và [server.py](../examples/custom_model_api/server.py) | Image ID đã ghim, kiểm thử thành công, chờ duyệt. |
| Sai hợp đồng | [Dockerfile.invalid](../examples/custom_model_api/Dockerfile.invalid) | ID khác mẫu đã ghim nên bị từ chối trước khi chạy. Chương trình chỉ in một dòng rồi thoát, không thể trả predictions. Không thêm ID này vào danh sách tin cậy. |

Đây là công thức build, chưa có image được phát hành kèm repo. Ví dụ build local cho người vận hành, chạy từ gốc dự án khi có Docker Linux.

```powershell
docker build --provenance=false -t m25-person:v1 examples/custom_model_api
docker image inspect --format '{{.Id}}' m25-person:v1
docker build --provenance=false -f examples/custom_model_api/Dockerfile.invalid -t m25-invalid:v1 examples/custom_model_api
```

Để thử Registry, dùng địa chỉ của hai bản do bạn đã phát hành. Ghim **Image ID** của đúng bản đã kiểm tra vào `M25_FIXTURE_IMAGE` hoặc thêm vào `M25_TRUSTED_IMAGE_IDS` của manager trước khi khởi động. Mỗi giá trị có dạng `sha256:` và 64 ký tự hex thường, phân tách bằng khoảng trắng. Image ID của cấu hình trên máy khác digest của manifest Registry. Build lại có thể tạo ID khác. Không đưa ID lạ vào danh sách chỉ vì pull thành công.

Khi Image Manager khởi động lại, các mẫu **Chờ duyệt** hoặc **Sẵn sàng** có Image ID không còn được tin cậy hoặc khác chế độ chạy sẽ chuyển sang **Thu hồi**. Lịch sử vẫn còn. Chọn **Sửa image** để gửi lại reference hoặc thêm phiên bản riêng rồi kiểm tra báo cáo trước khi duyệt.

Thử lỗi cú pháp ngay bằng `ghcr.io/nhom/detector` thiếu tag hoặc digest. API trả 422 trước bước pull. Trường hợp này khác với image đã tải nhưng không đạt kiểm định.

## Registry demo local

Trên máy demo, web và API vẫn dùng các cổng đã cấu hình. Docker Engine đọc image từ Registry chỉ mở tại `127.0.0.1:15000`. Cổng này dành cho Docker, không phải địa chỉ web M25. Không gửi thông tin đăng nhập. Các nút điền mẫu chỉ xuất hiện trong demo khi chọn Docker Registry.

| Nút | Reference | Kết quả |
|---|---|---|
| Điền YOLO26n | `127.0.0.1:15000/m25/yolo26n:v1` | Dự đoán person bằng checkpoint thật, xem [cách build](#yolo26n) |
| Điền mẫu hợp lệ | `127.0.0.1:15000/m25/person:v1` | ID khớp mẫu tin cậy, thử hai ảnh, chờ duyệt |
| Điền mẫu bị từ chối | `127.0.0.1:15000/m25/invalid:v1` | ID chưa được tin cậy, dừng trước khi khởi chạy |

Khi dựng lại trên máy khác, xác minh cổng 15000 trống, đúng project và không còn job chạy. Ví dụ bên dưới dùng tên project `m25dev`. Lệnh up cuối có thể tạo lại các container của project. Chỉ dùng trên máy cá nhân tin cậy.

```powershell
docker compose -p m25dev -f compose.yaml up -d --no-deps registry
docker build --provenance=false -t 127.0.0.1:15000/m25/person:v1 examples/custom_model_api
docker build --provenance=false -f examples/custom_model_api/Dockerfile.invalid -t 127.0.0.1:15000/m25/invalid:v1 examples/custom_model_api
docker push 127.0.0.1:15000/m25/person:v1
docker push 127.0.0.1:15000/m25/invalid:v1
$env:M25_FIXTURE_IMAGE = docker image inspect --format '{{.Id}}' 127.0.0.1:15000/m25/person:v1
.\.venv\Scripts\python.exe m25.py up -p m25dev --demo
```

Nếu trùng tên và phiên bản, chọn tên hoặc phiên bản mới trong M25, giữ nguyên reference. Khi kết thúc demo, bỏ cờ --demo và bảo đảm M25_DEMO_MODE=0 khi tạo lại backend. Dừng Registry riêng bằng `docker compose -p m25dev -f compose.yaml stop registry`. Dữ liệu image nằm trong volume registry_demo.

<a id="yolo26n"></a>
## YOLO26n thật trên Registry local

Dùng Docker Desktop Linux và Registry loopback đang chạy ở cổng 15000. Chạy PowerShell tại gốc repo. Thư mục weights chỉ cần chứa checkpoint COCO tin cậy `yolo26n.pt`. API và container dùng chung [hàm dự đoán person](../examples/custom_model_api/yolo.py). Image chứa PyTorch CPU và trọng số, không cần tải model khi chạy.

```powershell
$weights = (Resolve-Path workspace/compose-qwen/models).Path
$env:M25_YOLO_WEIGHTS = Join-Path $weights yolo26n.pt
$ref = "127.0.0.1:15000/m25/yolo26n:v1"
docker build --provenance=false --build-context "weights=$weights" -f examples/custom_model_api/Dockerfile.yolo -t $ref examples/custom_model_api
if ($LASTEXITCODE) { throw "Build failed" }
$id = docker image inspect --format '{{.Id}}' $ref
docker push $ref
if ($LASTEXITCODE) { throw "Registry push failed" }
.\.venv\Scripts\python.exe -X utf8 audit/yolo_compare.py $id yolo-results.json
```

Bài thử cần CUDA trên máy, ảnh `images/*.jpg` và GT Dataset Ninja `gt/<tên ảnh>.jpg.json`. Chọn đường dẫn kết quả mới mỗi lần. Script mở stack tạm, kiểm tra ID sau pull, tự duyệt đúng image đã ghim rồi chạy nhóm ba nguồn. So sánh lớp person theo ID của GT, chỉ dùng rectangle. Đối chiếu số GT từng ảnh, thời gian pipeline, mAP và số thao tác sửa. Request mean của API và Docker gồm chi phí giao tiếp, khác Latency của runner trực tiếp.

Khi dùng giao diện Compose, giữ ID mẫu cố định trong `M25_FIXTURE_IMAGE`, bổ sung ID YOLO đã xác minh vào `M25_TRUSTED_IMAGE_IDS` và đặt `M25_RUNTIME_MEMORY_MB=2048`, `M25_RUNTIME_CPUS=2`. Cần build lại frontend và manager với mã mới, bật demo local rồi chọn **Điền YOLO26n**. Container dùng thư mục tạm trong RAM 64 MiB, không có mạng. Ảnh đen phải không có khung. Ảnh kiểm tra `landing/31.jpg` phải có khung person hợp lệ ở confidence 0.25. Mẫu cố định không vượt qua phép kiểm tra này.

### Kiểm tra bằng Chrome trên stack đang chạy

Dùng Chrome và Playwright Python trên máy có `images/*.jpg` cùng `gt/*.jpg.json`. Thư viện phải có `yolo26n.pt` và `yolo-person.api` trỏ tới `http://127.0.0.1:19100` của worker. Chỉ chạy trên bản demo loopback tin cậy. Thay 13831 bằng cổng web thực tế và dùng Image ID từ bản build đã xác minh ở trên.

```powershell
.\.venv\Scripts\python.exe -X utf8 audit/chrome_yolo.py 13831 $id audit/tmp/chrome-yolo
```

Chrome tải cặp ZIP, kiểm tra API, duyệt đúng ID từ Registry, chạy ba nguồn và tải CSV, TXT. Ảnh, GT, đăng ký Docker và ba job được giữ trên stack. Dùng lại thư mục đầu ra để tiếp tục cùng lần thử hoặc chọn thư mục mới để tạo lần chạy khác.

## Các bước kiểm định

1. **Tiếp nhận**. Backend chuyển reference tới Image Manager. Tên trùng phiên bản trả 409.
2. **Pull**. Manager tải lần lượt bằng Docker CLI, giới hạn chờ mỗi lệnh pull là 900 giây. Kiểm tra quyền đọc, mạng và tag khi thất bại.
3. **Cấu hình**. Inspect hệ điều hành, kiến trúc và ID. Nhận Linux amd64 hoặc arm64 tương thích với máy chạy.
4. **Image ID**. ID ngoài danh sách tin cậy bị từ chối. Bước này không thay thế kiểm tra nguồn gốc, chữ ký hoặc quét lỗ hổng.
5. **Kiểm thử**. Tạo container tạm theo ID, tắt mạng, filesystem chỉ đọc, không mount dữ liệu. Adapter HTTP nội bộ kiểm tra health, lớp person và hai ảnh theo loại model. Dọn container thử kể cả khi lỗi.
6. **Xét duyệt**. Đọc báo cáo, đối chiếu lớp và ID rồi bấm **Duyệt mẫu** hoặc **Từ chối**. Token dịch vụ chỉ dùng nội bộ.
7. **Sẵn sàng**. Backend cấp runtime riêng cho mỗi job. Worker kết nối adapter bằng thông tin tạm, dùng ExternalAPIRunner và pipeline chung. Kết thúc, hủy hoặc lỗi đều thu hồi runtime.

### Giao thức mẫu

Container đọc một dòng JSON từ stdin cho mỗi ảnh, gồm `[png_base64, conf, iou]`. Ghi một dòng JSON ra stdout và flush ngay. Không ghi log vào stdout. Adapter cung cấp HTTP cho worker. Ở conf 0.1 và iou 0.7, ảnh đen trả `{"predictions":[]}`, ảnh trắng trả `{"predictions":[{"bbox":[10,20,90,80],"confidence":0.99,"class_id":0}]}`. Đây là mẫu kiểm thử cố định cho person. Dùng [Custom API](RUNNERS.md) cho detector HTTP hoặc model có đầu ra khác.

## Sửa image

1. Mở **Lịch sử kiểm tra**, chọn **Sửa image** bằng khóa người gửi hoặc trong demo. Bản Sẵn sàng ở chế độ thường phải được người duyệt thu hồi trước. Chờ kiểm tra và job kết thúc.
2. Đổi tên, phiên bản hoặc **Image reference**. **Hủy sửa** bỏ thay đổi. Giữ nguyên loại nguồn. Để giữ cả hai bản hoặc chuyển loại, tạo mục mới.
3. Bấm **Lưu và kiểm tra lại**. M25 giữ ID và lịch sử trạng thái, bỏ kết quả kiểm tra và duyệt trước. Kể cả chỉ đổi tên, Registry vẫn được pull và đối chiếu lại. Khi lỗi, mục dừng ở bước thất bại, không tự phục hồi bản đã duyệt.
4. Mở **Báo cáo kiểm tra**. Đối chiếu Image ID, nền tảng và lớp của lần mới nhất. Bấm **Duyệt mẫu** khi đúng bản tin cậy. Chỉ khi **Sẵn sàng** mới dùng được ở Benchmark.

## Xóa và thu hồi

Người duyệt hoặc người dùng demo có thể thu hồi và xóa. **Thu hồi** làm image mất quyền chạy và yêu cầu dừng job liên quan. **Xóa image** gỡ đăng ký và báo cáo khỏi thư viện dùng chung. Bị chặn khi đang kiểm thử hoặc có job sử dụng. Image trên Registry và cache Docker được giữ. Máy chủ cần đủ đĩa cho các layer, kể cả bản bị từ chối. API TAR cũ chỉ kiểm tra cấu trúc và cách ly. Xóa mục TAR cũng xóa file cách ly. Giao diện mới dùng Registry.
