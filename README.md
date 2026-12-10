Để chạy server backend gõ lệnh:  uvicorn backend_api.main:app --host 0.0.0.0 --port 8000 --workers 1  

Để chạy frontend -> vào frontend: npm install (lần đầu hoặc khi package.json đổi), rồi npm run dev
Yêu cầu Node.js >= 20.19 hoặc >= 22.12 (khuyên dùng Node 22 LTS, xem frontend/.nvmrc). Node cũ hơn sẽ báo thiếu @rolldown/binding khi chạy Vite.

workflow: 
- user vào library để up ảnh + gt ( auto convert sang format yolo nếu không chọn mục ann_format ), gt sẽ luôn đi kèm với 1 một dataset images, phải là file zip để upload
- vào benchmark, chọn model đang có sẵn hoặc up lên để test
