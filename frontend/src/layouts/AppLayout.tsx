import { useState, type ReactNode } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import {
  Blocks,
  FileText,
  Fingerprint,
  GitCompareArrows,
  History,
  KeyRound,
  LayoutDashboard,
  Menu,
  Search,
  Settings as SettingsIcon,
  ShieldCheck,
  Sparkles,
  Upload,
  X,
} from 'lucide-react';
import { BrandLogo } from '@/components/shared/BrandLogo';
import { ApiStatusPill } from '@/components/shared/ApiStatusPill';
import { ThemeToggle } from '@/components/navigation/ThemeToggle';
import { ExperienceModeToggle } from '@/components/navigation/ExperienceModeToggle';
import { WakeBanner } from '@/components/shared/WakeBanner';
import { cn } from '@/lib/utils';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/upload', label: 'APK Upload', icon: Upload },
  { to: '/search', label: 'App Search', icon: Search },
  { to: '/permissions', label: 'Permissions', icon: KeyRound },
  { to: '/sdks', label: 'SDK Intel', icon: Blocks },
  { to: '/identity', label: 'Identity Watch', icon: Fingerprint },
  { to: '/compare', label: 'Compare', icon: GitCompareArrows },
  { to: '/timeline', label: 'Timeline', icon: History },
  { to: '/assistant', label: 'Ask AI', icon: Sparkles },
  { to: '/reports', label: 'Reports', icon: FileText },
  { to: '/settings', label: 'Settings', icon: SettingsIcon },
];

export function AppLayout({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Desktop Sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-border/70 bg-surface/90 backdrop-blur-xl lg:flex">
        <div className="flex h-16 items-center px-5">
          <Link to="/" className="transition-opacity hover:opacity-85">
            <BrandLogo showSubtitle />
          </Link>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Primary navigation">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-150',
                  isActive
                    ? 'bg-accent-soft text-violet-700 dark:text-violet-300 shadow-[inset_0_0_0_1px_rgba(124,92,252,0.18)]'
                    : 'text-muted-foreground hover:bg-surface-muted hover:text-foreground'
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="space-y-3 border-t border-border/70 p-4">
          <div className="rounded-xl border border-violet-500/20 bg-accent-soft/60 p-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-violet-700 dark:text-violet-300">
              <ShieldCheck className="h-3.5 w-3.5" />
              PrivacyLens Platform
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-muted-foreground">
              Isolated static analyzer, intelligence, comparisons, PDF reports &amp; grounded AI.
            </p>
          </div>
          <div className="flex items-center justify-between gap-2">
            <ApiStatusPill compact />
            <ThemeToggle />
          </div>
          <Link
            to="/privacy"
            className="block text-center text-[11px] text-muted-foreground hover:text-foreground hover:underline"
          >
            Privacy Policy
          </Link>
        </div>
      </aside>

      {/* Mobile Header */}
      <header className="sticky top-0 z-40 flex h-14 items-center justify-between border-b border-border/70 glass-surface px-4 lg:hidden">
        <Link to="/" onClick={() => setMobileOpen(false)}>
          <BrandLogo size="sm" />
        </Link>
        <div className="flex items-center gap-2">
          <ThemeToggle />
          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-surface text-foreground"
            aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </header>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 top-14 z-30 bg-background/95 p-4 backdrop-blur-lg lg:hidden">
          <nav className="space-y-1.5" aria-label="Mobile navigation">
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
              <Link
                key={to}
                to={to}
                onClick={() => setMobileOpen(false)}
                className={cn(
                  'flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium',
                  location.pathname.startsWith(to)
                    ? 'bg-accent-soft text-violet-700 dark:text-violet-300'
                    : 'text-foreground hover:bg-surface-muted'
                )}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            ))}
          </nav>
          <div className="mt-6 space-y-3 border-t border-border pt-4">
            <ExperienceModeToggle />
            <ApiStatusPill />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="lg:pl-64">
        <div className="hidden h-14 items-center justify-end gap-3 border-b border-border/50 glass-surface px-8 lg:sticky lg:top-0 lg:z-20 lg:flex">
          <ExperienceModeToggle />
          <ApiStatusPill />
        </div>
        <main className="mx-auto max-w-6xl px-4 py-7 sm:px-6 lg:px-8 lg:py-9">{children}</main>
      </div>
      <WakeBanner />
    </div>
  );
}
