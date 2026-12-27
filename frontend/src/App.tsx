import { lazy, Suspense } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider } from '@/hooks/useTheme';
import { ExperienceModeProvider } from '@/hooks/useExperienceMode';
import { MarketingLayout } from '@/layouts/MarketingLayout';
import { AppLayout } from '@/layouts/AppLayout';
import { Skeleton } from '@/components/ui/Skeleton';

const LandingPage = lazy(() =>
  import('@/pages/LandingPage').then((m) => ({ default: m.LandingPage }))
);
const DashboardPage = lazy(() =>
  import('@/pages/DashboardPage').then((m) => ({ default: m.DashboardPage }))
);
const UploadPage = lazy(() =>
  import('@/pages/UploadPage').then((m) => ({ default: m.UploadPage }))
);
const SearchPage = lazy(() =>
  import('@/pages/SearchPage').then((m) => ({ default: m.SearchPage }))
);
const PermissionsPage = lazy(() =>
  import('@/pages/PermissionsPage').then((m) => ({ default: m.PermissionsPage }))
);
const SDKIntelligencePage = lazy(() =>
  import('@/pages/SDKIntelligencePage').then((m) => ({ default: m.SDKIntelligencePage }))
);
const IdentityWatchPage = lazy(() =>
  import('@/pages/IdentityWatchPage').then((m) => ({ default: m.IdentityWatchPage }))
);
const ComparisonStudioPage = lazy(() =>
  import('@/pages/ComparisonStudioPage').then((m) => ({ default: m.ComparisonStudioPage }))
);
const TimelinePage = lazy(() =>
  import('@/pages/TimelinePage').then((m) => ({ default: m.TimelinePage }))
);
const AuthPage = lazy(() =>
  import('@/pages/AuthPage').then((m) => ({ default: m.AuthPage }))
);
const AssistantPage = lazy(() =>
  import('@/pages/AssistantPage').then((m) => ({ default: m.AssistantPage }))
);
const SettingsPage = lazy(() =>
  import('@/pages/SettingsPage').then((m) => ({ default: m.SettingsPage }))
);
const PrivacyPolicyPage = lazy(() =>
  import('@/pages/PrivacyPolicyPage').then((m) => ({ default: m.PrivacyPolicyPage }))
);
const SampleReportsPage = lazy(() =>
  import('@/pages/SampleReportsPage').then((m) => ({ default: m.SampleReportsPage }))
);
const ReportDetailPage = lazy(() =>
  import('@/pages/ReportDetailPage').then((m) => ({ default: m.ReportDetailPage }))
);
const NotFoundPage = lazy(() =>
  import('@/pages/NotFoundPage').then((m) => ({ default: m.NotFoundPage }))
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 15_000,
      refetchOnWindowFocus: false,
    },
  },
});

function PageFallback() {
  return (
    <div className="mx-auto max-w-6xl space-y-4 px-4 py-12 sm:px-6">
      <Skeleton className="h-9 w-56" />
      <Skeleton className="h-4 w-96 max-w-full" />
      <Skeleton className="mt-6 h-56 w-full" />
    </div>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ExperienceModeProvider>
          <BrowserRouter>
            <Suspense fallback={<PageFallback />}>
              <Routes>
                <Route
                  path="/"
                  element={
                    <MarketingLayout>
                      <LandingPage />
                    </MarketingLayout>
                  }
                />
                <Route
                  path="/dashboard"
                  element={
                    <AppLayout>
                      <DashboardPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/upload"
                  element={
                    <AppLayout>
                      <UploadPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/search"
                  element={
                    <AppLayout>
                      <SearchPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/permissions"
                  element={
                    <AppLayout>
                      <PermissionsPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/sdks"
                  element={
                    <AppLayout>
                      <SDKIntelligencePage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/identity"
                  element={
                    <AppLayout>
                      <IdentityWatchPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/compare"
                  element={
                    <AppLayout>
                      <ComparisonStudioPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/timeline"
                  element={
                    <AppLayout>
                      <TimelinePage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/assistant"
                  element={
                    <AppLayout>
                      <AssistantPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/settings"
                  element={
                    <AppLayout>
                      <SettingsPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/login"
                  element={
                    <AppLayout>
                      <AuthPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/privacy"
                  element={
                    <MarketingLayout>
                      <PrivacyPolicyPage />
                    </MarketingLayout>
                  }
                />
                <Route
                  path="/reports"
                  element={
                    <AppLayout>
                      <SampleReportsPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="/reports/:analysisId"
                  element={
                    <AppLayout>
                      <ReportDetailPage />
                    </AppLayout>
                  }
                />
                <Route
                  path="*"
                  element={
                    <MarketingLayout>
                      <NotFoundPage />
                    </MarketingLayout>
                  }
                />
              </Routes>
            </Suspense>
          </BrowserRouter>
        </ExperienceModeProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

export default App;
