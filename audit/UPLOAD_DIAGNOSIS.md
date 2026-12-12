# Q1 — Chẩn đoán upload

> [Runner 2D](../docs/RUNNERS.md) · Upload thành công chỉ xác nhận file được lưu. Kiểm tra tiếp endpoint lớp với đúng framework để phát hiện sai định dạng và kiến trúc.


Baseline chạy trước thay đổi bằng `python audit/upload_probe.py before`: Uvicorn localhost, một worker, asyncio debug, workspace `audit/tmp/before` và client HTTP ở tiến trình riêng. Poll đồng thời `/health` và `/jobs`.

- PASS — Starlette 1.10.0 và python-multipart 0.0.34. `Request.form()` mặc định 1.000 file, 1.000 field, 1 MiB mỗi part văn bản. Request 2.000 file nhận HTTP 400 trước khi vào service (log `audit/tmp/before.log`).
- STATIC — `backend_api/logging_conf.py:39` không đọc body. `backend_api/routers/uploads.py:41` và `backend_api/services/upload_service.py:175` đã đưa công việc ghi/convert sang thread pool. ZIP được parser đệm vào file tạm rồi service lại ghi một bản ZIP trước khi giải nén. Content hash cần đọc lại ảnh giải nén.
- STATIC — Thư mục tạm Windows trả về ổ C:, workspace kiểm thử trên ổ D:. Không có phép đo đối chứng antivirus hoặc phép đo khi chạy đồng thời một job suy luận.
- STATIC — `frontend/src/api/uploads.ts` gửi FormData bằng XHR, không gọi arrayBuffer, không có timeout/abort, và Library chưa truyền callback tiến trình cho upload ảnh/GT.

## So sánh trước và sau

| Dữ liệu | HTTP trước → sau | Tổng trước → sau (giây) | Max health trước → sau (ms) | Max jobs trước → sau (ms) |
| --- | --- | ---: | ---: | ---: |
| ZIP ảnh 149,95 MiB | 200 → 200 | 31,283 → 31,134 | 137,2 → 275,6 | 160,1 → 273,3 |
| 2.000 file lẻ | 400 → 200 | 0,545 (lỗi) → 3,641 | 84,7 → 91,5 | 107,2 → 113,3 |
| ZIP Supervisely | 200 → 200 | 2,304 → 1,560 | 71,1 → 69,0 | 90,4 → 71,6 |
| Model giả 300 MiB | 201 → 201 | 56,281 → 49,323 | 152,6 → 134,0 | 181,1 → 168,9 |

1. ZIP ảnh mất 31,134 giây từ client; service đo 2,240 giây (giải nén 0,371 s, hash 1,868 s, meta 0,001 s). Khoảng 28,9 giây còn lại nằm ngoài service, gồm gửi HTTP và multipart spool; đây là ước lượng, không phải thông lượng mạng thuần. Tốc độ tổng là 4,82 MiB/s trong môi trường có asyncio debug.
2. Giới hạn multipart 1.000 file gây lỗi ở bộ nhiều file. Sau sửa service mất 2,897 s, gồm ghi 1,269 s và hash 1,627 s. Route mở giới hạn theo cài đặt hiện có. ZIP đọc trực tiếp từ file spool.
3. Với GT, convert mất 0,741 s trong 1,387 s xử lý service. Đầu ra chỉ chứa YOLO; định dạng đầu vào vẫn hiện trong metadata.
4. PASS — trong phép đo này health thấp hơn 500 ms. Chưa tách thời gian antivirus, ghi file tạm và ghi/hash model trước/sau. Chênh lệch model giữa hai lần chạy không chứng minh tối ưu model.

## Xác nhận sau khi bổ sung log multipart

`python audit/upload_probe.py verified` (log `audit/tmp/verified.log`). `recv_parse` gồm đọc body qua HTTP, xử lý multipart và spool file. So sánh ghi Python thuần 150 MiB trên cùng workspace mất 0,048 giây với bộ đệm hệ điều hành. Phép đo này không cô lập phần mềm quét virus hoặc ổ tạm C:.

| Dữ liệu | HTTP | Tổng client (s) | Nhận + parse (s) | Ghi/giải nén (s) | Convert (s) | Hash (s) | Meta (s) | Max health/jobs (ms) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ZIP ảnh | 200 | 27,398 | 25,051 | 0,354 | 0 | 1,843 | 0,001 | 90,8 / 115,3 |
| 2.000 file | 200 | 3,964 | 0,462 | 1,481 | 0 | 1,710 | 0,002 | 103,0 / 120,0 |
| ZIP Supervisely | 200 | 1,599 | 0,044 | 0,182 | 0,734 | 0,503 | 0,002 | 54,8 / 71,1 |
| Model giả | 201 | 56,733 | 56,055 | 0,258 | — | 0,334 | 0,001 | 139,7 / 179,0 |

Với ZIP ảnh, pha nhận và parse chiếm khoảng 92% tổng thời gian; model giả khoảng 99%. Đây là lý do chính để hiển thị tiến trình truyền ngay khi gửi và tách thông báo xử lý server. Các phép đo không chứng minh một cải thiện ổn định về tổng thời gian upload cho ZIP lớn.
