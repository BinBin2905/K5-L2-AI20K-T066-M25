# Nhật ký tuần · M25 Studio

## Phần bổ sung ngày 13/12/2026

Hoàn thiện lựa chọn Custom API và mẫu Docker từ Thư viện sang Benchmark. Bổ sung một bài thực hành GT với hai ZIP dự đoán, hướng dẫn thao tác trên web, cấu hình vận hành bằng Compose và bản đồ module cho người tiếp quản. [Trạng thái kiểm thử](TEST_PIPELINE.md) tách kiểm tra mã nguồn và thử nghiệm dịch vụ.

> Bản ghi lịch sử của M25 Prelabel Metrics. Khi tiếp tục công việc, đối chiếu [kiến trúc hiện tại](WORKFLOW.md), [hướng dẫn chạy](README.md) và [quy tắc cho agent](../AGENTS.md).

Tổng hợp theo ngày trong Git của nhánh phoebin-fullstack và kết quả rà soát local. Chỉ ghi các mốc có bằng chứng. Bảng này không xác nhận giờ làm hoặc phân công từng thành viên.

## Tuần 30/11 đến 06/12/2026

| Ngày | Công việc | Commit |
|---|---|---|
| 03/12 | Tạo tài liệu phân công | 3d7009d |
| 06/12 | Xây dựng pipeline YOLO, RT-DETR, thêm đánh giá trên BDD100K | 882f7b0, 4b5eb7c |

## Tuần 07/12 đến 13/12/2026

| Ngày | Công việc | Bằng chứng |
|---|---|---|
| 07/12 | Thêm đầu ra YOLO26m và thiết kế FE, BE ban đầu | ace13c5, 84c390b |
| 09/12 | Thêm API cho RT-DETR | 83c9266 |
| 10/12 | Cập nhật pipeline v2, API và hướng dẫn tích hợp | fac956d, ffe2d3c, 8fc297d |
| 11/12 | Cập nhật giao diện, 10 theme và logic đánh giá | 7042e26, 4e217aa |
| 12/12 | Bổ sung script train và định dạng tải model | acd404f, a8f96e7 |
| 13/12 | Tách worker, hỗ trợ nhiều nguồn dự đoán, đổi Dashboard và tổ chức docs | 2cd351d, 6b7a4a4, 2987a39, b2d12d5 |
| 13/12 | Mô phỏng runtime theo job, sửa lỗi UI, kiểm thử liên dịch vụ và chuẩn bị demo | f9b3cdc, ec14cf1, db8ac95 |
| 13/12 | Xác minh Compose CPU, chạy mẫu Docker theo job, đưa demo tương tác lên web | [Kiểm thử](TEST_PIPELINE.md) · [Demo](demo/README.md) |

**Việc tiếp theo đề xuất** là đo thời gian duyệt nhãn thật, kiểm tra các cấu hình model trên dữ liệu độc lập và đánh giá điều kiện cách ly trước khi cân nhắc chạy image bên ngoài.
