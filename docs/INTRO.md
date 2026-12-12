# M25 · Hướng dẫn sản phẩm

[Bản PDF có hình minh họa](../landing/M25.pdf) · [Đọc trên web](http://127.0.0.1:4100/guide.html) · [Xem video](../landing/intro.mp4)

## 1. M25 giúp bạn làm gì?

Bạn có một thư mục ảnh đường phố và cần đánh dấu từng người, ô tô và xe buýt để huấn luyện mô hình nhận diện. Với mỗi đối tượng, bạn cần trả lời hai câu hỏi. Đó là gì? Nó nằm ở đâu trong ảnh?

M25 dùng mô hình bạn chọn để vẽ khung chữ nhật quanh các đối tượng và gợi ý tên lớp. Bản nháp này gọi là nhãn dự đoán (pre-label). Bạn xem lại khung, sửa vị trí, loại khung thừa và tải nhãn YOLO cho ảnh đang duyệt.

![Ảnh đường phố dùng trong ví dụ](../landing/31.jpg)

### Ai sử dụng M25?

| Người dùng | Việc cần làm | Kết quả nhận được |
| --- | --- | --- |
| Người gán nhãn | Mở ảnh, kiểm tra vị trí và kích thước khung | File nhãn theo từng ảnh |
| Người kiểm tra chất lượng | Đối chiếu dự đoán với nhãn đã duyệt | Biết lớp nào dễ nhầm và ảnh nào cần kiểm tra |
| Kỹ sư thị giác máy tính | Chạy hai mô hình trên cùng dữ liệu | Báo cáo để cân nhắc chất lượng và tốc độ |

> Bạn chỉ cần ảnh và một mô hình tương thích để tạo bản nháp. Muốn biết mô hình làm đúng bao nhiêu, bạn cần thêm bộ nhãn chuẩn đã kiểm tra.

## 2. Bạn đang có dữ liệu gì?

### Trường hợp A · Chỉ có ảnh chưa gán nhãn

Ví dụ, bạn nhận 500 ảnh mới từ camera hành trình. Mục tiêu là tạo khung ban đầu để người gán nhãn có thể bắt đầu duyệt.

1. Trong Library, tải bộ ảnh lên. Giữ tùy chọn Kèm GT ở trạng thái tắt. Chọn một mô hình đã có hoặc tải trọng số từ nguồn tin cậy.
2. Trong Benchmark, chọn bộ ảnh và một mô hình. Chọn cách chạy phù hợp ở mục Runner rồi bấm Chạy.
3. Khi job hoàn tất, mở Workspace. Kiểm tra nhãn theo danh sách lớp của mô hình. Xuất file sau khi sửa từng ảnh.

Bạn có thể xem số khung và tốc độ xử lý. M25 chưa có đáp án để xác định khung đúng hoặc sai, nên không có mAP. Ô trống ở đây không có nghĩa là mô hình đạt 0 điểm.

### Trường hợp B · Đã có ảnh và nhãn chuẩn

Ground truth (GT) là bộ nhãn đã được kiểm tra và dùng làm đáp án. Trong Library, bật Kèm GT để gửi hai file ZIP, hoặc tải GT riêng và chọn bộ ảnh đã có để liên kết. Ví dụ tối giản với định dạng YOLO:

| images.zip | gt.zip | Mối liên hệ |
| --- | --- | --- |
| street_01.jpg | street_01.txt | Khung của ảnh thứ nhất |
| street_02.jpg | street_02.txt | Khung của ảnh thứ hai |
| — | classes.txt | Tên lớp theo thứ tự ID từ 0 |

Mở Benchmark và chọn ảnh. Kiểm tra GT tự điền có đúng bộ nhãn bạn vừa tải hay không. Tiếp theo, xác nhận tên lớp trước khi chạy.

> Nếu chỉ một phần dữ liệu đã được duyệt, hãy dùng phần đó để so sánh mô hình. Sau khi chọn được mô hình, chạy tạo nhãn cho phần ảnh còn lại. Đừng dùng chính dự đoán chưa kiểm tra làm đáp án.

## 3. Chọn mô hình và ghép lớp

### Cùng là file .pt, tại sao phải chọn runner?

Runner là phần mềm nạp mô hình, chuẩn bị ảnh và đọc kết quả. Đuôi file chỉ cho biết một phần thông tin. Hãy chọn theo cách mô hình được huấn luyện hoặc xuất ra.

| Bạn có gì? | Chọn runner | Cần lưu ý |
| --- | --- | --- |
| YOLO26x.pt của Ultralytics | Ultralytics | Chạy trực tiếp. Với RT-DETR, tên file cần chứa rtdetr. |
| YOLO26 detect đã xuất ONNX | ONNX Runtime | FP32 raw, 640 × 640, batch 1, end2end=False và có names. |
| Faster R-CNN ResNet50 FPN v1 | Torchvision | Cần state_dict và danh sách tên lớp, không thêm lớp nền. |
| Mô hình riêng dạng TorchScript | Custom | Cần names.json và đầu ra gồm tọa độ, điểm, ID. |

Chọn CPU nếu máy không có GPU tương thích. Khi yêu cầu CUDA, kiểm tra thiết bị thực tế trong kết quả vì một số tình huống có thể khiến job chuyển sang CPU.

### Cùng một đối tượng, hai cách đánh số

Trong bộ ảnh mẫu, lớp 0 của GT là xe đạp. Trong YOLO26x, lớp 0 lại là người. Giữ nguyên số 0 khi xuất dự đoán sẽ khiến người đọc file hiểu sai đối tượng.

| Nhãn chuẩn | Mô hình | Bạn cần làm gì? |
| --- | --- | --- |
| 4 · person | 0 · person | Tên trùng duy nhất, kiểm tra gợi ý tự động |
| 0 · bike | 1 · bicycle | Chọn thủ công sau khi xác nhận cùng ý nghĩa |
| 5 · rider | Không có lớp tương ứng | Đổi mô hình hoặc bỏ lớp khỏi cả lượt so sánh |

> Sau khi ghép, một người được xuất với ID 4. Mỗi ID mô hình chỉ ghép với một lớp GT. Bỏ một lớp sẽ thu hẹp phạm vi đánh giá của cả hai mô hình và giữ nguyên thứ tự ID trong danh sách GT.

## 4. 15 khung có đủ cho ảnh này?

Ảnh dưới đây thuộc lần chạy YOLO26x trên 5.000 ảnh. Hãy nhìn dọc hai bên đường và phía trên các xe. Một số đối tượng rất nhỏ. Nếu chỉ xem những khung AI đã vẽ, bạn có thể bỏ qua nhiều đối tượng cần gán nhãn.

[Xem hai ảnh đối chiếu trong tài liệu, trang 4](../landing/M25.pdf#page=4)

| Báo cáo của ảnh | Cách đọc |
| --- | --- |
| 27 đối tượng chuẩn | Số đối tượng cần tìm trong 8 lớp được đánh giá |
| 15 khung dự đoán | Các khung vượt ngưỡng xuất nhãn 0,25 |
| 13 khung đúng | Đúng lớp và đủ chồng khớp với khung chuẩn |
| 2 khung thừa | Kiểm tra để loại khỏi bản nháp |
| 14 đối tượng bị bỏ sót | Cần bổ sung khi hoàn thiện bộ nhãn |

### Vì sao 13 khung đúng vẫn chưa đủ?

Trong 15 khung được đề xuất, 13 khung đúng, tương đương 86,7%. Nhưng mô hình chỉ tìm đúng 13 trong số 27 đối tượng cần tìm, tương đương 48,1%. Hai tỷ lệ này lần lượt là precision và recall của riêng ảnh này.

> Thử lại trên trang giới thiệu. Chọn ảnh thứ nhất, kéo ngưỡng từ 0,85 xuống 0,25. Số khung tăng từ 6 lên 15. Thao tác này hiển thị thêm đề xuất có điểm thấp hơn. Bạn vẫn phải kiểm tra xem đề xuất nào đúng.

## 5. Một file nhãn dùng thế nào?

### Theo dõi một lượt chạy

Mỗi mô hình tạo một công việc gọi là job. Hai mô hình trong cùng lượt có hai job riêng. Với một worker mặc định, job thứ hai có thể chờ job đầu kết thúc.

| Bước trong Tiến trình | Điều đang xảy ra |
| --- | --- |
| Chờ → Chuẩn bị | Worker nhận job, nạp mô hình và kiểm tra dữ liệu. |
| Dự đoán | M25 xử lý từng ảnh, tạo khung và ảnh xem trước. |
| Tổng hợp | Số ảnh có thể đã đạt 100%. M25 còn phải tính chỉ số và ghi báo cáo. |
| Hoàn tất | Có thể mở kết quả. Kiểm tra số ảnh lỗi và thiếu GT trước khi kết luận. |

### Duyệt ảnh trong Workspace

1. Chọn job và ảnh. Xem tên lớp cùng điểm tin cậy. Điểm cao cho biết mô hình tự tin, không bảo đảm khung chính xác.
2. Mở Chỉnh nhãn. Kéo khung để di chuyển, kéo cạnh hoặc góc để đổi kích thước, loại khung thừa. Xem cả vùng chưa được đánh dấu.
3. Bấm Tải YOLO .txt trước khi đổi ảnh. Giữ file cùng tên gốc với ảnh và lưu kèm danh sách lớp đúng thứ tự. Bổ sung các đối tượng thiếu bằng công cụ gán nhãn của nhóm nếu cần.

### Giải mã một dòng đầu ra

`1 0.658882 0.290775 0.144445 0.290643`

Đây là dòng đầu tiên của file dự đoán cho ảnh ở trang trước. Số 1 là ID xe buýt trong danh sách GT của bộ ảnh này. Bốn số tiếp theo lần lượt là tâm ngang, tâm dọc, chiều rộng và chiều cao, tính theo tỷ lệ kích thước ảnh. Khung chiếm khoảng 14,4% chiều rộng và 29,1% chiều cao.

> Nút tải trên landing page dùng ID lớp COCO của mô hình. File trong lượt chạy có GT đã được chuyển về ID lớp của bộ dữ liệu. Đừng trộn hai bộ file nếu chưa đối chiếu classes.txt.

## 6. Chọn mô hình theo công việc

Trong Reports, chọn hai job chạy trên cùng ảnh, GT, phạm vi lớp và ngưỡng. Khi theo dõi nhiều phiên bản, giữ cùng vai trò cho vị trí A và B giữa các lượt. Ví dụ, A là mô hình hiện dùng và B là mô hình mới.

### Bạn muốn giảm loại lỗi nào?

| Câu hỏi | Xem chỉ số | Cách quyết định |
| --- | --- | --- |
| Người duyệt mất công xóa khung thừa? | Precision | Ưu tiên tỷ lệ khung đúng cao và kiểm tra số khung cần xóa. |
| Đối tượng nhỏ thường biến mất? | Recall theo lớp | Xem tỷ lệ tìm đúng từng lớp, đặc biệt ở ảnh xa hoặc tối. |
| Khung hay bị lệch? | IoU và mAP | IoU đo vùng giao chia cho vùng hợp của hai khung. mAP 50–95 tổng hợp chất lượng qua nhiều mức IoU và nhiều lớp. |
| Phải xử lý nhiều ảnh? | Độ trễ và P95 | P95 là mốc mà khoảng 95% mẫu có thời gian dự đoán không vượt quá. So trên cùng thiết bị. |

### Đừng chỉ nhìn một điểm tổng hợp

Giả sử ảnh chuẩn có 100 đối tượng. Mô hình A đề xuất 80 khung, đúng 72. Mô hình B đề xuất 110 khung, đúng 88. Đây là ví dụ tính toán để giải thích cách chọn.

| Mô hình | Precision | Recall | Công việc còn lại |
| --- | --- | --- | --- |
| A | 90% | 72% | 8 đề xuất sai, 28 đối tượng chưa tìm đúng |
| B | 80% | 88% | 22 đề xuất sai, 12 đối tượng chưa tìm đúng |

Nếu việc tự tìm và vẽ thêm một đối tượng tốn công hơn xóa khung thừa, hãy thử B trước. Nếu mọi báo nhầm đều cần kiểm tra kỹ, hãy thử A. Đo thời gian duyệt thực tế trên cùng tập ảnh trước khi triển khai.

> Ngưỡng tin cậy lọc đề xuất được xuất. Ngưỡng IoU đánh giá mức chồng khớp với nhãn chuẩn. Thay đổi một ngưỡng mỗi lần để hiểu vì sao kết quả khác nhau.

## 7. 5.000 ảnh còn bao nhiêu việc?

Lượt chạy 7bb4898039c2 dùng YOLO26x.pt trên RTX 3050 Laptop, CUDA. M25 xử lý đủ 5.000 ảnh, không có ảnh lỗi hoặc thiếu GT. Ngưỡng xuất nhãn là 0,25 và ngưỡng IoU để đếm khung đúng là 0,5.

Trong 10 lớp GT, nhóm chọn 8 lớp gồm xe đạp, xe buýt, ô tô, xe máy, người, đèn giao thông, tàu hỏa và xe tải. Hai lớp rider và traffic sign không có lớp COCO tương ứng trực tiếp nên được loại khỏi lượt này.

| Kết quả | Ý nghĩa |
| --- | --- |
| 75.624 đối tượng chuẩn | Tổng số đối tượng thuộc 8 lớp được chọn |
| 46.462 khung dự đoán | Trong đó 37.043 khung đúng |
| Precision 79,73% | Khoảng 80 trong 100 khung đề xuất là đúng |
| Recall 48,98% | Khoảng 49 trong 100 đối tượng chuẩn được tìm đúng |
| mAP 50–95 đạt 25,54% | Điểm đánh giá tổng hợp trên nhiều mức chồng khớp |

### Việc gì tiêu tốn công duyệt?

- 33.915 · Bổ sung đối tượng
- 4.753 · Xóa khung thừa
- 3.588 · Sửa vị trí khung
- 1.078 · Sửa tên lớp

M25 ước tính 43.334 thao tác sửa, trong đó việc bổ sung đối tượng thiếu chiếm phần lớn. Có 4.914 ảnh cần ít nhất một thao tác theo quy tắc đối chiếu. Nhóm nên ưu tiên kiểm tra vùng chưa có khung và thử tăng recall trên một tập nhỏ trước.

> Đây là số thao tác ước tính từ nhãn chuẩn. Muốn biết tiết kiệm được bao nhiêu giờ, cần đo thời gian gán nhãn từ đầu và thời gian sửa bản nháp trên hai nhóm ảnh có độ khó tương đương.

## 8. Lượt thử đầu tiên của bạn

### Nếu chỉ muốn hiểu sản phẩm

Mở trang trải nghiệm, chọn một ảnh và bấm Ẩn nhãn. Tự đếm các đối tượng bạn nhìn thấy. Bật lại nhãn rồi hạ ngưỡng. Quan sát khung mới xuất hiện và thử tải file YOLO. Ba ảnh demo dùng kết quả YOLO26x tính sẵn, không cần GPU.

### Nếu muốn dùng dữ liệu của nhóm

1. Chuẩn bị khoảng 20 ảnh đại diện, gồm cảnh dễ, cảnh đông, cảnh tối và ảnh không có đối tượng. Đây là gợi ý cho lượt thử, không phải giới hạn của hệ thống.
2. Duyệt nhãn chuẩn cho nhóm ảnh này. Thống nhất quy tắc cho vùng bị che khuất và tên lớp trước khi so sánh.
3. Chạy một mô hình đã biết trong Benchmark. Mở Workspace để xác minh vài khung đúng lớp, đúng vị trí và đúng ID trong file xuất.
4. Chạy thêm mô hình thứ hai với cùng cấu hình. Đối chiếu trong Reports, xuất CSV và ghi lại thời gian người duyệt cần để hoàn thiện nhãn.

### Nếu kết quả chưa như mong đợi

| Dấu hiệu | Kiểm tra trước |
| --- | --- |
| Nút Chạy bị khóa | Dòng chưa ghép, ID trùng, runner, ngưỡng và phiên bản dữ liệu |
| Không thấy mAP | GT có liên kết đúng bộ ảnh và có ảnh được đánh giá hay không |
| Khung đúng nhưng tên sai | Thứ tự classes.txt và mapping của đúng mô hình |
| Chạy chậm hơn dự kiến | Thiết bị thực tế, lý do chuyển sang CPU và bước Tổng hợp |
| Job thất bại | Mở log theo job, tìm mã job trong Nhật ký và kiểm tra định dạng mô hình |

> Trang giới thiệu chạy riêng ở cổng 4100. Để dùng dữ liệu thật, khởi động API ở cổng 8000 và giao diện ở cổng 3000 theo README.md. Chỉ tải mô hình từ nguồn tin cậy. Xem RUNNERS.md để kiểm tra định dạng và TEST_PIPELINE.md để tái hiện bài đánh giá.

[Chạy ứng dụng](README.md) · [Chọn runner](RUNNERS.md) · [Bài kiểm thử](TEST_PIPELINE.md)

Chạy trang giới thiệu từ thư mục gốc bằng `python landing/serve_landing.py`. Để triển khai riêng, đặt FRONTEND_URL trong .env, chạy `python landing/serve_landing.py --build` rồi chỉ đưa tài nguyên tĩnh trong landing lên host, bỏ qua file Python. Kiểm tra quyền sử dụng ảnh trước khi công bố.
