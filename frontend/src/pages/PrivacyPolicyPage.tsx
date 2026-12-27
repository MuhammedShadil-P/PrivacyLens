import { Link } from 'react-router-dom';
import { EyeOff, Lock, ShieldCheck, Trash2, Clock } from 'lucide-react';
import { PageHeader } from '@/components/shared/PageHeader';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';

export function PrivacyPolicyPage() {
  return (
    <div className="mx-auto max-w-4xl space-y-7 px-4 py-8 sm:px-6">
      <PageHeader
        eyebrow={<Badge variant="accent">Privacy Policy</Badge>}
        title="What PrivacyLens Stores &amp; How We Protect It"
        description="Plain-language summary of what data is stored, how long it is kept, who can see it, and how to delete it anytime."
      />

      <div className="grid gap-5 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <ShieldCheck className="h-4 w-4 text-accent" />
              What we store
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-muted-foreground">
            <p>
              <strong className="text-foreground">Guests:</strong> An opaque random browser cookie
              (<code className="text-xs">plens_guest</code>), stored only as a SHA-256 hash so your
              uploads, reports, comparisons, references, and preferences stay private to your browser.
            </p>
            <p>
              <strong className="text-foreground">Accounts (optional):</strong> Email address,
              display name, salted <code>scrypt</code> password hash, hashed session tokens, and
              saved watchlists.
            </p>
            <p>
              <strong className="text-foreground">APK Analysis:</strong> Filename, file size,
              SHA-256 fingerprint, extracted manifest metadata, declared permissions, components,
              certificate metadata, DEX/SDK indicators, and analysis reports.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Clock className="h-4 w-4 text-accent" />
              How long we keep it
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-muted-foreground">
            <p>
              <strong className="text-foreground">Raw APK binaries:</strong> Automatically removed
              from disk immediately after a completed or partial analysis finishes (unless you delete
              the upload earlier). Only the SHA-256 hash and extracted findings remain.
            </p>
            <p>
              <strong className="text-foreground">Reports &amp; accounts:</strong> Kept until you
              delete them from <Link to="/upload" className="text-violet-600 underline dark:text-violet-300">APK Upload</Link>, a report page, or{' '}
              <Link to="/settings" className="text-violet-600 underline dark:text-violet-300">Settings</Link>.
            </p>
            <p>
              <strong className="text-foreground">Free-tier database notice:</strong> Our free
              Render PostgreSQL instance expires on <strong>January 25, 2027</strong> unless migrated
              or upgraded. Do not rely on the free demo instance for permanent archival storage.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <EyeOff className="h-4 w-4 text-accent" />
              Who can see your data
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-muted-foreground">
            <p>
              Your uploads, analysis reports, saved comparisons, custom identity references, and
              settings are <strong>strictly scoped to your account or guest session</strong>. Other
              visitors cannot list, view, re-run, compare, download PDFs for, or delete your private
              records.
            </p>
            <p>
              Built-in <strong>DEMO</strong> sample records are shared and read-only for everyone.
            </p>
            <p>We do not sell personal data or run third-party advertising trackers.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Lock className="h-4 w-4 text-accent" />
              How APKs are handled
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-muted-foreground">
            <p>
              Uploaded APKs are treated as untrusted files and are <strong>never installed, launched,
              imported, or executed</strong>.
            </p>
            <p>
              Static parsing runs in an isolated subprocess with stripped environment variables (no
              database credentials or secrets), memory limits, and hard timeouts inside a non-root
              container.
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Trash2 className="h-4 w-4 text-accent" />
            Your controls &amp; deletion
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-muted-foreground">
          <p>
            You can delete any individual upload or analysis report immediately — deleting an upload
            removes both the database record and any remaining raw APK binary on disk.
          </p>
          <p>
            If you created an account, you can change your password or permanently delete your
            account (removing your uploads, reports, comparisons, custom references, watchlists,
            sessions, and preferences) at any time from{' '}
            <Link to="/settings" className="text-violet-600 underline dark:text-violet-300">
              Settings
            </Link>
            .
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
