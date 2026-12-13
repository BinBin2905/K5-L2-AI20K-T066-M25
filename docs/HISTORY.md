# Lịch sử M25 Studio đến 13/12/2026

## Cập nhật sau mốc bàn giao

- Mở rộng Benchmark đến tám vị trí A–H. Worker vẫn chạy tuần tự nếu chỉ cấu hình một sandbox. Có tùy chọn nhiều worker CPU riêng.
- Thêm giao diện đăng ký URL đã duyệt, kiểm tra lớp và mở Benchmark với model chọn sẵn. Docker Images phân biệt tắt, mô phỏng và Docker thật.
- Bổ sung giải thích kết quả so sánh bằng Qwen và giữ số liệu tính từ pipeline. Chuẩn hóa tên giao diện thành M25 Prelabel Metrics.
- Tập trung vận hành GPU và manager qua m25.py. Xem [workflow hiện tại](WORKFLOW.md) và [phạm vi đã kiểm thử](TEST_PIPELINE.md).

> Bản ghi lịch sử của M25 Prelabel Metrics. Khi tiếp tục công việc, đối chiếu [kiến trúc hiện tại](WORKFLOW.md), [hướng dẫn chạy](README.md) và [quy tắc cho agent](../AGENTS.md).

M25 bắt đầu bằng câu hỏi có thể dùng detector để tạo nhãn nháp cho ảnh giao thông hay không. Khi đã tạo được khung, nhóm cần biết model nào giúp người duyệt bớt sửa hơn. Từ đó mới cần nhãn chuẩn (GT), cách so sánh công bằng, giao diện kiểm tra từng ảnh và cơ chế chạy nhiều loại model.

**Kiểm kê tại thời điểm bàn giao** gồm 20 nhóm tính năng đã có mã, 8 quyết định kiến trúc đã áp dụng trong một hệ thống. Trong số đó có 2 phương án được chủ dự án xác nhận trực tiếp trong trao đổi. Đây là cách nhóm để tra cứu, không phải số ticket hoặc số lần phê duyệt của cả đội.

## Các mốc và nguyên nhân thay đổi

| Thời gian năm 2026 | Từ nhu cầu đến kết quả | Bằng chứng |
|---|---|---|
| 03/12 | Đặt đầu mối phân công. Đây là mốc đầu tiên tìm được trong Git. | 3d7009d |
| 06/12 | Viết pipeline YOLO và RT-DETR, rồi bổ sung đánh giá trên BDD100K để so kết quả với GT. | 882f7b0, 4b5eb7c |
| 07–09/12 | Thêm đầu ra YOLO26m, phác thảo FE và BE, đưa API RT-DETR vào be/. Đây là nhánh phát triển ban đầu của nhóm. | ace13c5, 84c390b, 83c9266 |
| 10/12 | Pipeline v2 và backend_api đưa việc chạy model từ script sang ứng dụng. Hoàn thiện bước tích hợp đầu tiên và hướng dẫn. | fac956d, ffe2d3c, aadd46d, 8fc297d |
| 11/12 | Chỉnh giao diện, bổ sung theme và tiếp tục sửa logic đánh giá. | 7042e26, 4e217aa |
| 12/12 | Bổ sung train và định dạng model, tích hợp thay đổi từ master. Giao diện Noir từng được thử rồi rút khỏi hướng bàn giao. | acd404f, a8f96e7, 7340b93. Noir nằm trên nhánh riêng 6e0af48 |
| Trước đợt tách dịch vụ | Chuẩn hóa mapping, đo YOLO26x trên 5.000 ảnh và làm hướng dẫn, PDF cùng demo ba ảnh. Bộ nhớ cũ mô tả trạng thái có thay đổi chưa commit. Không suy ra ngày chạy job từ ngày đưa file vào Git. | [Bản ghi cũ](https://github.com/BinBin2905/K5-L2-AI20K-T066-M25/blob/b2d12d5/docs/M25_CHAT_MEMORY.md), job 7bb4898039c2 |
| 13/12 · tách hệ thống | Sau khi rà soát phụ thuộc, bỏ DockerRunner cũ, dùng một worker chung cho CLI và web ở tầng pipeline. Đưa m25_env về backend_api, serve_landing về landing. Thêm ZIP dự đoán và API để hỗ trợ framework khác. | 2cd351d, 6b7a4a4 |
| 13/12 · giao diện | Sau vòng phản hồi chưa thấy thay đổi, cập nhật trực tiếp frontend. Chia tab ảnh và model, giữ chế độ tối và vị trí điều hướng. Tham khảo Linear, PostHog, Twenty và Cogover. | 2987a39, b2d12d5 |
| 13/12 · vận hành | Lỗi health 503 xuất hiện khi worker 9000 vắng mặt. Khôi phục worker đưa health về 200. UI phân biệt Sandbox ngoại tuyến. Thêm quy trình gửi mẫu, duyệt, cấp và thu hồi, tab Docker Images thành tab thứ ba. Bảo vệ xuất nhãn khi đọc lỗi. | f9b3cdc, ec14cf1, [ca kiểm thử](TEST_PIPELINE.md) |
| 13/12 · bàn giao | Gom tài liệu và hồ sơ Demo Day, đưa bản đầu lên main. Kiểm tra Compose CPU, chạy container cho mẫu do đội quản lý, cho phép loại khung và tải nhãn trực tiếp trên web. | db8ac95, bc1acc0, af73518, [demo](demo/README.md) |

## 20 nhóm tính năng đã triển khai

Mỗi số ứng với một việc người dùng hoặc người vận hành có thể thực hiện. Không đếm riêng từng nút, route, biểu đồ, adapter, định dạng hay bản sửa lỗi. Các mục thử nghiệm có giới hạn riêng.

| Mã | Khả năng | Nơi kiểm tra |
|---|---|---|
| F01 | Nhập, thay và quản lý bộ ảnh | [Thư viện](FRONTEND.md) |
| F02 | Nhập GT, chuyển định dạng và ghép cặp ảnh | [Backend](BACKEND.md) |
| F03 | Tải, kiểm tra và quản lý model | [API model](BACKEND.md) |
| F04 | Tạo pre-label bằng checkpoint với bốn adapter | [Runners](RUNNERS.md) |
| F05 | Chấm dự đoán có sẵn qua ZIP | [ZIP](RUNNERS.md) |
| F06 | Gọi dịch vụ model đã đăng ký khi được phép gửi ảnh | [API ngoài](RUNNERS.md) |
| F07 | Chọn phạm vi lớp và ánh xạ ID theo GT | [Mapping](WORKFLOW.md) |
| F08 | Đặt ngưỡng xuất và ngưỡng đánh giá riêng, chọn thiết bị | [CLI](RUNNERS.md) |
| F09 | Chuẩn bị dữ liệu và gọi huấn luyện qua script, chưa train lại đợt này | [Train](../script/train.py) |
| F10 | Chạy benchmark từ một đến tám nguồn | [Benchmark](FRONTEND.md) |
| F11 | Xếp hàng, xem tiến trình và hủy job | [Job service](../backend_api/services/job_service.py) |
| F12 | Tính precision, recall, mAP và ước lượng công sửa khi có GT | [Chỉ số](INTRO.md) |
| F13 | Xem trước và đối chiếu khung với GT trên từng ảnh | [Workspace](FRONTEND.md) |
| F14 | Chỉnh, chấp nhận, loại khung và tải TXT theo ảnh | [Duyệt nhãn](FRONTEND.md) |
| F15 | Chọn từ hai job tương thích từ lịch sử để đối chiếu | [Báo cáo](FRONTEND.md) |
| F16 | Theo dõi nhiều vòng Series và tải CSV | [Series](BACKEND.md) |
| F17 | Theo dõi trạng thái dịch vụ, thông báo và tra log | [Vận hành](BACKEND.md) |
| F18 | Đổi giao diện sáng, tối, màu và vị trí thanh điều hướng | [Giao diện](FRONTEND.md) |
| F19 | Gửi TAR để cách ly, duyệt và chạy riêng mẫu nội bộ theo job | [Runtime thử nghiệm](DYNAMIC_CONTAINER.md) |
| F20 | Trải nghiệm trên ba ảnh có sẵn, lọc và tải nhãn | [Demo local](README.md) |

## 8 quyết định kiến trúc đang áp dụng

Dấu **đã xác nhận** chỉ hai lựa chọn có yêu cầu áp dụng trực tiếp trong chat. Sáu mục khác có bằng chứng triển khai. Không tính riêng từng runner thành một kiến trúc.

| Mã | Lựa chọn và vị trí | Lợi ích | Chi phí hoặc giới hạn |
|---|---|---|---|
| A1 | [Pipeline dùng chung](../script/pipeline.py) cho CLI và worker, chọn adapter theo framework | Một cách xử lý đầu ra | Sáu nguồn có hợp đồng khác nhau |
| A2 | [ID xuất theo GT](RUNNERS.md), tách ngưỡng xuất với đánh giá | Tránh so nhầm lớp và ngưỡng | Không khôi phục được khung ZIP đã lọc |
| A3 | [FastAPI phân lớp](BACKEND.md) **đã xác nhận**. Router, schema, service, core và main | Phân biệt kiểm tra request với điều phối job | Cần đồng bộ schema giữa các module |
| A4 | [Worker HTTP và workspace chung](WORKFLOW.md) | API tách khỏi thư viện suy luận, worker tái sử dụng model | Worker ngừng thì API có thể trả 503 |
| A5 | [Job, group và Series](BACKEND.md) lưu bằng file, SSE kết hợp polling | Theo dõi từng lần chạy và vòng A/B | Mỗi workspace dùng một cặp API và worker |
| A6 | [React](FRONTEND.md) tách page, hook và API client | Có thể đổi URL triển khai | FE phụ thuộc hợp đồng HTTP, SSE, file và trạng thái |
| A7 | [Compose](../compose.yaml) đóng gói frontend, backend và sandbox | Cấu hình được cổng và thư mục dùng chung | Bản kiểm tra dùng CPU. Manager chưa nằm trong Compose |
| A8 | [Dynamic Container](DYNAMIC_CONTAINER.md) **đã xác nhận**, Image Manager cấp runtime theo job | Duyệt đúng ID, thu hồi sau chạy | Mới chạy mẫu do đội kiểm soát. [Image ngoài](IMAGE_INTAKE.md) cần hạ tầng riêng |

## Những gì không cộng vào tổng

- DockerRunner đã bỏ. Docker Compose phục vụ ba dịch vụ cố định. Docker mẫu theo job dùng lại external runner qua adapter. Ba khái niệm này có vai trò khác nhau.
- be/ được bảo toàn vì là phần riêng của nhóm và cấu hình VS Code còn tham chiếu. Luồng M25 hiện dùng backend_api. Không coi API cũ là kiến trúc thứ chín.
- Chưa có bằng chứng chạy TAR bên ngoài, máy ảo dùng một lần, registry kiểm duyệt, phân quyền nhiều khách hàng hoặc dịch vụ GPU công khai. Chưa đo số giờ công tiết kiệm thực tế.

**Cách kiểm tra lại** dùng `git log --reverse --format="%as %h %s"` trên lịch sử main và `git show <mã commit> --stat`. [Nhật ký tuần](WEEKLY_LOG.md) cho mốc ngắn, [bàn giao AI](AGENT.md) cho đường đi trong code và [kiểm thử](TEST_PIPELINE.md) cho phạm vi đã chạy.
