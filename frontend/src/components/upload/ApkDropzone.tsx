import { useEffect, useRef, useState, type ChangeEvent, type DragEvent } from 'react';
import { CheckCircle2, FileArchive, ShieldAlert, UploadCloud, X } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { validateApkFileClient } from '@/schemas/validation';
import { cn, formatBytes } from '@/lib/utils';

interface ApkDropzoneProps {
  maxSizeMb: number;
  isUploading: boolean;
  progress: number;
  error: string | null;
  resetSignal?: number;
  onSelectAndUpload: (file: File) => void;
  onClearError: () => void;
}

export function ApkDropzone({
  maxSizeMb,
  isUploading,
  progress,
  error,
  resetSignal = 0,
  onSelectAndUpload,
  onClearError,
}: ApkDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [clientError, setClientError] = useState<string | null>(null);

  useEffect(() => {
    if (resetSignal > 0) {
      setSelectedFile(null);
      setClientError(null);
    }
  }, [resetSignal]);

  const handleCandidate = (file: File | undefined) => {
    if (!file) return;
    onClearError();
    setClientError(null);

    const validationMsg = validateApkFileClient(file, maxSizeMb);
    if (validationMsg) {
      setSelectedFile(null);
      setClientError(validationMsg);
      return;
    }
    setSelectedFile(file);
  };

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
    handleCandidate(event.dataTransfer.files?.[0]);
  };

  const onFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    handleCandidate(event.target.files?.[0]);
    event.target.value = '';
  };

  const activeError = clientError || error;

  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
        className={cn(
          'relative flex flex-col items-center justify-center rounded-3xl border-2 border-dashed p-10 text-center transition-all duration-200 sm:p-14',
          isDragging
            ? 'border-accent bg-accent-soft/70 scale-[1.005]'
            : 'border-border bg-surface hover:border-violet-400/70 hover:bg-accent-soft/20'
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".apk,application/vnd.android.package-archive"
          className="hidden"
          onChange={onFileChange}
          aria-label="Select APK file"
        />

        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-500/15 to-violet-600/10 text-accent ring-1 ring-violet-500/20">
          <UploadCloud className="h-8 w-8" />
        </div>

        <h2 className="mt-5 text-lg font-semibold tracking-tight text-foreground">
          Drop your Android APK file here
        </h2>
        <p className="mt-1.5 max-w-md text-sm text-muted-foreground">
          Only <span className="font-mono text-xs text-foreground">.apk</span> files up to{' '}
          <span className="font-medium text-foreground">{maxSizeMb} MB</span> are accepted. Files
          are validated and hashed — never executed.
        </p>

        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          <Button
            variant="outline"
            onClick={() => inputRef.current?.click()}
            disabled={isUploading}
          >
            Choose .apk file
          </Button>
        </div>
      </div>

      {selectedFile && (
        <div className="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-5 shadow-card sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3.5 min-w-0">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-accent-soft text-accent">
              <FileArchive className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-foreground">{selectedFile.name}</p>
              <p className="text-xs text-muted-foreground">
                {formatBytes(selectedFile.size)} · Ready for static validation &amp; SHA-256 hashing
              </p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <Button
              variant="ghost"
              size="icon"
              disabled={isUploading}
              onClick={() => {
                setSelectedFile(null);
                setClientError(null);
              }}
              aria-label="Remove selected file"
            >
              <X className="h-4 w-4" />
            </Button>
            <Button
              onClick={() => onSelectAndUpload(selectedFile)}
              disabled={isUploading}
            >
              {isUploading ? `Uploading ${progress}%…` : 'Validate & Upload'}
            </Button>
          </div>
        </div>
      )}

      {isUploading && (
        <div className="space-y-1.5 rounded-2xl border border-violet-500/20 bg-accent-soft/40 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-violet-700 dark:text-violet-300">
            <span>Uploading and verifying APK header…</span>
            <span>{progress}%</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-surface-muted">
            <div
              className="h-full rounded-full bg-gradient-to-r from-violet-400 to-violet-600 transition-all duration-200"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {activeError && (
        <div
          role="alert"
          className="flex items-start gap-3 rounded-2xl border border-rose-500/25 bg-rose-500/10 p-4 text-sm text-rose-700 dark:text-rose-300"
        >
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
          <p>{activeError}</p>
        </div>
      )}

      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-500" />
        <span>
          Security guardrails active: extension check, max size limit, ZIP header &amp; central
          directory safety checks (anti-traversal &amp; anti-ZIP-bomb), filename sanitization, and
          SHA-256 hashing. Analysis runs in an isolated non-root worker without executing APKs.
        </span>
      </div>
    </div>
  );
}
