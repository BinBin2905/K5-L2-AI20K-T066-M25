# M25 · Các quyết định trong phiên đến 13/12/2026

**Cách dùng** — đây là nhật ký quyết định. Các ví dụ cũ về A/B chỉ mô tả hai vị trí đầu. Hệ thống hiện hỗ trợ 1–8 model, đăng ký API theo danh sách URL và mẫu Docker có kiểm duyệt. Khi tiếp quản hãy bắt đầu ở [AGENT.md](AGENT.md).

> Bản ghi lịch sử của M25 Prelabel Metrics. Khi tiếp tục công việc, đối chiếu [kiến trúc hiện tại](WORKFLOW.md), [hướng dẫn chạy](README.md) và [quy tắc cho agent](../AGENTS.md).

[Bắt đầu](README.md) · [Sơ đồ](WORKFLOW.md) · [Bàn giao cho AI](AGENT.md)

## Từ yêu cầu đến triển khai

| Đã bàn | Đã làm | Lợi ích | Giới hạn |
|---|---|---|---|
| Runner được chọn ở đâu? | Registry trong script. Đã bỏ DockerRunner cũ. Worker và CLI dùng chung pipeline. | Có thể dùng nhiều kiến trúc trong một quy trình. | Từng adapter cần đúng metadata và tensor. |
| Nếu user dùng framework khác? | Nhận ZIP YOLO, COCO, M25 hoặc API do quản trị viên đăng ký. | Ít phụ thuộc framework, có thể chỉ nộp dự đoán. | ZIP cần đủ ảnh, API cần đồng ý gửi ảnh. Không đo FPS model qua hai nguồn này. |
| Tách ba Dockerfile | Compose tách FE, backend_api và sandbox. Backend gọi worker bằng HTTP, dùng chung workspace. | Tách môi trường AI, giảm phụ thuộc backend. | Phải chạy worker ngay cả khi chỉ thử web local. |
| Refactor backend | Phân routers, schemas, services, core và main. Chuyển m25_env về backend_api và serve_landing về landing. | Biết chỗ sửa lỗi và kiểm tra hợp đồng. | Dùng file và hàng đợi local, chưa có phân quyền đa khách hàng. |
| Dashboard ưu tiên thao tác | Tham khảo hướng Linear, PostHog, Twenty, Cogover. Tách ảnh và model, giữ theme và bốn vị trí điều hướng. | Quy trình nhập, chạy, duyệt, so sánh rõ hơn. | Biểu đồ còn nặng. Chỉnh nhãn cần xuất thủ công. |
| Benchmark và đánh giá | Mapping GT, nhóm A/B, Series, cache, SSE, log, preview và CSV. | So sánh theo cùng điều kiện, truy được từng ảnh. | Phải kiểm tra phạm vi lớp, phiên bản và thiết bị. |
| Người dùng upload Docker image | Chọn Dynamic Container. Hiện có tab thứ ba, Image Manager, kho TAR và vòng đời mẫu Python hoặc Docker theo job. | Kiểm tra được duyệt, cấp, hủy và thu hồi bằng dữ liệu giả. | Chỉ chạy mẫu nội bộ do người vận hành ghim ID. Chưa có VM và registry cho image ngoài. |
| 503 ở health | Đã xác nhận worker cổng 9000 thiếu, khởi động lại đưa API về 200. UI nay phân biệt lỗi Sandbox. | Không phải đoán lỗi FE hay GPU. | Mỗi phiên local phải tự chạy đủ dịch vụ. |

## Mốc Git

Trên phoebin-fullstack đã có 2cd351d (script), 6b7a4a4 (backend), 2987a39 (frontend và landing), b2d12d5 (docs). Mốc tiếp theo gồm f9b3cdc (mô phỏng), ec14cf1 (duyệt và xuất), db8ac95 (tài liệu), bc1acc0 (Docker mẫu) và af73518 (demo). [Lịch sử từ ngày đầu](HISTORY.md) ghi rõ căn cứ và phạm vi.

Đợt rà soát thêm kiểm tra URL sai, nhãn theo từng ảnh, lỗi đọc file, hiển thị mobile và tham số rounds. [Xem kết quả và phạm vi chưa thử](TEST_PIPELINE.md). [Bảng phân công do nhóm cung cấp](https://docs.google.com/spreadsheets/d/1hCrL4imftcFFjLVsLc3swtffZWC8qfpSBR_dAjtDpSE/edit?usp=sharing) cần quyền truy cập riêng.
