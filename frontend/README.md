# M25 Prelabel Bench · React và Vite

Chạy từ gốc repo bằng `npm.cmd --prefix frontend run dev` sau khi cài dependency. Vite dùng FRONTEND_URL và VITE_API_URL của dự án. Bản Nginx dùng /api. Không đưa khóa vào VITE_*.

Trang Thư viện nằm ở [Library.tsx](src/pages/Library.tsx). ModelUpload dùng chung với Benchmark. [Bài kiểm tra bằng một ảnh](../docs/HUONG_DAN_SU_DUNG.md#thử-ngay-với-một-ảnh) đi từ upload đến xuất nhãn.

- [CustomApi](src/components/CustomApi.tsx) dùng `api_url` để hiện nút sửa và xóa. Khi lưu, gửi `expected_sha256` của kết nối đang sửa.
- [DockerImages](src/pages/DockerImages.tsx) lấy quyền từ backend. Sau mỗi lần sửa, [imageProcess](src/lib/imageProcess.ts) tính tiến trình từ lần tiếp nhận mới nhất.
- Hai biểu mẫu làm mới danh sách model dùng chung với Benchmark. Dùng `npm.cmd --prefix frontend test`, `npm.cmd --prefix frontend run lint` và `npm.cmd --prefix frontend run build` để kiểm tra.

[Chạy cùng API và worker](../docs/README.md) · [Màn hình, cấu hình và cách sửa](../docs/FRONTEND.md) · [Kiểm thử](../docs/TEST_PIPELINE.md)
