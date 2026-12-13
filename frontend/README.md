# M25 Prelabel Metrics · React và Vite

Chạy từ gốc repo bằng `npm.cmd --prefix frontend run dev` sau khi cài dependency. Vite dùng FRONTEND_URL và VITE_API_URL của dự án. Bản Nginx dùng /api. Không đưa khóa vào VITE_*.

Trang Thư viện nằm ở src/pages/Library.tsx. ModelUpload dùng chung với Benchmark. CustomApi và DockerImages có luồng cấp quyền khác nhau. [Bài kiểm tra bằng một ảnh](../docs/HUONG_DAN_SU_DUNG.md#thử-ngay-với-một-ảnh) giúp kiểm tra từ upload đến xuất nhãn.

[Chạy cùng API và worker](../docs/README.md) · [Màn hình, cấu hình và cách sửa](../docs/FRONTEND.md) · [Kiểm thử](../docs/TEST_PIPELINE.md)
