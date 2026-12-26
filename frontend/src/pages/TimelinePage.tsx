import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { History } from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { fetchPackageTimeline, fetchTimelinePackages } from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { PageHeader } from '@/components/shared/PageHeader';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { formatDate } from '@/lib/utils';

export function TimelinePage() {
  const indexQuery = useQuery({ queryKey: ['timeline-index'], queryFn: fetchTimelinePackages });
  const [selectedPkg, setSelectedPkg] = useState<string>('');

  const packages = indexQuery.data?.items ?? [];
  useEffect(() => {
    if (!selectedPkg && packages.length > 0) {
      setSelectedPkg(packages[0].package_name);
    }
  }, [packages, selectedPkg]);

  const detailQuery = useQuery({
    queryKey: ['timeline-detail', selectedPkg],
    queryFn: () => fetchPackageTimeline(selectedPkg),
    enabled: Boolean(selectedPkg),
  });

  const detail = detailQuery.data;
  const chartData =
    detail && detail.demo_version_history.length > 0 && detail.is_demo
      ? detail.demo_version_history.map((v) => ({
          version: v.version_name,
          score: v.risk_score,
          permissions: v.permissions_count,
        }))
      : (detail?.builds ?? []).map((b, idx) => ({
          version: b.version_name || `Build #${idx + 1}`,
          score: b.risk_score,
          permissions: b.permissions_count,
        }));

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow={<Badge variant="accent">Privacy Timeline · Phase 5</Badge>}
        title="Privacy Timeline"
        description="Chronological history of analyzed builds and clearly labeled DEMO snapshots. PrivacyLens never invents unreleased app versions."
      />

      {indexQuery.isError && (
        <ErrorBanner
          message={extractApiErrorMessage(indexQuery.error)}
          onRetry={() => indexQuery.refetch()}
        />
      )}

      <div className="grid gap-6 lg:grid-cols-[280px_1fr]">
        <Card className="h-fit">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm">Packages ({packages.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1.5 text-xs">
            {packages.map((pkg) => (
              <button
                key={pkg.package_name}
                type="button"
                onClick={() => setSelectedPkg(pkg.package_name)}
                className={`w-full rounded-xl border px-3 py-2 text-left transition-colors ${
                  selectedPkg === pkg.package_name
                    ? 'border-violet-500/40 bg-accent-soft text-violet-700 dark:text-violet-300'
                    : 'border-border/70 bg-surface text-foreground hover:bg-surface-muted'
                }`}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="truncate font-semibold">{pkg.app_label}</span>
                  {pkg.is_demo && <DemoBadge label="DEMO" />}
                </div>
                <p className="truncate font-mono text-[10px] text-muted-foreground">
                  {pkg.package_name}
                </p>
              </button>
            ))}
          </CardContent>
        </Card>

        <div className="space-y-6">
          {detail && (
            <>
              <Card>
                <CardHeader className="flex-row items-start justify-between space-y-0">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <History className="h-4 w-4 text-accent" />
                      {detail.app_label}
                    </CardTitle>
                    <CardDescription className="font-mono text-[11px]">
                      {detail.package_name}
                    </CardDescription>
                  </div>
                  {detail.is_demo && <DemoBadge label="DEMO" />}
                </CardHeader>
                <CardContent>
                  <div className="h-52 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={chartData} margin={{ top: 8, right: 16, left: -16, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                        <XAxis
                          dataKey="version"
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
                          contentStyle={{
                            backgroundColor: 'hsl(var(--surface))',
                            borderColor: 'hsl(var(--border))',
                            borderRadius: '12px',
                            fontSize: '12px',
                          }}
                        />
                        <Line
                          type="monotone"
                          dataKey="score"
                          stroke="#7c5cfc"
                          strokeWidth={2.5}
                          dot={{ r: 4, fill: '#7c5cfc' }}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-sm">
                    Stored Build History ({detail.builds.length})
                  </CardTitle>
                  <CardDescription>{detail.note}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  {detail.builds.map((b) => (
                    <div key={b.analysis_id} className="rounded-xl border border-border/70 p-3.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <Link
                          to={`/reports/${b.analysis_id}`}
                          className="font-semibold text-foreground hover:text-violet-600 dark:hover:text-violet-300"
                        >
                          v{b.version_name || 'unknown'}
                          {b.version_code !== null ? ` (${b.version_code})` : ''}
                        </Link>
                        <div className="flex items-center gap-2">
                          <Badge variant="outline">{b.permissions_count} perms</Badge>
                          {b.risk_score !== null && (
                            <Badge variant="accent">Score {b.risk_score}</Badge>
                          )}
                          <span className="text-muted-foreground">{formatDate(b.analyzed_at)}</span>
                        </div>
                      </div>
                      {b.diff_from_previous && (
                        <div className="mt-2 flex flex-wrap gap-1.5 text-[11px]">
                          {b.diff_from_previous.added_permissions.map((p) => (
                            <code
                              key={p}
                              className="rounded bg-emerald-500/10 px-1.5 py-0.5 text-emerald-700 dark:text-emerald-300"
                            >
                              + {p}
                            </code>
                          ))}
                          {b.diff_from_previous.removed_permissions.map((p) => (
                            <code
                              key={p}
                              className="rounded bg-rose-500/10 px-1.5 py-0.5 text-rose-700 dark:text-rose-300"
                            >
                              − {p}
                            </code>
                          ))}
                          {b.diff_from_previous.sha256_changed && (
                            <Badge variant="outline">APK hash changed</Badge>
                          )}
                          {b.diff_from_previous.certificate_changed && (
                            <Badge variant="warning">Certificate changed</Badge>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
