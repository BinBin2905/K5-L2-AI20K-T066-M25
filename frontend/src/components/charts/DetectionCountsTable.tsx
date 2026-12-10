// Bảng detection_counts.
import type { DetectionCounts } from "../../api/schema";
import { Table, THead, TH, TR, TD } from "../ui/Table";
import { fmt, fmtInt } from "../../lib/format";

export function DetectionCountsTable({
  dc,
}: {
  dc: DetectionCounts | null | undefined;
}) {
  if (!dc) return null;
  return (
    <Table>
      <THead>
        <TR>
          <TH>tp</TH>
          <TH>misclass</TH>
          <TH>mislocal</TH>
          <TH>fp</TH>
          <TH>fn</TH>
          <TH>precision</TH>
          <TH>recall</TH>
          <TH>f1</TH>
        </TR>
      </THead>
      <tbody>
        <TR>
          <TD>{fmtInt(dc.tp)}</TD>
          <TD>{fmtInt(dc.misclassified)}</TD>
          <TD>{fmtInt(dc.mislocalized)}</TD>
          <TD>{fmtInt(dc.fp)}</TD>
          <TD>{fmtInt(dc.fn)}</TD>
          <TD>{fmt(dc.precision)}</TD>
          <TD>{fmt(dc.recall)}</TD>
          <TD>{fmt(dc.f1)}</TD>
        </TR>
      </tbody>
    </Table>
  );
}
