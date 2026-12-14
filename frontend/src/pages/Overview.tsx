import { useState } from "react";
import { Link } from "react-router-dom";
import { jobFilePath } from "../api/jobs";
import type { JobListItem } from "../api/schema";
import { useJobs, useUploadFiles } from "../hooks/useQueries";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Icon } from "../components/ui/Icon";
import { PageHeader } from "../components/ui/PageHeader";
import { Table, TD, TH, THead, TR } from "../components/ui/Table";

const percent = (v?: number | null) => v == null ? "—" : (v * 100).toFixed(1) + "%";
const status: Record<string, string> = { done: "Hoàn tất", failed: "Lỗi", running: "Đang chạy", queued: "Đang chờ", cancelled: "Đã hủy" };

function Preview({ job }: { job: JobListItem }) {
  const [index, setIndex] = useState(0);
  const files = useUploadFiles(job.images_upload_id ?? null, index, 1);
  const name = files.data?.items?.[0]?.name;
  const total = files.data?.total ?? 0;
  const [missing, setMissing] = useState("");
  const folder = job.model.replace(/\.[^.]+$/, "") + "_preview_label/";
  const src = name && jobFilePath(job.job_id, folder + name);
  return <Card title="Xem trước dự đoán" bodyClassName="!p-0"
    right={<Link className="action" to={`/workspace?job=${job.job_id}&image=${index}`}>Duyệt nhãn ↗</Link>}>
    <div className="relative grid aspect-video place-items-center overflow-hidden bg-black/95 text-xs text-white">
      {src && missing !== src ? <img key={src} src={src} className="absolute inset-0 h-full w-full object-contain" alt={"Dự đoán trên " + name}
        onError={e => {
          if (name.includes("/") && e.currentTarget.src === src)
            e.currentTarget.src = jobFilePath(job.job_id, folder + name.split("/").pop());
          else setMissing(src);
        }} /> : files.isLoading ? "Đang tải ảnh…" : "Không có ảnh dự đoán"}
    </div>
    <div className="flex items-center gap-3 px-4 py-2 text-xs">
      <span className="mr-auto truncate text-muted">{name}</span>
      <button className="pager" aria-label="Ảnh trước" disabled={!index || files.isFetching} onClick={() => setIndex(index - 1)}><Icon name="chevron-left" size={15}/></button>
      <span className="whitespace-nowrap tabular-nums">{total ? index + 1 : 0} / {total}</span>
      <button className="pager" aria-label="Ảnh sau" disabled={index + 1 >= total} onClick={() => setIndex(index + 1)}><Icon name="chevron-right" size={15}/></button>
    </div>
  </Card>;
}

export default function Overview() {
  const jobs = useJobs({ limit: 8 });
  const rows = jobs.data?.items ?? [];
  const [id, select] = useState("");
  const done = rows.filter(j => j.status === "done");
  const job = done.find(j => j.job_id === id) ?? done[0];
  const metrics = job?.metrics_brief;
  return <div className="page">
    <PageHeader title="Tổng quan" description="Bắt đầu ở Thư viện nếu chưa có ảnh. Xem các lần chạy trước trong Báo cáo → Lịch sử job." right={<Link className="primary-link" to="/benchmark?new=1"><Icon name="plus" size={16}/>Benchmark mới</Link>}/>
    {jobs.error && <ErrorBanner error={jobs.error}/>}
    {jobs.isLoading && <div className="skeleton h-64"/>}
    {job && <div className="grid gap-5 lg:grid-cols-[minmax(0,1.45fr)_minmax(310px,1fr)]">
      <Preview key={job.job_id} job={job}/>
      <Card title="Kết quả mô hình" right={<Link className="action" to={"/benchmark?group=" + job.group_id}>Chi tiết ↗</Link>}>
        <select className="field w-full" aria-label="Lượt chạy hoàn tất" value={job.job_id} onChange={e => select(e.target.value)}>
          {done.map(j => <option key={j.job_id} value={j.job_id}>{j.model} · {j.job_id}</option>)}
        </select>
        <div className="my-5 grid grid-cols-2 divide-x divide-border">
          {[[ "mAP 50–95", percent(metrics?.mAP)], ["Độ trễ / ảnh", metrics?.latency_ms == null ? "—" : metrics.latency_ms.toFixed(1) + " ms"]].map(([label,value]) =>
            <div key={label} className="last:pl-5"><p className="text-xs text-muted">{label}</p><strong className="mt-1 block text-2xl font-semibold tracking-tight">{value}</strong></div>)}
        </div>
        {metrics?.mAP == null ? <p className="text-muted">Lượt này chưa có chỉ số mAP.</p> :
          <div className="space-y-4 border-t border-border pt-4">
            {(["mAP_50", "mAP_75"] as const).map((key,i) => <div key={key}>
              <div className="mb-2 flex justify-between text-xs"><span>{["mAP 50","mAP 75"][i]}</span><strong>{percent(metrics[key])}</strong></div>
              <div className="h-2 rounded bg-surface-3"><div className="h-full rounded bg-accent" style={{width: ((metrics[key] ?? 0) * 100) + "%"}}/></div>
            </div>)}
          </div>}
        <dl className="mt-5 space-y-3 border-t border-border pt-4 text-xs">
          <div className="flex justify-between"><dt className="text-muted">Lần sửa ước tính / 100 đối tượng</dt><dd>{metrics?.correction_rate == null ? "—" : (metrics.correction_rate * 100).toFixed(1)}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Bộ ảnh</dt><dd className="font-mono">{job.images_upload_id ?? "—"}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Bắt đầu</dt><dd>{new Date(job.created_at).toLocaleString("vi-VN")}</dd></div>
        </dl>
      </Card>
    </div>}
    {jobs.data && <Card title="Lượt chạy gần đây" right={<Link className="action" to="/reports?tab=jobs">Xem tất cả ↗</Link>} bodyClassName="!p-0">
      {rows.length ? <Table className="!border-0"><THead><TR>{["Mô hình","Trạng thái","Bộ ảnh","mAP 50–95","Độ trễ","Thời gian"].map(h => <TH key={h}>{h}</TH>)}</TR></THead>
        <tbody>{rows.map(j => <TR key={j.job_id}>
          <TD><Link className="action" to={"/benchmark?group=" + j.group_id}>{j.model}</Link></TD>
          <TD><span className="inline-flex items-center gap-2 whitespace-nowrap"><i className={`h-2 w-2 rounded-full ${j.status === "done" ? "bg-ok" : j.status === "failed" ? "bg-danger" : "bg-muted"}`}/>{status[j.status] ?? j.status}</span></TD>
          <TD className="font-mono text-xs text-muted">{j.images_upload_id ?? "—"}</TD>
          <TD>{percent(j.metrics_brief?.mAP)}</TD>
          <TD className="whitespace-nowrap">{j.metrics_brief?.latency_ms == null ? "—" : j.metrics_brief.latency_ms + " ms"}</TD>
          <TD className="whitespace-nowrap text-muted">{new Date(j.created_at).toLocaleString("vi-VN",{dateStyle:"short",timeStyle:"short"})}</TD>
        </TR>)}</tbody>
      </Table> : <p className="p-6">Chưa có lượt chạy. <Link className="action" to="/library">Tải ảnh và mô hình lên</Link> để bắt đầu.</p>}
    </Card>}
  </div>;
}
