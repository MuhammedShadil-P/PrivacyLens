import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const idx = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  const value = bytes / Math.pow(1024, idx);
  return `${value.toFixed(value >= 10 || idx === 0 ? 0 : 1)} ${units[idx]}`;
}

export function formatDate(isoString: string): string {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(date);
}

export function formatRelativeTime(isoString: string): string {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return '';
  const diffMs = Date.now() - date.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
  if (diffDays <= 0) return 'Today';
  if (diffDays === 1) return 'Yesterday';
  if (diffDays < 30) return `${diffDays}d ago`;
  return formatDate(isoString);
}

export function riskBadgeTone(level?: string | null): {
  bg: string;
  text: string;
  border: string;
  label: string;
} {
  switch ((level || '').toLowerCase()) {
    case 'informational':
    case 'low':
      return {
        bg: 'bg-emerald-500/10',
        text: 'text-emerald-700 dark:text-emerald-300',
        border: 'border-emerald-500/20',
        label: level === 'low' ? 'Low (Demo)' : 'Informational',
      };
    case 'moderate':
      return {
        bg: 'bg-violet-500/10',
        text: 'text-violet-700 dark:text-violet-300',
        border: 'border-violet-500/20',
        label: 'Moderate (Demo)',
      };
    case 'review_recommended':
    case 'elevated':
      return {
        bg: 'bg-amber-500/10',
        text: 'text-amber-700 dark:text-amber-300',
        border: 'border-amber-500/20',
        label: level === 'elevated' ? 'Elevated (Demo)' : 'Review recommended',
      };
    case 'high_sensitivity':
    case 'high':
      return {
        bg: 'bg-rose-500/10',
        text: 'text-rose-700 dark:text-rose-300',
        border: 'border-rose-500/20',
        label: level === 'high' ? 'High (Demo)' : 'High sensitivity',
      };
    case 'insufficient_evidence':
      return {
        bg: 'bg-muted',
        text: 'text-muted-foreground',
        border: 'border-border',
        label: 'Insufficient evidence',
      };
    default:
      return {
        bg: 'bg-muted',
        text: 'text-muted-foreground',
        border: 'border-border',
        label: 'Pending analysis',
      };
  }
}

export function appAccentClass(accent: string): string {
  switch (accent) {
    case 'emerald':
      return 'from-emerald-400 to-teal-500';
    case 'amber':
      return 'from-amber-400 to-orange-500';
    case 'rose':
      return 'from-rose-400 to-pink-500';
    default:
      return 'from-violet-400 to-indigo-600';
  }
}
