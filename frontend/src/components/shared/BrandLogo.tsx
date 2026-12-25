import { cn } from '@/lib/utils';

export function BrandLogo({
  size = 'md',
  showSubtitle = false,
  className,
}: {
  size?: 'sm' | 'md' | 'lg';
  showSubtitle?: boolean;
  className?: string;
}) {
  const boxClass = size === 'sm' ? 'h-8 w-8 rounded-lg' : size === 'lg' ? 'h-11 w-11 rounded-2xl' : 'h-9 w-9 rounded-xl';
  const textClass = size === 'sm' ? 'text-sm' : size === 'lg' ? 'text-lg' : 'text-[15px]';

  return (
    <div className={cn('inline-flex items-center gap-2.5', className)}>
      <span
        className={cn(
          'relative inline-flex shrink-0 items-center justify-center bg-gradient-to-br from-violet-400 to-violet-600 shadow-sm ring-1 ring-white/20',
          boxClass
        )}
      >
        <svg viewBox="0 0 24 24" fill="none" className="h-[58%] w-[58%] text-white" aria-hidden="true">
          <path
            d="M12 3L19 6V11.2C19 15.9 16 19.6 12 20.9C8 19.6 5 15.9 5 11.2V6L12 3Z"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinejoin="round"
          />
          <circle cx="12" cy="11.5" r="2.6" stroke="currentColor" strokeWidth="1.9" />
        </svg>
      </span>
      <div className="flex flex-col leading-tight">
        <span className={cn('font-semibold tracking-tight text-foreground', textClass)}>
          PrivacyLens
        </span>
        {showSubtitle && (
          <span className="text-[11px] font-medium text-muted-foreground">
            Android Privacy Intelligence
          </span>
        )}
      </div>
    </div>
  );
}
