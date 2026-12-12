# Nghiệm thu Q1–Q6

> [Runner 2D](../docs/RUNNERS.md) · Đã kiểm thử đối chiếu PT và ONNX, cache worker và giao thức Docker. Kết quả mới nằm trong [TEST_PIPELINE.md](../docs/TEST_PIPELINE.md).


## Phạm vi và tiêu chí

Áp dụng prompt trên `backend_api.main:app`, React trong `frontend/` và script chuyển GT hiện có. Backend dùng một Uvicorn worker theo README. Kiểm thử ghi vào `audit/tmp/`. Kết quả phân biệt PASS (đã chạy), STATIC (đã đọc code) và BLOCKED (chưa có điều kiện hoặc quyền duyệt).

| Mục | Thay đổi và nơi kiểm chứng | Kết quả |
| --- | --- | --- |
| Q1 | `backend_api/routers/uploads.py`, `services/upload_service.py`, `routers/models.py`, `services/model_service.py`, `logging_conf.py`. Điều chỉnh multipart, bỏ sao chép ZIP, đo các pha. `python audit/upload_probe.py before` và `after` chạy cả bốn fixture qua Uvicorn. | PASS — 2.000 file 400 → 200, health tối đa 275,6 ms sau sửa. Xem bảng và giới hạn trong `UPLOAD_DIAGNOSIS.md`. |
| Q1 / GT | `backend_api/services/upload_service.py`, `backend_api/test_upload_flow.py`. GT ZIP COCO chỉ để lại `gt_yolo`; GT mặc định vẫn phát hiện được định dạng nguồn; giữ liên kết ảnh. | PASS — pytest kiểm tra dữ liệu trên đĩa và metadata. |
| Q2 | `frontend/src/components/ui/UploadForm.tsx`, `lib/uploadState.ts`, `pages/Library.tsx`, `pages/Benchmark.tsx`, `api/uploads.ts`, `api/models.ts`, `hooks/useQueries.ts`. Dùng chung bộ chọn, validate, tiến trình XHR, cancel và phản hồi lỗi. | PASS — browser /library hiện tức thì tên hai ZIP, với một ZIP nút bị khóa, đủ ZIP thì gửi và danh sách tăng lên 1 ảnh + 1 GT. Vitest xác nhận chuyển trạng thái, lỗi, hủy, thử lại. |
| Q2 | Đo tiến trình trong 1 giây với ZIP 150 MiB, thử hủy XHR và điều hướng khi đang truyền. | STATIC — UI chuyển sang đang tải trước khi gọi XHR; trạng thái unmount không gọi abort. Có cảnh báo native khi đóng/tải lại trang trong lúc đang gửi hoặc xử lý. Chưa đo latency hoặc hủy/chuyển trang khi chạy ZIP lớn trong browser. |
| Q4 | `backend_api/services/series_service.py`, `services/job_service.py`, `services/compare_service.py`. Backend series giữ dataset/config và danh sách round; mỗi round giữ group_id và job_ids; mỗi job có slot. UI gọi tập này là Benchmark và gọi mỗi round là Series. `frontend/src/components/SeriesResults.tsx` xử lý chọn round và gọi compare cho từng slot. | PASS — hai lượt A+B hoàn tất; Reports tự nạp A+B của lượt đã chọn và hiện bốn cột model/Series cùng Δ theo slot. Vitest thử tập slot thiếu/khác. |
| Q4 | Case Series một job, đang chạy, lỗi. Backend trả trạng thái từng slot; UI cập nhật trạng thái và ghi console dev. | STATIC — đã rà nhánh hiển thị cho mỗi tình huống; chưa tái hiện đủ ba tình huống ở Reports. |
| Q4 | So sánh `class_map` và Δ cho metric ngoài phạm vi API. | BLOCKED — API hiện không so `class_map` và chỉ trả Δ giới hạn. Đề xuất API-01/API-02, chờ duyệt. |
| Q3 | `frontend/src/components/MetricTabs.tsx`, `content/metricGroups.ts`, `components/ComparisonView.tsx`, `components/ui/Tabs.tsx`. Một cấu hình bảy nhóm, lọc panel rỗng, bảng và chart. | PASS — xem mAP của một job và bốn kết quả Series trên browser. Dùng phím mũi tên đổi tab. Vitest kiểm tra nhóm threshold. Chưa xem đủ mọi metric bằng browser. |
| Q5 | `frontend/src/App.tsx`, `index.css`, `components/ui/Sidebar.tsx`, `pages/Workspace.tsx`. Đổi vị trí, lưu lựa chọn, giảm kích thước Konva theo nội dung. | PASS — browser 1280/1024/768/600 px, lần lượt left/right/top/bottom không tràn main. Reload giữ trạng thái thu gọn. ECharts 844 → 684 px khi mở sidebar và đổi tab, Konva 826 → 410 px khi mở sidebar. |
| Q6 | `frontend/src/pages/Benchmark.tsx`, `components/RobotMascot.tsx`, `lib/mascotState.ts`. Tiến trình, log cuối, kết quả, URL group và robot. | PASS — tạo job CPU từ UI, tự chuyển tab, job hoàn tất, mascot báo hoàn tất, reload khôi phục nhóm. Vitest kiểm tra sáu trạng thái mascot. |
| Q6 | Hủy job khi đang chạy và nhóm có job lỗi. | STATIC — nối nút hủy với API có sẵn, chưa tái hiện bằng UI. |

## Lệnh kiểm tra

- PASS — `npm --prefix frontend run build` chạy cả hai lệnh typecheck và Vite. Vite cảnh báo bundle JS vượt 500 kB.
- PASS — `npm --prefix frontend run lint`, `npm --prefix frontend test` (15 test).
- PASS — `python -m pytest -q --basetemp audit/tmp/pytest-final backend_api/test_upload_flow.py script/test/test_metrics.py` (13 test).
- Browser tích hợp tại `http://127.0.0.1:5177/` qua proxy dev đến Uvicorn 8766. Thử Library → Benchmark → Reports → Workspace. Lượt kiểm thử không ghi lỗi console trên các bước đã kiểm tra.

## Câu hỏi cần chốt

1. Dùng tên **Benchmark** cho backend series và **Series** cho round/group đúng như đề xuất hiện tại?
2. Bộ chọn hai Series chạy trong cùng Benchmark. Có cần chọn Series thuộc hai Benchmark khác nhau khi backend xác nhận công bằng?
3. So `class_map` riêng khi so cùng slot hay cho mọi cặp job? Có cần Δ theo lớp và các chỉ số còn thiếu trong API?

## Workspace và event thông báo

| Luồng | Kiểm chứng | Kết quả |
| --- | --- | --- |
| Màu Series và resize | Mở Workspace, đọc màu viền của bốn job cùng Series. Mở ảnh fixture có một prediction, bấm trong khung và kéo tay nắm cạnh ngang. | PASS — bốn job cùng màu; khung rộng ra và UI báo chưa lưu lên server. |
| Mở lại job | Chạy job CPU, sang Library, vào lại Benchmark qua menu, rồi hủy. | PASS — tab Tiến trình vẫn hiện job đang chạy, SSE báo job đã hủy. |
| Upload theo ID | Dùng HTTP localhost và header `X-Event-Id`, theo dõi luồng SSE suốt upload. Thử ngắt kết nối giữa multipart. | PASS — cùng ID cho `uploading` → `processing` → `done`, và cùng ID cho `uploading` → `cancelled`. Kiểm tra Library chỉ có một thông báo hoàn tất. |
| Hiển thị tiến độ | Gửi ZIP chậm qua HTTP localhost và quan sát thông báo ở Library. | PASS — thông báo hiện 74% và ETA khoảng 5 giây, không có spinner. |
| Lưu event | Đọc `audit/tmp/events-be.err` hoặc `api.log` của workspace thử. | PASS — có bản ghi `backend_api.events` khi đổi trạng thái của job và upload. |

Các test `backend_api/test_events.py` kiểm tra vòng đời upload trên ASGI, gồm thành công, thất bại, ngắt kết nối và chặn trạng thái cũ ghi đè sau khi kết thúc. Phần tối ưu gom nguồn thông báo vào một SSE và gom luồng cập nhật tọa độ box. Luồng SSE dùng bộ nhớ của một worker.
