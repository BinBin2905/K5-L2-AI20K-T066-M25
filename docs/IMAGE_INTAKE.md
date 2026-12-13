# Docker image do người dùng cung cấp · thiết kế đề xuất

| Nguồn | Có thể làm hiện nay | Giới hạn |
|---|---|---|
| Mẫu nội bộ | Kiểm thử → duyệt digest → tạo runtime theo job → thu hồi | Chỉ mẫu đã ghim tại manager |
| TAR tải lên | Kiểm tra cấu trúc → báo cáo → cách ly hoặc từ chối | Không load, chạy lệnh, duyệt thực thi hoặc đưa vào Benchmark |
| Image riêng đã cung cấp dịch vụ HTTP | Kiểm tra hợp đồng và [đăng ký Custom API](RUNNERS.md) | Máy chủ của người cung cấp vận hành model và phải được phép nhận ảnh |

Để tự chạy thử, dùng [quy trình Windows, kiểm tra TAR và duyệt mẫu](DYNAMIC_CONTAINER.md). Không dùng các bước đề xuất bên dưới làm hướng dẫn vận hành.

[Runtime hiện tại](DYNAMIC_CONTAINER.md) chạy được mẫu nội bộ bằng Python hoặc Docker với ID do người vận hành ghim. Người dùng chỉ gửi được TAR vào vùng cách ly. Các bước kiểm duyệt và chạy image bên ngoài dưới đây là thiết kế cho tương lai.

## Từ upload đến duyệt

1. Backend nhận file có hạn mức, xác thực chủ sở hữu và lưu riêng. Ghi hash của file, phiên bản và lịch sử. Không đưa file sang /models hay tự kích hoạt khi upload.
2. Hệ thống kiểm duyệt độc lập kiểm tra định dạng, nền tảng, dung lượng, nguồn gốc, chữ ký và chính sách. Hash file tải lên khác với digest của image được duyệt.
3. Dùng máy ảo dùng một lần với dữ liệu tổng hợp để kiểm tra health, classes, predict, phản hồi sai và timeout. Không cấp workspace, bí mật dịch vụ hoặc quyền quản lý Docker của host. Hủy môi trường sau thử nghiệm.
4. Người duyệt xác nhận đúng digest và báo cáo. Ghim phiên bản trong registry riêng. Ready nghĩa là đủ điều kiện cấp runtime. Thu hồi sẽ chặn lần cấp mới.

## Từ Benchmark đến dọn dẹp

Backend gửi job ID và digest đã duyệt. Bộ điều phối kiểm tra quyền, hạn mức, cấp môi trường riêng và chờ dịch vụ sẵn sàng. Worker gửi từng PNG qua [giao thức API](RUNNERS.md). Người dùng phải đồng ý gửi ảnh. Đo riêng khởi động, truyền dữ liệu và suy luận. Khi kết thúc, hủy, mất heartbeat hoặc quá giờ, thu hồi thông tin kết nối và hủy môi trường. Cần kiểm tra lại các phiên mồ côi.

**Lợi ích** là hỗ trợ framework riêng, giải phóng tài nguyên rảnh. **Chi phí** gồm độ trễ khởi động, registry, quota GPU, kiểm duyệt và vận hành. Nếu người dùng đã có kết quả, ZIP dự đoán đơn giản hơn.

## Điều kiện nghiệm thu

- Giai đoạn 4 thử image nội bộ tin cậy, giới hạn CPU, RAM, dung lượng và thời gian, kiểm tra hủy và dọn tài nguyên.
- Giai đoạn 5 mới xem xét image bên ngoài. Cần cô lập từng khách hàng và máy ảo riêng cả lúc kiểm thử lẫn lúc chạy. Thử sai quyền, digest thay đổi, upload gián đoạn, timeout, mất kết nối, thu hồi khi đang chạy và cấm đọc dữ liệu ngoài job.
- Tuyệt đối không đổi trạng thái TAR trong kho cách ly để cấp quyền chạy.
