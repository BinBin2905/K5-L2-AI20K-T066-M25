import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { apiUrl, parseErrPayload, request } from "../api/client";
import { modelKeys } from "../api/models";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";

type Entry = {
  id: string; name: string; version: string; fixture: boolean; docker?: boolean; state: string;
  digest: string | null; archive_sha256: string | null; history: string[];
  classes: Record<string, string>; report: string;
};
type Catalog = { role: "submit" | "review"; items: Entry[] };
const path = "/image-submissions";
const titles: Record<string, string> = {
  quarantined: "Cách ly", scanning: "Đọc cấu trúc", testing: "Thử API",
  pending_review: "Chờ duyệt", approved: "Đã duyệt", ready: "Sẵn sàng",
  rejected: "Từ chối", revoked: "Thu hồi", failed: "Lỗi",
};

export function DockerImages() {
  const [key, setKey] = useState("");
  const [session, setSession] = useState("");
  const [name, setName] = useState("");
  const [version, setVersion] = useState("1.0");
  const [fixture, setFixture] = useState(true);
  const [file, setFile] = useState<File>();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const qc = useQueryClient();
  const availability = useQuery({
    queryKey: ["image-manager-mode"],
    queryFn: () => request<{ mode: "docker" | "simulation" | "disabled" }>("GET", path + "/availability"),
    retry: false,
  });
  const mode = availability.data?.mode;
  const headers = { "X-Image-Key": key };
  const query = useQuery({
    queryKey: ["image-submissions", session],
    queryFn: () => request<Catalog>("GET", path, undefined, { headers }),
    enabled: !!session, retry: false, gcTime: 0,
    refetchInterval: q => q.state.data?.items.some(r => ["scanning","testing"].includes(r.state) ||
      r.report === "Chờ kiểm tra") ? 900 : 7000,
  });
  const data = query.data;
  async function change(action?: string) {
    setBusy(true);
    setMessage("");
    try {
      if (action) await request("POST", path + action, undefined, { headers });
      else if (fixture) await request("POST", path + "/fixtures", { name, version }, { headers });
      else {
        if (!file || !file.name.toLowerCase().endsWith(".tar") || !file.size || file.size > 16*1024*1024)
          throw new Error("Chọn TAR không nén, lớn hơn 0 byte và tối đa 16 MiB.");
        const result = await fetch(apiUrl(path + "?" + new URLSearchParams({name, version})), {
          method: "POST", body: file, headers: {...headers, "Content-Type": "application/x-tar"},
        });
        if (!result.ok) throw parseErrPayload(result.status, await result.json());
      }
      if (!action) setName("");
      await query.refetch();
      await qc.invalidateQueries({queryKey: modelKeys.root});
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return <div className="space-y-5">
    <Card title="Docker Images" icon="model" right={<Badge tone={mode === "docker" ? "ok" : "muted"}>
      {availability.isError ? "Không kết nối được" : mode === "docker" ? "Docker" : mode === "simulation" ? "Mô phỏng Python" : mode === "disabled" ? "Chưa bật" : "Đang kiểm tra…"}
    </Badge>} subtitle="Chỉ mẫu nội bộ đã duyệt mới chạy được. TAR tải lên chỉ được kiểm tra cấu trúc và cách ly.">
      {availability.isError || mode === "disabled" ? <div className="space-y-3 text-sm">
        <p role="status">{availability.isError ? "Không kết nối được Image Manager." : "Máy chủ chưa bật Image Manager."} Liên hệ người vận hành M25 để mở quyền dùng mẫu. Bạn không cần cài Docker trên máy cá nhân.</p>
        <Button onClick={() => availability.refetch()} disabled={availability.isFetching}>Kiểm tra lại</Button>
      </div> : mode && <>
      {!session && <p className="mb-4 text-sm leading-relaxed text-muted">Xin khóa người gửi từ quản trị viên để kiểm thử mẫu. Sau khi người duyệt xác nhận, chọn Mở Benchmark và nhập lại khóa người gửi. Không nhập khóa nội bộ của máy chủ.</p>}
      {!session ? <form className="flex flex-wrap items-end gap-3" onSubmit={e => {
        e.preventDefault(); setMessage(""); setKey(key.trim()); setSession(crypto.randomUUID());
      }}>
        <label className="block"><span className="form-label">Khóa người gửi hoặc người duyệt</span>
          <input className="field w-full" type="password" autoComplete="off" required value={key} onChange={e=>setKey(e.target.value)} />
        </label>
        <Button type="submit" variant="primary">Mở danh sách</Button>
      </form> : <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="text-sm">{data ? data.role === "review" ? "Người duyệt" : "Người gửi" : "Truy cập danh sách"}</span>
        <Button disabled={busy} onClick={()=>{setKey("");setSession("");setMessage("");setFile(undefined);}}>Đổi khóa</Button>
      </div>}
      {query.isLoading && <p role="status">Đang tải…</p>}
      {query.error && <p role="alert" className="text-danger">{query.error.message}</p>}
      {data?.role === "submit" && <form className="mt-4 space-y-4 border-t border-border pt-4" onSubmit={e=>{e.preventDefault();void change();}}>
        <div className="grid gap-4 sm:grid-cols-3">
          <label><span className="form-label">Nguồn</span>
            <select className="field w-full" value={fixture ? "demo" : "tar"} onChange={e=>{setFixture(e.target.value==="demo");setFile(undefined);}}>
              <option value="demo">Mẫu M25 · person</option><option value="tar">Tệp TAR · chỉ kiểm tra</option>
            </select></label>
          <label><span className="form-label">Tên image</span><input className="field w-full" required maxLength={64} value={name} onChange={e=>setName(e.target.value)}/></label>
          <label><span className="form-label">Phiên bản</span><input className="field w-full" required maxLength={32} value={version} onChange={e=>setVersion(e.target.value)}/></label>
        </div>
        {!fixture && <label className="block"><span className="form-label">TAR Linux AMD64 / ARM64 · tối đa 16 MiB</span>
          <input type="file" accept=".tar" required onChange={e=>setFile(e.target.files?.[0])}/></label>}
        <Button variant="primary" type="submit" disabled={busy}>{busy ? "Đang gửi…" : fixture ? "Kiểm thử mẫu" : "Gửi vào khu cách ly"}</Button>
      </form>}
      {message && <p className="mt-3 text-danger" role="alert">{message}</p>}
      </>}
    </Card>
    {data && <Card title="Lịch sử kiểm tra" right={<Button size="sm" onClick={()=>query.refetch()}>Làm mới</Button>} bodyClassName="divide-y divide-border">
      {!data.items.length && <p className="p-5 text-sm text-muted">Chưa có image được gửi.</p>}
      {data.items.map(item=><article key={item.id} className="space-y-3 p-5">
        <div className="flex flex-wrap items-center gap-3">
          <strong className="break-all">{item.name}</strong><code>{item.version}</code>
          <Badge tone={item.state==="ready"?"ok":item.state==="rejected"?"danger":"muted"}>{titles[item.state]}</Badge>
          <span className="text-xs text-muted">{item.docker ? "Docker · mạng tắt" : item.fixture ? "Mẫu mô phỏng" : "TAR"}</span>
        </div>
        <p className="text-sm text-fg-dim">{item.report}</p>
        <details className="space-y-2 text-xs text-muted"><summary className="cursor-pointer text-accent">Báo cáo kiểm tra</summary>
          <p>{item.history.map(s=>titles[s]).join(" → ")}</p>
          <p className="break-all">{item.docker ? "Image ID" : item.fixture ? "SHA-256 mã mẫu" : "SHA-256 TAR"} · {item.digest ?? item.archive_sha256}</p>
          <p>Lớp · {Object.values(item.classes).join(", ") || "Chưa có"}</p>
        </details>
        <div className="flex flex-wrap items-center gap-2">
          {item.state==="ready" && <Link className="primary-link" to={`/benchmark?new=1&model=managed-${item.id}.api`}>Mở Benchmark</Link>}
          {data.role==="review" && <>
            {item.state==="pending_review" && item.fixture && <Button disabled={busy} variant="primary" onClick={()=>change("/"+item.id+"/approve?digest="+item.digest)}>Duyệt mẫu</Button>}
            {["pending_review","quarantined"].includes(item.state) && <Button disabled={busy} onClick={()=>change("/"+item.id+"/reject")}>Từ chối</Button>}
            {item.state==="ready" && <Button variant="danger" disabled={busy} onClick={()=>{if(confirm("Thu hồi mẫu và dừng các job liên quan?")) void change("/"+item.id+"/revoke");}}>Thu hồi</Button>}
          </>}
        </div>
      </article>)}
    </Card>}
  </div>;
}
