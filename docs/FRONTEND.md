# Frontend M25

> [Runner 2D](RUNNERS.md) · Library nhận .pt và .onnx. Benchmark nhận cuda, cuda:N hoặc cpu cho ONNX. Workspace hiển thị thiết bị thực tế và lý do fallback. Benchmark chọn runner từng model và lưu mapping đã xác nhận. Workspace đọc output_classes trước model_classes.


Giao diện React, TypeScript và Vite để quản lý ảnh, ground truth (GT) và model, chạy benchmark, xem lại nhãn và đối chiếu kết quả. TanStack Query tải dữ liệu từ API. Konva hiển thị canvas chỉnh nhãn, ECharts hiển thị biểu đồ.

## Chạy ứng dụng

Từ gốc repo, chạy backend bằng `python -m backend_api`. Trong `frontend/`, chạy `npm run dev` và mở `http://127.0.0.1:3000`. API mặc định là `http://127.0.0.1:8000`. Đặt `FRONTEND_URL` và `VITE_API_URL` trong `.env` ở gốc repo rồi khởi động lại cả hai dịch vụ để đổi địa chỉ, kể cả địa chỉ dùng để lấy ảnh và kết quả trong Workspace. Xem cấu hình CORS tại [BACKEND.md](BACKEND.md).

## Library — tải dữ liệu

- **Ảnh**: chọn ZIP, các file ảnh lẻ hoặc thư mục. **GT riêng**: chọn bộ ảnh đã tải lên để liên kết, rồi chọn ZIP, file JSON/TXT/XML hoặc thư mục. **Kèm GT**: chọn một ZIP ảnh và một ZIP GT rồi bấm **Tải lên**. Chọn file hiển thị tên, dung lượng và số lượng ngay trên form.
- `ann_format` mặc định là `yolo`. Khi để mặc định, backend nhận diện định dạng GT đã tải lên. Nếu chọn định dạng khác, backend đọc theo lựa chọn đó. Sau khi chuyển đổi thành công, backend chỉ lưu nhãn chuẩn hóa trong `gt_yolo/`.
- Bộ chọn file dùng chung cho ảnh, GT và model `.pt` và `.onnx`, kể cả trong hộp thoại model ở Benchmark. Form kiểm tra đuôi, tối đa 5.000 file và 2 GiB mỗi bộ hoặc 1 GiB mỗi model. Khi gửi, form hiển thị phần trăm, dung lượng và tốc độ ước tính. Sau khi gửi hết, form báo server đang xử lý. Có thể hủy trong lúc gửi hoặc thử lại khi lỗi với các file đã chọn.
- API được gọi từ [uploads.ts](../frontend/src/api/uploads.ts) và [models.ts](../frontend/src/api/models.ts). Giao diện tải file nằm trong [UploadForm.tsx](../frontend/src/components/ui/UploadForm.tsx).

## Benchmark — cấu hình và theo dõi

- Tab **Cấu hình và chạy** nhận một hoặc hai model. Khi chọn bộ ảnh, GT đã liên kết được điền theo bộ ảnh. Job chạy riêng có thể không có GT.
- Khi API nhận job, trang chuyển sang tab **Tiến trình** và lưu `?group=<id>` trên URL. Tải lại trang sẽ tìm các job của nhóm đó. Mỗi job có tiến độ, trạng thái, số ảnh đã xử lý/lỗi/thiếu GT, log 200 dòng cuối và nút hủy khi còn hoạt động. Robot thông báo chung theo dõi trạng thái job kể cả khi chuyển sang trang khác trong ứng dụng.
- Khi job xong, kết quả hiển thị ngay trong **Tiến trình**. Xem [Benchmark.tsx](../frontend/src/pages/Benchmark.tsx) và [useJobPolling.ts](../frontend/src/hooks/useJobPolling.ts).
- Benchmark lưu nhóm gần nhất trong trình duyệt. Nếu trở về từ trang khác hoặc mở lại `/benchmark` mà URL chưa có nhóm, tab **Tiến trình** tải lại trạng thái từ API. Mở link `?group=` ưu tiên nhóm trong link.

## Reports — kết quả và so sánh

Giao diện gọi tập lượt chạy dùng chung bộ dữ liệu và cấu hình là **Benchmark** (backend `series`). Mỗi **Series** trong giao diện là một lượt (backend `round`), có một `group_id` và một hoặc hai job theo slot. Chọn Series tự nạp kết quả. Khi chọn Series thứ hai trong cùng Benchmark, UI ghép A với A, B với B và hiển thị Δ từ API. Lượt có bộ slot khác bị vô hiệu hóa. API có thể trả `409 unfair_compare` kèm chi tiết. Xem [SeriesResults.tsx](../frontend/src/components/SeriesResults.tsx).

[MetricTabs.tsx](../frontend/src/components/MetricTabs.tsx) dùng chung cho kết quả một job và so sánh. Có bảy nhóm: mAP; Precision/Recall/F1; sửa nhãn; lỗi và ma trận; độ trễ/FPS; theo lớp; thông tin chạy. Nhóm thiếu dữ liệu tự ẩn. Dùng phím mũi tên để đổi tab. Lịch sử job và xuất CSV vẫn có ở Reports.

## Workspace — preview và chỉnh nhãn

Chọn job đã xong rồi chọn ảnh. Preview hiển thị ảnh do pipeline vẽ với tên class và score. Chế độ **Chỉnh nhãn** đọc GT từ `gt_yolo/<stem>.txt` trước, có fallback cho dữ liệu cũ, và đọc dự đoán từ `<model_stem>_prelabel/<stem>.txt`. Tuyến ảnh gốc, preview và nhãn đều dùng API. Nhãn YOLO xuất từ canvas có năm cột, còn điểm dự đoán xuất hiện trên ảnh preview. Xem [Workspace.tsx](../frontend/src/pages/Workspace.tsx) và [tài liệu pipeline](PIPELINE_SCRIPTS_v2.md).

Các job cùng Series có cùng màu viền và cùng nhãn ID Series. Trong **Chỉnh nhãn**, bấm bên trong khung dự đoán để chọn, kéo cạnh hoặc góc để đổi chiều rộng và chiều cao. Khung GT chỉ dùng để đối chiếu. Bấm **Tải YOLO .txt** để xuất thay đổi đang chỉnh.

## Điều hướng

Sidebar đặt được bên trái, phải, trên hoặc dưới. Chế độ thu gọn chỉ hiện icon điều hướng. Trình duyệt lưu vị trí và trạng thái thu gọn. Biểu đồ và canvas điều chỉnh kích thước theo vùng nội dung.

## Thông báo

Robot dùng màu giao diện hiện tại. Có thể kéo robot hoặc dùng phím mũi tên khi robot được focus. Nút chuông ở thanh trên mở phần cài đặt kích thước, đặt lại vị trí và chuyển sang toast truyền thống. Trình duyệt lưu các tùy chọn.

Robot và toast dùng cùng luồng `GET /events` để nhận thông báo upload và job. Một thao tác cập nhật đúng thông báo theo ID. Khi có % hoặc ETA, thông báo hiển thị số liệu thay cho spinner. Spinner dùng khi thao tác đang chạy nhưng chưa đo được tiến độ. Card Benchmark vẫn đọc chi tiết job từ API; upload giữ phản hồi HTTP làm dự phòng nếu SSE mất kết nối.

## Nhật ký

Mở **Nhật ký** ở thanh điều hướng (`/logs`). Chọn `api.log` hoặc bản xoay vòng, lọc theo mức và module nguồn rồi nhập từ khóa và nhấn **Tìm log**. Kết quả mới nhất nằm trên đầu và được phân trang. Bấm **Làm mới** để đọc các dòng mới. Backend chỉ phục vụ tra cứu qua kết nối cục bộ.

## Kiểm tra gần nhất

Ngày 2026-12-11, `npm run build`, `npm run lint` và `npm test` đạt, với 15 test frontend. Đã kiểm tra trên trình duyệt luồng tải hai ZIP, chuyển tab sau khi chạy job, mở lại nhóm, so sánh hai lượt A/B và bố cục ở 1280, 1024, 768 và 600 px. Xem [bảng nghiệm thu](../audit/CHANGES.md) để biết các nhánh chưa kiểm thử. API vẫn còn [đề xuất đang chờ duyệt](../audit/API_PROPOSALS.md) về Δ cho các chỉ số còn thiếu.

## Cập nhật workflow 12/12/2026

Benchmark đọc GET /runners và lấy gợi ý mapping từ API theo model, runner, GT và phạm vi đã chọn. Tên khớp duy nhất được điền tự động. Khi đổi dữ liệu, đợi bảng mới trước khi chạy. Nếu gặp 409 do thay đổi phiên bản, tải lại dữ liệu và kiểm tra mapping. Khi so sánh, cảnh báo class_map_mismatch yêu cầu xem lại mapping cùng checkpoint trước khi diễn giải chênh lệch.

## Mapping và quy trình benchmark

Trong Benchmark, chọn runner theo kiến trúc. Đọc gợi ý dưới từng file. Chọn ảnh có GT để mở “Cách ghép lớp GT với model”. Số bên trái là ID xuất, số bên phải là ID dự đoán. JSON chỉ chứa ghi đè thủ công. Đổi bộ ảnh sẽ xóa bộ lọc lớp. Khi tạo series từ cùng GT, lựa chọn thủ công được giữ trong phiên cấu hình. Phạm vi của series đã tạo là cố định.

Tab Tiến trình hiển thị Quy trình từng job. Chờ → Chuẩn bị → Dự đoán → Tổng hợp → Hoàn tất. Tỷ lệ phần trăm chỉ đo số ảnh đã đi qua vòng xử lý. Đợi Hoàn tất trước khi đọc kết quả. Polling mỗi hai giây có thể bỏ qua bước ngắn. Màn hình dưới 640 px dùng thanh điều hướng ngang, chỉnh vị trí và thu gọn trên màn hình lớn.
