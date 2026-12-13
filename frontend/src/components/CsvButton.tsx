import { csv, type CsvRow } from "../lib/csv";
import { Button } from "./ui/Button";
import { Icon } from "./ui/Icon";

export function CsvButton({ filename, rows, children }: {
  filename: string; rows: () => CsvRow[]; children: string;
}) {
  function download() {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([csv(rows())], { type: "text/csv;charset=utf-8" }));
    link.download = filename + ".csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  return <Button size="sm" onClick={download}><Icon name="download" size={14} />{children}</Button>;
}
