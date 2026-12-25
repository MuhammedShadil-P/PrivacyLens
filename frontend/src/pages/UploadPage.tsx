import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Clock, FileArchive, ShieldCheck } from 'lucide-react';
import { uploadApkFile } from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { usePlatformSettings, useUploads } from '@/hooks/usePrivacyLens';
import type { APKUploadItem } from '@/types/api';
import { ApkDropzone } from '@/components/upload/ApkDropzone';
import { PageHeader } from '@/components/shared/PageHeader';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { DEFAULT_MAX_UPLOAD_MB } from '@/schemas/validation';
import { formatBytes, formatDate } from '@/lib/utils';

export function UploadPage() {
  const queryClient = useQueryClient();
  const settingsQuery = usePlatformSettings();
  const uploadsQuery = useUploads();
  const [progress, setProgress] = useState(0);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<APKUploadItem | null>(null);
  const [resetSignal, setResetSignal] = useState(0);

  const maxSizeMb = settingsQuery.data?.max_upload_size_mb ?? DEFAULT_MAX_UPLOAD_MB;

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

  const uploads = uploadsQuery.data?.items ?? [];

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={<Badge variant="accent">Safe Binary Intake · Phase 1</Badge>}
        title="Upload an Android APK"
        description="Submit an .apk file to test validation, hashing, and secure storage. Phase 1 queues valid uploads without executing them — static analysis begins in Phase 2."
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
          className="rounded-2xl border border-emerald-500/25 bg-emerald-500/10 p-5 text-sm"
        >
          <div className="flex items-start gap-3">
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600 dark:text-emerald-400" />
            <div className="space-y-1.5 min-w-0">
              <p className="font-semibold text-foreground">
                APK validated and stored safely — {lastResult.original_filename}
              </p>
              <p className="text-muted-foreground">{lastResult.analysis_note}</p>
              <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 font-mono text-[11px] text-muted-foreground">
                <span>Size: {formatBytes(lastResult.file_size_bytes)}</span>
                <span className="truncate">SHA-256: {lastResult.sha256_hash.slice(0, 20)}…</span>
                <span>Status: {lastResult.analysis_status}</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Upload History */}
      <Card>
        <CardHeader className="flex-row items-center justify-between space-y-0">
          <div>
            <CardTitle>Recent Intake Uploads</CardTitle>
            <CardDescription>
              Persisted in PostgreSQL with UUID filenames on an isolated Docker volume.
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
                Valid .apk files you upload will appear here with their SHA-256 digest and status.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-border/70">
              {uploads.map((item) => (
                <div
                  key={item.id}
                  className="flex flex-col gap-2 py-3.5 sm:flex-row sm:items-center sm:justify-between"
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
                  <div className="flex shrink-0 items-center gap-2.5 text-xs">
                    <Badge variant="accent">
                      <Clock className="h-3 w-3" />
                      {item.analysis_status}
                    </Badge>
                    <span className="text-muted-foreground">{formatDate(item.created_at)}</span>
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
