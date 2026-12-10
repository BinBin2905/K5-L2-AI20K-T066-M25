// App: router + layout + provider.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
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

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <ToastProvider>
        <BrowserRouter>
          <div className="h-full flex bg-bg text-fg">
            <Sidebar />
            <div className="flex-1 flex flex-col min-w-0">
              <Topbar />
              <MobileNav />
              <main className="flex-1 overflow-auto">
                <ErrorBoundary>
                  <Routes>
                    <Route
                      path="/"
                      element={<Navigate to="/benchmark" replace />}
                    />
                    <Route path="/library" element={<LibraryPage />} />
                    <Route path="/benchmark" element={<BenchmarkPage />} />
                    <Route path="/workspace" element={<WorkspacePage />} />
                    <Route path="/reports" element={<ReportsPage />} />
                  </Routes>
                </ErrorBoundary>
              </main>
            </div>
          </div>
        </BrowserRouter>
      </ToastProvider>
    </QueryClientProvider>
  );
}
