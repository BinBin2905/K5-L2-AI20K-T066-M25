// Topbar với badge health + nút "?" mở GuideDrawer.
import { useState } from "react";
import { useHealth } from "../../hooks/useQueries";
import { Badge } from "./Badge";
import { GuideDrawer } from "./GuideDrawer";
import { API_URL } from "../../api/client";

export function Topbar() {
  const h = useHealth();
  const isError = h.isError;
  const [guideOpen, setGuideOpen] = useState(false);
  return (
    <>
      <header className="bg-surface border-b border-border px-4 py-2 flex items-center justify-between gap-3">
        <div className="text-xs text-muted">
          API <span className="font-mono">{API_URL}</span>
        </div>
        <div className="flex items-center gap-2">
          {isError || !h.data ? (
            <Badge tone="danger" title="Mất kết nối backend">
              ● Backend offline
            </Badge>
          ) : (
            <>
              <Badge tone={h.data.cuda_available ? "ok" : "warn"}>
                {h.data.cuda_available ? "CUDA" : "CPU"}
              </Badge>
              {h.data.gpu_name && <Badge tone="muted">{h.data.gpu_name}</Badge>}
              <Badge tone="accent">v{h.data.version}</Badge>
              <Badge tone="muted">{h.data.status}</Badge>
            </>
          )}
          <button
            onClick={() => setGuideOpen(true)}
            className="w-6 h-6 rounded-full border border-border text-muted hover:text-accent text-xs"
            title="Hướng dẫn"
            aria-label="Mở hướng dẫn"
          >
            ?
          </button>
        </div>
      </header>
      <GuideDrawer open={guideOpen} onClose={() => setGuideOpen(false)} />
    </>
  );
}
