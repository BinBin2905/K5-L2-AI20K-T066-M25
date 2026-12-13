import { useMutation } from "@tanstack/react-query";
import { analyzePair } from "../api/compare";
import { Button } from "./ui/Button";
import { useState } from "react";
import { useCompareJobIds, useJobResult } from "../hooks/useQueries";
import { explainComparison } from "../lib/explainComparison";
import { fmtDelta, fmtPct } from "../lib/format";
import { ErrorBanner } from "./ui/ErrorBanner";
import { MetricTabs, type MetricJob } from "./MetricTabs";

const name = (job: MetricJob) => [job.slot, job.model, job.job_id.slice(0, 6)].filter(Boolean).join(" · ");

function Delta({ value, higher = false }: { value: number; higher?: boolean }) {
  const tone = value === 0 ? "text-muted" : (value > 0) === higher ? "bg-ok/10 text-ok" : "bg-danger/10 text-danger";
  return <strong className={`inline-block rounded px-1.5 tabular-nums ${tone}`}>{value === 0 ? "0" : fmtDelta(value, higher ? 4 : 0)}</strong>;
}

function Explanation({ base, job }: { base: MetricJob; job: MetricJob }) {
  const ai = useMutation({ mutationFn: () => analyzePair(base.job_id, job.job_id), retry: false });
  const info = explainComparison(base.summary, job.summary);
  if (info.reason !== undefined) return <p className="break-words text-sm">{name(job)} — {info.reason}</p>;
  const x = base.summary.detection_counts!;
  const y = job.summary.detection_counts!;
  return <section className="min-w-0 space-y-2 rounded border border-border p-3 text-sm">
    <h4 className="break-words font-semibold">{name(job)}</h4>
    <div className="flex flex-wrap gap-3">
      <span>Thao tác sửa ước tính <Delta value={info.total} /></span>
      {job.delta?.mAP != null && <span>mAP <Delta value={job.delta.mAP} higher /></span>}
    </div>
    {info.advice.map(text => <p key={text}>{text}</p>)}
    <details>
      <summary className="cursor-pointer font-medium">Chi tiết lỗi và ma trận</summary>
      <p className="my-2 text-muted">Đúng {x.tp} → {y.tp} trên {x.num_gt} đối tượng GT · Dự đoán {x.num_pred} → {y.num_pred}</p>
      <div className="flex flex-wrap gap-x-3">
        {x.recall != null && y.recall != null && <span>Recall {fmtPct(x.recall)} → {fmtPct(y.recall)}</span>}
        {x.precision != null && y.precision != null && <span>Precision {fmtPct(x.precision)} → {fmtPct(y.precision)}</span>}
      </div>
      <table className="w-full text-right tabular-nums">
        <thead className="text-muted"><tr><th className="text-left">Loại lỗi</th><th>Mốc</th><th>Model</th><th>Δ</th></tr></thead>
        <tbody>{info.changes.map(c => <tr key={c.label} className="border-t border-border">
          <th scope="row" className="py-1 text-left font-normal">{c.label}</th>
          <td>{c.before}</td><td>{c.after}</td><td><Delta value={c.delta} /></td>
        </tr>)}</tbody>
      </table>
      {info.cells.length ? <div>
        <p className="font-medium">Ô thay đổi nhiều nhất (GT → dự đoán)</p>
        {info.cells.slice(0, 3).map((c,i) => <p key={i} className="break-words">
          {c.label} · {c.before} → {c.after} <Delta value={c.delta} />
        </p>)}
      </div> : <p>Các ô lỗi trong ma trận giữ nguyên.</p>}
    </details>
    <div className="border-t border-border pt-2" aria-live="polite">
      {!ai.data && <Button size="sm" disabled={ai.isPending} onClick={() => ai.mutate()}>
        {ai.isPending ? "AI đang phân tích…" : "Phân tích với AI"}
      </Button>}
      {ai.error && <p className="mt-2 text-muted">{ai.error.message} Bảng thống kê vẫn dùng được.</p>}
      {ai.data && <div className="space-y-2 break-words">
        <p className="font-medium">Nhận xét của AI · Cần kiểm chứng</p>
        <p>{ai.data.focus} {ai.data.basis} <Delta value={ai.data.after - ai.data.before} /></p>
        <p>{ai.data.gia_thuyet}</p>
        <p><strong>Cách kiểm tra</strong> · {ai.data.thu_nghiem}</p>
        {ai.data.trial && <p className="text-muted">Ước tính ở confidence {ai.data.trial.conf}
          {" · "}tỷ lệ sửa {fmtPct(job.summary.correction_rate)} → {fmtPct(ai.data.trial.correction_rate)}
          {" · "}recall {fmtPct(y.recall)} → {fmtPct(ai.data.trial.recall)}.
          Kiểm tra lại trước khi đổi ngưỡng.</p>}
      </div>}
    </div>
  </section>;
}

export function ComparisonView({ jobs, jobId }: { jobs: MetricJob[]; jobId?: string }) {
  const result = useJobResult(jobId ?? null);
  const [selected, setSelected] = useState("");
  const group = !jobId && jobs.length > 1 && !jobs.some(j => j.seriesLabel);
  const base = jobs.find(j => j.job_id === selected) ?? jobs[0];
  const others = jobs.filter(j => j !== base);
  // Reuse the API's fairness checks and deltas for every metric tab.
  const changed = group && base !== jobs[0];
  const compare = useCompareJobIds(changed ? [base, ...others].map(j => j.job_id) : []);
  if (result.error) return <ErrorBanner error={result.error} />;
  if (result.isLoading) return <p>Đang nạp kết quả…</p>;
  const summary = result.data?.summary;
  if (!group) return <MetricTabs jobs={summary && jobId ? [{ job_id: jobId, model: summary.model, summary }] : jobs} />;
  const rows = changed ? compare.data?.jobs : jobs;
  return <div className="min-w-0 space-y-4">
    <label className="flex flex-wrap items-center gap-2 text-sm font-medium">Model làm mốc
      <select className="field min-w-0 max-w-full" value={base.job_id} onChange={e => setSelected(e.target.value)}>
        {jobs.map(job => <option key={job.job_id} value={job.job_id}>{name(job)}</option>)}
      </select>
    </label>
    {changed && compare.error && <ErrorBanner error={compare.error} />}
    {changed && compare.isLoading && <p role="status">Đang tính lại chênh lệch…</p>}
    <details className="rounded border border-border p-3">
      <summary className="cursor-pointer font-medium">Vì sao kết quả khác nhau? · {others.length} model so với mốc</summary>
      <p className="my-3 text-sm text-muted">Chênh lệch so với mốc. Mỗi lỗi tính một lần sửa. Ma trận ở một ngưỡng không giải thích toàn bộ chênh lệch mAP.</p>
      <div className={`grid min-w-0 gap-3 ${others.length > 1 ? "lg:grid-cols-2" : ""}`}>
        {rows?.slice(1).map(job => <Explanation key={rows[0].job_id + ":" + job.job_id} base={rows[0]} job={job} />)}
      </div>
    </details>
    {rows && <MetricTabs jobs={jobs.map(job => rows.find(row => row.job_id === job.job_id) ?? job)} />}
  </div>;
}
