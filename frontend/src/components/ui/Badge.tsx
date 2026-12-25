import type { HTMLAttributes } from 'react';
import { cn } from '@/lib/utils';

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'accent' | 'demo' | 'success' | 'warning' | 'danger' | 'outline';
}

export function Badge({ className, variant = 'default', ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-medium tracking-wide',
        variant === 'default' && 'border-border bg-surface-muted text-foreground',
        variant === 'accent' &&
          'border-violet-500/25 bg-accent-soft text-violet-700 dark:text-violet-300',
        variant === 'demo' &&
          'border-violet-500/30 bg-violet-500/10 text-violet-700 dark:text-violet-300 font-semibold uppercase tracking-wider',
        variant === 'success' &&
          'border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300',
        variant === 'warning' &&
          'border-amber-500/25 bg-amber-500/10 text-amber-700 dark:text-amber-300',
        variant === 'danger' &&
          'border-rose-500/25 bg-rose-500/10 text-rose-700 dark:text-rose-300',
        variant === 'outline' && 'border-border bg-transparent text-muted-foreground',
        className
      )}
      {...props}
    />
  );
}
