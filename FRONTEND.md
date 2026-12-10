# Frontend M25 — hiện trạng theo code

## Mục tiêu và công nghệ

Ứng dụng React 19, TypeScript, Vite, TanStack Query, React Router, Konva và ECharts cho upload dữ liệu, chạy benchmark, xem ảnh và lịch sử. Nguồn: `frontend/package.json`, `frontend/src/App.tsx:1-43`.

## Chạy và cấu hình

Từ `frontend/`: `npm run dev` (port 3000 tại `127.0.0.1`, `frontend/vite.config.ts:6`), `npm run test`, `npm run lint`, `npm run build`. `VITE_API_URL` chọn backend; mặc định `http://127.0.0.1:8000` (`frontend/src/api/client.ts:4-6`). Backend cho CORS từ `localhost` và `127.0.0.1` port 3000 (`backend_api/main.py:36-46`). Không có Vite proxy; API gọi trực tiếp URL tuyệt đối, riêng `Workspace.tsx:29-38` hardcode URL backend và bỏ qua `VITE_API_URL` (F-11).

Hiện `npm run build` bị TypeScript 5.6.2 chặn bởi `erasableSyntaxOnly` (F-06), `npm run test` thiếu `jsdom` (F-07), lint có 6 lỗi. `npx vite build --outDir ../audit/frontend_dist` riêng đã chạy được. Chưa có kiểm thử trình duyệt.

## Cấu trúc và trang

`src/api/` chứa client và hàm endpoint; `src/hooks/` bọc TanStack Query và polling; `src/pages/` có bốn trang; `src/components/` chứa giao diện, chart và canvas; `src/lib/` chứa xử lý YOLO/format; `src/content/glossary.ts` chứa chú thích thuật ngữ. Điều hướng ở `src/App.tsx:25-40`; hướng dẫn trên trang dùng `PageGuide`, chú thích chỉ số dùng `MetricLabel`.

| Trang | Mục đích và API gọi | Trạng thái và giới hạn |
| --- | --- | --- |
| Library `/library` | Upload images/GT cùng hoặc riêng (`POST /uploads`, `/uploads/pair`, `/uploads/from-path`); xem/thay/xóa upload; upload/xóa model (`src/pages/Library.tsx`, `src/api/uploads.ts`, `models.ts`) | Dùng `ErrorBanner`, `EmptyState`, toast; tối đa 5.000 file và 2 GB ở UI, khác backend (F-10) |
| Benchmark `/benchmark` | Chọn 1–2 model, images, GT tùy chọn; `POST /jobs`, poll detail 2 giây, lấy log, `GET /compare?group_id=` (`src/pages/Benchmark.tsx:163-257`, `src/hooks/useJobPolling.ts:9-23`) | Có nút hủy, trạng thái job và chart; không tạo series/slot; route detail/log/cancel backend thiếu (F-01/F-02/F-04) |
| Workspace `/workspace` | Chọn job, lấy result và danh sách file upload; đọc GT và prelabel dạng YOLO, xem/chỉnh trên canvas, xuất `.txt` (`src/pages/Workspace.tsx:29-119`) | Ảnh từ `/uploads/{id}/files/{path}`; prelabel từ `/jobs/{id}/files/{stem}_prelabel/{relative_stem}.txt`; API job file/result thiếu (F-02); URL detail hardcode (F-11) |
| Reports `/reports` | Danh sách series, job; detail, so sánh, CSV, sửa/xóa (`src/pages/Reports.tsx`, `src/api/series.ts`, `compare.ts`) | Series list đọc sai `id` (F-05); job list schema sai (F-03); không tạo series ở UI (F-04) |

## Luồng dữ liệu Workspace

Ảnh và GT nằm trong upload backend; ảnh liệt kê qua `GET /uploads/{id}/files`. GT YOLO được đọc ở cùng stem ảnh với đuôi `.txt`; prelabel pipeline ghi 5 cột `class cx cy w h` theo đường dẫn tương đối (`script/pipeline.py:479-492`). `Workspace.tsx:78-90` ghép stem của ảnh với `<model_stem>_prelabel/<stem>.txt`; `script/pipeline.py:480-481` giữ thư mục con khi ghi prelabel. `per_image.file` cần đối chiếu bằng fixture thực trước khi chốt tương thích mọi dữ liệu.

## Vấn đề đã biết

Xem F-01 đến F-08, F-10, F-11 trong `audit/AUDIT_REPORT.md`. Tài liệu này mô tả code đang có; các luồng chưa chạy được không được coi là thiết kế mong muốn.

## Changelog

- 2026-12-10: Tạo từ code hiện tại để định vị trang, endpoint, dữ liệu Workspace và giới hạn đã xác minh trong đợt kiểm toán.

## Cập nhật sau sửa 2026-12-10

Các nhận định F-01–F-05, F-11 và F-12 phía trên là ảnh chụp trạng thái trước sửa. Benchmark hiện tạo được series, chạy một hoặc hai model theo slot A/B; Workspace mở được ảnh/prelabel; Reports đọc đúng danh sách job/series và so sánh các lượt theo baseline `first` hoặc `previous`. Đã kiểm tra trên giao diện với ảnh thử một file, `npm run test` (10 pass), lint và build production.
