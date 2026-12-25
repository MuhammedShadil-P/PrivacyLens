import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Blocks, History, KeyRound, ShieldAlert } from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAnalysisDetail } from '@/hooks/usePrivacyLens';
import { extractApiErrorMessage } from '@/services/apiClient';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { appAccentClass, riskBadgeTone } from '@/lib/utils';

export function ReportDetailPage() {
  const { analysisId } = useParams<{ analysisId: string }>();
  const query = useAnalysisDetail(analysisId);

  if (query.isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-48" />
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-72 w-full" />
      </div>
    );
  }

  if (query.isError || !query.data) {
    return (
      <div className="space-y-4">
        <Link to="/reports">
          <Button variant="ghost" size="sm">
            <ArrowLeft className="h-4 w-4" />
            Back to reports
          </Button>
        </Link>
        <ErrorBanner
          title="Report unavailable"
          message={extractApiErrorMessage(query.error)}
          onRetry={() => query.refetch()}
        />
      </div>
    );
  }

  const report = query.data;
  const tone = riskBadgeTone(report.risk_assessment?.risk_level);

  return (
    <div className="space-y-7">
      <Link to="/reports">
        <Button variant="ghost" size="sm">
          <ArrowLeft className="h-4 w-4" />
          Back to Sample Reports
        </Button>
      </Link>

      {/* Header */}
      <Card className="p-6 sm:p-8">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-start gap-4">
            <span
              className={`flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br text-xl font-semibold text-white shadow-sm ${appAccentClass(report.application?.icon_accent ?? 'violet')}`}
            >
              {(report.application?.name ?? 'A').slice(0, 1)}
            </span>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-2xl font-semibold tracking-tight text-foreground">
                  {report.application?.name ?? 'Queued APK Upload'}
                </h1>
                {report.is_demo && <DemoBadge label="DEMO REPORT" />}
              </div>
              <p className="mt-1 font-mono text-xs text-muted-foreground">
                {report.application?.package_name ?? `Job ID: ${report.id}`}
              </p>
              {report.summary && (
                <p className="mt-3 max-w-2xl text-sm leading-relaxed text-muted-foreground">
                  {report.summary}
                </p>
              )}
            </div>
          </div>

          <div className="shrink-0 rounded-2xl border border-border bg-surface-muted/60 p-4 text-center sm:min-w-[140px]">
            <p className="text-[11px] font-medium text-muted-foreground">
              {report.is_demo ? 'Demo Indicator' : 'Status'}
            </p>
            <p className="mt-1 text-3xl font-semibold text-foreground">
              {report.risk_assessment ? Math.round(report.risk_assessment.score) : '—'}
            </p>
            <span
              className={`mt-1.5 inline-flex rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${tone.bg} ${tone.text} ${tone.border}`}
            >
              {tone.label}
            </span>
          </div>
        </div>

        <div className="mt-6 flex items-start gap-3 rounded-xl border border-violet-500/20 bg-accent-soft/60 p-3.5 text-xs leading-relaxed text-muted-foreground">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
          <p>{report.disclaimer}</p>
        </div>
      </Card>

      {/* Permissions + SDKs */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <KeyRound className="h-4 w-4 text-accent" />
              Declared Permissions ({report.permissions.length})
            </CardTitle>
            <CardDescription>
              {report.is_demo
                ? 'Illustrative manifest declarations with plain-language context.'
                : 'Available once Phase 2 static manifest parsing runs.'}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {report.permissions.length === 0 ? (
              <p className="py-6 text-sm text-muted-foreground">No permissions parsed in Phase 1.</p>
            ) : (
              report.permissions.map((perm) => (
                <div key={perm.id} className="rounded-xl border border-border/70 p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <code className="text-xs font-medium text-foreground">
                      {perm.permission_name}
                    </code>
                    <Badge variant={perm.is_sensitive ? 'warning' : 'outline'}>
                      {perm.is_sensitive ? 'Sensitive' : perm.protection_level}
                    </Badge>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
                    {perm.plain_explanation}
                  </p>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Blocks className="h-4 w-4 text-accent" />
                SDK Detections ({report.sdks.length})
              </CardTitle>
              <CardDescription>
                {report.is_demo
                  ? 'Example analytics, ads, and diagnostic SDK signatures.'
                  : 'SDK detection engine is scheduled for Phase 2.'}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {report.sdks.length === 0 ? (
                <p className="py-6 text-sm text-muted-foreground">No SDK entries yet.</p>
              ) : (
                report.sdks.map((sdk) => (
                  <div key={sdk.id} className="rounded-xl border border-border/70 p-3.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-medium text-foreground">{sdk.sdk_name}</span>
                      <Badge variant="accent">{sdk.sdk_category}</Badge>
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">{sdk.privacy_note}</p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          {report.version_history.length > 0 && (
            <Card>
              <CardHeader className="flex-row items-start justify-between space-y-0">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <History className="h-4 w-4 text-accent" />
                    Version Timeline
                  </CardTitle>
                  <CardDescription>Illustrative score trend (DEMO).</CardDescription>
                </div>
                <DemoBadge />
              </CardHeader>
              <CardContent>
                <div className="h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={report.version_history} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                      <XAxis
                        dataKey="version_name"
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
                        dataKey="risk_score"
                        stroke="#7c5cfc"
                        strokeWidth={2.5}
                        dot={{ r: 4, fill: '#7c5cfc' }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
