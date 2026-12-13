import { sameSlots } from "../lib/seriesSlots";
import { useEffect, useState } from "react";
import { useQueries } from "@tanstack/react-query";
import { compareJobIds, compareKeys } from "../api/compare";
import type { SeriesCompareResponse } from "../api/schema";
import { labels } from "../content/labels";
import { useCompareGroup, useCompareSeries } from "../hooks/useQueries";
import { ComparisonView } from "./ComparisonView";
import { ErrorBanner } from "./ui/ErrorBanner";

type Round = SeriesCompareResponse["rounds"][number];

const slotList = (round: Round) => Object.keys(round.slots).sort();
const ready = (round: Round) => slotList(round).length > 0 && Object.values(round.slots).every((job) => job.job_status === "done");

export function SeriesResults({ benchmarkId, groupId }: { benchmarkId: string; groupId?: string }) {
  const rounds = useCompareSeries(benchmarkId, "first", "");
  const items = rounds.data?.rounds ?? [];
  const [first, setFirst] = useState("");
  const [second, setSecond] = useState("");
  const selected = items.find((round) => String(round.round) === first)
    ?? items.find((round) => round.group_id === groupId) ?? items.at(-1);
  const other = items.find((round) => String(round.round) === second);
  const slots = selected ? slotList(selected) : [];
  const seriesState = selected && `${selected.group_id}: ${Object.entries(selected.slots)
    .map(([slot, item]) => `${slot}=${item.job_status}`).join(", ")}`;
  useEffect(() => {
    if (import.meta.env.DEV && seriesState) console.debug("[series]", seriesState);
  }, [seriesState]);
  const group = useCompareGroup(selected && slots.length >= 2 && ready(selected) ? selected.group_id : null);
  const pairs = useQueries({
    queries: selected && other && ready(selected) && ready(other) && sameSlots(slots, slotList(other))
      ? slots.map((slot) => {
        const ids = [selected.slots[slot].job_id, other.slots[slot].job_id];
        return { queryKey: compareKeys.jobIds(ids), queryFn: () => compareJobIds(ids) };
      }) : [],
  });
  const error = pairs.find((query) => query.error)?.error;
  const results = pairs.length > 0 && pairs.every((query) => query.isSuccess)
    ? pairs.flatMap((query) => query.data?.jobs.map((job, index) => ({
      ...job, seriesLabel: `${labels.series} ${index === 0 ? selected?.round : other?.round}`,
    })) ?? []) : [];

  if (rounds.error) return <ErrorBanner error={rounds.error} />;
  if (!selected) return <p>{rounds.isLoading ? "Đang nạp Series…" : "Chưa có Series."}</p>;
  const single = slots.length === 1 ? selected.slots[slots[0]] : undefined;
  return <section className="min-w-0 space-y-4">
    <div className="flex flex-wrap gap-3">
      <label>{labels.series}
        <select className="field ml-2" value={selected.round} onChange={(e) => { setFirst(e.target.value); setSecond(""); }}>
          {items.map((round) => <option key={round.round} value={round.round}>{labels.series} {round.round}</option>)}
        </select>
      </label>
      <label>{labels.compareSeries}
        <select className="field ml-2" value={second} onChange={(e) => setSecond(e.target.value)}>
          <option value="">Chọn Series thứ hai</option>
          {items.filter((round) => round.round !== selected.round).map((round) => {
            const compatible = sameSlots(slots, slotList(round));
            return <option key={round.round} value={round.round} disabled={!compatible || !ready(round)}>
              {labels.series} {round.round}{!compatible ? ` · Khác thành phần (${slots.join("+")} / ${slotList(round).join("+")})` : !ready(round) ? " · Chưa hoàn tất" : ""}
            </option>;
          })}
        </select>
      </label>
    </div>
    <div aria-live="polite">
      {single && <p>Series này chỉ có một job.</p>}
      {Object.entries(selected.slots).filter(([, job]) => job.job_status !== "done").map(([slot, job]) =>
        <p key={slot}>Slot {slot} · {job.job_status === "failed" ? "Thất bại" : job.job_status === "cancelled" ? "Đã hủy" : job.job_status === "running" ? "Đang chạy" : "Đang chờ"}</p>)}
      {group.isLoading && <p>Đang nạp kết quả nhóm job…</p>}
      {pairs.some((query) => query.isLoading) && <p>Đang đối chiếu từng slot…</p>}
    </div>
    {group.error && <ErrorBanner error={group.error} />}
    {error && <ErrorBanner error={error} />}
    {[...(group.data?.warnings ?? []), ...pairs.flatMap(pair => pair.data?.warnings ?? [])]
      .map((w, i) => <p key={i} className="text-xs text-warn">{w.message}</p>)}
    {results.length > 0 ? <ComparisonView jobs={results} />
      : group.data ? <ComparisonView jobs={group.data.jobs} />
      : single?.job_status === "done" ? <ComparisonView jobs={[]} jobId={single.job_id} /> : null}
  </section>;
}
