import { Link } from 'react-router-dom';
import { ArrowRight, FlaskConical, ShieldAlert } from 'lucide-react';
import { useAnalyses } from '@/hooks/usePrivacyLens';
import { extractApiErrorMessage } from '@/services/apiClient';
import { PageHeader } from '@/components/shared/PageHeader';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Card } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { appAccentClass, formatDate, riskBadgeTone } from '@/lib/utils';

export function SampleReportsPage() {
  const analysesQuery = useAnalyses();
  const items = analysesQuery.data?.items ?? [];

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={<DemoBadge label="DEMO REPORTS ONLY" />}
        title="Sample Privacy Reports"
        description="Explore illustrative reports demonstrating how PrivacyLens presents declared permissions, SDK detections, and version timelines. These are NOT real APK analysis results."
      />

      <div className="flex items-start gap-3 rounded-2xl border border-violet-500/25 bg-accent-soft/60 p-4 text-sm text-foreground">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
        <p className="leading-relaxed">
          All records labeled <strong>DEMO</strong> are seeded demonstration fixtures loaded from
          PostgreSQL to preview the Phase 2 report experience. A permissions list alone never proves
          an app is malicious.
        </p>
      </div>

      {analysesQuery.isError && (
        <ErrorBanner
          message={extractApiErrorMessage(analysesQuery.error)}
          onRetry={() => analysesQuery.refetch()}
        />
      )}

      {analysesQuery.isLoading ? (
        <div className="grid gap-5 md:grid-cols-2">
          {[1, 2, 3, 4].map((idx) => (
            <Skeleton key={idx} className="h-48 w-full" />
          ))}
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {items.map((item) => {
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
                          <h2 className="truncate text-base font-semibold text-foreground">
                            {item.application?.name ?? 'Queued APK Upload'}
                          </h2>
                          <p className="truncate font-mono text-[11px] text-muted-foreground">
                            {item.application?.package_name ?? item.engine_version}
                          </p>
                        </div>
                      </div>
                      {item.is_demo ? (
                        <DemoBadge />
                      ) : (
                        <span className="rounded-full border border-border px-2.5 py-0.5 text-[11px] font-medium text-muted-foreground">
                          Queued
                        </span>
                      )}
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
                          {item.sensitive_permissions}
                        </p>
                        <p className="text-[11px] text-muted-foreground">Sensitive</p>
                      </div>
                      <div>
                        <p className="text-lg font-semibold text-foreground">
                          {item.detected_sdks_count}
                        </p>
                        <p className="text-[11px] text-muted-foreground">SDKs</p>
                      </div>
                    </div>
                  </div>

                  <div className="mt-5 flex items-center justify-between gap-2 pt-2 text-xs">
                    <span
                      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-medium ${tone.bg} ${tone.text} ${tone.border}`}
                    >
                      {item.is_demo && <FlaskConical className="h-3 w-3" />}
                      {tone.label}
                      {item.risk_score !== null ? ` · ${Math.round(item.risk_score)}` : ''}
                    </span>
                    <span className="inline-flex items-center gap-1 font-medium text-violet-600 group-hover:translate-x-0.5 transition-transform dark:text-violet-300">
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
    </div>
  );
}
