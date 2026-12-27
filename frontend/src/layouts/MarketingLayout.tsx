import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { BrandLogo } from '@/components/shared/BrandLogo';
import { ThemeToggle } from '@/components/navigation/ThemeToggle';
import { ExperienceModeToggle } from '@/components/navigation/ExperienceModeToggle';
import { WakeBanner } from '@/components/shared/WakeBanner';
import { Button } from '@/components/ui/Button';

export function MarketingLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <header className="sticky top-0 z-40 border-b border-border/60 glass-surface">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="transition-opacity hover:opacity-85">
            <BrandLogo />
          </Link>

          <nav className="hidden items-center gap-7 text-sm font-medium text-muted-foreground md:flex">
            <a href="#features" className="transition-colors hover:text-foreground">
              Features
            </a>
            <a href="#how-it-works" className="transition-colors hover:text-foreground">
              How it works
            </a>
            <a href="#security" className="transition-colors hover:text-foreground">
              Security
            </a>
            <Link to="/reports" className="transition-colors hover:text-foreground">
              Sample Reports
            </Link>
          </nav>

          <div className="flex items-center gap-2.5">
            <ExperienceModeToggle className="hidden sm:inline-flex" />
            <ThemeToggle />
            <Link to="/dashboard">
              <Button size="sm">
                Open App
                <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-border/70 bg-surface/60">
        <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10 sm:px-6 md:flex-row md:items-center md:justify-between">
          <div className="space-y-2">
            <BrandLogo size="sm" />
            <p className="text-xs text-muted-foreground">
              Know what&apos;s inside your apps. Static Android privacy intelligence — no APK
              execution or unverified malware claims.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-5 text-xs font-medium text-muted-foreground">
            <Link to="/dashboard" className="hover:text-foreground">
              Dashboard
            </Link>
            <Link to="/upload" className="hover:text-foreground">
              APK Upload
            </Link>
            <Link to="/search" className="hover:text-foreground">
              App Search
            </Link>
            <Link to="/reports" className="hover:text-foreground">
              Sample Reports (DEMO)
            </Link>
            <Link to="/privacy" className="hover:text-foreground">
              Privacy Policy
            </Link>
          </div>
        </div>
      </footer>
      <WakeBanner />
    </div>
  );
}
