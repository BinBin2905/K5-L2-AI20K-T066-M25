# Frontend · bản đồ màn hình

[Chạy local](README.md) · [Mã nguồn](../frontend/src/) · [Luồng hệ thống](WORKFLOW.md)

| URL | Việc cần làm | Điều cần nhớ |
|---|---|---|
| / | Xem kết quả gần đây, chuyển ảnh, mở Duyệt nhãn | Chọn trong các job xong thuộc 8 job gần nhất. Lịch sử đầy đủ ở Báo cáo. |
| /library | Nhập ảnh hoặc GT riêng, bộ ZIP ảnh + GT, xem liên kết | Chọn xong cần bấm Tải lên. Khi bật Kèm GT, dùng đúng hai ZIP. |
| /library?tab=models | Nhập .pt, .onnx hoặc ZIP dự đoán | Tên file không xác định được kiến trúc .pt. |
| /library?tab=docker | Xem kiểm tra, duyệt và thu hồi mẫu | [Cần cấu hình riêng](DYNAMIC_CONTAINER.md). TAR luôn cách ly. |
| /benchmark | Chọn dữ liệu, lớp và model, chạy và theo dõi | Có thể trở lại nhóm gần nhất. Dùng Benchmark mới để cấu hình lại. Kiểm tra bước tổng hợp và trạng thái cuối. |
| /workspace?job=ID | Duyệt preview, kéo khung, thay kích thước, Accept hoặc Reject | Bản sửa theo từng ảnh chỉ tồn tại khi còn mở job. Xuất từng ảnh trước khi chuyển job, đổi trang hay reload. |
| /reports | Theo dõi các vòng Series, chọn mốc và tải CSV | So cùng vị trí A với A, B với B. |
| /reports?tab=jobs | Lọc, sửa ghi chú, chọn job để so sánh | Các nhóm chỉ số chỉ xuất hiện khi có dữ liệu. |
| /logs | Lọc theo file, mức, nguồn và từ khóa | Tìm bằng job ID. Xem log job trong Benchmark khi không truy cập được log máy chủ. |

## Khi duyệt

Ảnh preview đã vẽ sẵn. Để sửa, chuyển sang Chỉnh nhãn. Bật/tắt lớp GT và khung dự đoán để đối chiếu. File xuất giữ cả khung pending và accepted, bỏ rejected. Khi đọc nhãn lỗi, hãy bấm Thử lại. File nhãn rỗng hợp lệ nếu ảnh không có dự đoán. Kết quả đánh giá gốc giữ nguyên sau sửa.

## Khi sửa code

- [App.tsx](../frontend/src/App.tsx) định tuyến và tải trang theo nhu cầu. Theme sáng/tối, vị trí và trạng thái thu gọn lưu trong trình duyệt. Điều hướng tab hỗ trợ phím mũi tên, Home và End.
- [Client](../frontend/src/api/client.ts) dùng VITE_API_URL. Ngoài URL, FE phụ thuộc payload, mã lỗi, CORS, SSE, đường dẫn artifact và ý nghĩa ID lớp. [useQueries](../frontend/src/hooks/useQueries.ts) quản lý cache, [useJobPolling](../frontend/src/hooks/useJobPolling.ts) theo dõi job. Thanh trên hỏi health mỗi 15 giây.
- [Workspace](../frontend/src/pages/Workspace.tsx) ghép ảnh với nhãn theo đường dẫn tương đối. Kiểm tra output_classes trước model_classes. [Các nhóm chỉ số](../frontend/src/content/metricGroups.ts) và biểu đồ dùng chung cho Benchmark và Báo cáo.
- Khi đổi API, khởi động đúng backend rồi chạy `npm.cmd --prefix frontend run gen:types`. Kiểm tra phần alias sau dấu mốc trong schema.d.ts. [Kiểm thử](TEST_PIPELINE.md).
