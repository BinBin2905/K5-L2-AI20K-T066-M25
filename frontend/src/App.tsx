// App: router + layout + provider.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import { lazy, Suspense, useEffect, useState } from "react";
import { Sidebar } from "./components/ui/Sidebar";
import { positions, type NavPosition } from "./lib/navPosition";
import { Topbar } from "./components/ui/Topbar";
import { ToastProvider } from "./components/ui/Toast";
import { ErrorBoundary } from "./components/ui/ErrorBoundary";
import Overview from "./pages/Overview";

const LibraryPage = lazy(() => import("./pages/Library"));
const BenchmarkPage = lazy(() => import("./pages/Benchmark"));
const WorkspacePage = lazy(() => import("./pages/Workspace"));
const ReportsPage = lazy(() => import("./pages/Reports"));
const DocsPage = lazy(() => import("./pages/Docs"));
const LogsPage = lazy(() => import("./pages/Logs"));

const qc = new QueryClient({
  defaultOptions: {
    queries: { retry: 0, refetchOnWindowFocus: false, staleTime: 1000 },
  },
});

// Bọc Routes để mỗi lần đổi trang có hiệu ứng xuất hiện nhẹ.
function AnimatedRoutes() {
  const location = useLocation();
  useEffect(() => { document.querySelector("main")?.scrollTo(0, 0); }, [location.pathname]);
  return (
    <div key={location.pathname} className="animate-fade-up">
      <Routes location={location}>
        <Route path="/" element={<Overview />} />
        <Route path="/library" element={<LibraryPage />} />
        <Route path="/benchmark" element={<BenchmarkPage />} />
        <Route path="/workspace" element={<WorkspacePage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/docs" element={<DocsPage />} />
        <Route path="/logs" element={<LogsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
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
              <main className="relative flex-1 overflow-auto">
                <ErrorBoundary>
                  <Suspense fallback={<div role="status" className="page">Đang tải…</div>}>
                    <AnimatedRoutes />
                  </Suspense>
                </ErrorBoundary>
              </main>
            </div>
          </div>
        </BrowserRouter>
      </ToastProvider>
    </QueryClientProvider>
  );
}
