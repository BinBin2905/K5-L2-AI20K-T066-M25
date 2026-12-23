# M25 Prelabel Bench · Hướng dẫn sử dụng trên web

**Chọn đường ngắn nhất**

- Đã có model và bộ ảnh? Vào [Thư viện](#thư-viện) → [Benchmark](#benchmark) → [Duyệt nhãn](#duyệt-nhãn).
- Đã có URL? Xem [Custom API](#custom-api).
- Có image trên Registry? Xem [Docker Images](#docker-images).
- Mở **Tài liệu** trên thanh điều hướng để xem bản đồ hệ thống và các quy trình.

M25 giúp bạn tạo khung gợi ý trên ảnh, sửa khung sai và chọn mô hình tốn ít công chỉnh sửa hơn. Nếu đã có đường dẫn tới M25, hãy mở trang đó trên trình duyệt. Bạn không cần tải mã nguồn để làm bài đầu tiên.

**Bạn đang ở đúng trang khi thấy** Tổng quan, Thư viện, Benchmark, Duyệt nhãn, Báo cáo và Nhật ký. Nếu bạn chỉ thấy vài ảnh minh họa có sẵn, đó có thể là trang demo. Hãy mở ứng dụng đầy đủ do đơn vị vận hành cung cấp.

| Bạn muốn làm gì? | Đọc phần này |
|---|---|
| Chạy thử với ảnh của bạn | [Thử ngay với một ảnh](#thử-ngay-với-một-ảnh) |
| Tải dữ liệu riêng, chọn runner cho model | [Thư viện](#thư-viện) |
| Dùng dịch vụ dự đoán của bạn | [Custom API](#custom-api) |
| Dùng Docker Registry hoặc mẫu nội bộ | [Docker Images](#docker-images) |
| Chạy model, chỉnh ngưỡng hoặc tạo Series | [Benchmark](#benchmark) |
| Sửa khung và tải nhãn về | [Duyệt nhãn](#duyệt-nhãn) |
| Đọc chỉ số, so sánh và tải CSV | [Báo cáo](#báo-cáo) |
| Xem lại kết quả, chỉnh giao diện, tìm lỗi | [Tổng quan và Nhật ký](#tổng-quan-và-nhật-ký) |
| Tự vận hành M25 trên máy riêng | [Phần dành cho người vận hành](#dành-cho-người-vận-hành) |

## Tài liệu trong ứng dụng

Mở **Tài liệu** trên thanh điều hướng hoặc **Xem Workflow** trong khung **Cấu hình chạy** tại Benchmark. Trong **Thư viện**, liên kết ở từng tab API và Docker mở đúng sơ đồ. Nút **Hướng dẫn** cũng có liên kết **Xem sơ đồ Workflow**.

**Tổng quan hệ thống** mở mặc định tại `/docs`. Chọn Benchmark, Custom API, Docker Registry, Duyệt nhãn hoặc Series. Bấm một điểm trên bản đồ hoặc dùng **Trước** và **Tiếp** để xem thao tác, thành phần xử lý, kết quả và lưu ý. Nút **Mở** dẫn đến chức năng tương ứng. Sao chép URL để chia sẻ đúng điểm đang xem, ví dụ `/docs?tab=overview&route=docker&stop=4` cho bước xét duyệt.

Ba tab còn lại có 8 bước tương tác mỗi tab. Bấm thẻ bất kỳ để xem thành phần xử lý và kết quả. Màu xanh ngọc đánh dấu bước đang xem, viền và mũi tên cùng màu chỉ các bước liền kề. Dùng **Liên kết trực tiếp** để chuyển giữa chúng. Ví dụ `/docs?tab=api&stop=6` mở bước gửi ảnh.

| Tab | Sơ đồ giai đoạn đầu | Sơ đồ giai đoạn sau |
|---|---|---|
| Chức năng chính | Nhận dữ liệu, tạo nhóm và xếp hàng job | Chạy model, duyệt nhãn và so sánh khi có GT |
| Custom API | Kiểm tra URL, health và classes | Gửi ảnh sau xác nhận, kiểm tra predictions và trả kết quả |
| Docker Registry | Pull, inspect, kiểm tra ID, kiểm thử và xét duyệt | Cấp runtime, gọi container qua adapter, thu hồi khi job kết thúc |

Sơ đồ mô tả kiến trúc. Để xem trạng thái thật của từng lượt, vào **Thư viện → Docker Images** hoặc **Benchmark → Tiến trình**.

## Thử ngay với một ảnh

1. Vào **Thư viện → Ảnh và nhãn**, tắt **Kèm GT** và tải lên một ảnh bạn được phép sử dụng.
2. Mở **Benchmark**, chọn bộ ảnh và một model đã có trong Thư viện. Giữ ngưỡng mặc định và bấm **Chạy benchmark**.
3. Khi job hoàn tất, mở **Duyệt nhãn**, kiểm tra khung và tải nhãn về. Để đo Precision và Recall, hãy tải thêm GT tương ứng.

## Thư viện

### Tải ảnh và nhãn của bạn

Khi tải một ảnh hoặc một ZIP ảnh, Thư viện và Benchmark hiển thị tên file cùng ID bộ ảnh. Nếu tải nhiều lần cùng tên, dùng ID để chọn đúng lượt. Với cặp ZIP, hai mục dùng tên ZIP ảnh và có ID riêng.

| Tình huống | Thao tác trong **Ảnh và nhãn** |
|---|---|
| Chưa có nhãn, muốn tạo nhãn nháp | Tắt **Kèm GT**, chọn **Loại → Ảnh**. Chọn tệp, thư mục hoặc ZIP, bấm **Tải lên**. Bạn vẫn có thể duyệt và xuất nhãn. |
| Có cả ảnh và GT | Bật **Kèm GT**, chọn hai ZIP riêng cho ảnh và GT. Chọn đúng định dạng nhãn trước khi tải. |
| Đã tải ảnh và muốn thêm GT | Tắt **Kèm GT**, chọn **Nhãn chuẩn**, chọn bộ ảnh ở **Images đã upload**, chọn định dạng và file GT rồi bấm **Tải lên**. |
| Ảnh đã nằm trên máy chủ | Chỉ dùng **Nhập từ đường dẫn** khi quản trị viên đã cho phép thư mục đó. Đường dẫn trên máy cá nhân của bạn thường không tồn tại trên máy chủ. Nếu bị từ chối, dùng **Chọn tệp**. |

Với YOLO, ảnh `cam/a.jpg` đi với `cam/a.txt` trong ZIP nhãn. Đặt `classes.txt` ở gốc ZIP nhãn. Mỗi dòng là một tên lớp theo thứ tự ID từ 0. Giữ nguyên tên, chữ hoa, chữ thường và thư mục con. Nhãn chuẩn có 5 số mỗi khung, ZIP dự đoán có thêm số thứ 6 là điểm tin cậy. Có thể mở các ZIP mẫu để đối chiếu.

Nếu nguồn là COCO, VOC, Supervisely hoặc Dataset Ninja, chọn đúng mục tương ứng. Với hai định dạng cuối, kiểm tra lựa chọn hình học khi biểu mẫu hiện ra. Sau khi chuyển đổi, mở **Chi tiết dữ liệu** để kiểm tra số tệp, lớp và thông báo. Giữ lại bản gốc.

### Tải model và chọn runner

Runner là cách M25 đọc file hoặc gọi dịch vụ. Trong **Thư viện → Mô hình**, đối chiếu tên file dưới tên hiển thị rồi chọn **Mở Benchmark** ở cùng dòng. Model đã được chọn sẵn. Chọn bộ ảnh và kiểm tra **Runner** trước khi chạy. Không thể xác định mọi kiến trúc chỉ bằng đuôi .pt.

| Bạn có | Chọn ở đâu | Runner cần thấy |
|---|---|---|
| YOLO hoặc RT-DETR .pt | Mô hình | Ultralytics · YOLO / RT-DETR. Giữ `rtdetr` trong tên file RT-DETR. |
| YOLO26 .onnx FP32 raw, batch 1, cố định 640 × 640 | Mô hình | ONNX Runtime · YOLO26 |
| Faster R-CNN ResNet50 FPN v1 .pt | Mô hình | Torchvision · Faster R-CNN |
| TorchScript .pt, đầu ra N × 6 sau lọc trùng | Mô hình | Custom · TorchScript Nx6 |
| ZIP dự đoán YOLO, COCO hoặc M25 | Mô hình | Nhập dự đoán · YOLO / COCO / M25 |
| Dịch vụ HTTP đã đăng ký | Chọn tên dịch vụ ở Benchmark | API model bên ngoài |
| Mẫu Docker **Sẵn sàng** | Chọn tên mẫu ở Benchmark | API model bên ngoài, chỉ cần khóa người gửi ở chế độ thường |

Trong **Thư viện → Mô hình** hoặc **Benchmark → + Tải mô hình lên**, chọn từng file tin cậy, nhập tên hiển thị nếu cần và bấm **Tải lên**. Giới hạn mặc định là 1 GiB cho checkpoint và 32 MiB cho ZIP dự đoán. ZIP phải có đủ mục tương ứng với ảnh, kể cả ảnh không có dự đoán. Nếu trùng tên, đổi tên file trên máy hoặc dùng lại đúng bản cũ. Đổi tên hiển thị không đổi tên file.

Khi mới thử một checkpoint, chọn vài ảnh và một model trước. Nếu không đọc được lớp, hỏi người xuất model về kiến trúc và xem [quy cách từng runner](RUNNERS.md). Không thử chạy file lạ trên máy chủ dùng chung.

## Custom API

Sau khi gửi, xem **Tiến trình đăng ký**. Bước **Kiểm tra API** gồm xác minh URL, kiểm tra kết nối và đọc lớp. Chỉ khi máy chủ xác nhận lưu thành công mới hiện **Đã lưu**. Với API đã có, **Kiểm tra kết nối** kết thúc ở **Đã kết nối**. Nếu gặp lỗi, đọc gợi ý ngay dưới tiến trình. Kiểm tra dự đoán bằng một ảnh thử ở Benchmark.

[Thực hành Custom API và Docker Images với dữ liệu tạm](THUC_HANH_LOCAL.md).

**Trên stack chính có YOLO nội bộ**, tìm yolo-person.api trong Thư viện. Nếu chưa đăng ký và quản trị viên đã bật [cấu hình tích hợp](WORKFLOW.md), nhập `http://127.0.0.1:19100` ở ô URL. Worker gọi địa chỉ này bên trong Docker. Để thử ảnh thật, tải bus.jpg của Ultralytics, tắt **Kèm GT**, chạy Benchmark rồi mở **Duyệt nhãn dự đoán**.

Để so sánh ba nguồn, chọn yolo26n.pt, yolo-person.api và mẫu Docker đã duyệt trên cùng bộ ảnh và GT có lớp person. Trong demo, chọn mẫu có nhãn **Docker Images · Demo local** và chạy trực tiếp. Chế độ thường cần khóa người gửi. API nội bộ chỉ trả person. Mẫu Docker luôn dùng quy tắc hình chữ nhật nên chỉ dùng để kiểm tra luồng dữ liệu.

### Tôi có thể dán URL vào M25 ở đâu?

Chế độ thường nhận URL do quản trị viên duyệt. **Demo local** nhận thêm URL HTTPS công khai trên IPv4 cổng 443. Thay đổi áp dụng chung cho mọi người dùng M25.

Mở **Thư viện → Custom API** hoặc chọn **+ Thêm Custom API** trong **Mô hình**. Với mục đã có, liên kết **Quản lý** mở đúng tab.

- **Thêm**. Nhập **Tên hiển thị** nếu cần. Dán **URL gốc của Model API**, bỏ token, mật khẩu, query và đuôi `/predict`. Bấm **Kiểm tra và thêm**. Khi thấy danh sách lớp, chọn **Mở Benchmark** để thử một ảnh.
- **Sửa API**. Đổi tên hoặc URL rồi bấm **Kiểm tra và lưu**. M25 kiểm tra lại trước khi thay kết nối. Nếu lỗi, cấu hình cũ vẫn còn. **Hủy sửa** bỏ phần đang nhập. Sau khi đổi URL, kiểm tra lại lớp và địa chỉ trên hộp xác nhận chạy.
- **Xóa API**. Xác nhận để gỡ kết nối khỏi thư viện chung. Dịch vụ gốc vẫn hoạt động. Thao tác này không xóa báo cáo của job đã chạy.

Chỉ sửa hoặc xóa API đăng ký trên web còn được phép và không có job đang chờ hoặc đang chạy. Nếu chỉ thấy **Kiểm tra kết nối**, liên hệ người vận hành để đổi cấu hình. Không cần khóa Docker cho Custom API.

- **Đã thấy tên API trong Benchmark** — đi thẳng đến bước 3.
- **Bạn có một URL dự đoán riêng** — thử bước 2 rồi gửi yêu cầu đăng ký ở bước 3.
- **Bạn chưa có API và chỉ muốn hiểu một ảnh được gửi đi thế nào** — làm bước 1. Chỉ cần Bruno, trình duyệt và một ảnh PNG tự tạo, không có thông tin riêng tư, đặt tên sample.png.

### 1. Dùng Bruno gửi ảnh đến Webhook.site

Hãy hình dung Bruno là bên gửi thư và Webhook.site là hộp thư để bạn mở ra xem. Bước này chạy độc lập với M25. Dịch vụ nhận có thể lưu nội dung gửi đến, vì vậy chỉ dùng ảnh mẫu. Không gửi ảnh khách hàng, token, cookie, khóa Docker hoặc URL riêng của tổ chức.

1. Mở [Webhook.site](https://webhook.site/) trong trình duyệt. Tìm **Your unique URL** và sao chép địa chỉ dạng `https://webhook.site/…`. Giữ tab mở. Không sao chép địa chỉ trang quản lý có ký tự `#`.
2. Mở [Bruno](https://www.usebruno.com/downloads). Chọn **Create Collection**, đặt tên `Thu M25`, chọn thư mục lưu trên máy rồi tạo collection. Đây là thư mục lưu các lần thử.
3. Trong collection, tạo **New Request** loại HTTP, đặt tên `Gui anh mau`. Chọn phương thức **POST**, dán nguyên URL vừa sao chép vào ô địa chỉ. Để xác thực ở **No Auth**.
4. Mở **Body**, chọn **Multipart Form** và thêm ba dòng sau. Chọn loại **File** cho dòng đầu tiên để hiện nút chọn tệp. Để Bruno tự tạo Content-Type.

| Tên trường | Kiểu | Giá trị |
|---|---|---|
| `image` | File | Chọn **sample.png** đã tạo, không gửi images.zip |
| `conf` | Text | `0.25` |
| `iou` | Text | `0.7` |

5. Bấm **Send** một lần. Quay lại Webhook.site, chọn request **POST** mới nhất. Kiểm tra phần dữ liệu biểu mẫu có conf và iou, phần file có image với tên sample.png. Nếu chỉ thấy chữ “sample.png” mà không có tệp, đổi kiểu của image từ Text sang File rồi gửi lại.
6. Đổi conf thành `0.60`, gửi lần nữa và mở hai request để so sánh. Bạn vừa kiểm tra được bên nhận nhận đủ dữ liệu thay đổi như thế nào.

**Dừng ở đây nếu chỉ thử gửi.** HTTP 200 từ Webhook.site cho biết request đã được tiếp nhận. URL mặc định không nhận diện vật thể và không cung cấp ba phản hồi M25 cần. Đừng gửi URL này cho quản trị viên làm model.

Tham khảo [cách tạo collection](https://docs.usebruno.com/get-started/bruno-basics/create-a-collection), [Multipart Form trong Bruno](https://docs.usebruno.com/send-requests/REST/body-data) và [cách Webhook.site nhận request](https://docs.webhook.site/api/tokens.html).

### 2. Dùng Bruno kiểm tra dịch vụ dự đoán thật

Hỏi bên cung cấp model địa chỉ gốc HTTPS và cách xác thực. Ví dụ minh họa dưới đây dùng `https://model.example.org/v1`. Đây là địa chỉ giả, hãy thay bằng địa chỉ được cấp. Tạo ba request **mới** trong Bruno, tách khỏi request Webhook.site. Nếu cần token, chỉ đặt trong **Auth → Bearer Token** của dịch vụ thật sau khi kiểm tra đúng tên miền.

| Thứ tự | Phương thức và URL minh họa | Kết quả cần kiểm tra |
|---|---|---|
| 1 | GET `https://model.example.org/v1/health` | HTTP 200 và `{"status":"ok"}` |
| 2 | GET `https://model.example.org/v1/classes` | HTTP 200 và danh sách lớp dạng `{"classes":{"0":"person"}}` |
| 3 | POST `https://model.example.org/v1/predict` | Body giống bước 1. Kết quả JSON có trường predictions. |

Ví dụ một khung với hai góc tính theo pixel ảnh gốc, điểm tin cậy và ID lớp.

```json
{"predictions":[{"bbox":[10,20,90,80],"confidence":0.99,"class_id":0}]}
```

Với ảnh hình chữ nhật và model nhận diện người, `{"predictions":[]}` hoàn toàn hợp lệ. Nếu nhận HTML, trang đăng nhập, 404 hoặc cấu trúc khác, nhờ nhà cung cấp kiểm tra API. Bruno chạy từ máy bạn, M25 gọi từ máy chủ, nên quản trị viên vẫn cần kiểm tra kết nối từ worker.

### 3. Đăng ký và chạy trên web

| Điều bạn thấy | Cách xử lý |
|---|---|
| URL chưa được phép | So sánh cả tên miền, cổng và đường dẫn phiên bản với địa chỉ quản trị viên đã duyệt. Dùng URL gốc, bỏ /predict. |
| API đã có trong thư viện | Bấm **Kiểm tra kết nối** ở dòng tương ứng rồi **Mở Benchmark**. |
| Dịch vụ trả 401 | Nhờ quản trị viên kiểm tra xác thực của worker. Không dán token vào ô URL. |
| Kiểm tra kết nối thành công nhưng job lỗi | Hai GET chỉ xác minh kết nối và lớp. Kiểm tra POST /predict bằng ảnh mẫu, sau đó xem log job. |
| Đã kết nối nhưng không có mAP | Kiểm tra bộ ảnh đã gắn GT và các lớp được ghép đúng chưa. |

Nếu URL chưa được duyệt, bạn có thể gửi nội dung sau cho người vận hành M25 qua kênh hỗ trợ của đơn vị.

> Tôi muốn thêm model [tên và phiên bản] vào Benchmark. URL gốc HTTPS là [địa chỉ]. Dịch vụ hỗ trợ GET /health, GET /classes và POST /predict. Xác thực [không cần/Bearer]. Xin kiểm tra kết nối từ worker và cho tôi biết tên model sau khi đăng ký. Tôi sẽ chuyển thông tin xác thực qua kênh bảo mật riêng nếu cần.

Khi được duyệt, bấm **Kiểm tra và thêm**. Nếu tên đã có ở **API đã đăng ký**, bấm **Kiểm tra kết nối** bên cạnh tên đó. Khi thấy danh sách lớp, bấm **Mở Benchmark**. API được chọn sẵn. Chọn bộ ảnh nhỏ để thử. Kiểm tra runner **API model bên ngoài**. Không chọn **Custom · TorchScript Nx6**. Bấm **Chạy benchmark**, đọc kỹ tên đích và chỉ đồng ý khi được phép gửi **toàn bộ bộ ảnh**. Kết quả xem tại **Duyệt nhãn** như bài đầu. Không cần khóa Docker cho API thông thường.

Nếu bạn chưa có dịch vụ thật và muốn tự chạy cả ba request, có thể dùng [server mẫu trên máy riêng](THUC_HANH_LOCAL.md#custom-api).

## Docker Images

Trong demo Docker, chọn **Điền YOLO26n** để dùng detector thật cho lớp person. [Chuẩn bị Registry và ghim Image ID](IMAGE_INTAKE.md#yolo26n) trước khi bấm **Tải và kiểm tra**. **Điền mẫu hợp lệ** vẫn dùng khung cố định để kiểm tra giao thức.

1. Mở **Thư viện → Docker Images**. Chế độ thường dùng khóa người gửi. Chế độ demo mở thẳng thư viện và cho phép thêm, sửa, duyệt và xóa. Mô phỏng Python chỉ có mẫu nội bộ.
2. Nếu đã [chuẩn bị Registry demo local](IMAGE_INTAKE.md#registry-demo-local), bấm **Điền mẫu hợp lệ** hoặc **Điền mẫu bị từ chối**. Bạn cũng có thể chọn **Docker Registry**, nhập tên, phiên bản và **Image reference** có tag hoặc digest. Bấm **Tải và kiểm tra**. Để thử mẫu đã cài sẵn, chọn **Mẫu M25 · person** rồi bấm **Kiểm thử mẫu**.
3. Theo dõi **Tiếp nhận → Pull → Cấu hình → Image ID → Kiểm thử → Xét duyệt → Sẵn sàng**. Khi dừng, mở **Báo cáo kiểm tra**. [Xem ví dụ đúng và sai](IMAGE_INTAKE.md).
4. Khi **Chờ duyệt**, người duyệt mở danh sách bằng khóa riêng hoặc dùng phiên demo. Đối chiếu lớp, Image ID và báo cáo trước khi bấm **Duyệt mẫu**.
5. Chọn **Mở Benchmark**, chọn dataset và xác nhận chạy. Bản thường cần khóa người gửi. Sau job, kiểm tra **Runtime · Đã thu hồi**.
6. Để cập nhật, chọn **Sửa image**, đổi tên, phiên bản hoặc **Image reference** rồi bấm **Lưu và kiểm tra lại**. **Hủy sửa** bỏ thay đổi. Lần lưu mới thay báo cáo và cần duyệt lại. Muốn giữ cả hai bản, thêm mục mới với tên hoặc phiên bản khác.
7. Ở chế độ thường, người gửi sửa mục chưa sẵn sàng. Người duyệt phải **Thu hồi** bản Sẵn sàng trước khi người gửi sửa. Thu hồi có thể dừng job. Trong demo, xác nhận khi sửa bản Sẵn sàng.
8. Người duyệt hoặc người dùng demo chọn **Xóa image** để gỡ đăng ký và báo cáo M25. Image trên Registry và cache Docker vẫn còn. Chờ kiểm thử, job và runtime kết thúc trước khi sửa hoặc xóa.

## Benchmark

### Cấu hình một lần chạy

1. Từ **Thư viện → Benchmark mới**, chọn bộ ảnh. Nếu có hơn bốn bộ, tìm trong **Tất cả bộ ảnh**. Kiểm tra dòng GT trước khi chạy. **Chưa có GT** vẫn dùng được để tạo nhãn, nhưng không có mAP.
2. Chọn 1–8 model. Chữ A đến H biểu thị vị trí theo thứ tự chọn. Khi thử lần đầu, chỉ chọn một model và vài ảnh. Đọc mô tả runner dưới mỗi model.
3. Trong **Lớp cần đánh giá**, để trống nếu giữ tất cả hoặc nhập từng tên lớp rồi nhấn Enter. Trong **Đối chiếu lớp**, điền các dòng chưa khớp. Ví dụ person ở GT là ID 4 còn model là ID 0, chọn person 0 ở dòng GT 4. Nhãn xuất dùng ID 4. Không ghép hai lớp GT vào cùng một ID model. Bỏ qua một lớp sẽ loại lớp đó cho mọi model trong lượt chạy.
4. Giữ mặc định cho lần đầu. Khi thay đổi, chỉ đổi một thông số mỗi lần để biết điều gì tạo ra khác biệt.

| Ô trên màn hình | Cách hiểu và thao tác |
|---|---|
| Confidence Threshold · `conf_threshold` | Mặc định 0.25. Giữ khung có confidence score từ mức này để xuất nhãn, tính Precision, Recall, F1 và Confusion Matrix khi có GT. |
| Min Confidence (mAP) · `eval_conf` | Mặc định 0.001. Lọc dự đoán từ bước suy luận để tính mAP. Giữ `0 ≤ eval_conf ≤ conf_threshold ≤ 1`. Khung có điểm 0.20 được xét cho mAP nếu model trả về, nhưng không được xuất với cấu hình mặc định. |
| NMS IoU Threshold · `iou_threshold` | Mặc định 0.70. So sánh các khung dự đoán với nhau để lọc trùng khi runner hỗ trợ Non-Maximum Suppression. |
| Matching IoU Threshold · `correction_iou` | Mặc định 0.50. Ghép dự đoán với GT để đếm lỗi và ước tính công sửa. mAP dùng dải IoU riêng từ 0.50 đến 0.95. |
| Thiết bị | Nếu ô cho nhập, dùng `cpu` khi không có GPU phù hợp hoặc `cuda` trên máy chủ có hỗ trợ. Với toàn API hoặc ZIP, ô này bị khóa. |

5. Chọn **Chạy riêng** để thử một lần. Khi thấy **Sẵn sàng chạy**, bấm **Chạy benchmark**. Với API, đọc hộp xác nhận trước khi gửi.
6. Theo dõi từng job qua **Chuẩn bị → Dự đoán → Tổng hợp → Hoàn tất**. Số ảnh đã đủ chưa có nghĩa báo cáo đã ghi xong. Một worker xử lý lần lượt nên các job khác có thể đang chờ. Mở **Log (200 dòng)** nếu có lỗi. Nút **Hủy** yêu cầu dừng sau ảnh đang xử lý.

### Tạo Series để theo dõi nhiều lần

Ví dụ bạn muốn so hai phiên bản của cùng một model. Dùng bộ ảnh có GT, chọn phạm vi lớp và ngưỡng trước khi tạo Series.

1. Ở ô **Series**, chọn **Chạy riêng**, mở **+ Tạo series mới**, nhập tên như `kiem-tra-thang-12` rồi bấm **Tạo series**.
2. Kiểm tra tên Series đã chọn. Chọn model phiên bản đầu, để **Slot khi chạy 1 model** là A rồi bấm **Chạy benchmark**. Tạo Series và chạy job là hai thao tác riêng.
3. Lần sau mở **Benchmark mới**, chọn lại Series đó, chọn model phiên bản sau vào cùng vị trí A. Nếu chạy nhiều model, giữ thứ tự tương ứng giữa các lần. Muốn đổi bộ ảnh, GT hoặc phạm vi lớp, hãy tạo Series khác.
4. Vào **Báo cáo → Series** để xem thay đổi từng lượt và tải CSV.

## Duyệt nhãn

1. Chọn model và ID lượt đã hoàn tất. Chọn đúng ảnh theo tên. **Xem dự đoán** hiển thị ảnh được vẽ sẵn. Để sửa phải chuyển sang **Chỉnh nhãn**.
2. Bật **GT** để xem khung chuẩn nếu có. Bật **Prediction** để xem dự đoán. Tắt từng lớp hiển thị để phân biệt hai đường viền trùng nhau.
3. Chọn khung muốn sửa. Kéo thân khung để di chuyển hoặc kéo điểm điều chỉnh để đổi kích thước. Bấm **Accept** nếu giữ, **Reject** nếu loại. Khung chưa duyệt vẫn có trong file xuất.
4. Bấm **Tải YOLO .txt** cho từng ảnh. Mở file kiểm tra số dòng. Ảnh không có khung giữ lại có thể có file rỗng hợp lệ. Nếu màn hình báo lỗi tải nhãn, bấm **Thử lại** trước khi kết luận là ảnh rỗng.
5. Dùng danh sách ảnh và phân trang để tiếp tục. **Xuất file trước khi đổi job, tải lại hoặc rời trang** vì chỉnh sửa đang ở phiên làm việc. Giữ file xuất riêng với bộ GT gốc.

## Báo cáo

### So sánh các job đã chạy

1. Chọn **Lịch sử job**. Lọc theo trạng thái, tên model hoặc ID Series. Bấm **Xoá lọc** nếu thiếu kết quả. Dùng **Sửa ghi chú** để lưu mục đích thử, chẳng hạn “bản tháng 12, ngưỡng 0.25”.
2. Đánh dấu ít nhất hai job đã hoàn tất trên cùng dữ liệu, phạm vi lớp và ngưỡng. Nếu hệ thống báo không tương thích, kiểm tra lại cấu hình thay vì gộp các lần chạy khác điều kiện.
3. Chọn **Model làm mốc**. Đổi mốc chỉ tính lại so sánh từ kết quả đã lưu. Muốn thử ngưỡng khác cần chạy job mới.

| Câu hỏi | Xem chỉ số nào? |
|---|---|
| Trong số khung đã vẽ, bao nhiêu đúng? | Precision. Thấp thì kiểm tra báo dư hoặc sai lớp. |
| Trong số đối tượng thật, tìm được bao nhiêu? | Recall. Thấp thì xem các ảnh bị bỏ sót. |
| Chất lượng phát hiện tổng thể ra sao? | mAP. Xem cùng phạm vi lớp và bộ dữ liệu. Một ma trận ở một ngưỡng không giải thích hết mAP. |
| Có thể phải sửa bao nhiêu? | Xem nhầm lớp, lệch khung, báo dư và bỏ sót. Đây là ước tính thao tác, không phải thời gian thực tế. |
| Vì sao không có FPS? | ZIP và API không cung cấp thời gian suy luận riêng. Job API và Docker mới có Request mean, Request P95 và Request FPS trong Latency · FPS và CSV. Chúng gồm cả mã hóa ảnh và truyền dữ liệu. |

4. Mở **Vì sao kết quả khác nhau?**. Đọc ma trận theo hàng GT, cột dự đoán. Một khung lệch có thể xuất hiện ở hai ô nền. Dùng tổng thao tác hệ thống đã tính để tránh đếm đôi.
5. Nếu máy chủ hỗ trợ, bấm **Phân tích với AI**. Đối chiếu giả thuyết với ảnh trong **Duyệt nhãn** trước khi kết luận. Nếu AI không khả dụng, bảng số liệu vẫn dùng được.

### Đọc các tab kết quả

| Tab | Dùng khi cần |
|---|---|
| Label Corrections | Ước tính số lần đổi lớp, sửa khung, xóa hoặc thêm nhãn |
| Confusion Matrix | Xem lỗi theo lớp. Hàng là nhãn chuẩn, cột là dự đoán |
| Per-Class Metrics | So sánh AP, Precision và Recall của từng lớp có dữ liệu |
| Run Details | Xem thiết bị, số ảnh đã xử lý và cảnh báo |

Mở **Vì sao kết quả khác nhau? → Chi tiết lỗi và ma trận** để đối chiếu số liệu. Dấu + và − biểu thị thay đổi so với mốc. Màu xanh là cải thiện, đỏ là kém đi. Ví dụ ít lỗi hơn và mAP cao hơn đều là cải thiện.

<a id="csv"></a>
### Tải CSV để mở trong Excel

- **Báo cáo → Lịch sử job → Tải CSV trang này** xuất cả trang sau khi lọc. Việc đánh dấu job chỉ dùng để so sánh.
- **Kết quả benchmark hoặc so sánh → Tải CSV tất cả chỉ số** xuất tất cả tab của các job đang xem. Chọn model làm mốc trước khi tải để lấy chênh lệch tương ứng. Ô trống biểu thị thiếu dữ liệu.
- **Duyệt nhãn → Tải CSV ảnh này** xuất khung của ảnh hiện tại, tọa độ YOLO chuẩn hóa và trạng thái duyệt, kể cả khung đã từ chối. Để lấy nhãn dùng tiếp, chọn **Tải YOLO .txt**.

Nếu Excel gom các cột vào một ô, chọn **Data → From Text/CSV**, chọn UTF-8 và dấu phẩy làm dấu phân cách.

### Tải CSV theo Series

Mở **Báo cáo → Series**, chọn tên Series. Chọn `first` để so với lượt đầu hoặc `previous` để so với lượt ngay trước. Để trống danh sách lượt để xem toàn bộ hoặc nhập `1,2`. Đọc cùng slot A với A, B với B. Bấm **Tải CSV** và mở file trong thư mục tải xuống. Nếu trước đây chỉ chọn **Chạy riêng**, hãy xem **Lịch sử job**.

## Tổng quan và Nhật ký

- **Tổng quan** — chọn lượt đã hoàn tất trong **Kết quả mô hình**. Dùng mũi tên để chuyển ảnh, bấm **Duyệt nhãn** để sửa hoặc **Chi tiết** để xem nhóm job. **Xem tất cả** mở lịch sử đầy đủ.
- **Giao diện** — bấm biểu tượng bảng màu trên thanh trên cùng để đổi Sáng/Tối và chọn màu. Dùng **Vị trí thanh điều hướng** để chuyển menu sang trái, phải, trên hoặc dưới. Biểu tượng chuông mở cài đặt thông báo.
- **Kết nối** — nếu thấy **Sandbox ngoại tuyến**, website chưa kết nối được worker xử lý ảnh. Ghi lại thời điểm và báo người vận hành. Trạng thái **Đã kết nối** không đảm bảo từng API, Image Manager và Qwen đều đang chạy.
- **Nhật ký** — với job lỗi, xem **Log (200 dòng)** trong Benchmark trước. Nếu được phép đọc nhật ký hệ thống, chọn file log, mức, nguồn, nhập ID job vào **Từ khóa** rồi bấm **Tìm log**. Dùng **Làm mới** để xem dòng mới hoặc **Xóa bộ lọc** để tìm rộng hơn. Nếu gặp `local_only` trên web công khai, gửi ID job, thời điểm và thông báo lỗi đã che thông tin riêng cho người vận hành.

## Dành cho người vận hành

**Giới hạn của bản hiện tại** — giao diện có thể được mở qua một địa chỉ web, nhưng M25 chưa có cơ chế tự cấp quyền Docker hay đăng ký API theo từng tài khoản. Các khóa người gửi và người duyệt dùng chung theo cấu hình hệ thống. Không công bố các khóa này hoặc khóa manager cho khách truy cập. Nếu không có cơ chế kiểm soát người dùng phù hợp, giữ luồng Docker trong môi trường nội bộ. Website công khai có thể cung cấp bài ZIP mà không bật Image Manager.

| Việc cần làm | Cấu hình phía máy chủ |
|---|---|
| Thêm Custom API | Cấu hình M25_APPROVED_APIS trên backend theo [hướng dẫn](RUNNERS.md) rồi khởi động lại backend, hoặc đặt file .api như trước. Với Compose, thư mục trên host là `<M25_DATA>/models`. Dùng HTTPS cho dịch vụ ngoài loopback. Nếu có token, đặt M25_API_TOKENS cho từng worker. Kiểm tra từ worker vì 127.0.0.1 trong container trỏ vào chính nó. Xem [hợp đồng API](RUNNERS.md). |
| Bật Docker Images | Compose mặc định không có manager. [Cấu hình dynamic](../compose.dynamic.yaml) tự đặt M25_IMAGE_SIMULATION=1 cho backend, sandbox và manager. Khi chạy trực tiếp, người vận hành đặt biến cho ba dịch vụ. Với giá trị 0, các kiểm tra phía dịch vụ từ chối luồng này. |
| Phân biệt hai chế độ | Khi chạy trực tiếp và không đặt M25_FIXTURE_IMAGE, manager dùng mẫu Python. Với Docker, ghim Image ID nội bộ đầy đủ trong M25_FIXTURE_IMAGE. Overlay dynamic yêu cầu ID này. Kiểm tra /health của manager trả mode docker. Không thực thi TAR tải lên. |
| Giữ đúng quyền | Backend phân biệt khóa gửi và duyệt. Khóa manager chỉ dùng giữa các dịch vụ. Manager trong Compose dynamic gắn Docker socket. Không mở trực tiếp manager hoặc socket ra Internet. |

[Thực hành local trên Windows](THUC_HANH_LOCAL.md) · [Cài đặt M25](README.md) · [Vòng đời mẫu Docker](DYNAMIC_CONTAINER.md) · [Kiến trúc](WORKFLOW.md)
