import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowLeft,
  Blocks,
  CheckCircle2,
  Download,
  FileCode2,
  Fingerprint,
  GitCompareArrows,
  History,
  KeyRound,
  Layers,
  Loader2,
  Play,
  Printer,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Trash2,
} from 'lucide-react';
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
import { useExperienceMode } from '@/hooks/useExperienceMode';
import { deleteAnalysis, getReportPdfUrl, retryAnalysis } from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { ExperienceModeToggle } from '@/components/navigation/ExperienceModeToggle';
import { ExpandablePermissionCard } from '@/components/permissions/ExpandablePermissionCard';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { appAccentClass, formatBytes, formatDate, riskBadgeTone } from '@/lib/utils';

type ComponentFilter = 'all' | 'activity' | 'service' | 'receiver' | 'provider';

function sectionBadgeVariant(status: string): 'success' | 'warning' | 'danger' | 'outline' {
  switch (status) {
    case 'complete':
    case 'extracted':
      return 'success';
    case 'partial':
      return 'warning';
    case 'failed':
    case 'malformed':
      return 'danger';
    default:
      return 'outline';
  }
}

export function ReportDetailPage() {
  const { analysisId } = useParams<{ analysisId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { isAdvanced } = useExperienceMode();
  const query = useAnalysisDetail(analysisId);
  const [compFilter, setCompFilter] = useState<ComponentFilter>('all');

  const retryMutation = useMutation({
    mutationFn: (id: string) => retryAnalysis(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['analysis', analysisId] });
      queryClient.invalidateQueries({ queryKey: ['analyses'] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => deleteAnalysis(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['uploads'] });
      queryClient.invalidateQueries({ queryKey: ['analyses'] });
      navigate('/upload');
    },
  });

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
  const evidenceLevel = report.evidence_level ?? (report.is_demo ? 'demo' : 'apk_analysis');
  const isCatalogDisclosure =
    evidenceLevel === 'play_store_disclosure' || evidenceLevel === 'fdroid_metadata';
  const isReal = !report.is_demo && !isCatalogDisclosure;
  const isRunning = report.status === 'queued' || report.status === 'processing';
  const evidenceBadgeLabel =
    evidenceLevel === 'play_store_disclosure'
      ? 'Play Store disclosure'
      : evidenceLevel === 'fdroid_metadata'
        ? 'F-Droid metadata'
        : evidenceLevel === 'demo'
          ? 'DEMO REPORT'
          : `APK analysis · ${report.status}`;

  const filteredComponents =
    compFilter === 'all'
      ? report.components
      : report.components.filter((c) => c.component_type === compFilter);

  const componentCounts = {
    all: report.components.length,
    activity: report.components.filter((c) => c.component_type === 'activity').length,
    service: report.components.filter((c) => c.component_type === 'service').length,
    receiver: report.components.filter((c) => c.component_type === 'receiver').length,
    provider: report.components.filter((c) => c.component_type === 'provider').length,
  };

  return (
    <div className="space-y-7">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/reports">
          <Button variant="ghost" size="sm">
            <ArrowLeft className="h-4 w-4" />
            Back to Reports
          </Button>
        </Link>
        <div className="flex flex-wrap items-center gap-2 print:hidden">
          <ExperienceModeToggle />
          <Link to={`/assistant?analysis=${report.id}`}>
            <Button variant="outline" size="sm">
              <Sparkles className="h-3.5 w-3.5" />
              Ask AI
            </Button>
          </Link>
          <Link to={`/compare?a=${report.id}`}>
            <Button variant="outline" size="sm">
              <GitCompareArrows className="h-3.5 w-3.5" />
              Compare
            </Button>
          </Link>
          <Button variant="outline" size="sm" onClick={() => window.print()}>
            <Printer className="h-3.5 w-3.5" />
            Print
          </Button>
          <a href={getReportPdfUrl(report.id)} download>
            <Button size="sm">
              <Download className="h-3.5 w-3.5" />
              Download PDF
            </Button>
          </a>
          {isReal && !isRunning && report.apk_file_id && !report.apk_binary_deleted && (
            <Button
              variant={report.status === 'awaiting_start' ? 'primary' : 'outline'}
              size="sm"
              onClick={() => retryMutation.mutate(report.id)}
              disabled={retryMutation.isPending}
            >
              {report.status === 'awaiting_start' ? (
                <>
                  <Play className="h-3.5 w-3.5" />
                  {retryMutation.isPending ? 'Starting…' : 'Start analysis'}
                </>
              ) : (
                <>
                  <RefreshCw className="h-3.5 w-3.5" />
                  Re-run Analysis
                </>
              )}
            </Button>
          )}
          {isReal && !isRunning && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                if (window.confirm('Delete this report permanently? This cannot be undone.')) {
                  deleteMutation.mutate(report.id);
                }
              }}
              disabled={deleteMutation.isPending}
            >
              <Trash2 className="h-3.5 w-3.5" />
              Delete
            </Button>
          )}
        </div>
      </div>

      {/* Header Card */}
      <Card className="p-6 sm:p-8">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-start gap-4 min-w-0">
            <span
              className={`flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br text-xl font-semibold text-white shadow-sm ${appAccentClass(report.application?.icon_accent ?? 'violet')}`}
            >
              {(report.app_label || report.application?.name || report.original_filename || 'A').slice(
                0,
                1
              )}
            </span>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="break-words text-2xl font-semibold tracking-tight text-foreground">
                  {report.app_label ||
                    report.application?.name ||
                    report.original_filename ||
                    'Uploaded APK'}
                </h1>
                {report.is_demo ? (
                  <DemoBadge label="DEMO REPORT" />
                ) : (
                  <Badge
                    variant={
                      report.status === 'failed'
                        ? 'danger'
                        : isCatalogDisclosure
                          ? evidenceLevel === 'fdroid_metadata'
                            ? 'success'
                            : 'accent'
                          : 'success'
                    }
                  >
                    {report.status === 'completed' ? (
                      <CheckCircle2 className="h-3 w-3" />
                    ) : isRunning ? (
                      <Loader2 className="h-3 w-3 animate-spin" />
                    ) : (
                      <AlertTriangle className="h-3 w-3" />
                    )}
                    {evidenceBadgeLabel}
                  </Badge>
                )}
              </div>
              <p className="mt-1 break-all font-mono text-xs text-muted-foreground">
                {report.package_name ?? `Job ID: ${report.id}`}
                {report.version_name ? ` · v${report.version_name}` : ''}
                {report.version_code != null ? ` (${report.version_code})` : ''}
              </p>
              {report.summary && (
                <p className="mt-3 max-w-2xl text-sm leading-relaxed text-muted-foreground">
                  {report.summary}
                </p>
              )}
            </div>
          </div>

          <div className="shrink-0 rounded-2xl border border-border bg-surface-muted/60 p-4 text-center sm:min-w-[155px]">
            {report.is_demo ? (
              <>
                <p className="text-[11px] font-medium text-muted-foreground">Demo Indicator</p>
                <p className="mt-1 text-3xl font-semibold text-foreground">
                  {report.risk_assessment?.score != null
                    ? Math.round(report.risk_assessment.score)
                    : '—'}
                </p>
                <span
                  className={`mt-1.5 inline-flex rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${tone.bg} ${tone.text} ${tone.border}`}
                >
                  {tone.label}
                </span>
              </>
            ) : (
              <>
                <p className="text-[11px] font-medium text-muted-foreground">
                  {report.risk_assessment ? 'Prioritization Score' : 'Analysis Status'}
                </p>
                <p className="mt-1 text-3xl font-semibold text-foreground">
                  {report.risk_assessment?.score != null
                    ? Math.round(report.risk_assessment.score)
                    : report.status === 'completed'
                      ? '—'
                      : `${report.progress_pct}%`}
                </p>
                <span className="mt-1 inline-flex rounded-full border border-violet-500/25 bg-accent-soft px-2 py-0.5 text-[10px] font-medium text-violet-700 dark:text-violet-300">
                  {report.risk_assessment
                    ? report.risk_assessment.risk_level.replace('_', ' ')
                    : report.status}
                </span>
                {report.risk_assessment?.confidence_score != null && (
                  <p className="mt-1 text-[10px] text-muted-foreground">
                    Confidence: {report.risk_assessment.confidence_score}% (
                    {report.risk_assessment.confidence_level})
                  </p>
                )}
              </>
            )}
          </div>
        </div>

        {/* Live progress bar for queued / processing jobs */}
        {isRunning && (
          <div className="mt-5 space-y-1.5 rounded-xl border border-violet-500/20 bg-accent-soft/40 p-4">
            <div className="flex items-center justify-between text-xs font-medium text-violet-700 dark:text-violet-300">
              <span>{report.current_step || 'Waiting for isolated non-root worker…'}</span>
              <span>{report.progress_pct}%</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-surface-muted">
              <div
                className="h-full rounded-full bg-gradient-to-r from-violet-400 to-violet-600 transition-all duration-300"
                style={{ width: `${Math.max(report.progress_pct, 8)}%` }}
              />
            </div>
          </div>
        )}

        {/* Failure callout */}
        {report.error_message && (
          <div
            role="alert"
            className="mt-5 flex items-start gap-3 rounded-xl border border-rose-500/25 bg-rose-500/10 p-4 text-xs text-rose-700 dark:text-rose-300"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <div>
              <p className="font-semibold">
                {report.error_code ? `Error (${report.error_code})` : 'Analysis issue'}
              </p>
              <p className="mt-0.5">{report.error_message}</p>
            </div>
          </div>
        )}

        {/* Honest disclaimer */}
        <div className="mt-6 flex items-start gap-3 rounded-xl border border-violet-500/20 bg-accent-soft/60 p-3.5 text-xs leading-relaxed text-muted-foreground">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
          <div className="space-y-1">
            <p>{report.disclaimer}</p>
            {report.apk_binary_deleted && (
              <p className="font-medium text-foreground">
                Privacy notice: the raw APK binary was automatically deleted after analysis; only
                the SHA-256 hash and extracted findings remain.
              </p>
            )}
          </div>
        </div>

        {/* Extraction status badges (Real analyses) */}
        {isReal && Object.keys(report.extraction_status).length > 0 && (
          <div className="mt-4 flex flex-wrap items-center gap-2">
            {Object.entries(report.extraction_status).map(([section, status]) => (
              <Badge key={section} variant={sectionBadgeVariant(status)}>
                <span className="capitalize">{section}:</span> {status}
              </Badge>
            ))}
          </div>
        )}
      </Card>

      {/* What should I do? Practical action checklist grounded in actual findings */}
      <Card className="border-violet-500/20">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <ShieldCheck className="h-4 w-4 text-accent" />
            What should I do?
          </CardTitle>
          <CardDescription>
            Plain-language steps tailored to the findings extracted in this report.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="space-y-2 text-sm text-muted-foreground">
            {(() => {
              const steps: string[] = [];
              const unexpected = report.permissions.filter(
                (p) => p.purpose_match_status === 'unexpected_for_category'
              );
              const sensitive = report.permissions.filter((p) => p.is_sensitive);
              if (unexpected.length > 0) {
                steps.push(
                  `Double-check why this app declares ${unexpected
                    .slice(0, 2)
                    .map((p) => p.permission_name.split('.').pop())
                    .join(', ')} — it is unusual for its category. Deny it in Android Settings unless you actively use a feature that needs it.`
                );
              }
              if (sensitive.length > 0) {
                steps.push(
                  `Choose "Only while using the app" or "Ask every time" for sensitive permissions (${sensitive.length} declared) such as location, camera, microphone, or contacts.`
                );
              }
              if (report.identity?.status === 'clone_indicator_review') {
                steps.push(
                  'Verify the publisher name and package identifier in an official app store before installing or signing in, because the identity check flagged differences against a reference.'
                );
              }
              if (report.application_flags?.debuggable === true) {
                steps.push(
                  'This build appears to have the debuggable flag enabled. Avoid entering sensitive passwords unless you are testing your own development build.'
                );
              }
              if (report.sdks.length > 0) {
                steps.push(
                  `Review the app's privacy policy and opt out of personalized ads/analytics in settings if offered (${report.sdks.length} SDK signature(s) matched).`
                );
              }
              if (report.status === 'failed') {
                steps.push(
                  'Analysis could not finish. Check that the file is a complete, uncorrupted Android .apk and try uploading it again.'
                );
              }
              if (steps.length === 0) {
                steps.push(
                  'No high-priority warnings stood out in the extracted static manifest. Keep Android and your apps updated, and re-check permissions after major app updates.'
                );
              }
              return steps.map((step, idx) => (
                <li key={idx} className="flex items-start gap-2.5">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accent-soft text-[11px] font-semibold text-violet-700 dark:text-violet-300">
                    {idx + 1}
                  </span>
                  <span>{step}</span>
                </li>
              ));
            })()}
          </ul>
        </CardContent>
      </Card>

      {/* Phase 3 Dual-Mode Summary + Risk Breakdown & Confidence */}
      {report.risk_assessment && (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>
                {isAdvanced ? 'Explainable Risk Breakdown (Advanced)' : 'What We Found (Simple Mode)'}
              </CardTitle>
              <CardDescription>{report.risk_assessment.rationale}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {report.intelligence?.explanations && (
                <div className="rounded-xl border border-violet-500/20 bg-accent-soft/40 p-4 text-xs leading-relaxed">
                  <p className="font-medium text-foreground">
                    {isAdvanced
                      ? report.intelligence.explanations.advanced.summary
                      : report.intelligence.explanations.simple.summary}
                  </p>
                  {!isAdvanced &&
                    report.intelligence.explanations.simple.recommendations.length > 0 && (
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-muted-foreground">
                        {report.intelligence.explanations.simple.recommendations.map((tip) => (
                          <li key={tip}>{tip}</li>
                        ))}
                      </ul>
                    )}
                </div>
              )}

              {report.risk_assessment.breakdown.length > 0 && (
                <div className="space-y-3">
                  {report.risk_assessment.breakdown.map((factor) => {
                    const pct = factor.max_points > 0 ? Math.min(100, (factor.points / factor.max_points) * 100) : 0;
                    return (
                      <div key={factor.factor} className="space-y-1 text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium text-foreground">{factor.label}</span>
                          <span className="font-mono text-muted-foreground">
                            {factor.points} / {factor.max_points}
                          </span>
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-surface-muted">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-violet-400 to-violet-600"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <p className="text-[11px] text-muted-foreground">{factor.explanation}</p>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Confidence &amp; Relationships</CardTitle>
              <CardDescription>Evidence coverage and notable combinations.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl border border-border/70 p-3 text-center">
                  <p className="text-muted-foreground">Confidence</p>
                  <p className="mt-1 text-xl font-semibold text-foreground">
                    {report.risk_assessment.confidence_score ?? '—'}%
                  </p>
                </div>
                <div className="rounded-xl border border-border/70 p-3 text-center">
                  <p className="text-muted-foreground">Coverage</p>
                  <p className="mt-1 text-xl font-semibold text-foreground">
                    {report.risk_assessment.evidence_coverage_pct ?? '—'}%
                  </p>
                </div>
              </div>

              {report.risk_assessment.relationships.length > 0 ? (
                <div className="space-y-2">
                  <p className="font-semibold text-foreground">Declared Combinations</p>
                  {report.risk_assessment.relationships.map((rel) => (
                    <div key={rel.id} className="rounded-xl border border-amber-500/25 bg-amber-500/10 p-3">
                      <p className="font-medium text-foreground">{rel.title}</p>
                      <p className="mt-0.5 text-[11px] text-muted-foreground">{rel.explanation}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-muted-foreground">
                  No notable high-sensitivity permission combinations matched.
                </p>
              )}

              {isAdvanced && report.risk_assessment.missing_evidence.length > 0 && (
                <div className="space-y-1">
                  <p className="font-semibold text-foreground">Missing Evidence</p>
                  <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-muted-foreground">
                    {report.risk_assessment.missing_evidence.map((m) => (
                      <li key={m}>{m}</li>
                    ))}
                  </ul>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* REAL PHASE 2: SHA-256 Fingerprint & Evidence-backed Metadata */}
      {isReal && (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileCode2 className="h-4 w-4 text-accent" />
                Extracted Metadata &amp; Evidence
              </CardTitle>
              <CardDescription>
                Unavailable fields are explicitly labeled unavailable — never fabricated.
              </CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              {report.metadata_fields.length === 0 ? (
                <p className="py-6 text-sm text-muted-foreground">
                  Metadata will populate once the isolated analyzer finishes.
                </p>
              ) : (
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-border text-muted-foreground">
                      <th className="pb-2 pr-3 font-medium">Field</th>
                      <th className="pb-2 pr-3 font-medium">Value</th>
                      <th className="pb-2 pr-3 font-medium">Source</th>
                      <th className="pb-2 font-medium">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border/60">
                    {report.metadata_fields.map((field) => (
                      <tr key={field.key}>
                        <td className="py-2.5 pr-3 font-medium text-foreground">{field.label}</td>
                        <td className="py-2.5 pr-3 font-mono text-[11px] text-foreground break-all">
                          {field.value !== null && field.value !== '' ? (
                            String(field.value)
                          ) : (
                            <span className="italic text-muted-foreground">unavailable</span>
                          )}
                        </td>
                        <td className="py-2.5 pr-3 text-muted-foreground">{field.source}</td>
                        <td className="py-2.5">
                          <Badge variant={sectionBadgeVariant(field.status)}>{field.status}</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Fingerprint className="h-4 w-4 text-accent" />
                SHA-256 &amp; Archive Facts
              </CardTitle>
              <CardDescription>Computed directly from uploaded binary bytes.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-xs">
              <div>
                <p className="text-muted-foreground">SHA-256 Digest</p>
                <code className="mt-1 block break-all rounded-xl border border-border bg-surface-muted/70 p-2.5 text-[11px] text-foreground">
                  {report.sha256_hash ?? 'unavailable'}
                </code>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl border border-border/70 p-3">
                  <p className="text-muted-foreground">File Size</p>
                  <p className="mt-1 font-semibold text-foreground">
                    {report.file_size_bytes != null ? formatBytes(report.file_size_bytes) : '—'}
                  </p>
                </div>
                <div className="rounded-xl border border-border/70 p-3">
                  <p className="text-muted-foreground">Manifest</p>
                  <p className="mt-1 font-semibold text-foreground">
                    {report.manifest_present === true
                      ? 'Present'
                      : report.manifest_present === false
                        ? 'Missing'
                        : 'Pending'}
                  </p>
                </div>
              </div>
              <div className="text-[11px] text-muted-foreground">
                <p>Engine: {report.engine_version}</p>
                {report.worker_id && <p className="mt-0.5">Worker: {report.worker_id}</p>}
                {report.completed_at && (
                  <p className="mt-0.5">Completed: {formatDate(report.completed_at)}</p>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Permissions + Certificates / SDKs */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <KeyRound className="h-4 w-4 text-accent" />
              Declared Permissions ({report.permissions.length})
            </CardTitle>
            <CardDescription>
              {report.is_demo
                ? 'Illustrative manifest declarations (DEMO fixture).'
                : evidenceLevel === 'play_store_disclosure'
                  ? 'Human-readable permission disclosures from Google Play. Original wording is preserved; unmapped items are marked explicitly.'
                  : evidenceLevel === 'fdroid_metadata'
                    ? 'Exact permission names declared in the official F-Droid repository metadata.'
                    : 'Exact strings from AndroidManifest.xml enriched by the neutral permission catalog. Declared permissions do not prove runtime usage or malice.'}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {report.permissions.length === 0 ? (
              <p className="py-6 text-sm text-muted-foreground">
                {isRunning
                  ? 'Waiting for isolated analyzer…'
                  : isCatalogDisclosure
                    ? 'Permissions are unavailable from this provider. This does NOT mean the app requires no permissions or is safe.'
                    : 'No declared permissions found in this manifest.'}
              </p>
            ) : report.intelligence?.enriched_permissions &&
              report.intelligence.enriched_permissions.length > 0 ? (
              report.intelligence.enriched_permissions.map((entry) => {
                const rawPerm = report.permissions.find(
                  (p) => p.permission_name === entry.permission_name
                );
                return (
                  <ExpandablePermissionCard
                    key={entry.permission_name}
                    knowledge={entry.knowledge}
                    purposeMatch={entry.purpose_match}
                    occurrenceCount={rawPerm?.occurrence_count ?? 1}
                    sourceElement={rawPerm?.source_element}
                    source={rawPerm?.source ?? 'AndroidManifest.xml'}
                  />
                );
              })
            ) : (
              report.permissions.map((perm) => (
                <div key={perm.id} className="rounded-xl border border-border/70 p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <code className="break-all text-xs font-medium text-foreground">
                      {perm.permission_name}
                    </code>
                    <div className="flex flex-wrap items-center gap-1.5">
                      {perm.occurrence_count > 1 && (
                        <Badge variant="outline">×{perm.occurrence_count} declared</Badge>
                      )}
                      {perm.extraction_status === 'unmapped_disclosure' && (
                        <Badge variant="warning">Unmapped disclosure</Badge>
                      )}
                      {perm.extraction_status === 'mapped_disclosure' && (
                        <Badge variant="accent">Mapped from Play</Badge>
                      )}
                      <Badge variant="outline">{perm.source_element ?? 'uses-permission'}</Badge>
                    </div>
                  </div>
                  {perm.plain_explanation && (
                    <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
                      {perm.plain_explanation}
                    </p>
                  )}
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <div className="space-y-6">
          {/* Real Phase 2 Certificates */}
          {isReal ? (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-accent" />
                  Signing &amp; Certificates ({report.certificates.length})
                </CardTitle>
                <CardDescription>
                  Presence of a certificate proves signing metadata only, not trustworthiness.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {report.signing_summary && (
                  <div className="flex flex-wrap gap-1.5">
                    {Object.entries(report.signing_summary.schemes_present).map(([scheme, val]) => (
                      <Badge key={scheme} variant={val === true ? 'success' : 'outline'}>
                        {scheme.replace('_', '.').toUpperCase()}:{' '}
                        {val === true ? 'present' : val === false ? 'absent' : 'unknown'}
                      </Badge>
                    ))}
                  </div>
                )}

                {report.certificates.length === 0 ? (
                  <p className="py-4 text-xs text-muted-foreground">
                    No extractable X.509 certificates detected in this archive.
                  </p>
                ) : (
                  report.certificates.map((cert) => (
                    <div
                      key={cert.id}
                      className="space-y-2 rounded-xl border border-border/70 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <Badge variant={sectionBadgeVariant(cert.status)}>{cert.status}</Badge>
                        <div className="flex gap-1">
                          {cert.signature_schemes.map((s) => (
                            <Badge key={s} variant="accent">
                              {s}
                            </Badge>
                          ))}
                        </div>
                      </div>
                      {cert.subject && (
                        <p className="break-words text-foreground">
                          <span className="text-muted-foreground">Subject:</span> {cert.subject}
                        </p>
                      )}
                      {cert.issuer && (
                        <p className="break-words text-foreground">
                          <span className="text-muted-foreground">Issuer:</span> {cert.issuer}
                        </p>
                      )}
                      {(cert.valid_from || cert.valid_until) && (
                        <p className="text-muted-foreground">
                          Valid: {cert.valid_from ?? 'unknown'} → {cert.valid_until ?? 'unknown'}
                        </p>
                      )}
                      {cert.sha256_fingerprint && (
                        <code className="block break-all rounded-lg bg-surface-muted/60 px-2 py-1 text-[10px] text-foreground">
                          SHA-256: {cert.sha256_fingerprint}
                        </code>
                      )}
                      {cert.notes && <p className="text-[11px] text-muted-foreground">{cert.notes}</p>}
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          ) : isCatalogDisclosure ? (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Blocks className="h-4 w-4 text-muted-foreground" />
                  SDKs, Trackers, DEX &amp; Certificates
                </CardTitle>
                <CardDescription>Unavailable without an APK binary.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-xs text-muted-foreground">
                <p>
                  This report is based on <strong>{evidenceBadgeLabel}</strong> only. PrivacyLens
                  never claims SDKs, trackers, code references, or signing certificates without
                  analyzing the actual <code>.apk</code> file.
                </p>
                <Link to="/upload">
                  <Button size="sm" variant="outline">
                    Upload APK for Full Static Analysis
                  </Button>
                </Link>
              </CardContent>
            </Card>
          ) : (
            <>
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Blocks className="h-4 w-4 text-accent" />
                    SDK Detections ({report.sdks.length})
                  </CardTitle>
                  <CardDescription>
                    Illustrative analytics, ads, and diagnostic SDK entries (DEMO fixture; real
                    analyses detect SDK signatures statically from DEX packages).
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {report.sdks.map((sdk) => (
                    <div key={sdk.id} className="rounded-xl border border-border/70 p-3.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-medium text-foreground">{sdk.sdk_name}</span>
                        <Badge variant="accent">{sdk.sdk_category}</Badge>
                      </div>
                      <p className="mt-1 text-xs text-muted-foreground">{sdk.privacy_note}</p>
                    </div>
                  ))}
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
                        <LineChart
                          data={report.version_history}
                          margin={{ top: 8, right: 12, left: -18, bottom: 0 }}
                        >
                          <CartesianGrid
                            strokeDasharray="3 3"
                            stroke="hsl(var(--border))"
                            vertical={false}
                          />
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
            </>
          )}
        </div>
      </div>

      {/* Real Phase 2 Components */}
      {isReal && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileCode2 className="h-4 w-4 text-accent" />
                DEX Static Evidence ({report.code_evidence.length})
              </CardTitle>
              <CardDescription>
                Static bytecode references only — never proof of runtime execution or transmission.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              {report.dex_summary && (
                <div className="flex flex-wrap gap-2">
                  <Badge variant={sectionBadgeVariant(report.dex_summary.status)}>
                    DEX: {report.dex_summary.status}
                  </Badge>
                  <Badge variant="outline">{report.dex_summary.dex_count} file(s)</Badge>
                  {report.dex_summary.total_classes_seen > 0 && (
                    <Badge variant="outline">
                      {report.dex_summary.total_classes_seen} classes
                    </Badge>
                  )}
                </div>
              )}
              {report.code_evidence.length === 0 ? (
                <p className="text-muted-foreground">
                  {report.dex_summary?.status === 'unavailable'
                    ? 'No classes*.dex entries found inside this archive.'
                    : 'No matched static API references extracted.'}
                </p>
              ) : (
                <div className="space-y-2">
                  {report.code_evidence.map((ev) => (
                    <div key={ev.id} className="rounded-xl border border-border/70 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-foreground">{ev.category}</span>
                        <Badge variant="outline">{ev.source}</Badge>
                      </div>
                      <code className="mt-1 block break-all text-[11px] text-foreground">
                        {ev.api_signature}
                      </code>
                      <p className="mt-1 text-muted-foreground">{ev.evidence_note}</p>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Blocks className="h-4 w-4 text-accent" />
                  Detected SDKs &amp; Libraries ({report.sdks.length})
                </CardTitle>
                <CardDescription>
                  Signature-based matches; presence of an analytics or ad SDK is not proof of malice.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-2.5 text-xs">
                {report.sdks.length === 0 ? (
                  <p className="text-muted-foreground">No known SDK signatures detected.</p>
                ) : (
                  report.sdks.map((sdk) => (
                    <div key={sdk.id} className="rounded-xl border border-border/70 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-foreground">{sdk.sdk_name}</span>
                        <div className="flex gap-1">
                          <Badge variant="accent">{sdk.sdk_category}</Badge>
                          <Badge variant="outline">{sdk.confidence}</Badge>
                        </div>
                      </div>
                      <p className="mt-1 text-muted-foreground">{sdk.privacy_note}</p>
                      {isAdvanced && sdk.matched_evidence && (
                        <code className="mt-1 block break-all text-[10px] text-muted-foreground">
                          {sdk.matched_evidence}
                        </code>
                      )}
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            {report.identity && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Fingerprint className="h-4 w-4 text-accent" />
                    App Identity &amp; Clone Watch
                  </CardTitle>
                  <CardDescription>{report.identity.note}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-2.5 text-xs">
                  <Badge
                    variant={
                      report.identity.status === 'matches_reference'
                        ? 'success'
                        : report.identity.status === 'clone_indicator_review'
                          ? 'warning'
                          : 'outline'
                    }
                  >
                    {report.identity.status.replace(/_/g, ' ')}
                  </Badge>
                  {report.identity.best_match?.findings?.map((f, idx) => (
                    <div key={idx} className="rounded-xl border border-border/70 p-2.5">
                      <p className="font-medium text-foreground">{f.label}</p>
                      <p className="text-muted-foreground">{f.detail}</p>
                    </div>
                  ))}
                  <p className="text-[11px] text-muted-foreground">
                    {report.identity.best_match?.uncertainty_note}
                  </p>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      )}

      {/* Real Phase 2 Components */}
      {isReal && (
        <Card>
          <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Layers className="h-4 w-4 text-accent" />
                Manifest Components ({report.components.length})
              </CardTitle>
              <CardDescription>
                Activities, services, broadcast receivers, and content providers declared in
                AndroidManifest.xml.
              </CardDescription>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {(['all', 'activity', 'service', 'receiver', 'provider'] as ComponentFilter[]).map(
                (type) => (
                  <button
                    key={type}
                    type="button"
                    onClick={() => setCompFilter(type)}
                    className={`rounded-full border px-2.5 py-1 text-[11px] font-medium capitalize transition-colors ${
                      compFilter === type
                        ? 'border-violet-500/40 bg-accent-soft text-violet-700 dark:text-violet-300'
                        : 'border-border text-muted-foreground hover:bg-surface-muted hover:text-foreground'
                    }`}
                  >
                    {type} ({componentCounts[type]})
                  </button>
                )
              )}
            </div>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {filteredComponents.length === 0 ? (
              <p className="py-6 text-sm text-muted-foreground">
                No {compFilter === 'all' ? '' : `${compFilter} `}components extracted.
              </p>
            ) : (
              filteredComponents.map((comp) => (
                <div key={comp.id} className="rounded-xl border border-border/70 p-3.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <code className="break-all font-medium text-foreground">{comp.name}</code>
                    <div className="flex flex-wrap gap-1.5">
                      <Badge variant="accent">{comp.component_type}</Badge>
                      <Badge
                        variant={
                          comp.exported_status === 'true'
                            ? 'warning'
                            : comp.exported_status === 'false'
                              ? 'outline'
                              : 'outline'
                        }
                      >
                        exported: {comp.exported_status}
                      </Badge>
                    </div>
                  </div>
                  {comp.permission && (
                    <p className="mt-1 font-mono text-[11px] text-muted-foreground">
                      requires permission: {comp.permission}
                    </p>
                  )}
                  {comp.intent_filters.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {comp.intent_filters.flatMap((flt, idx) =>
                        flt.actions.map((action) => (
                          <span
                            key={`${idx}-${action}`}
                            className="rounded-md bg-surface-muted px-2 py-0.5 font-mono text-[10px] text-muted-foreground"
                          >
                            {action}
                          </span>
                        ))
                      )}
                    </div>
                  )}
                </div>
              ))
            )}
          </CardContent>
        </Card>
      )}

      {/* Evidence & Limitations */}
      {isReal && report.limitations.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Evidence &amp; Limitations</CardTitle>
            <CardDescription>
              Scope boundaries, warnings, and unavailable extraction notes for this analysis.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2 text-xs leading-relaxed text-muted-foreground">
              {report.limitations.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
