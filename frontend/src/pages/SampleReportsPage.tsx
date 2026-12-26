import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, FileArchive, FlaskConical, ShieldAlert } from 'lucide-react';
import { useAnalyses } from '@/hooks/usePrivacyLens';
import { extractApiErrorMessage } from '@/services/apiClient';
import { PageHeader } from '@/components/shared/PageHeader';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { appAccentClass, formatDate, riskBadgeTone } from '@/lib/utils';

export function SampleReportsPage() {
  const analysesQuery = useAnalyses();
  const items = analysesQuery.data?.items ?? [];
  const realItems = items.filter((item) => !item.is_demo);
  const demoItems = items.filter((item) => item.is_demo);

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={
          <>
            <Badge variant="accent">Phase 3 Reports</Badge>
            <DemoBadge label="Sample Data Separated" />
          </>
        }
        title="Analysis & Sample Reports"
        description="Real static APK analyses extracted by the isolated Androguard worker and evaluated with Phase 3 intelligence appear first, separated from illustrative DEMO reports."
      />

      {analysesQuery.isError && (
        <ErrorBanner
          message={extractApiErrorMessage(analysesQuery.error)}
          onRetry={() => analysesQuery.refetch()}
        />
      )}

      {/* Real Static Analyses */}
      <section className="space-y-4">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-lg font-semibold tracking-tight text-foreground">
            Real Static APK Analyses ({realItems.length})
          </h2>
          <Link
            to="/upload"
            className="text-xs font-medium text-violet-600 hover:underline dark:text-violet-300"
          >
            Upload APK →
          </Link>
        </div>

        {analysesQuery.isLoading ? (
          <Skeleton className="h-32 w-full" />
        ) : realItems.length === 0 ? (
          <Card className="border-dashed py-10 text-center">
            <FileArchive className="mx-auto h-7 w-7 text-muted-foreground/70" />
            <p className="mt-2 text-sm font-medium text-foreground">No real APK analyses yet</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Upload an Android .apk file to run real static extraction inside the isolated worker.
            </p>
          </Card>
        ) : (
          <div className="grid gap-5 md:grid-cols-2">
            {realItems.map((item) => (
              <Link key={item.id} to={`/reports/${item.id}`} className="group">
                <Card className="flex h-full flex-col justify-between p-6 transition-all duration-200 hover:-translate-y-0.5 hover:border-violet-400/60 hover:shadow-soft">
                  <div>
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <h3 className="truncate text-base font-semibold text-foreground">
                          {item.app_label || item.original_filename || 'Uploaded APK'}
                        </h3>
                        <p className="truncate font-mono text-[11px] text-muted-foreground">
                          {item.package_name || item.engine_version}
                        </p>
                      </div>
                      <Badge
                        variant={
                          item.status === 'completed'
                            ? 'success'
                            : item.status === 'failed'
                              ? 'danger'
                              : 'accent'
                        }
                      >
                        <CheckCircle2 className="h-3 w-3" />
                        {item.status}
                      </Badge>
                    </div>

                    <div className="mt-5 grid grid-cols-3 gap-3 rounded-xl bg-surface-muted/60 p-3.5 text-center">
                      <div>
                        <p className="text-lg font-semibold text-foreground">
                          {item.total_permissions}
                        </p>
                        <p className="text-[11px] text-muted-foreground">Permissions</p>
                      </div>
                      <div>
                        <p className="text-lg font-semibold text-foreground">
                          {item.total_components}
                        </p>
                        <p className="text-[11px] text-muted-foreground">Components</p>
                      </div>
                      <div>
                        <p className="text-lg font-semibold text-foreground">
                          {item.total_certificates}
                        </p>
                        <p className="text-[11px] text-muted-foreground">Certificates</p>
                      </div>
                    </div>
                  </div>
                  <div className="mt-5 flex items-center justify-between text-xs text-muted-foreground">
                    <span>Real static extraction</span>
                    <span className="inline-flex items-center gap-1 font-medium text-violet-600 dark:text-violet-300">
                      Open report · {formatDate(item.created_at)}
                      <ArrowRight className="h-3.5 w-3.5" />
                    </span>
                  </div>
                </Card>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* DEMO Sample Reports */}
      <section className="space-y-4">
        <div className="flex items-start gap-3 rounded-2xl border border-violet-500/25 bg-accent-soft/60 p-4 text-sm text-foreground">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
          <p className="leading-relaxed">
            The records below are <strong>DEMO</strong> demonstration fixtures — they are{' '}
            <strong>NOT</strong> real APK analysis results.
          </p>
        </div>

        <h2 className="text-lg font-semibold tracking-tight text-foreground">
          Sample Demonstration Reports (DEMO · {demoItems.length})
        </h2>

        {analysesQuery.isLoading ? (
          <div className="grid gap-5 md:grid-cols-2">
            {[1, 2, 3, 4].map((idx) => (
              <Skeleton key={idx} className="h-48 w-full" />
            ))}
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2">
            {demoItems.map((item) => {
              const tone = riskBadgeTone(item.risk_level);
              return (
                <Link key={item.id} to={`/reports/${item.id}`} className="group">
                  <Card className="flex h-full flex-col justify-between p-6 transition-all duration-200 hover:-translate-y-0.5 hover:border-violet-400/60 hover:shadow-soft">
                    <div>
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-center gap-3 min-w-0">
                          <span
                            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br text-base font-semibold text-white ${appAccentClass(item.application?.icon_accent ?? 'violet')}`}
                          >
                            {(item.application?.name ?? 'A').slice(0, 1)}
                          </span>
                          <div className="min-w-0">
                            <h3 className="truncate text-base font-semibold text-foreground">
                              {item.application?.name ?? 'Demo Report'}
                            </h3>
                            <p className="truncate font-mono text-[11px] text-muted-foreground">
                              {item.application?.package_name ?? item.engine_version}
                            </p>
                          </div>
                        </div>
                        <DemoBadge />
                      </div>

                      <div className="mt-5 grid grid-cols-3 gap-3 rounded-xl bg-surface-muted/60 p-3.5 text-center">
                        <div>
                          <p className="text-lg font-semibold text-foreground">
                            {item.total_permissions}
                          </p>
                          <p className="text-[11px] text-muted-foreground">Permissions</p>
                        </div>
                        <div>
                          <p className="text-lg font-semibold text-foreground">
                            {item.sensitive_permissions ?? '—'}
                          </p>
                          <p className="text-[11px] text-muted-foreground">Sensitive (Demo)</p>
                        </div>
                        <div>
                          <p className="text-lg font-semibold text-foreground">
                            {item.detected_sdks_count}
                          </p>
                          <p className="text-[11px] text-muted-foreground">SDKs (Demo)</p>
                        </div>
                      </div>
                    </div>

                    <div className="mt-5 flex items-center justify-between gap-2 pt-2 text-xs">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-medium ${tone.bg} ${tone.text} ${tone.border}`}
                      >
                        <FlaskConical className="h-3 w-3" />
                        {tone.label}
                        {item.risk_score !== null ? ` · ${Math.round(item.risk_score)}` : ''}
                      </span>
                      <span className="inline-flex items-center gap-1 font-medium text-violet-600 transition-transform group-hover:translate-x-0.5 dark:text-violet-300">
                        Open report · {formatDate(item.created_at)}
                        <ArrowRight className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </Card>
                </Link>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
