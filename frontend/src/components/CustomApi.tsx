import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { http } from "../api/client";
import { isManagedModel, modelKeys } from "../api/models";
import { useModels } from "../hooks/useQueries";
import { Button } from "./ui/Button";
import { Card } from "./ui/Card";
import { ErrorBanner } from "./ui/ErrorBanner";

type Connection = { name: string; classes: Record<string, string> };

export function CustomApi() {
  const [url, setUrl] = useState("");
  const models = useModels();
  const client = useQueryClient();
  const connections = models.data?.models?.filter(m => m.type === "external" && !isManagedModel(m.name));
  const check = useMutation({
    mutationFn: async (name?: string): Promise<Connection> => {
      if (!name) return http.post<Connection>("/models/connect-api", { url: url.trim() });
      const classes = await http.get<Connection["classes"]>(`/models/${encodeURIComponent(name)}/classes?framework=external`);
      return { name, classes };
    },
    onSuccess: async (_, name) => {
      if (!name) {
        setUrl("");
        await client.invalidateQueries({ queryKey: modelKeys.root });
      }
    },
  });

  return <Card title="Thêm Custom API" icon="model" subtitle="Kết nối dịch vụ dự đoán ảnh qua HTTP.">
    <div className="space-y-4">
      <form className="flex flex-wrap items-end gap-3" onSubmit={e => {
        e.preventDefault();
        check.mutate(undefined);
      }}>
        <label className="min-w-0 flex-auto">
          <span className="form-label">URL gốc đã được duyệt</span>
          <input type="url" required maxLength={2048} autoComplete="off" placeholder="https://model.example.org/v1"
            className="field w-full" value={url} disabled={check.isPending}
            onChange={e => { setUrl(e.target.value); check.reset(); }} />
        </label>
        <Button type="submit" variant="primary" disabled={check.isPending || !url.trim()}>Kiểm tra và thêm</Button>
      </form>
      <p className="text-sm leading-relaxed text-muted">Dùng URL do quản trị viên cho phép, bỏ phần /predict và không nhập token.
        M25 kiểm tra /health và /classes trước khi lưu vào thư viện chung. Chỉ gửi ảnh khi bạn xác nhận chạy Benchmark.</p>
      <details className="text-sm">
        <summary className="cursor-pointer text-accent">Chưa có URL được duyệt?</summary>
        <p className="mt-2 leading-relaxed">Gửi tên model và URL gốc cho quản trị viên. Dịch vụ cần GET /health, GET /classes và POST /predict nhận image, conf, iou. Webhook.site chỉ nhận yêu cầu thử, không tạo dự đoán.</p>
      </details>
      {check.isPending && <p role="status">Đang kiểm tra dịch vụ…</p>}
      {check.error && <ErrorBanner error={check.error} />}
      {check.data && <div role="status" className="space-y-2 rounded-lg border border-border bg-surface-2 p-4">
        <p className="break-all font-medium">Đã kết nối · {check.data.name}</p>
        <p className="break-words text-sm text-muted">Lớp nhận được · {Object.values(check.data.classes).join(", ")}</p>
        <Link className="primary-link" to={`/benchmark?new=1&model=${encodeURIComponent(check.data.name)}`}>Mở Benchmark</Link>
      </div>}
      <h3 className="border-t border-border pt-4 font-semibold">API đã đăng ký</h3>
      {models.error && <ErrorBanner error={models.error} />}
      {models.isLoading && <p>Đang đọc danh sách…</p>}
      {connections?.length === 0 && <p className="text-sm text-muted">Chưa có dịch vụ trong thư viện.</p>}
      {connections?.map(m => <div key={m.name} className="flex flex-wrap items-center justify-between gap-2">
        <span className="break-all">{m.display_name || m.name}</span>
        <Button size="sm" disabled={check.isPending} onClick={() => check.mutate(m.name)}>Kiểm tra kết nối</Button>
      </div>)}
    </div>
  </Card>;
}
