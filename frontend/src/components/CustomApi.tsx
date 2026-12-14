import { useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { http, request } from "../api/client";
import type { ModelItem } from "../api/schema";
import { isManagedModel, modelKeys } from "../api/models";
import { useModels, useDeleteModel, useDemoMode } from "../hooks/useQueries";
import { Button } from "./ui/Button";
import { Card } from "./ui/Card";
import { ErrorBanner } from "./ui/ErrorBanner";
import { ProcessSteps } from "./ui/ProcessSteps";

type Connection = { name: string; classes: Record<string, string> };

export function CustomApi() {
  const [url, setUrl] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [editing, setEditing] = useState<ModelItem>();
  const nameInput = useRef<HTMLInputElement>(null);
  const models = useModels();
  const demo = useDemoMode();
  const remove = useDeleteModel();
  const client = useQueryClient();
  const connections = models.data?.models?.filter(m => m.type === "external" && !isManagedModel(m.name));
  const check = useMutation({
    mutationFn: async (name?: string): Promise<Connection> => {
      if (!name) {
        const body = { url: url.trim(), display_name: displayName.trim() };
        return editing
          ? request<Connection>("PUT", `/models/${encodeURIComponent(editing.name)}/api`, { ...body, expected_sha256: editing.sha256 })
          : http.post<Connection>("/models/connect-api", body);
      }
      const classes = await http.get<Connection["classes"]>(`/models/${encodeURIComponent(name)}/classes?framework=external`);
      return { name, classes };
    },
    onSuccess: async (_, name) => {
      if (!name) {
        fillForm();
        await client.invalidateQueries({ queryKey: modelKeys.root });
      }
    },
  });

  function fillForm(model?: ModelItem) {
    setEditing(model);
    setDisplayName(model?.display_name ?? "");
    setUrl(model?.api_url ?? "");
    remove.reset();
  }

  const busy = check.isPending || remove.isPending;
  const existing = !!check.variables;
  const locked = busy || !!editing;
  return <Card title={editing ? "Sửa Custom API" : "Thêm Custom API"} icon="model" className="[overflow-wrap:anywhere]"
    subtitle={editing ? `Đang sửa ${editing.name}. Nếu kiểm tra thất bại, cấu hình cũ vẫn được giữ.` : "Đăng ký dịch vụ mới hoặc quản lý các API đã có bên dưới."}>
    <div className="space-y-4">
      <form className="flex flex-wrap items-end gap-3" onSubmit={e => {
        e.preventDefault();
        check.mutate(undefined);
      }}>
        <label className="min-w-0 flex-auto basis-48">
          <span className="form-label">Tên hiển thị</span>
          <input ref={nameInput} className="field w-full" maxLength={64} value={displayName} disabled={busy}
            title="Tối đa 64 ký tự. Dùng chữ, số, khoảng trắng và các dấu . _ ( ) -" placeholder="Tự đặt theo URL nếu bỏ trống" onChange={e => { setDisplayName(e.target.value); check.reset(); }} />
        </label>
        <label className="min-w-0 flex-auto basis-64">
          <span className="form-label">URL gốc của Model API</span>
          <input type="url" required maxLength={2048} autoComplete="off" placeholder="https://model.example.org/v1"
            className="field w-full" value={url} disabled={busy} aria-describedby="api-url-help"
            onChange={e => { setUrl(e.target.value); check.reset(); }} />
        </label>
        <Button type="submit" variant="primary" disabled={busy || !url.trim()}>{check.isPending && !existing ? "Đang kiểm tra…" : editing ? "Kiểm tra và lưu" : "Kiểm tra và thêm"}</Button>
        {editing && <Button disabled={busy} onClick={() => { fillForm(); check.reset(); }}>Hủy sửa</Button>}
      </form>
      <p id="api-url-help" className="text-sm leading-relaxed text-muted">{demo ? "Demo · Dùng HTTPS công khai (IPv4, cổng 443) hoặc URL đã được cấp phép." : "Dán URL gốc do quản trị viên cấp."} Bỏ đuôi /predict, mật khẩu và token. M25 chỉ gửi ảnh khi bạn xác nhận chạy Benchmark.</p>
      <details className="text-sm">
        <summary className="cursor-pointer text-accent">Yêu cầu kết nối API</summary>
        <p className="mt-2 leading-relaxed">Với địa chỉ nội bộ, gửi URL cho quản trị viên để cấp quyền truy cập từ worker. Dịch vụ cần GET /health, GET /classes và POST /predict nhận image, conf, iou. Nếu đã bật YOLO nội bộ, tìm yolo-person bên dưới hoặc đăng ký <code className="break-all">http://127.0.0.1:19100</code> từ mạng của worker.</p>
      </details>
      <Link className="inline-block text-sm text-accent" to="/docs?tab=api">Xem Workflow Custom API và hợp đồng HTTP</Link>
      <ProcessSteps title={existing ? `Kiểm tra · ${check.variables}` : editing ? "Cập nhật API" : "Tiến trình đăng ký"}
        steps={[existing ? "Chọn API" : "Nhập URL", "Kiểm tra API", existing ? "Đã kết nối" : "Đã lưu"]}
        stage={check.isIdle ? 0 : check.isSuccess ? 2 : 1}
        state={check.isIdle ? "waiting" : check.isPending ? "active" : check.isError ? "stopped" : "done"}
        detail={check.isPending ? "Đang xác minh kết nối và đọc danh sách lớp qua /health và /classes."
          : check.isSuccess ? "Đã đọc được lớp. Mở Benchmark và chạy một ảnh thử để kiểm tra /predict." : check.isIdle ? "Nhập URL gốc hoặc chọn một API trong danh sách." : undefined}/>
      {check.error && <ErrorBanner error={check.error} />}
      {check.data && <div role="status" className="space-y-2 rounded-lg border border-border bg-surface-2 p-4">
        <p className="break-all font-medium">Đã kết nối · {check.data.name}</p>
        <p className="break-words text-sm text-muted">Lớp nhận được · {Object.values(check.data.classes).join(", ")}</p>
        <Link className="primary-link" to={`/benchmark?new=1&model=${encodeURIComponent(check.data.name)}`}>Mở Benchmark</Link>
      </div>}
      <h3 className="border-t border-border pt-4 font-semibold">API đã đăng ký</h3>
      {remove.error && <ErrorBanner error={remove.error} />}
      {models.error && <ErrorBanner error={models.error} />}
      {models.isLoading && <p>Đang đọc danh sách…</p>}
      {connections?.length === 0 && <p className="text-sm text-muted">Chưa có dịch vụ trong thư viện.</p>}
      {connections?.map(m => <div key={m.name} className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0 flex-auto basis-48 break-all">
          <strong>{m.display_name || m.name}</strong>
          <p className="text-xs text-muted">{m.api_url ?? "Cấu hình do quản trị viên quản lý"}</p>
        </div>
        {m.api_url && <>
          <Button size="sm" disabled={locked} onClick={() => {
            fillForm(m); check.reset(); nameInput.current?.focus();
          }}>Sửa API</Button>
          <Button variant="danger" size="sm" disabled={locked} onClick={() => {
            if (!confirm("Xóa " + (m.display_name || m.name) + " (" + m.api_url + ") khỏi thư viện chung? Dịch vụ gốc vẫn hoạt động.")) return;
            remove.mutate(m.name, { onSuccess: () => {
              if (check.data?.name === m.name || check.variables === m.name) check.reset();
            } });
          }}>Xóa API</Button>
        </>}
        <Button size="sm" disabled={locked} onClick={() => check.mutate(m.name)}>{check.isPending && check.variables === m.name ? "Đang kiểm tra…" : "Kiểm tra kết nối"}</Button>
      </div>)}
    </div>
  </Card>;
}
