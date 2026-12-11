# Hướng dẫn chạy & làm việc với Frontend (bản giao diện mới)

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

Backend chạy riêng ở thư mục gốc dự án (xem `README.md`):

```bash
uvicorn backend_api.main:app --host 0.0.0.0 --port 8000 --workers 1
```

Frontend gọi backend tại `http://127.0.0.1:8000`. Muốn đổi địa chỉ: tạo file `frontend/.env.local` với nội dung
`VITE_API_URL=http://<ip-may-backend>:8000` rồi chạy lại `npm run dev`.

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
localStorage.removeItem("ui:theme:v2"); location.reload();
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

**Đổi giao diện (bản "Noir" — tối giản đen/trắng, nền khói động):**
- Theme mặc định mới **Noir** (đen đơn sắc) và bản sáng **Frost**; 10 bộ màu cũ vẫn còn trong nút **Giao diện**. Tự lưu lựa chọn (key `ui:theme:v2`, nên lần đầu mở bản mới sẽ thấy Noir).
- Sidebar trái được thay bằng **thanh điều hướng nổi** ở trên, xếp theo thứ tự quy trình: Library → Benchmark → Workspace → Reports. Màn hẹp (< 1024px) có thêm một hàng menu bên dưới.
- Nền **khói động**: khối sáng mờ trôi chậm, dải sáng cong có đốm sáng chạy dọc, nghiêng nhẹ theo chuột, phủ hạt nhiễu (`SmokeBackdrop.tsx`).
- Đầu mỗi trang là **hero**: nhãn bước, tiêu đề lớn hiện dần, dòng "Cuộn xuống" (bấm biểu tượng chuột để cuộn tới nội dung).
- Nút bo tròn: nút chính có chữ cuộn lên + quầng sáng khi hover, nút phụ có vệt sáng lướt qua, nhấn thì co nhẹ.
- Card bo góc lớn, có đốm sáng theo con trỏ và hiện dần khi cuộn tới. Mọi hiệu ứng tự tắt nếu máy bật "giảm chuyển động".
- Endpoint API chuyển xuống chân trang.
- Biểu đồ đổi màu theo theme; model **A luôn xanh dương, B luôn cam** để dễ so sánh.
- Sửa lỗi: modal (vd. "Upload model") có lúc hiện lệch khỏi màn hình do hiệu ứng xuất hiện giữ `transform` — nay modal render qua portal và hiệu ứng dùng fill `backwards`.
- Sửa lỗi hiển thị nhỏ: bảng lệch cột (Library, Reports), cảnh báo `.pt` bị lặp, thanh upload đứng 0%, chú thích biểu đồ đè trục X.

**File mới đáng chú ý:**

| File | Vai trò |
|---|---|
| `src/lib/theme.ts` | Danh sách theme, lưu/đổi theme, hook `useTheme()` |
| `src/components/ui/ThemePicker.tsx` | Nút & bảng chọn giao diện |
| `src/components/ui/Icon.tsx` | Bộ icon SVG dùng chung |
| `src/components/ui/PageHeader.tsx` | Hero đầu mỗi trang (nhãn bước, tiêu đề, gợi ý cuộn) |
| `src/components/ui/Topbar.tsx` | Thanh điều hướng nổi + trạng thái backend + nút Hướng dẫn |
| `src/components/ui/SmokeBackdrop.tsx` | Nền khói động phía sau toàn app |
| `src/components/ui/Footer.tsx`, `BrandMark.tsx` | Chân trang (endpoint API) và logo |
| `src/index.css` | Biến màu của 12 theme + style dùng chung (`.field`, `.eyebrow`, `.pill`, `.btn-sheen`, …) |

---

## 6. Quy ước khi viết thêm giao diện (để không phá theme)

- **Không dùng mã màu cứng** (`#1f2937`, `bg-[#0b203a]`…). Dùng token: `bg-surface`, `bg-surface-2`, `border-border`, `text-fg`, `text-muted`, `text-accent`, `bg-ok/10`, `text-danger`… → tự đổi theo theme.
- Ô nhập liệu: dùng class **`field`** (`<input className="field w-full" />`).
- Card có màu: `<Card title="..." icon="model" tone="accent">` — `tone` nhận `accent` | `accent-2` | `accent-3` | `neutral`.
- Icon: `<Icon name="upload" size={14} />` (xem danh sách tên trong `Icon.tsx`).
- Thêm theme mới: thêm khối `[data-theme="ten-moi"] { ... }` trong `index.css` **và** thêm 1 mục vào `THEMES` trong `src/lib/theme.ts`.
