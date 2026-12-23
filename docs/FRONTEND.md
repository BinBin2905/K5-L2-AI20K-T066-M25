# Frontend · bản đồ màn hình

## Từ thao tác đến request

- `pages/Library.tsx` và hộp thoại của `pages/Benchmark.tsx` dùng chung `components/ModelUpload.tsx`. `ui/UploadForm` quản lý chọn file, tiến độ, hủy và thử lại. `useUploadModel` gửi file và cập nhật danh sách. [Hướng dẫn từng nguồn](RUNNERS.md).
- `pages/DockerImages.tsx` mở phiên theo khóa, hiển thị lịch sử và thao tác theo vai trò. Đổi khóa để chuyển từ gửi sang duyệt. [Cấu hình manager](DYNAMIC_CONTAINER.md).
- `hooks/useJobPolling.ts` theo dõi job. `ComparisonView.tsx` nhận mốc so sánh, `lib/explainComparison.ts` diễn giải số liệu. Phân tích Qwen là thao tác riêng, lỗi AI vẫn đọc được bảng.

[Chạy local](README.md) · [Mã nguồn](../frontend/src/) · [Luồng hệ thống](WORKFLOW.md)

| URL | Việc cần làm | Điều cần nhớ |
|---|---|---|
| / | Xem kết quả gần đây, chuyển ảnh, mở Duyệt nhãn | Chọn trong các job xong thuộc 8 job gần nhất. Lịch sử đầy đủ ở Báo cáo. |
| /library | Nhập ảnh hoặc GT riêng, bộ ZIP ảnh + GT, xem liên kết | Chọn xong cần bấm Tải lên. Khi bật Kèm GT, dùng đúng hai ZIP. |
| /library?tab=models | Nhập .pt, .onnx hoặc ZIP dự đoán | Tên file không xác định được kiến trúc .pt. |
| /library?tab=api | Thêm, sửa tên và URL, kiểm tra lớp, xóa và mở Benchmark | Mẫu Docker nằm ở tab riêng. |
| /library?tab=docker | Tải từ Registry, sửa và kiểm thử lại, xem báo cáo, duyệt, thu hồi và xóa | [Điều kiện](IMAGE_INTAKE.md) |
| /docs | Tổng quan hệ thống mở mặc định. SystemMap có 5 tuyến, mỗi tuyến 6 điểm. Ba tab hướng dẫn có 8 node tương tác mỗi tab, dùng chung SystemMap | ?tab=overview&route=bench&stop=1 hoặc ?tab=images, api, docker |
| /benchmark | Chọn dữ liệu, lớp và 1–8 model, chạy và theo dõi | Có thể trở lại nhóm gần nhất. Dùng Benchmark mới để cấu hình lại. Kiểm tra bước tổng hợp và trạng thái cuối. |
| /workspace?job=ID | Duyệt preview, kéo khung, thay kích thước, Accept hoặc Reject | Bản sửa theo từng ảnh chỉ tồn tại khi còn mở job. Xuất từng ảnh trước khi chuyển job, đổi trang hay reload. |
| /reports | Theo dõi các vòng Series, chọn mốc và tải CSV | So cùng vị trí A với A, B với B. |
| /reports?tab=jobs | Lọc, sửa ghi chú, chọn job để so sánh | Các nhóm chỉ số chỉ xuất hiện khi có dữ liệu. |
| /logs | Lọc theo file, mức, nguồn và từ khóa | Tìm bằng job ID. Xem log job trong Benchmark khi không truy cập được log máy chủ. |

## Kiểm tra luồng chuyển trang

- Từ Benchmark, Custom API, Docker Images và Hướng dẫn, bấm liên kết Workflow để đến đúng tab. Chọn từng node bằng chuột và phím Enter. Kiểm tra mũi tên, các bước liền kề, bảng chi tiết và tham số stop từ 1 đến 8. Docker báo tình trạng manager khi tắt hoặc ở chế độ mô phỏng.

- Nút Hướng dẫn chọn nội dung theo trang và tab. Kiểm tra riêng Ảnh và nhãn, Mô hình, Custom API, Docker Images, Series và Lịch sử job. Chú thích chỉ số mở bằng chuột hoặc bàn phím, Esc đóng.
- ProcessSteps hiển thị tiến trình API và Docker. Health và classes nằm cùng một request. imageProcess dựa vào state và history cho từng bước Registry, hiển thị lần kiểm tra mới nhất sau khi sửa và giữ đúng bước khi lỗi. Demo lấy quyền từ backend. Không đưa khóa vào VITE_.

- **Thư viện → Mô hình → + Thêm Custom API** mở cùng tab `?tab=api`. Khi thành công, CustomApi làm mới danh sách model. Kiểm tra kết nối gọi health và classes. Chỉ hiện Sửa API và Xóa API khi có api_url. Khi lưu, gửi expected_sha256 của bản đã mở. Hủy sửa giữ nguyên danh sách. Lần gửi ảnh đầu tiên xảy ra khi người dùng xác nhận chạy.
- **Docker Images** kiểm tra availability trước khi hiện ô khóa. Đổi khóa phải xóa phiên và dữ liệu biểu mẫu cũ. Sửa image dùng cùng biểu mẫu, khóa loại nguồn và làm mới catalog sau khi lưu. Chỉ bản ready có liên kết sang Benchmark. Chế độ thường phân quyền gửi và duyệt theo [bảng quyền](WORKFLOW.md#quan-ly-nguon). Không lưu khóa trong query string, localStorage hoặc log.
- **Mở Benchmark** đi đến `/benchmark?new=1&model=...`. Trang kiểm tra lại model còn trong catalog và chọn runner theo hậu tố. Nếu đã bị thu hồi, bỏ model không khả dụng rồi chọn lại. Ô Thiết bị bị khóa khi mọi lựa chọn là API hoặc ZIP.
- **Xuất dữ liệu** dùng [CsvButton](../frontend/src/components/CsvButton.tsx) và [csv.ts](../frontend/src/lib/csv.ts) cho lịch sử, kết quả và ảnh đang duyệt. Series tải từ backend. Xem [phạm vi từng nút](HUONG_DAN_SU_DUNG.md#csv).
- **Báo cáo** hiển thị số liệu dù Qwen tắt. Chọn model làm mốc làm mới phép so sánh. Khi chọn nhiều job, kiểm tra số liệu cùng điều kiện và không tạo job mới do đổi mốc.
- Khi kiểm thử UI, mở cả màn hình rộng và hẹp. Dùng bàn phím chọn tab, mở phần hướng dẫn dài, cuộn hộp thoại và kiểm tra thông báo lỗi lẫn đường trở lại trạng thái hợp lệ.

## Khi duyệt

Ảnh preview đã vẽ sẵn. Để sửa, chuyển sang Chỉnh nhãn. Bật/tắt lớp GT và khung dự đoán để đối chiếu. File xuất giữ cả khung pending và accepted, bỏ rejected. Khi đọc nhãn lỗi, hãy bấm Thử lại. File nhãn rỗng hợp lệ nếu ảnh không có dự đoán. Kết quả đánh giá gốc giữ nguyên sau sửa.

## Khi sửa code

- [App.tsx](../frontend/src/App.tsx) định tuyến và tải trang theo nhu cầu. Theme sáng/tối, vị trí và trạng thái thu gọn lưu trong trình duyệt. Điều hướng tab hỗ trợ phím mũi tên, Home và End.
- [Client](../frontend/src/api/client.ts) dùng VITE_API_URL. Ngoài URL, FE phụ thuộc payload, mã lỗi, CORS, SSE, đường dẫn artifact và ý nghĩa ID lớp. [useQueries](../frontend/src/hooks/useQueries.ts) quản lý cache, [useJobPolling](../frontend/src/hooks/useJobPolling.ts) theo dõi job. Thanh trên hỏi health mỗi 15 giây.
- [Workspace](../frontend/src/pages/Workspace.tsx) ghép ảnh với nhãn theo đường dẫn tương đối. Kiểm tra output_classes trước model_classes. [Các nhóm chỉ số](../frontend/src/content/metricGroups.ts) và biểu đồ dùng chung cho Benchmark và Báo cáo.
- Khi đổi API, khởi động đúng backend rồi chạy `npm.cmd --prefix frontend run gen:types`. Kiểm tra phần alias sau dấu mốc trong schema.d.ts. [Kiểm thử](TEST_PIPELINE.md).
