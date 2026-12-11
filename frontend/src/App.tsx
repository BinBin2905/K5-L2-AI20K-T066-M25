// App: router + layout + provider.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import { useEffect, useState } from "react";
import { Sidebar } from "./components/ui/Sidebar";
import { positions, type NavPosition } from "./lib/navPosition";
import { Topbar } from "./components/ui/Topbar";
import { ToastProvider } from "./components/ui/Toast";
import { ErrorBoundary } from "./components/ui/ErrorBoundary";
import LibraryPage from "./pages/Library";
import BenchmarkPage from "./pages/Benchmark";
import WorkspacePage from "./pages/Workspace";
import ReportsPage from "./pages/Reports";
import LogsPage from "./pages/Logs";

const qc = new QueryClient({
  defaultOptions: {
    queries: { retry: 0, refetchOnWindowFocus: false, staleTime: 1000 },
  },
});

// Bọc Routes để mỗi lần đổi trang có hiệu ứng xuất hiện nhẹ.
function AnimatedRoutes() {
  const location = useLocation();
  return (
    <div key={location.pathname} className="animate-fade-up">
      <Routes location={location}>
        <Route path="/" element={<Navigate to="/benchmark" replace />} />
        <Route path="/library" element={<LibraryPage />} />
        <Route path="/benchmark" element={<BenchmarkPage />} />
        <Route path="/workspace" element={<WorkspacePage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/logs" element={<LogsPage />} />
      </Routes>
    </div>
  );
}

export default function App() {
  const [position, setPosition] = useState<NavPosition>(() => {
    try { return positions.find((item) => item === localStorage.getItem("nav-position")) ?? "left"; }
    catch { return "left"; }
  });
  const [collapsed, setCollapsed] = useState(() => {
    try { return localStorage.getItem("nav-collapsed") === "true"; }
    catch { return false; }
  });
  useEffect(() => {
    try {
      localStorage.setItem("nav-position", position);
      localStorage.setItem("nav-collapsed", String(collapsed));
    } catch { /* Trình duyệt có thể chặn lưu thiết lập. */ }
  }, [position, collapsed]);
  return (
    <QueryClientProvider client={qc}>
      <ToastProvider>
        <BrowserRouter>
          <div data-nav-position={position} className="app-layout flex h-full bg-bg text-fg">
            <Sidebar position={position} collapsed={collapsed} setPosition={setPosition} toggle={() => setCollapsed(!collapsed)} />
            <div className="flex min-h-0 min-w-0 flex-1 flex-col">
              <Topbar />
              <main className="relative flex-1 overflow-auto bg-grid">
                {/* quầng sáng rất nhẹ ở đầu trang */}
                <div className="pointer-events-none absolute inset-x-0 top-0 h-64 bg-[radial-gradient(60%_100%_at_50%_0%,rgb(var(--accent)/0.045),transparent)]" />
                <div className="relative">
                  <ErrorBoundary>
                    <AnimatedRoutes />
                  </ErrorBoundary>
                </div>
              </main>
            </div>
          </div>
        </BrowserRouter>
      </ToastProvider>
    </QueryClientProvider>
  );
}
