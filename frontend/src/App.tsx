// App: router + layout + provider.
import { useEffect } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import { AppShell } from "./components/ui/AppShell";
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

// Bọc Routes để mỗi lần đổi trang có hiệu ứng xuất hiện nhẹ và cuộn về đầu trang.
function AnimatedRoutes() {
  const location = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [location.pathname]);
  return (
    <div key={location.pathname} className="animate-enter">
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
          <AppShell>
            <ErrorBoundary>
              <AnimatedRoutes />
            </ErrorBoundary>
          </AppShell>
        </BrowserRouter>
      </ToastProvider>
    </QueryClientProvider>
  );
}
