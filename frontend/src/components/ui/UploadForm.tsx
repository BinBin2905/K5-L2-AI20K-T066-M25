import { Icon } from "./Icon";
import { uploadStatus, validateSelection, type Picker, type Status, type Action } from "../../lib/uploadState";
import { useEffect, useMemo, useRef, useState } from "react";
import type { UploadTransfer } from "../../api/uploads";
import { newEventId } from "../../api/events";
import { Button } from "./Button";
import { HintText } from "./HintText";
import { ProgressBar } from "./ProgressBar";
import { SvgStatus } from "./SvgStatus";
import { useToast } from "./Toast";

const MB = 1024 ** 2;
const mb = (bytes: number) => (bytes / MB).toFixed(1);
export function UploadForm({ pickers, reason, send }: {
  pickers: Picker[];
  reason?: string;
  send: (files: File[][], transfer: UploadTransfer) => Promise<string>;
}) {
  const { report } = useToast();
  const [selection, setSelection] = useState<File[][]>(() => pickers.map(() => []));
  const [status, setStatus] = useState<Status>("empty");
  const [message, setMessage] = useState("");
  const [bytes, setBytes] = useState({ loaded: 0, total: 0, speed: 0 });
  const [seconds, setSeconds] = useState(0);
  const controller = useRef<AbortController | null>(null);
  const active = status === "sending" || status === "processing";
  const change = (next: Action) => {
    setStatus((previous) => uploadStatus(previous, next));
    if (import.meta.env.DEV) console.debug("[upload]", next);
  };

  useEffect(() => {
    if (!active) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    addEventListener("beforeunload", warn);
    return () => removeEventListener("beforeunload", warn);
  }, [active]);
  useEffect(() => {
    if (status !== "processing") return;
    const start = Date.now();
    const timer = window.setInterval(() => setSeconds(Math.floor((Date.now() - start) / 1000)), 250);
    return () => window.clearInterval(timer);
  }, [status]);

  const invalid = useMemo(() => selection.map((files, i) => validateSelection(files, pickers[i])).find(Boolean), [pickers, selection]);
  const sizes = useMemo(() => selection.map((files) => mb(files.reduce((sum, file) => sum + file.size, 0))), [selection]);
  const missing = pickers.filter((_, i) => !selection[i]?.length).map((p) => p.label).join(", ");
  const disabled = invalid || (missing && `Cần chọn ${missing}.`) || reason;
  const percent = bytes.total ? (100 * bytes.loaded) / bytes.total : 0;

  function select(index: number, files: File[]) {
    const next = selection.map((current, i) => i === index ? files : current);
    setSelection(next);
    setMessage("");
    change(next.some((item) => item.length) ? "selected" : "empty");
  }

  async function submit() {
    if (controller.current || disabled) return;
    const abort = new AbortController();
    const eventId = newEventId();
    const noticeId = `upload:${eventId}`;
    controller.current = abort;
    setBytes({ loaded: 0, total: 0, speed: 0 });
    setSeconds(0);
    setMessage("");
    change("sending");
    const target = pickers.map((picker) => picker.label).join(" + ");
    report(noticeId, `Đang tải lên: ${target}.`, "running");
    const start = performance.now();
    let tick = start - 200;
    try {
      const result = await send(selection, {
        eventId,
        signal: abort.signal,
        progress: (loaded, total) => {
          const now = performance.now();
          if (now - tick < 150 && loaded !== total) return;
          tick = now;
          setBytes({ loaded, total, speed: loaded / Math.max(.001, (now - start) / 1000) });
        },
        processing: () => {
          change("processing");
        },
      });
      setMessage(result);
      change("done");
      report(noticeId, `Tải lên thành công: ${target}. ${result}`, "done");
    } catch (error) {
      const cancelled = abort.signal.aborted;
      const detail = cancelled ? "Đã hủy tải lên." : error instanceof Error ? error.message : "Tải lên thất bại.";
      setMessage(detail);
      change(cancelled ? "cancelled" : "error");
      report(noticeId, detail, cancelled ? "cancelled" : "failed");
    } finally {
      controller.current = null;
    }
  }

  return (
    <div className="space-y-3">
      <div className="grid gap-3 sm:grid-cols-2">
        {pickers.map((p, i) => {
          const files = selection[i];
          const folder = files[0]?.webkitRelativePath.split("/")[0];
          const size = sizes[i];
          return <div key={p.label} className="dropzone only:col-span-full min-w-0 items-center text-center">
            <Icon name="upload" size={23} className="text-accent" />
            <strong>{p.label}</strong>
            <div className="flex flex-wrap justify-center gap-2">
            <label className="pick-file">Chọn tệp
              <input type="file" className="sr-only" accept={p.accept} multiple={p.multiple} disabled={active} onChange={(e) => {
                select(i, Array.from(e.target.files ?? []));
                e.target.value = "";
              }} />
            </label>
            {p.folders && <label className="pick-file">Chọn thư mục
              <input type="file" className="sr-only" {...{ webkitdirectory: "" }} disabled={active} onChange={(e) => {
                select(i, Array.from(e.target.files ?? []));
                e.target.value = "";
              }} />
            </label>}
            </div>
            {files.length > 0 && <div className="space-y-1 break-all text-xs">
              <p>{folder && `${folder} · `}{files.length} file · {size} MiB</p>
              {!folder && files.slice(0, 5).map((file, index) => <p key={index}>{file.name}</p>)}
              {files.length > 5 && <details><summary>{folder ? "Xem danh sách" : `và ${files.length - 5} file khác · Xem tất cả`}</summary>
                <ul className="max-h-40 overflow-auto">{files.slice(0, 200).map((file, index) => <li key={index}>{file.name}</li>)}</ul>
                {files.length > 200 && <p>Hiển thị 200 file đầu.</p>}
              </details>}
              <Button size="sm" disabled={active} onClick={() => select(i, [])}>Xóa lựa chọn</Button>
            </div>}
          </div>;
        })}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Button variant="primary" disabled={active || !!disabled} onClick={submit}>
          {(status === "processing" || (status === "sending" && !bytes.total)) && <SvgStatus state="running" className="shrink-0" />}{status === "error" || status === "cancelled" ? "Thử lại" : "Tải lên"}
        </Button>
        {status === "sending" && <Button onClick={() => controller.current?.abort()}>Hủy</Button>}
        {disabled && <HintText>{disabled}</HintText>}
      </div>
      <div aria-live="polite">
        {status === "sending" && <ProgressBar percent={percent} label={`Đang tải lên · ${mb(bytes.loaded)}/${mb(bytes.total)} MiB · ${mb(bytes.speed)} MiB/s${bytes.speed ? ` · còn ~${Math.ceil((bytes.total - bytes.loaded) / bytes.speed)} giây` : ""}`} />}
        {status === "processing" && <p className="flex items-center gap-2 text-sm"><SvgStatus state="running" className="shrink-0" /> Server đang xử lý · {seconds} giây</p>}
        {message && <p className={status === "error" ? "text-danger" : "text-fg-dim"}>{message}</p>}
      </div>
    </div>
  );
}

