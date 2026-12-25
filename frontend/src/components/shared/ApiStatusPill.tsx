import { Activity, AlertCircle } from 'lucide-react';
import { useHealth } from '@/hooks/usePrivacyLens';
import { cn } from '@/lib/utils';

export function ApiStatusPill({ compact = false }: { compact?: boolean }) {
  const { data, isLoading, isError } = useHealth();

  if (isLoading) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-surface-muted px-2.5 py-1 text-[11px] text-muted-foreground">
        <Activity className="h-3 w-3 animate-pulse" />
        Checking API…
      </span>
    );
  }

  if (isError || !data) {
    return (
      <span
        className="inline-flex items-center gap-1.5 rounded-full border border-rose-500/25 bg-rose-500/10 px-2.5 py-1 text-[11px] font-medium text-rose-700 dark:text-rose-300"
        title="Unable to reach FastAPI backend at /api/v1/health"
      >
        <AlertCircle className="h-3 w-3" />
        {compact ? 'API offline' : 'Backend offline'}
      </span>
    );
  }

  const dbConnected = data.database.status === 'connected';
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium',
        dbConnected
          ? 'border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
          : 'border-amber-500/25 bg-amber-500/10 text-amber-700 dark:text-amber-300'
      )}
      title={`FastAPI ${data.version} (${data.phase}) • DB: ${data.database.status}`}
    >
      <span
        className={cn(
          'h-1.5 w-1.5 rounded-full',
          dbConnected ? 'bg-emerald-500' : 'bg-amber-500'
        )}
      />
      {compact
        ? dbConnected
          ? 'API & DB live'
          : 'DB degraded'
        : dbConnected
          ? `API live · PostgreSQL connected`
          : `API live · DB ${data.database.status}`}
    </span>
  );
}
