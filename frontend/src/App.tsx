// App: router + layout + provider.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import { Sidebar, MobileNav } from "./components/ui/Sidebar";
import { Topbar } from "./components/ui/Topbar";
import { ToastProvider } from "./components/ui/Toast";
import { ErrorBoundary } from "./components/ui/ErrorBoundary";
import LibraryPage from "./pages/Library";
import BenchmarkPage from "./pages/Benchmark";
import WorkspacePage from "./pages/Workspace";
import ReportsPage from "./pages/Reports";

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
      </Routes>
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <ToastProvider>
        <BrowserRouter>
          <div className="flex h-full bg-bg text-fg">
            <Sidebar />
            <div className="flex min-w-0 flex-1 flex-col">
              <Topbar />
              <MobileNav />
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
