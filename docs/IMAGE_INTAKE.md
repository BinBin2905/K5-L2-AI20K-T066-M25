# Thiết kế tiếp nhận Docker image cho M25

**Trạng thái đề xuất.** Bản local hiện chỉ cho chọn dịch vụ đã đăng ký. POST /models từ chối .tar, .api và .py. Chưa có endpoint nhận image, tiến trình nạp image hay trình điều phối container. Không cho người dùng tự mở endpoint qua URL trong form.

## Chọn cách tích hợp

| Nhu cầu | Cách làm |
|---|---|
| Đã có nhãn dự đoán | Nhập ZIP, dữ liệu giữ ở M25 |
| Đã có máy phục vụ model | Đăng ký API sau khi chủ dữ liệu phê duyệt |
| Chỉ có image | Kiểm duyệt ở khu vực cách ly, triển khai thành API, đăng ký như trên |
| Cần môi trường tạm cho từng job | Chỉ bật sau khi có phân quyền, quota, bộ điều phối và cách ly theo chủ dữ liệu |

## Luồng nhận file dự kiến

```mermaid
flowchart LR
  U[Thư viện · Gửi image] --> Q[Kho cách ly]
  Q --> V[Kiểm tra tĩnh]
  V --> S[Chạy thử bằng ảnh giả trong máy ảo tạm]
  S --> A[Người duyệt]
  A --> R[Registry riêng theo digest]
  R --> D[Triển khai dịch vụ]
  D --> M[Đăng ký API cho Benchmark]
  V --> X[Từ chối]
  S --> X
  A --> X
```

1. **Nhận file.** Tạo tab riêng với tên, phiên bản, nền tảng CPU/GPU, nguồn gốc, quyền sử dụng và file .tar. V1 chỉ nhận một image Linux đúng kiến trúc máy chạy, dạng Docker save. Từ chối filesystem export, Dockerfile, Compose, archive lồng ngoài quy cách và nhiều image. Chỉ mở tính năng cho tài khoản có quyền nộp image. Đặt hạn mức theo người nộp và dung lượng còn lại trước khi cấp phiên upload.
2. **Cách ly.** Stream file vào kho riêng ngoài workspace với ID sinh bởi server, giới hạn byte cả ở proxy lẫn ứng dụng. Tính SHA-256 của archive, ghi người nộp, thời gian, kích thước. Xóa phần dang dở nếu ngắt kết nối. Trả HTTP 202 và ID. Không nạp file vào Docker daemon của máy chạy Backend. Lệnh load có thể khôi phục cả tag, nên tag do người nộp đặt không quyết định image được chạy.
3. **Kiểm tra tĩnh.** Dùng máy kiểm tra dùng một lần, không có secret hoặc dữ liệu thật. Giới hạn số file, layer, kích thước sau giải nén và thời gian. Kiểm tra đường dẫn, liên kết, loại file, cấu trúc manifest, config, digest từng layer, nền tảng, entrypoint và user. Ghi SBOM, quét lỗ hổng, mã độc, secret và xác minh chữ ký theo chính sách. Thiếu kết quả hoặc lỗi công cụ thì giữ trong kho cách ly. Không trích xuất archive trực tiếp trên máy chủ.
4. **Chạy thử.** Mỗi image chưa tin cậy chạy trong máy ảo tạm riêng. Chỉ cho phép kênh kiểm thử đi vào, chặn kết nối ra và dịch vụ metadata. Không chia sẻ socket daemon, workspace, GPU mặc định hoặc credential của hạ tầng. Chạy non-root, filesystem chỉ đọc, thư mục tạm có hạn mức, bỏ capabilities, giới hạn PID, CPU, RAM, dung lượng log và thời gian. GPU cần node riêng với chính sách cấp phát phù hợp. Hủy môi trường khi hết giờ hoặc hoàn tất.
5. **Kiểm tra giao thức.** Dùng ảnh tổng hợp có và không có vật thể. Kiểm tra GET /health, GET /classes và POST /predict theo [RUNNERS.md](RUNNERS.md). Từ chối response quá lớn, ID ngoài danh sách, box sai hệ tọa độ, timeout và redirect. Quét đạt không chứng minh phần mềm an toàn.
6. **Phê duyệt.** Người duyệt xem báo cáo và phạm vi dữ liệu được phép xử lý. Lưu riêng SHA-256 file upload và digest manifest trong registry. Chỉ cho triển khai bằng digest đã duyệt. Thay image tạo phiên bản mới và duyệt lại. Hệ thống cấp URL HTTPS cố định, xác thực dịch vụ, không chuyển token của M25 vào image. Sandbox truyền từng ảnh sau khi có xác nhận. Không gửi GT hoặc toàn bộ workspace.
7. **Vận hành.** UI hiển thị trạng thái, lý do từ chối đã lọc và người duyệt. Ghi lại digest, phiên bản giao thức và quyết định chia sẻ ảnh trong job. Khi thu hồi, chặn dispatch mới, hủy job liên quan, dừng dịch vụ và giữ lịch sử kết quả. Có chính sách hết hạn archive và xóa dữ liệu theo tenant.

## Hợp đồng quản lý dự kiến

| Endpoint | Quyền | Kết quả |
|---|---|---|
| POST /image-submissions | Người nộp | 202, submission_id và trạng thái quarantined |
| GET /image-submissions/{id} | Chủ sở hữu hoặc người duyệt | Tiến độ và lý do đã lọc |
| POST /image-submissions/{id}/approve | Người duyệt độc lập | Chỉ nhận digest đã qua kiểm tra |
| POST /image-submissions/{id}/reject | Người duyệt | Lý do và lịch dọn dữ liệu |
| POST /image-submissions/{id}/revoke | Quản trị | Dừng cấp quyền dịch vụ |

Các trạng thái lần lượt là quarantined → scanning → testing → pending_review → approved → deploying → ready. Chỉ ready mới có thể chọn ở Benchmark. Rejected và revoked chặn mọi lần chạy mới. Lỗi triển khai giữ trạng thái failed và không công bố endpoint.

## Nếu cần container theo job

Một bộ điều phối riêng nhận job ID và digest đã phê duyệt từ hàng đợi. Kiểm tra quyền của tenant và giới hạn tài nguyên trước khi cấp máy ảo tạm. Sau health check, tạo endpoint dùng riêng cho job. Thu hồi endpoint và hủy máy ảo khi kết thúc, hủy job, timeout hoặc mất kết nối. Có tác vụ thu dọn phiên mồ côi. Backend và worker hiện tại không cần quyền quản lý Docker.

## Điều kiện trước khi mở upload

Kiểm thử từ chối archive lỗi, vượt quota, sai digest, sai nền tảng và chữ ký không hợp lệ. Kiểm tra quyền giữa hai tenant, thay phiên bản sau duyệt, thu hồi lúc job đang chạy, mất điện khi upload, timeout, dọn tài nguyên và việc image không đọc được dữ liệu ngoài phạm vi được cấp. Các kiểm thử hạ tầng này chưa thực hiện.

Tham khảo [Docker image load](https://docs.docker.com/reference/cli/docker/image/load/), [quyền Docker daemon](https://docs.docker.com/engine/security/), [giới hạn tài nguyên](https://docs.docker.com/engine/containers/resource_constraints/) và [OWASP File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).
