import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  FileArchive,
  Loader2,
  Play,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import { retryAnalysis, uploadApkFile } from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { useAnalysisStatus, usePlatformSettings, useUploads } from '@/hooks/usePrivacyLens';
import type { APKUploadItem } from '@/types/api';
import { ApkDropzone } from '@/components/upload/ApkDropzone';
import { PageHeader } from '@/components/shared/PageHeader';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { DEFAULT_MAX_UPLOAD_MB } from '@/schemas/validation';
import { formatBytes, formatDate } from '@/lib/utils';

function statusBadgeVariant(status: string): 'success' | 'warning' | 'danger' | 'accent' | 'outline' {
  switch (status) {
    case 'completed':
      return 'success';
    case 'partial':
      return 'warning';
    case 'failed':
      return 'danger';
    case 'processing':
    case 'queued':
      return 'accent';
    default:
      return 'outline';
  }
}

export function UploadPage() {
  const queryClient = useQueryClient();
  const settingsQuery = usePlatformSettings();
  const uploadsQuery = useUploads();
  const [progress, setProgress] = useState(0);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<APKUploadItem | null>(null);
  const [resetSignal, setResetSignal] = useState(0);

  const maxSizeMb = settingsQuery.data?.max_upload_size_mb ?? DEFAULT_MAX_UPLOAD_MB;
  const activeJobId = lastResult?.analysis_job_id ?? null;
  const statusQuery = useAnalysisStatus(activeJobId);
  const liveStatus = statusQuery.data;

  useEffect(() => {
    if (
      liveStatus &&
      (liveStatus.status === 'completed' ||
        liveStatus.status === 'partial' ||
        liveStatus.status === 'failed')
    ) {
      queryClient.invalidateQueries({ queryKey: ['uploads'] });
      queryClient.invalidateQueries({ queryKey: ['analyses'] });
    }
  }, [liveStatus, queryClient]);

  const uploadMutation = useMutation({
    mutationFn: (file: File) => uploadApkFile(file, (pct) => setProgress(pct)),
    onSuccess: (result) => {
      setLastResult(result);
      setUploadError(null);
      setProgress(100);
      setResetSignal((count) => count + 1);
      queryClient.invalidateQueries({ queryKey: ['uploads'] });
      queryClient.invalidateQueries({ queryKey: ['analyses'] });
    },
    onError: (err) => {
      setUploadError(extractApiErrorMessage(err));
      setProgress(0);
    },
  });

  const retryMutation = useMutation({
    mutationFn: (jobId: string) => retryAnalysis(jobId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['uploads'] });
      queryClient.invalidateQueries({ queryKey: ['analyses'] });
      if (activeJobId) {
        queryClient.invalidateQueries({ queryKey: ['analysis-status', activeJobId] });
      }
    },
  });

  const uploads = uploadsQuery.data?.items ?? [];
  const effectiveStatus = liveStatus?.status ?? lastResult?.analysis_status ?? 'queued';
  const effectiveProgress = liveStatus?.progress_pct ?? 0;

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={<Badge variant="accent">Static APK Analyzer</Badge>}
        title="Upload & Analyze an Android APK"
        description="Submit an .apk binary for safe static inspection inside an isolated non-root worker. PrivacyLens extracts metadata, AndroidManifest.xml, declared permissions, components, certificates, DEX evidence, SDKs, and SHA-256 without executing the APK."
      />

      <ApkDropzone
        maxSizeMb={maxSizeMb}
        isUploading={uploadMutation.isPending}
        progress={progress}
        error={uploadError}
        resetSignal={resetSignal}
        onClearError={() => setUploadError(null)}
        onSelectAndUpload={(file) => {
          setProgress(0);
          setLastResult(null);
          uploadMutation.mutate(file);
        }}
      />

      {lastResult && (
        <div
          role="status"
          className={`rounded-2xl border p-5 text-sm ${
            effectiveStatus === 'failed'
              ? 'border-rose-500/25 bg-rose-500/10'
              : effectiveStatus === 'partial'
                ? 'border-amber-500/25 bg-amber-500/10'
                : 'border-emerald-500/25 bg-emerald-500/10'
          }`}
        >
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="flex items-start gap-3 min-w-0">
              {effectiveStatus === 'queued' || effectiveStatus === 'processing' ? (
                <Loader2 className="mt-0.5 h-5 w-5 shrink-0 animate-spin text-accent" />
              ) : effectiveStatus === 'failed' ? (
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600 dark:text-rose-400" />
              ) : (
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600 dark:text-emerald-400" />
              )}
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="font-semibold text-foreground">{lastResult.original_filename}</p>
                  <Badge variant={statusBadgeVariant(effectiveStatus)}>{effectiveStatus}</Badge>
                </div>
                <p className="text-muted-foreground">
                  {liveStatus?.error_message ||
                    liveStatus?.status_message ||
                    liveStatus?.current_step ||
                    lastResult.analysis_note}
                </p>
                <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 font-mono text-[11px] text-muted-foreground">
                  <span>Size: {formatBytes(lastResult.file_size_bytes)}</span>
                  <span className="truncate">SHA-256: {lastResult.sha256_hash.slice(0, 20)}…</span>
                  {liveStatus?.duration_ms != null && <span>{liveStatus.duration_ms} ms</span>}
                </div>
                {(effectiveStatus === 'queued' || effectiveStatus === 'processing') && (
                  <div className="mt-2.5 max-w-md space-y-1">
                    <div className="flex justify-between text-[11px] text-muted-foreground">
                      <span>{liveStatus?.current_step || 'Waiting for isolated worker…'}</span>
                      <span>{effectiveProgress}%</span>
                    </div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-surface-muted">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-violet-400 to-violet-600 transition-all duration-300"
                        style={{ width: `${Math.max(effectiveProgress, 8)}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>
            </div>

            {activeJobId && (
              <div className="flex shrink-0 flex-wrap items-center gap-2">
                {effectiveStatus === 'awaiting_start' && (
                  <Button
                    size="sm"
                    onClick={() => retryMutation.mutate(activeJobId)}
                    disabled={retryMutation.isPending}
                  >
                    <Play className="h-3.5 w-3.5" />
                    {retryMutation.isPending ? 'Starting…' : 'Start analysis'}
                  </Button>
                )}
                {effectiveStatus === 'failed' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => retryMutation.mutate(activeJobId)}
                    disabled={retryMutation.isPending}
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Retry
                  </Button>
                )}
                <Link to={`/reports/${activeJobId}`}>
                  <Button variant={effectiveStatus === 'awaiting_start' ? 'outline' : 'primary'} size="sm">
                    View Report
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                </Link>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Upload History */}
      <Card>
        <CardHeader className="flex-row items-center justify-between space-y-0">
          <div>
            <CardTitle>Uploaded APKs &amp; Analysis Jobs</CardTitle>
            <CardDescription>
              Stored on an isolated volume (read-only to the non-root analyzer worker).
            </CardDescription>
          </div>
          <Badge variant="outline">{uploads.length} stored</Badge>
        </CardHeader>
        <CardContent>
          {uploadsQuery.isLoading ? (
            <div className="space-y-3">
              <Skeleton className="h-14 w-full" />
              <Skeleton className="h-14 w-full" />
            </div>
          ) : uploads.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-border py-10 text-center">
              <ShieldCheck className="mx-auto h-7 w-7 text-muted-foreground/70" />
              <p className="mt-2 text-sm font-medium text-foreground">No APKs uploaded yet</p>
              <p className="mt-1 text-xs text-muted-foreground">
                Uploaded .apk files are automatically queued for static inspection and appear here.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-border/70">
              {uploads.map((item) => (
                <div
                  key={item.id}
                  className="flex flex-col gap-3 py-3.5 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-surface-muted text-accent">
                      <FileArchive className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-foreground">
                        {item.original_filename}
                      </p>
                      <p className="truncate font-mono text-[11px] text-muted-foreground">
                        {formatBytes(item.file_size_bytes)} · SHA-256:{' '}
                        {item.sha256_hash.slice(0, 16)}…
                      </p>
                    </div>
                  </div>
                  <div className="flex shrink-0 flex-wrap items-center gap-2.5 text-xs">
                    <Badge variant={statusBadgeVariant(item.analysis_status)}>
                      {item.analysis_status === 'queued' ||
                      item.analysis_status === 'processing' ? (
                        <Loader2 className="h-3 w-3 animate-spin" />
                      ) : (
                        <Clock className="h-3 w-3" />
                      )}
                      {item.analysis_status}
                    </Badge>
                    <span className="text-muted-foreground">{formatDate(item.created_at)}</span>
                    {item.analysis_job_id && item.analysis_status === 'awaiting_start' && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => retryMutation.mutate(item.analysis_job_id!)}
                        disabled={retryMutation.isPending}
                      >
                        <Play className="h-3 w-3" />
                        Start analysis
                      </Button>
                    )}
                    {item.analysis_job_id && (
                      <Link
                        to={`/reports/${item.analysis_job_id}`}
                        className="inline-flex items-center gap-1 font-medium text-violet-600 hover:underline dark:text-violet-300"
                      >
                        Report
                        <ArrowRight className="h-3 w-3" />
                      </Link>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
