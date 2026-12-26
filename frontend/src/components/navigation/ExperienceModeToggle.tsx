import { Sparkles, Terminal } from 'lucide-react';
import { useExperienceMode } from '@/hooks/useExperienceMode';
import { cn } from '@/lib/utils';

export function ExperienceModeToggle({ className }: { className?: string }) {
  const { mode, setMode } = useExperienceMode();

  return (
    <div
      role="group"
      aria-label="Experience mode"
      className={cn(
        'inline-flex items-center rounded-xl border border-border/80 bg-surface-muted/80 p-1 text-xs font-medium',
        className
      )}
    >
      <button
        type="button"
        onClick={() => setMode('simple')}
        aria-pressed={mode === 'simple'}
        className={cn(
          'inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 transition-all',
          mode === 'simple'
            ? 'bg-surface text-violet-700 shadow-sm ring-1 ring-border/70 dark:text-violet-300'
            : 'text-muted-foreground hover:text-foreground'
        )}
      >
        <Sparkles className="h-3 w-3" />
        Simple
      </button>
      <button
        type="button"
        onClick={() => setMode('advanced')}
        aria-pressed={mode === 'advanced'}
        className={cn(
          'inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 transition-all',
          mode === 'advanced'
            ? 'bg-surface text-violet-700 shadow-sm ring-1 ring-border/70 dark:text-violet-300'
            : 'text-muted-foreground hover:text-foreground'
        )}
      >
        <Terminal className="h-3 w-3" />
        Advanced
      </button>
    </div>
  );
}
