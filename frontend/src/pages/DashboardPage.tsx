import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Database,
  FileText,
  FlaskConical,
  Search,
  ShieldAlert,
  Upload,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAnalyses, useApps, useHealth, useUploads } from '@/hooks/usePrivacyLens';
import { extractApiErrorMessage } from '@/services/apiClient';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Skeleton } from '@/components/ui/Skeleton';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { PageHeader } from '@/components/shared/PageHeader';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { appAccentClass, formatRelativeTime, riskBadgeTone } from '@/lib/utils';

export function DashboardPage() {
  const healthQuery = useHealth();
  const appsQuery = useApps();
  const analysesQuery = useAnalyses();
  const uploadsQuery = useUploads();

  const apps = appsQuery.data?.items ?? [];
  const analyses = analysesQuery.data?.items ?? [];
  const uploads = uploadsQuery.data?.items ?? [];

  const demoAnalyses = analyses.filter((a) => a.is_demo);
  const avgDemoPermissions = demoAnalyses.length
    ? (
        demoAnalyses.reduce((acc, item) => acc + item.total_permissions, 0) / demoAnalyses.length
      ).toFixed(1)
    : '0';

  const chartData = demoAnalyses.map((item) => ({
    name: (item.application?.name ?? 'App').replace(/\s*\(DEMO\)|\s*Demo/gi, '').trim(),
    score: item.risk_score ?? 0,
    permissions: item.total_permissions,
    level: item.risk_level ?? 'informational',
  }));

  const barColor = (level: string) => {
    switch (level) {
      case 'high':
      case 'high_sensitivity':
        return '#f43f5e';
      case 'elevated':
      case 'review_recommended':
        return '#f59e0b';
      case 'low':
      case 'informational':
        return '#10b981';
      default:
        return '#7c5cfc';
    }
  };

  const hasError = appsQuery.isError || analysesQuery.isError;

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={
          <>
            <Badge variant="accent">PrivacyLens Workspace</Badge>
            <DemoBadge label="Sample Data Marked DEMO" />
          </>
        }
        title="Welcome to PrivacyLens"
        description="Monitor live API health, manage safe APK uploads, and explore real static analyses alongside clearly labeled demonstration reports."
        actions={
          <>
            <Link to="/search">
              <Button variant="outline">
                <Search className="h-4 w-4" />
                Search Apps
              </Button>
            </Link>
            <Link to="/upload">
              <Button>
                <Upload className="h-4 w-4" />
                Upload APK
              </Button>
            </Link>
          </>
        }
      />

      {hasError && (
        <ErrorBanner
          title="Could not reach PrivacyLens API"
          message={extractApiErrorMessage(appsQuery.error || analysesQuery.error)}
          onRetry={() => {
            appsQuery.refetch();
            analysesQuery.refetch();
            healthQuery.refetch();
          }}
        />
      )}

      {/* Overview KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-muted-foreground">Backend &amp; DB</span>
            <Database className="h-4 w-4 text-accent" />
          </div>
          {healthQuery.isLoading ? (
            <Skeleton className="mt-3 h-7 w-28" />
          ) : (
            <p className="mt-2.5 text-2xl font-semibold tracking-tight text-foreground">
              {healthQuery.data?.database.status === 'connected' ? 'Connected' : 'Check DB'}
            </p>
          )}
          <p className="mt-1 text-xs text-muted-foreground">
            {healthQuery.data
              ? `FastAPI ${healthQuery.data.version} · ${healthQuery.data.phase}`
              : 'PostgreSQL health check'}
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-muted-foreground">Sample Apps</span>
            <DemoBadge />
          </div>
          {appsQuery.isLoading ? (
            <Skeleton className="mt-3 h-7 w-16" />
          ) : (
            <p className="mt-2.5 text-2xl font-semibold tracking-tight text-foreground">
              {appsQuery.data?.total ?? 0}
            </p>
          )}
          <p className="mt-1 text-xs text-muted-foreground">Illustrative seed entries</p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-muted-foreground">APK Uploads Received</span>
            <Upload className="h-4 w-4 text-accent" />
          </div>
          {uploadsQuery.isLoading ? (
            <Skeleton className="mt-3 h-7 w-16" />
          ) : (
            <p className="mt-2.5 text-2xl font-semibold tracking-tight text-foreground">
              {uploadsQuery.data?.total ?? 0}
            </p>
          )}
          <p className="mt-1 text-xs text-muted-foreground">
            Validated &amp; queued ({uploads.length} recent)
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-muted-foreground">Avg. Permissions</span>
            <DemoBadge />
          </div>
          {analysesQuery.isLoading ? (
            <Skeleton className="mt-3 h-7 w-16" />
          ) : (
            <p className="mt-2.5 text-2xl font-semibold tracking-tight text-foreground">
              {avgDemoPermissions}
            </p>
          )}
          <p className="mt-1 text-xs text-muted-foreground">Across DEMO fixtures only</p>
        </Card>
      </div>

      {/* Chart + Recent Activity */}
      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <CardHeader className="flex-row items-start justify-between gap-2 space-y-0">
            <div>
              <CardTitle>Illustrative Risk Indicators</CardTitle>
              <CardDescription>
                Demonstration scores from PostgreSQL seed fixtures (not real APK scans).
              </CardDescription>
            </div>
            <DemoBadge />
          </CardHeader>
          <CardContent className="pt-4">
            {analysesQuery.isLoading ? (
              <Skeleton className="h-60 w-full" />
            ) : chartData.length === 0 ? (
              <p className="py-16 text-center text-sm text-muted-foreground">
                No demonstration reports available.
              </p>
            ) : (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} margin={{ top: 8, right: 12, left: -16, bottom: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                    <XAxis
                      dataKey="name"
                      tick={{ fontSize: 12, fill: 'hsl(var(--muted-foreground))' }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <YAxis
                      domain={[0, 100]}
                      tick={{ fontSize: 12, fill: 'hsl(var(--muted-foreground))' }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <Tooltip
                      cursor={{ fill: 'hsl(var(--surface-muted))' }}
                      contentStyle={{
                        backgroundColor: 'hsl(var(--surface))',
                        borderColor: 'hsl(var(--border))',
                        borderRadius: '12px',
                        fontSize: '12px',
                      }}
                      formatter={(value: number) => [`${value} / 100 (DEMO)`, 'Illustrative Score']}
                    />
                    <Bar dataKey="score" radius={[10, 10, 4, 4]} maxBarSize={56}>
                      {chartData.map((entry) => (
                        <Cell key={entry.name} fill={barColor(entry.level)} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Recent Analyses</CardTitle>
            <CardDescription>Queued uploads and DEMO sample reports.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {analysesQuery.isLoading ? (
              <>
                <Skeleton className="h-14 w-full" />
                <Skeleton className="h-14 w-full" />
                <Skeleton className="h-14 w-full" />
              </>
            ) : analyses.length === 0 ? (
              <p className="py-8 text-center text-sm text-muted-foreground">No records yet.</p>
            ) : (
              analyses.slice(0, 4).map((analysis) => {
                const tone = riskBadgeTone(analysis.risk_level);
                return (
                  <Link
                    key={analysis.id}
                    to={`/reports/${analysis.id}`}
                    className="flex items-center justify-between gap-3 rounded-xl border border-border/70 p-3 transition-colors hover:bg-surface-muted/70"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="truncate text-sm font-medium text-foreground">
                          {analysis.app_label ??
                            analysis.application?.name ??
                            analysis.original_filename ??
                            'Uploaded APK'}
                        </p>
                        {analysis.is_demo && <FlaskConical className="h-3 w-3 shrink-0 text-accent" />}
                      </div>
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        {formatRelativeTime(analysis.created_at)} ·{' '}
                        {analysis.is_demo
                          ? `${analysis.total_permissions} perms (DEMO)`
                          : `${analysis.status} · ${analysis.total_permissions} perms`}
                      </p>
                    </div>
                    <span
                      className={`shrink-0 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${tone.bg} ${tone.text} ${tone.border}`}
                    >
                      {analysis.risk_score !== null
                        ? `${Math.round(analysis.risk_score)}`
                        : analysis.status}
                    </span>
                  </Link>
                );
              })
            )}

            <Link
              to="/reports"
              className="mt-2 inline-flex items-center gap-1.5 text-xs font-medium text-violet-600 hover:underline dark:text-violet-300"
            >
              View all sample reports
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <div className="grid gap-4 md:grid-cols-3">
        <Link to="/upload" className="group">
          <Card className="h-full p-5 transition-all hover:border-violet-400/60 hover:shadow-soft">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
              <Upload className="h-5 w-5" />
            </div>
            <h3 className="mt-4 text-sm font-semibold text-foreground">Upload an APK</h3>
            <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
              Validate extension, file size, and ZIP magic header safely without executing binaries.
            </p>
          </Card>
        </Link>
        <Link to="/search" className="group">
          <Card className="h-full p-5 transition-all hover:border-violet-400/60 hover:shadow-soft">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
              <Search className="h-5 w-5" />
            </div>
            <h3 className="mt-4 text-sm font-semibold text-foreground">Search or Paste Play URL</h3>
            <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
              Look up app names, package IDs, or extract a package identifier from a Play Store link.
            </p>
          </Card>
        </Link>
        <Link to="/reports" className="group">
          <Card className="h-full p-5 transition-all hover:border-violet-400/60 hover:shadow-soft">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
              <FileText className="h-5 w-5" />
            </div>
            <h3 className="mt-4 text-sm font-semibold text-foreground">Explore Sample Reports</h3>
            <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
              Preview how permission breakdowns, SDK detections, and timelines will appear.
            </p>
          </Card>
        </Link>
      </div>

      {/* App Discovery Grid */}
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold tracking-tight text-foreground">App Discovery</h2>
            <p className="text-xs text-muted-foreground">
              Illustrative seed applications stored in PostgreSQL and marked DEMO.
            </p>
          </div>
          <DemoBadge />
        </div>

        {appsQuery.isLoading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[1, 2, 3, 4].map((idx) => (
              <Skeleton key={idx} className="h-36 w-full" />
            ))}
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {apps.map((app) => (
              <Card key={app.id} className="flex flex-col justify-between p-5">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span
                      className={`inline-flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br text-sm font-semibold text-white shadow-sm ${appAccentClass(app.icon_accent)}`}
                    >
                      {app.name.slice(0, 1)}
                    </span>
                    {app.is_demo && <DemoBadge />}
                  </div>
                  <h3 className="mt-3.5 text-sm font-semibold text-foreground">{app.name}</h3>
                  <p className="mt-0.5 truncate font-mono text-[11px] text-muted-foreground">
                    {app.package_name}
                  </p>
                </div>
                <div className="mt-4 flex items-center justify-between text-xs text-muted-foreground">
                  <span>{app.category}</span>
                  <span>v{app.latest_version_name ?? '—'}</span>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Honest disclaimer bar */}
      <div className="flex items-start gap-3 rounded-2xl border border-violet-500/20 bg-accent-soft/50 p-4 text-xs leading-relaxed text-muted-foreground">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
        <p>
          <strong className="font-semibold text-foreground">Transparency notice:</strong>{' '}
          Sample applications and illustrative scores marked{' '}
          <strong className="text-foreground">DEMO</strong> are seeded into PostgreSQL and kept
          separate from real static APK analyses. Declared permissions never prove runtime use or
          malicious intent.
        </p>
      </div>
    </div>
  );
}
