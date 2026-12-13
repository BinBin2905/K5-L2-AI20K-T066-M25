# M25 Prelabel Metrics · Hướng dẫn sử dụng trên web

**Chọn đường ngắn nhất**

- Đã có model và bộ ảnh? Vào [Thư viện](#thư-viện) → [Benchmark](#benchmark) → [Duyệt nhãn](#duyệt-nhãn).
- Đã có URL? Dùng [Custom API](#custom-api). Hãy lấy URL gốc được duyệt từ người vận hành. Trình duyệt không cần token dịch vụ.
- Đã có khóa người gửi? Mở [Docker Images](#docker-images). Nếu có mẫu Sẵn sàng, bỏ qua bước gửi và duyệt.
- Chỉ có file TAR? Bạn xem được kết quả kiểm tra cấu trúc. Để đánh giá dự đoán của model riêng, dùng API tương thích hoặc tải ZIP dự đoán.

M25 giúp bạn tạo khung gợi ý trên ảnh, sửa khung sai và chọn mô hình tốn ít công chỉnh sửa hơn. Nếu đã có đường dẫn tới M25, hãy mở trang đó trên trình duyệt. Bạn không cần tải mã nguồn để làm bài đầu tiên.

**Bạn đang ở đúng trang khi thấy** Tổng quan, Thư viện, Benchmark, Duyệt nhãn, Báo cáo và Nhật ký. Nếu bạn chỉ thấy vài ảnh minh họa có sẵn, đó có thể là trang demo. Hãy mở ứng dụng đầy đủ do đơn vị vận hành cung cấp.

| Bạn muốn làm gì? | Đọc phần này |
|---|---|
| Lần đầu dùng, chưa có dữ liệu | [Thử ngay với một ảnh](#thử-ngay-với-một-ảnh) |
| Tải dữ liệu riêng, chọn runner cho model | [Thư viện](#thư-viện) |
| Dùng dịch vụ dự đoán của bạn | [Custom API](#custom-api) |
| Dùng mẫu Docker hoặc gửi TAR | [Docker Images](#docker-images) |
| Chạy model, chỉnh ngưỡng hoặc tạo Series | [Benchmark](#benchmark) |
| Sửa khung và tải nhãn về | [Duyệt nhãn](#duyệt-nhãn) |
| Đọc chỉ số, so sánh và tải CSV | [Báo cáo](#báo-cáo) |
| Xem lại kết quả, chỉnh giao diện, tìm lỗi | [Tổng quan và Nhật ký](#tổng-quan-và-nhật-ký) |
| Tự vận hành M25 trên máy riêng | [Phần dành cho người vận hành](#dành-cho-người-vận-hành) |

## Thử ngay với một ảnh

**Mục tiêu** — tìm ra mô hình nào vẽ thừa một khung, xóa khung đó và tải nhãn đúng về máy. Bài này dùng hai kết quả dự đoán có sẵn. Không cần GPU, Docker, API hay khóa truy cập.

### Bước 1. Lấy dữ liệu mẫu

Tải [m25-practice.zip](demo/m25-practice.zip). Trên Windows, nhấp chuột phải → **Extract All / Giải nén tất cả**. Chỉ giải nén **một lần**. Giữ nguyên bốn ZIP bên trong.

| File | Nội dung | Dùng ở đâu |
|---|---|---|
| `sample.png` | Hình chữ nhật xanh trên nền trắng | Mở để xem hoặc thử Bruno |
| `images.zip` | Một ảnh sample.png | Ô **Ảnh ZIP** |
| `gt.zip` | Một khung đúng do người làm bài quy định, gọi là GT | Ô **GT ZIP** |
| `model-a.zip` | Dự đoán A, một khung đúng | Tab **Mô hình** |
| `model-b.zip` | Dự đoán B, thêm một khung nhỏ sai ở góc trái trên | Tab **Mô hình** |

Không tải nguyên m25-practice.zip vào M25. Nếu nhiều người dùng chung máy chủ và hai model mẫu đã có, dùng lại bản có sẵn sau khi xác nhận đúng bộ ví dụ. Không xóa dữ liệu của người khác.

### Bước 2. Tải ảnh cùng đáp án

1. Mở **Thư viện → Ảnh và nhãn**. Bật **Kèm GT** để hiện hai ô chọn tệp.
2. Chọn định dạng **yolo**. Tại **Ảnh ZIP** chọn `images.zip`. Tại **GT ZIP** chọn `gt.zip`.
3. Bấm **Tải lên**, đợi thông báo thành công. Ghi lại ID bộ ảnh. Bấm ID trong bảng **Bộ ảnh** để xem **Chi tiết dữ liệu** và tìm `sample.png`.

**Kiểm tra** — bộ ảnh có một ảnh và đã liên kết nhãn. Nếu thấy “Chưa liên kết”, hãy kiểm tra lại cặp file trước khi chạy.

### Bước 3. Tải hai kết quả dự đoán

1. Vẫn trong **Thư viện**, chọn tab **Mô hình**. Bỏ trống tên hiển thị.
2. Bấm **Chọn tệp**, chọn `model-a.zip`, bấm **Tải lên**. Đợi tên xuất hiện trong bảng.
3. Lặp lại với `model-b.zip`. Bạn cần thấy hai mục model-a và model-b.

### Bước 4. Chạy và đọc kết quả

1. Bấm **Benchmark mới**. Trong **Cấu hình**, bấm thẻ bộ ảnh vừa tải có dòng **1 ảnh · Có GT**. Nếu có nhiều bộ, đối chiếu ID ở bước 2.
2. Để trống **Lớp cần đánh giá**. Đánh dấu model-a trước, rồi model-b. Kiểm tra cả hai ô **Runner** đều là **Nhập dự đoán · YOLO / COCO / M25**.
3. Trong **Đối chiếu lớp**, kiểm tra lớp `rectangle` khớp với `rectangle` ID 0 ở cả hai model. Giữ ngưỡng mặc định và **Chạy riêng**. Ô **Thiết bị** bị khóa là bình thường với ZIP.
4. Bấm **Chạy benchmark**. Mỗi model tạo một job, tức một lần xử lý bộ ảnh. Đợi cả hai **Hoàn tất**, kể cả giai đoạn **Tổng hợp**.
5. Mở **Báo cáo → Lịch sử job**. Đánh dấu hai dòng vừa chạy ở bảng dưới, chọn **Model làm mốc** là model-a. Đối chiếu với bảng sau.

| Kết quả mẫu | Khung đúng | Báo dư | Precision | Recall | mAP | Số lần sửa ước tính |
|---|---:|---:|---:|---:|---:|---:|
| model-a | 1 | 0 | 100% | 100% | 1,00 | 0 |
| model-b | 1 | 1 | 50% | 100% | 1,00 | 1 |

Cả hai đều tìm thấy hình chữ nhật. B còn báo dư một khung có điểm thấp hơn khung đúng. Trong ví dụ này mAP bằng nhau, nhưng nếu chọn B bạn phải bỏ thêm một khung.

### Bước 5. Tự sửa một lỗi

Vào **Duyệt nhãn**, chọn lượt model-b vừa chạy và ảnh sample.png. Bấm **Chỉnh nhãn**. Tắt **GT** nếu các đường viền chồng nhau. Chọn khung nhỏ ở góc trái trên và bấm **Reject**. Giữ khung lớn bao quanh hình xanh. Bấm **Tải YOLO .txt**, mở bằng Notepad.

File đúng chỉ còn một dòng tương đương `0 0.5 0.5 0.8 0.6`. Số 0 là lớp rectangle, hai số 0.5 đặt tâm ở giữa ảnh, hai số cuối là chiều rộng và chiều cao theo tỷ lệ ảnh. Báo cáo gốc vẫn ghi một lỗi của B vì đó là kết quả trước khi sửa.

## Thư viện

### Tải ảnh và nhãn của bạn

| Tình huống | Thao tác trong **Ảnh và nhãn** |
|---|---|
| Chưa có nhãn, muốn tạo nhãn nháp | Tắt **Kèm GT**, chọn **Loại → Ảnh**. Chọn tệp, thư mục hoặc ZIP, bấm **Tải lên**. Bạn vẫn có thể duyệt và xuất nhãn. |
| Có cả ảnh và GT | Bật **Kèm GT**, chọn hai ZIP riêng như bài mẫu. Chọn đúng định dạng nhãn trước khi tải. |
| Đã tải ảnh và muốn thêm GT | Tắt **Kèm GT**, chọn **Nhãn chuẩn**, chọn bộ ảnh ở **Images đã upload**, chọn định dạng và file GT rồi bấm **Tải lên**. |
| Ảnh đã nằm trên máy chủ | Chỉ dùng **Nhập từ đường dẫn** khi quản trị viên đã cho phép thư mục đó. Đường dẫn trên máy cá nhân của bạn thường không tồn tại trên máy chủ. Nếu bị từ chối, dùng **Chọn tệp**. |

Với YOLO, ảnh `cam/a.jpg` đi với `cam/a.txt` trong ZIP nhãn. Đặt `classes.txt` ở gốc ZIP nhãn. Mỗi dòng là một tên lớp theo thứ tự ID từ 0. Giữ nguyên tên, chữ hoa, chữ thường và thư mục con. Nhãn chuẩn có 5 số mỗi khung, ZIP dự đoán có thêm số thứ 6 là điểm tin cậy. Có thể mở các ZIP mẫu để đối chiếu.

Nếu nguồn là COCO, VOC, Supervisely hoặc Dataset Ninja, chọn đúng mục tương ứng. Với hai định dạng cuối, kiểm tra lựa chọn hình học khi biểu mẫu hiện ra. Sau khi chuyển đổi, mở **Chi tiết dữ liệu** để kiểm tra số tệp, lớp và thông báo. Giữ lại bản gốc.

### Tải model và chọn runner

Runner là cách M25 đọc file hoặc gọi dịch vụ. Giao diện chọn runner trong **Benchmark** sau khi bạn đánh dấu model. Không thể xác định mọi kiến trúc chỉ bằng đuôi .pt.

| Bạn có | Chọn ở đâu | Runner cần thấy |
|---|---|---|
| YOLO hoặc RT-DETR .pt | Mô hình | Ultralytics · YOLO / RT-DETR. Giữ `rtdetr` trong tên file RT-DETR. |
| YOLO26 .onnx FP32 raw, batch 1, cố định 640 × 640 | Mô hình | ONNX Runtime · YOLO26 |
| Faster R-CNN ResNet50 FPN v1 .pt | Mô hình | Torchvision · Faster R-CNN |
| TorchScript .pt, đầu ra N × 6 sau lọc trùng | Mô hình | Custom · TorchScript Nx6 |
| ZIP dự đoán YOLO, COCO hoặc M25 | Mô hình | Nhập dự đoán · YOLO / COCO / M25 |
| Dịch vụ HTTP đã đăng ký | Chọn tên dịch vụ ở Benchmark | API model bên ngoài |
| Mẫu Docker **Sẵn sàng** | Chọn tên mẫu ở Benchmark | API model bên ngoài, cần khóa người gửi |

Trong **Thư viện → Mô hình** hoặc **Benchmark → + Tải mô hình lên**, chọn từng file tin cậy, nhập tên hiển thị nếu cần và bấm **Tải lên**. Giới hạn mặc định là 1 GiB cho checkpoint và 32 MiB cho ZIP dự đoán. ZIP phải có đủ mục tương ứng với ảnh, kể cả ảnh không có dự đoán. Nếu trùng tên, đổi tên file trên máy hoặc dùng lại đúng bản cũ. Đổi tên hiển thị không đổi tên file.

Khi mới thử một checkpoint, chọn vài ảnh và một model trước. Nếu không đọc được lớp, hỏi người xuất model về kiến trúc và xem [quy cách từng runner](RUNNERS.md). Không thử chạy file lạ trên máy chủ dùng chung.

## Custom API

### Tôi có thể dán URL vào M25 ở đâu?

Mở **Thư viện → Custom API** hoặc **Thư viện → Mô hình → + Thêm Custom API**. Dán URL gốc đã được duyệt vào ô URL. Không nhập token, mật khẩu hoặc đuôi /predict. Bấm **Kiểm tra và thêm**. Nếu /health và /classes hợp lệ, M25 lưu API vào thư viện dùng chung và hiển thị tên cùng danh sách lớp. Bạn không cần tạo file .api trên máy cá nhân khi dùng website của người khác.

- **Đã thấy tên API trong Benchmark** — đi thẳng đến bước 3.
- **Bạn có một URL dự đoán riêng** — thử bước 2 rồi gửi yêu cầu đăng ký ở bước 3.
- **Bạn chưa có API và chỉ muốn hiểu một ảnh được gửi đi thế nào** — làm bước 1. Chỉ cần Bruno, trình duyệt và sample.png trong bộ mẫu.

### 1. Dùng Bruno gửi ảnh đến Webhook.site

Hãy hình dung Bruno là bên gửi thư và Webhook.site là hộp thư để bạn mở ra xem. Bước này chạy độc lập với M25. Dịch vụ nhận có thể lưu nội dung gửi đến, vì vậy chỉ dùng ảnh mẫu. Không gửi ảnh khách hàng, token, cookie, khóa Docker hoặc URL riêng của tổ chức.

1. Mở [Webhook.site](https://webhook.site/) trong trình duyệt. Tìm **Your unique URL** và sao chép địa chỉ dạng `https://webhook.site/…`. Giữ tab mở. Không sao chép địa chỉ trang quản lý có ký tự `#`.
2. Mở [Bruno](https://www.usebruno.com/downloads). Chọn **Create Collection**, đặt tên `Thu M25`, chọn thư mục lưu trên máy rồi tạo collection. Đây là thư mục lưu các lần thử.
3. Trong collection, tạo **New Request** loại HTTP, đặt tên `Gui anh mau`. Chọn phương thức **POST**, dán nguyên URL vừa sao chép vào ô địa chỉ. Để xác thực ở **No Auth**.
4. Mở **Body**, chọn **Multipart Form** và thêm ba dòng sau. Chọn loại **File** cho dòng đầu tiên để hiện nút chọn tệp. Để Bruno tự tạo Content-Type.

| Tên trường | Kiểu | Giá trị |
|---|---|---|
| `image` | File | Chọn **sample.png** đã giải nén, không gửi images.zip |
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

### Tôi dùng website công khai, lấy quyền ở đâu?

**Bạn không phải clone dự án hoặc sửa .env.** Mở **Thư viện → Docker Images** và đối chiếu tình huống của bạn.

| Điều bạn thấy hoặc muốn làm | Việc tiếp theo |
|---|---|
| Trang yêu cầu khóa | Xin quyền người gửi từ đơn vị vận hành. Giao diện hiện chưa có nút tự cấp quyền. |
| Nhãn **Chưa bật** hoặc **Không kết nối được** | Nhờ người vận hành kiểm tra máy chủ. Cài Docker trên máy cá nhân không thay đổi website đang mở. |
| Đã được cấp khóa người gửi và mẫu đã sẵn sàng | Chuyển đến bước 3. Không cần gửi lại mẫu. |
| Bạn có file .tar của model riêng | Xem mục gửi TAR. Website hiện chỉ kiểm tra cấu trúc file này. |
| Muốn chạy chính model trong image riêng | Nếu đã có dịch vụ dự đoán tương thích, dùng [Custom API](#custom-api). Nếu có thể xuất dự đoán sẵn, dùng ZIP như bài đầu. |

Mẫu lời nhắn khi bạn chưa có quyền.

> Tôi muốn thử Docker Images trên trang M25 của đơn vị. Máy chủ đã bật Image Manager chưa? Nếu có, xin cho biết mẫu nào được phép dùng và cách nhận quyền người gửi qua kênh riêng. Nếu chưa hỗ trợ, tôi sẽ dùng ZIP dự đoán.

**Nếu bạn tự vận hành trên Windows**, xem [lệnh mở hệ thống và lấy khóa gửi, duyệt](WORKFLOW.md). Khóa người duyệt không thay thế khóa người gửi khi chạy job.

**Vì sao có tên M25_IMAGE_SIMULATION?** Đây là công tắc của máy chủ cho cả luồng Image Manager. Giá trị 1 cho phép backend, worker và manager phối hợp. Nó không cấp quyền cho người dùng và cũng chưa cho biết mẫu chạy trong Docker thật hay bằng Python. Trên web, hãy xem nhãn **Docker · mạng tắt** hoặc **Mẫu mô phỏng** trong lịch sử. Quyền truy cập được kiểm tra riêng bằng khóa.

### 1. Người gửi yêu cầu kiểm thử mẫu

1. Vào **Thư viện → Docker Images**. Dán khóa người gửi được cấp vào ô **Khóa người gửi hoặc người duyệt**, bấm **Mở danh sách**. Kiểm tra đúng vai trò **Người gửi**.
2. Ở **Nguồn**, chọn **Mẫu M25 · person**. Nhập tên dễ nhận biết như `person-demo` và phiên bản `v1`. Đây là tên của lượt đăng ký mẫu có sẵn trên máy chủ. Nhập tên một image trên Docker Hub không làm máy chủ tải image đó.
3. Bấm **Kiểm thử mẫu**. Xem **Lịch sử kiểm tra → Làm mới**. Khi thấy **Chờ duyệt**, gửi tên và phiên bản cho người duyệt. Không gửi khóa của bạn.
4. Nếu thấy **Lỗi**, mở **Báo cáo kiểm tra** và ghi lại lý do. Nếu tên và phiên bản đã tồn tại, xem lại mục cũ trước khi tạo phiên bản khác.

### 2. Người duyệt kiểm tra

Nếu chỉ có quyền gửi, bỏ qua bước này và chờ trạng thái **Sẵn sàng**. Người duyệt mở danh sách bằng khóa duyệt riêng, kiểm tra đúng tên, phiên bản, lớp `person`, báo cáo và Image ID hoặc mã mẫu đã được đơn vị xác nhận. Chỉ bấm **Duyệt mẫu** khi thông tin khớp. Nếu không khớp, không duyệt. **Thu hồi** mẫu đang dùng có thể dừng các job liên quan.

### 3. Người gửi chạy mẫu

1. Khi thấy **Sẵn sàng**, bấm **Mở Benchmark**. Mẫu đã được chọn sẵn. Kiểm tra tên, sau đó chọn bộ ảnh thử. Không phải tạo file .api.
2. Kiểm tra runner **API model bên ngoài**. M25 dùng cùng cách nhận khung qua HTTP cho mẫu nội bộ. Với ảnh chưa có GT, để trống lớp. Nếu GT có nhiều lớp và có person, nhập `person` vào **Lớp cần đánh giá** rồi nhấn Enter. GT của bài hình chữ nhật chỉ có rectangle, vì vậy không dùng GT đó để chấm mẫu person.
3. Dán **khóa người gửi** vào ô **Khóa người gửi · chạy mẫu nội bộ**. Bấm **Chạy benchmark**, kiểm tra đúng bộ ảnh và xác nhận. Đợi hoàn tất, mở **Duyệt nhãn dự đoán**.
4. Để thử nhanh, tải riêng `sample.png` ở tab **Ảnh và nhãn**, tắt Kèm GT. Ở ngưỡng xuất 0.25, mẫu nội bộ dự kiến vẽ một khung person trên ảnh có điểm sáng. Đây là kết quả cố định để thử đường truyền, không phải khả năng nhận diện người thật.

### 4. Gửi TAR để đọc báo cáo

Tại **Docker Images**, dùng khóa người gửi → **Nguồn → Tệp TAR · chỉ kiểm tra**. Điền tên và phiên bản. Chọn TAR không nén chứa một image Linux AMD64 hoặc ARM64, tối đa 16 MiB. Bấm **Gửi vào khu cách ly** rồi mở **Lịch sử kiểm tra → Báo cáo kiểm tra**.

- **Cách ly** kèm thông tin kiến trúc và số lớp lưu trữ là kết quả kiểm tra cấu trúc. File vẫn chưa được quét bảo mật hay cấp phép chạy.
- **Từ chối** nghĩa là file không được tiếp nhận. Xem lý do trong báo cáo, kiểm tra định dạng, kích thước và nội dung.
- Không có bước bấm **Duyệt mẫu** cho TAR. Đổi tên, đổi phiên bản hay bật công tắc trên máy chủ cũng không biến TAR thành model chạy được.

## Benchmark

### Cấu hình một lần chạy

1. Từ **Thư viện → Benchmark mới**, chọn bộ ảnh. Nếu có hơn bốn bộ, tìm trong **Tất cả bộ ảnh**. Kiểm tra dòng GT trước khi chạy. **Chưa có GT** vẫn dùng được để tạo nhãn, nhưng không có mAP.
2. Chọn 1–8 model. Chữ A đến H biểu thị vị trí theo thứ tự chọn. Khi thử lần đầu, chỉ chọn một model và vài ảnh. Đọc mô tả runner dưới mỗi model.
3. Trong **Lớp cần đánh giá**, để trống nếu giữ tất cả hoặc nhập từng tên lớp rồi nhấn Enter. Trong **Đối chiếu lớp**, điền các dòng chưa khớp. Ví dụ person ở GT là ID 4 còn model là ID 0, chọn person 0 ở dòng GT 4. Nhãn xuất dùng ID 4. Không ghép hai lớp GT vào cùng một ID model. Bỏ qua một lớp sẽ loại lớp đó cho mọi model trong lượt chạy.
4. Giữ mặc định cho lần đầu. Khi thay đổi, chỉ đổi một thông số mỗi lần để biết điều gì tạo ra khác biệt.

| Ô trên màn hình | Cách hiểu và thao tác |
|---|---|
| Ngưỡng xuất nhãn | Bắt đầu ở 0.25. Tăng nếu có nhiều khung yếu, sau đó kiểm tra có bỏ mất vật thể thật không. |
| Ngưỡng đánh giá | Mặc định 0.001. Phải nhỏ hơn hoặc bằng ngưỡng xuất. Hạ ngưỡng không khôi phục khung mà nguồn đã bỏ. |
| IoU lọc trùng | Mức chồng lấp dùng để lọc các khung trùng ở runner có hỗ trợ. Giữ 0.7 khi chưa rõ. |
| IoU sửa nhãn | Mức chồng khớp với GT dùng khi đánh giá khung cần sửa. Bắt đầu ở 0.5. |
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
| Vì sao không có FPS? | M25 không đo tốc độ suy luận gốc cho ZIP hoặc API. Thời gian HTTP còn gồm truyền dữ liệu. |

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
