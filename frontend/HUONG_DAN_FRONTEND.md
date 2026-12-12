# Hướng dẫn chạy & làm việc với Frontend (bản giao diện mới)

> [Runner 2D](../docs/RUNNERS.md) · Chọn runner đúng cho từng checkpoint trong Benchmark, kiểm tra từng dòng GT và loại lớp không hỗ trợ khỏi phạm vi chung trước khi chạy.


Tài liệu này dành cho mọi người trong nhóm khi pull nhánh giao diện mới về. Đọc phần **1–3** trước khi chạy; phần **4** tra cứu khi gặp lỗi.

---

## 1. Yêu cầu trước khi chạy

| Thứ cần có | Phiên bản | Kiểm tra bằng |
|---|---|---|
| Node.js | **≥ 20.19** hoặc **≥ 22.12** (khuyên dùng Node 22 LTS) | `node -v` |
| npm | đi kèm Node | `npm -v` |

> ⚠️ **Node 20.18 trở xuống sẽ KHÔNG chạy được** (Vite 8 cần Node mới). Đây là lỗi hay gặp nhất — xem mục 4.1.

Nếu dùng `nvm` / `fnm`: trong thư mục `frontend` có file `.nvmrc` → chạy `nvm use` (hoặc `fnm use`) là đúng phiên bản.

---

## 2. Chạy lần đầu (hoặc sau khi pull)

```bash
cd frontend
npm install        # BẮT BUỘC chạy lại vì nhánh này thêm 2 gói font
npm run dev        # mở http://127.0.0.1:3000
```

Backend chạy riêng ở thư mục gốc dự án (xem [README.md](../docs/README.md)):

```bash
python -m backend_api
```

Đặt `VITE_API_URL` và `FRONTEND_URL` trong `.env` tại gốc repo. Khởi động lại backend và Vite sau khi đổi. Lệnh `npm run gen:types` đọc cùng địa chỉ API khi chạy trong frontend/.

---

## 3. Trước khi commit — checklist

```bash
cd frontend
npx tsc --noEmit -p tsconfig.app.json   # kiểm tra kiểu
npm run lint                            # ESLint
npm run build                           # build thử
```

- Tạo file mới thì nhớ **`git add`** file đó. Quên add → người khác pull về build lỗi "Cannot find module".
- Sửa `package.json` thì commit kèm **`package-lock.json`**.
- **Không** commit `node_modules/`, `dist/`, `.env.local` (đã có trong `.gitignore`).

---

## 4. Lỗi thường gặp & cách sửa

### 4.1. `Cannot find module '@rolldown/binding-win32-x64-msvc'` (hoặc `binding-linux-…`, `binding-darwin-…`)

**Nguyên nhân:** Node quá cũ (< 20.19). npm bỏ qua gói native của Vite vì không hợp phiên bản Node, nên Vite không khởi động được. Thường kèm cảnh báo `EBADENGINE` khi `npm install`.

**Cách sửa đúng:**
1. Cài Node 22 LTS (https://nodejs.org).
2. Xoá `frontend/node_modules` rồi chạy lại `npm install`.

**Cách chữa cháy tạm** (khi chưa nâng Node được — chỉ dùng trên máy mình, không commit):
```bash
npm install --no-save --force @rolldown/binding-win32-x64-msvc@1.4.0
```
(đổi `win32-x64-msvc` theo hệ điều hành; phiên bản lấy trong `package-lock.json`).

### 4.2. Không thấy font mới / build báo không tìm thấy `@fontsource/...`

**Nguyên nhân:** chưa chạy `npm install` sau khi pull. **Sửa:** `npm install`.

### 4.3. `Port 3000 is already in use`

Vite được cấu hình cố định cổng 3000 (`strictPort`). Tắt tiến trình đang giữ cổng (một cửa sổ `npm run dev` khác), hoặc trên Windows:
```powershell
netstat -ano | findstr :3000
taskkill /PID <PID> /F
```

### 4.4. Góc trên hiện **"Backend offline"**, các trang báo `network_error`

Frontend vẫn chạy bình thường, chỉ là chưa kết nối được backend.
- Kiểm tra backend đã chạy ở cổng 8000 chưa: mở `http://127.0.0.1:8000/health`.
- Nếu backend ở máy khác → đặt `VITE_API_URL` (mục 2).

### 4.5. Badge GPU / số liệu hiển thị "lạ"

Thanh trên cùng hiển thị **đúng những gì backend trả về** ở `/health` (tên GPU, CUDA/CPU, version). Nếu thấy giá trị không khớp máy mình → đang kết nối nhầm backend (kiểm tra cổng 8000 đang do chương trình nào chạy).

### 4.6. Giao diện bị "kẹt" màu lạ / muốn về mặc định

Theme đang chọn được lưu trong trình duyệt. Bấm nút **Giao diện** ở góc trên bên phải để đổi lại, hoặc mở DevTools → Console:
```js
localStorage.removeItem("ui:theme"); location.reload();
```

### 4.7. Git báo sửa cả file dù chỉ đổi vài dòng

Do khác kiểu xuống dòng (CRLF ↔ LF). Repo hiện lưu phần lớn file `.tsx` ở dạng **CRLF**. Trên Windows nên để `git config core.autocrlf true`; khi dùng công cụ tự sửa file (sed, script…) kiểm tra lại bằng `git diff --stat` trước khi commit.

### 4.8. Lỗi kiểu TypeScript sau khi backend đổi API

`src/api/schema.d.ts` được **sinh tự động** — không sửa tay. Khi backend đang chạy:
```bash
npm run gen:types
```

---

## 5. Những gì thay đổi trong bản giao diện này

**Không đổi:** route, logic gọi API (`src/api/`), hooks (`src/hooks/`), dữ liệu gửi lên backend. → Backend không cần sửa gì.

**Đổi giao diện:**
- Hệ màu & font mới (Be Vietnam Pro cho chữ, JetBrains Mono cho số liệu) — tự host qua npm, **không cần mạng** khi chạy.
- **Nút "Giao diện"** (góc trên phải): 10 bộ màu — 5 tối, 5 sáng (trắng/kem + cam). Tự lưu lựa chọn.
- Card có màu nhấn, icon SVG, hiệu ứng chuyển trang/modal mượt (tự tắt nếu máy bật "giảm chuyển động").
- Biểu đồ đổi màu theo theme; model **A luôn xanh dương, B luôn cam** để dễ so sánh.
- Sửa lỗi hiển thị nhỏ: bảng lệch cột (Library, Reports), cảnh báo `.pt` bị lặp, thanh upload đứng 0%, chú thích biểu đồ đè trục X.

**File mới đáng chú ý:**

| File | Vai trò |
|---|---|
| `src/lib/theme.ts` | Danh sách theme, lưu/đổi theme, hook `useTheme()` |
| `src/components/ui/ThemePicker.tsx` | Nút & bảng chọn giao diện |
| `src/components/ui/Icon.tsx` | Bộ icon SVG dùng chung |
| `src/components/ui/PageHeader.tsx` | Tiêu đề đầu mỗi trang |
| `src/index.css` | Biến màu của 10 theme + style dùng chung (`.field`, `.eyebrow`, …) |

---

## 6. Quy ước khi viết thêm giao diện (để không phá theme)

- **Không dùng mã màu cứng** (`#1f2937`, `bg-[#0b203a]`…). Dùng token: `bg-surface`, `bg-surface-2`, `border-border`, `text-fg`, `text-muted`, `text-accent`, `bg-ok/10`, `text-danger`… → tự đổi theo theme.
- Ô nhập liệu: dùng class **`field`** (`<input className="field w-full" />`).
- Card có màu: `<Card title="..." icon="model" tone="accent">` — `tone` nhận `accent` | `accent-2` | `accent-3` | `neutral`.
- Icon: `<Icon name="upload" size={14} />` (xem danh sách tên trong `Icon.tsx`).
- Thêm theme mới: thêm khối `[data-theme="ten-moi"] { ... }` trong `index.css` **và** thêm 1 mục vào `THEMES` trong `src/lib/theme.ts`.
