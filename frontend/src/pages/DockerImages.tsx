import { useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { newEventId } from "../api/events";
import { request } from "../api/client";
import { useImageAvailability } from "../hooks/useQueries";
import { modelKeys } from "../api/models";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { ProcessSteps } from "../components/ui/ProcessSteps";
import { imageProcess } from "../lib/imageProcess";

type Entry = {
  id: string; reference?: string; platform?: string; name: string; version: string; fixture: boolean; docker?: boolean; state: string;
  digest: string | null; archive_sha256: string | null; history: string[];
  classes: Record<string, string>; report: string;
};
type Catalog = { role: "submit" | "review" | "demo"; items: Entry[] };
const path = "/image-submissions";
const titles: Record<string, string> = {
  received: "Đã nhận", pulling: "Đang tải", inspecting: "Kiểm tra cấu hình", verifying: "Đối chiếu Image ID",
  quarantined: "Cách ly", scanning: "Đọc cấu trúc", testing: "Thử API",
  pending_review: "Chờ duyệt", approved: "Đã duyệt", ready: "Sẵn sàng",
  rejected: "Từ chối", revoked: "Thu hồi", failed: "Lỗi",
};

export function DockerImages() {
  const [key, setKey] = useState("");
  const [session, setSession] = useState("");
  const [name, setName] = useState("");
  const [version, setVersion] = useState("1.0");
  const [source, setSource] = useState("registry");
  const [reference, setReference] = useState("");
  const [editing, setEditing] = useState<Entry>();
  const nameInput = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const qc = useQueryClient();
  const availability = useImageAvailability();
  const mode = availability.data?.mode;
  const demo = availability.data?.demo;
  const fixture = source === "demo" || mode === "simulation";
  const headers = { "X-Image-Key": key };
  const queryKey = ["image-submissions", demo ? "demo" : session];
  const query = useQuery({
    queryKey,
    queryFn: () => request<Catalog>("GET", path, undefined, { headers }),
    enabled: !!session || (!!demo && mode !== "disabled"), retry: false, gcTime: 0,
    refetchInterval: q => q.state.data?.items.some(r => imageProcess(r, false).state === "active") ? 900 : 7000,
  });
  const data = query.data;
  function fillForm(item?: Entry) {
    setEditing(item);
    setSource(item && !item.reference ? "demo" : "registry");
    setName(item?.name ?? "");
    setVersion(item?.version ?? "1.0");
    setReference(item?.reference ?? "");
    setError(null);
    if (item) nameInput.current?.focus();
  }

  async function change(action?: string, remove = false) {
    setBusy(true);
    setError(null);
    try {
      if (remove) {
        await request("DELETE", path + action, undefined, { headers });
      } else {
        const local = demo && /^127\.0\.0\.1:15000\/m25\/(person|invalid|yolo26n):v1$/.test(reference.trim());
        if (!action && !fixture && !local && !/^(docker\.io|ghcr\.io)\/[a-z0-9._-]+(?:\/[a-z0-9._-]+)+(?::[\w][\w.-]{0,127}|@sha256:[a-f0-9]{64})$/.test(reference.trim()))
          throw new Error("Image reference cần docker.io hoặc ghcr.io, namespace, repository và :tag hoặc @sha256:digest.");
        const route = action ?? (editing ? "/" + editing.id : fixture ? "/fixtures" : "/registry");
        const body = action ? undefined : { name: name.trim(), version: version.trim(), ...(!fixture && {reference: reference.trim()}) };
        const item = await request<Entry>(editing && !action ? "PUT" : "POST", path + route, body, { headers });
        qc.setQueryData<Catalog>(queryKey, old => old && ({
          ...old, items: [item, ...old.items.filter(r => r.id !== item.id)],
        }));
        if (!action) {
          fillForm();
          requestAnimationFrame(() => document.getElementById("submission-" + item.id)?.scrollIntoView({ block: "nearest" }));
        }
      }
      await query.refetch();
      await qc.invalidateQueries({queryKey: modelKeys.root});
    } catch (err) {
      setError(err as Error);
    } finally {
      setBusy(false);
    }
  }
  return <div className="space-y-5">
    <Card title="Docker Images" icon="model" right={<Badge tone={mode === "docker" ? "ok" : "muted"}>
      {availability.isError ? "Không kết nối được" : mode === "docker" ? "Docker" : mode === "simulation" ? "Mô phỏng Python" : mode === "disabled" ? "Chưa bật" : "Đang kiểm tra…"}
    </Badge>} subtitle="Image Manager tải image từ Registry. Chỉ Image ID tin cậy đã qua kiểm thử và xét duyệt mới chạy Benchmark.">
      <Link className="mb-3 inline-block text-sm font-medium text-accent" to="/docs?tab=docker">Xem Workflow Docker Registry</Link>
      {availability.isError || mode === "disabled" ? <div className="space-y-3 text-sm">
        <p role="status">{availability.isError ? "Không kết nối được Image Manager." : "Máy chủ chưa bật Image Manager."} Liên hệ người vận hành M25 để mở quyền dùng mẫu. Bạn không cần cài Docker trên máy cá nhân.</p>
        <Button onClick={() => availability.refetch()} disabled={availability.isFetching}>Kiểm tra lại</Button>
      </div> : mode && <>
      {!demo && !session && <p className="mb-4 text-sm leading-relaxed text-muted">Xin khóa người gửi từ quản trị viên để kiểm thử mẫu. Sau khi người duyệt xác nhận, chọn Mở Benchmark và nhập lại khóa người gửi. Không nhập khóa nội bộ của máy chủ.</p>}
      {demo ? <p className="text-sm text-fg-dim">Demo local · Bạn có thể thêm, sửa, duyệt và xóa image trong thư viện dùng chung.</p> : !session ? <form className="flex flex-wrap items-end gap-3" onSubmit={e => {
        e.preventDefault(); setError(null); setKey(key.trim()); setSession(newEventId());
      }}>
        <label className="block min-w-0"><span className="form-label">Khóa người gửi hoặc người duyệt</span>
          <input className="field w-full" type="password" autoComplete="off" required value={key} onChange={e=>setKey(e.target.value)} />
        </label>
        <Button type="submit" disabled={!key.trim()} variant="primary">Mở danh sách</Button>
        <details className="w-full text-sm leading-relaxed text-fg-dim">
          <summary className="cursor-pointer text-accent">Lấy khóa ở đâu?</summary>
          <p className="mt-2">Nếu tự vận hành trên Windows, mở PowerShell tại thư mục M25. Chạy <code>python m25.py submit</code> để gửi hoặc chạy mẫu. Người duyệt dùng <code>python m25.py review</code>. Lệnh thay nội dung clipboard. Dán khóa vào ô trên và giữ kín.</p>
        </details>
      </form> : <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="text-sm">{data ? data.role === "review" ? "Người duyệt" : "Người gửi" : "Truy cập danh sách"}</span>
        <Button disabled={busy} onClick={()=>{setKey("");setSession("");fillForm();}}>Đổi khóa</Button>
      </div>}
      {query.isLoading && <p role="status">Đang tải…</p>}
      {query.error && <ErrorBanner error={query.error}/>}
      {data?.role === "review" && <p className="mt-3 text-sm text-fg-dim">Kiểm tra báo cáo trước khi duyệt. Thu hồi mẫu sẽ dừng các job liên quan. Để chạy mẫu, hãy đổi sang khóa người gửi.</p>}
      {data && data.role !== "review" && <form className="mt-4 space-y-4 border-t border-border pt-4" onSubmit={e=>{
        e.preventDefault();
        if (editing?.state === "ready" && !confirm("Lưu thay đổi sẽ gỡ image khỏi Benchmark đến khi được duyệt lại. Tiếp tục?")) return;
        void change();
      }}>
        <fieldset disabled={busy} className="min-w-0 space-y-3">
        {editing && <legend className="mb-2 break-all text-sm font-medium">Sửa {editing.name} · {editing.version}. Mỗi lần lưu cần kiểm thử và duyệt lại.</legend>}
        <div className="grid gap-4 sm:grid-cols-3">
          <label><span className="form-label">Nguồn</span>
            <select className="field w-full" disabled={!!editing} value={fixture ? "demo" : "registry"} onChange={e=>setSource(e.target.value)}>
              <option value="registry" disabled={mode !== "docker"}>Docker Registry</option>
              <option value="demo">Mẫu M25 · person</option>
            </select></label>
          <label><span className="form-label">Tên image</span><input ref={nameInput} className="field w-full" placeholder="Ví dụ person-demo" required maxLength={64} value={name} onChange={e=>setName(e.target.value)}/></label>
          <label><span className="form-label">Phiên bản</span><input className="field w-full" required maxLength={32} value={version} onChange={e=>setVersion(e.target.value)}/></label>
        </div>
        {fixture ? <p className="text-sm text-fg-dim">{mode === "simulation" ? "Chế độ mô phỏng không tải image. Bật Docker để dùng Registry. " : ""}Mẫu nội bộ trả khung person cố định.</p> :
          <label className="block">
            <span className="form-label">Image reference</span>
            <input className="field w-full font-mono" value={reference} required maxLength={255} autoComplete="off"
              placeholder="ghcr.io/team/detector:v1" onChange={e => setReference(e.target.value)} />
            <span className="mt-2 block text-xs text-muted">Docker Hub (docker.io) hoặc GHCR (ghcr.io) · Nhập repository kèm :tag hoặc @sha256:digest. Phiên bản bên trên chỉ là nhãn trong M25. Không nhập token.</span>
          </label>}
        <div className="flex flex-wrap items-center gap-4">
          <Button variant="primary" type="submit" disabled={!name.trim() || !version.trim() || (!fixture && !reference.trim())}>{busy ? "Đang gửi…" : editing ? "Lưu và kiểm tra lại" : fixture ? "Kiểm thử mẫu" : "Tải và kiểm tra"}</Button>
          {editing && <Button onClick={() => fillForm()}>Hủy sửa</Button>}
          {demo && !fixture && ["yolo26n", "person", "invalid"].map(kind =>
            <Button key={kind} size="sm" onClick={() => {
              setReference(`127.0.0.1:15000/m25/${kind}:v1`);
              setName(kind === "yolo26n" ? "YOLO26n" : kind === "person" ? "M25 Person" : "M25 Invalid");
              setVersion("v1");
              setError(null);
            }}>{kind === "yolo26n" ? "Điền YOLO26n" : kind === "person" ? "Điền mẫu hợp lệ" : "Điền mẫu bị từ chối"}</Button>)}
        </div>
        </fieldset>
      </form>}
      {error && <div className="mt-3"><ErrorBanner error={error}/></div>}
      </>}
    </Card>
    {data && <Card title="Lịch sử kiểm tra" right={<Button size="sm" onClick={()=>query.refetch()}>Làm mới</Button>} bodyClassName="divide-y divide-border">
      {!data.items.length && <p className="p-5 text-sm text-muted">Chưa có image được gửi.</p>}
      {data.items.map(item => {
        const progress = imageProcess(item, data.role !== "submit", demo);
        const idle = progress.state !== "active";
        return <article key={item.id} id={"submission-" + item.id} className="scroll-mt-16 space-y-3 p-4 sm:p-5">
        <div className="flex flex-wrap items-center gap-3">
          <strong className="break-all">{item.name}</strong><code className="break-all">{item.version}</code>
          <Badge tone={item.state==="ready"?"ok":item.state==="pending_review"?"warn":["failed","rejected","revoked"].includes(item.state)?"danger":"muted"}>{titles[item.state]}</Badge>
          <span className="text-xs text-muted">{item.docker ? "Docker · runtime không có mạng" : item.fixture ? "Mẫu mô phỏng" : "TAR"}</span>
        </div>
        {item.reference && <p className="break-all font-mono text-xs text-fg-dim">{item.reference} · {item.platform ?? "Chưa đọc cấu hình"}</p>}
        <ProcessSteps title={item.reference ? "Docker Registry" : item.fixture ? "Tiến trình mẫu" : "Kiểm tra TAR"} {...progress}/>
        <details className="space-y-2 text-xs text-muted"><summary className="cursor-pointer text-accent">Báo cáo kiểm tra</summary>
          <p className="text-sm text-fg-dim">{item.report}</p>
          <p>{item.history.map(s=>titles[s]).join(" → ")}</p>
          <p className="break-all">{item.docker ? "Image ID" : item.fixture ? "SHA-256 mã mẫu" : "SHA-256 TAR"} · {item.digest ?? item.archive_sha256}</p>
          <p>Lớp · {Object.values(item.classes).join(", ") || "Chưa có"}</p>
        </details>
        <fieldset disabled={busy || !!editing} className="flex min-w-0 flex-wrap items-center gap-2">
          {item.state==="ready" && <Link className="primary-link" to={`/benchmark?new=1&model=managed-${item.id}.api`}>Mở Benchmark</Link>}
          {idle && item.fixture && data.role !== "review" && (!item.reference || mode === "docker") &&
            (item.state !== "ready" || demo
              ? <Button onClick={() => fillForm(item)}>Sửa image</Button>
              : <span className="text-xs text-muted">Cần người duyệt thu hồi trước khi sửa.</span>)}
          {data.role!=="submit" && <>
            {item.state==="pending_review" && item.fixture && <Button variant="primary" onClick={()=>change("/"+item.id+"/approve?digest="+item.digest)}>Duyệt mẫu</Button>}
            {idle && ["pending_review","quarantined"].includes(item.state) && <Button onClick={()=>change("/"+item.id+"/reject")}>Từ chối</Button>}
            {idle && <Button variant="danger" onClick={() => {
              const detail = item.fixture ? "Image trên Registry và cache Docker vẫn được giữ." : "Bản TAR cách ly cũng sẽ bị xóa.";
              if (confirm("Xóa " + item.name + " · " + item.version + " khỏi thư viện M25? " + detail)) void change("/"+item.id, true);
            }}>Xóa image</Button>}
            {item.state==="ready" && <Button variant="danger" onClick={()=>{if(confirm("Thu hồi mẫu và dừng các job liên quan?")) void change("/"+item.id+"/revoke");}}>Thu hồi</Button>}
          </>}
        </fieldset>
      </article>})}
    </Card>}
  </div>;
}
