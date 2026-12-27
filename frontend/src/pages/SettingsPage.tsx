import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bookmark, KeyRound, LogOut, ShieldAlert, Trash2, UserCheck } from 'lucide-react';
import {
  addWatchlistEntry,
  changePassword,
  deleteAccount,
  deleteWatchlistEntry,
  fetchApps,
  fetchCurrentUser,
  fetchSettings,
  fetchWatchlists,
  logoutUser,
  updateSettings,
} from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { useExperienceMode } from '@/hooks/useExperienceMode';
import { useTheme } from '@/hooks/useTheme';
import { PageHeader } from '@/components/shared/PageHeader';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ExperienceModeToggle } from '@/components/navigation/ExperienceModeToggle';
import { ThemeToggle } from '@/components/navigation/ThemeToggle';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

export function SettingsPage() {
  const queryClient = useQueryClient();
  const { mode } = useExperienceMode();
  const { theme } = useTheme();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [deletePassword, setDeletePassword] = useState('');
  const [acctMsg, setAcctMsg] = useState<string | null>(null);
  const [acctErr, setAcctErr] = useState<string | null>(null);

  const meQuery = useQuery({ queryKey: ['auth-me'], queryFn: fetchCurrentUser });
  const settingsQuery = useQuery({ queryKey: ['settings'], queryFn: fetchSettings });
  const appsQuery = useQuery({ queryKey: ['apps'], queryFn: () => fetchApps() });
  const watchQuery = useQuery({
    queryKey: ['watchlists'],
    queryFn: fetchWatchlists,
    enabled: Boolean(meQuery.data?.authenticated),
  });

  const logoutMutation = useMutation({
    mutationFn: logoutUser,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['auth-me'] });
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
      queryClient.invalidateQueries({ queryKey: ['settings'] });
    },
  });

  const changePwdMutation = useMutation({
    mutationFn: () => changePassword({ current_password: currentPassword, new_password: newPassword }),
    onSuccess: (res) => {
      setAcctErr(null);
      setAcctMsg(res.message);
      setCurrentPassword('');
      setNewPassword('');
    },
    onError: (err) => {
      setAcctMsg(null);
      setAcctErr(extractApiErrorMessage(err));
    },
  });

  const deleteAcctMutation = useMutation({
    mutationFn: () => deleteAccount(deletePassword),
    onSuccess: (res) => {
      setAcctErr(null);
      setAcctMsg(res.message);
      setDeletePassword('');
      queryClient.invalidateQueries({ queryKey: ['auth-me'] });
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
      queryClient.invalidateQueries({ queryKey: ['uploads'] });
      queryClient.invalidateQueries({ queryKey: ['analyses'] });
      queryClient.invalidateQueries({ queryKey: ['settings'] });
    },
    onError: (err) => {
      setAcctMsg(null);
      setAcctErr(extractApiErrorMessage(err));
    },
  });

  const addWlMutation = useMutation({
    mutationFn: (appId: string) => addWatchlistEntry(appId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['watchlists'] }),
  });

  const delWlMutation = useMutation({
    mutationFn: (id: string) => deleteWatchlistEntry(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['watchlists'] }),
  });

  const notifMutation = useMutation({
    mutationFn: (next: boolean) => updateSettings({ notifications_enabled: next }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['settings'] }),
  });

  const user = meQuery.data?.user;
  const watchlist = watchQuery.data?.items ?? [];
  const apps = appsQuery.data?.items ?? [];
  const s = settingsQuery.data;

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow={<Badge variant="accent">Settings &amp; Watchlists</Badge>}
        title="Settings &amp; Account"
        description="Manage appearance, Simple/Advanced experience mode, account security, and your personal app watchlist."
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Display &amp; Preferences</CardTitle>
            <CardDescription>Saved privately per user or guest session.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-foreground">Experience Mode</p>
                <p className="text-muted-foreground">Current: {mode}</p>
              </div>
              <ExperienceModeToggle />
            </div>
            <div className="flex items-center justify-between border-t border-border/60 pt-4">
              <div>
                <p className="font-medium text-foreground">Theme</p>
                <p className="text-muted-foreground">Current: {theme}</p>
              </div>
              <ThemeToggle />
            </div>
            {s && (
              <div className="flex items-center justify-between border-t border-border/60 pt-4">
                <div>
                  <p className="font-medium text-foreground">Change Notifications</p>
                  <p className="text-muted-foreground">
                    Alert preference for future verified update feeds.
                  </p>
                </div>
                <Button
                  size="sm"
                  variant={s.notifications_enabled ? 'primary' : 'outline'}
                  onClick={() => notifMutation.mutate(!s.notifications_enabled)}
                >
                  {s.notifications_enabled ? 'Enabled' : 'Disabled'}
                </Button>
              </div>
            )}
            {s && (
              <p className="rounded-xl bg-surface-muted/60 p-3 text-[11px] text-muted-foreground">
                Platform: {s.app_name} v{s.version} · Queue: {s.queue_backend} · Max upload:{' '}
                {s.max_upload_size_mb} MB ·{' '}
                <Link to="/privacy" className="underline">
                  Privacy Policy
                </Link>
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <UserCheck className="h-4 w-4 text-accent" />
              Account Session
            </CardTitle>
            <CardDescription>Guest usage remains fully supported.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            {acctMsg && (
              <div
                role="status"
                className="rounded-xl border border-emerald-500/25 bg-emerald-500/10 p-3 text-emerald-700 dark:text-emerald-300"
              >
                {acctMsg}
              </div>
            )}
            {acctErr && (
              <div
                role="alert"
                className="rounded-xl border border-rose-500/25 bg-rose-500/10 p-3 text-rose-700 dark:text-rose-300"
              >
                {acctErr}
              </div>
            )}
            {user ? (
              <div className="space-y-3">
                <div className="rounded-xl border border-border/70 p-3.5">
                  <p className="text-sm font-semibold text-foreground">{user.display_name}</p>
                  <p className="text-muted-foreground">{user.email}</p>
                  <Badge variant="success" className="mt-2">
                    Signed in · {user.role}
                  </Badge>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => logoutMutation.mutate()}
                  disabled={logoutMutation.isPending}
                >
                  <LogOut className="h-3.5 w-3.5" />
                  Sign Out
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                <p className="text-muted-foreground">
                  You are currently browsing as a <strong>Guest</strong>. Sign in or create an
                  account to save a personal app watchlist.
                </p>
                <Link to="/login">
                  <Button size="sm">Sign In / Register</Button>
                </Link>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {user && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <KeyRound className="h-4 w-4 text-accent" />
                Change Password
              </CardTitle>
              <CardDescription>Signs out all other active sessions automatically.</CardDescription>
            </CardHeader>
            <CardContent>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  changePwdMutation.mutate();
                }}
                className="space-y-3"
              >
                <Input
                  type="password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  placeholder="Current password"
                  required
                />
                <Input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="New password (min 8 characters)"
                  minLength={8}
                  required
                />
                <Button type="submit" size="sm" disabled={changePwdMutation.isPending}>
                  {changePwdMutation.isPending ? 'Updating…' : 'Update Password'}
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card className="border-rose-500/30">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base text-rose-600 dark:text-rose-400">
                <ShieldAlert className="h-4 w-4" />
                Delete Account
              </CardTitle>
              <CardDescription>
                Permanently deletes your account, uploads, reports, comparisons, custom references,
                watchlists, and settings.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (
                    window.confirm(
                      'Permanently delete your account and ALL owned uploads and reports? This cannot be undone.'
                    )
                  ) {
                    deleteAcctMutation.mutate();
                  }
                }}
                className="space-y-3"
              >
                <Input
                  type="password"
                  value={deletePassword}
                  onChange={(e) => setDeletePassword(e.target.value)}
                  placeholder="Confirm your password to delete account"
                  required
                />
                <Button
                  type="submit"
                  size="sm"
                  variant="outline"
                  className="border-rose-500/40 text-rose-600 hover:bg-rose-500/10 dark:text-rose-400"
                  disabled={deleteAcctMutation.isPending}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  {deleteAcctMutation.isPending ? 'Deleting…' : 'Delete My Account'}
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Bookmark className="h-4 w-4 text-accent" />
            App Watchlist ({user ? watchlist.length : 'Sign in required'})
          </CardTitle>
          <CardDescription>
            Save applications to monitor permission and version changes over time.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 text-xs">
          {!user ? (
            <p className="text-muted-foreground">
              Sign in via <Link to="/login" className="text-violet-600 underline dark:text-violet-300">/login</Link> to manage your private watchlist.
            </p>
          ) : (
            <>
              {watchlist.length === 0 ? (
                <p className="text-muted-foreground">No apps saved to your watchlist yet.</p>
              ) : (
                <div className="space-y-2">
                  {watchlist.map((item) => (
                    <div
                      key={item.id}
                      className="flex items-center justify-between gap-2 rounded-xl border border-border/70 p-3"
                    >
                      <div>
                        <p className="font-semibold text-foreground">{item.app_name}</p>
                        <p className="font-mono text-[11px] text-muted-foreground">
                          {item.package_name}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        {item.is_demo && <DemoBadge label="DEMO" />}
                        <button
                          type="button"
                          onClick={() => delWlMutation.mutate(item.id)}
                          className="rounded-lg p-1.5 text-muted-foreground hover:bg-surface-muted hover:text-rose-600"
                          aria-label={`Remove ${item.app_name} from watchlist`}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <div className="flex flex-wrap gap-2 border-t border-border/60 pt-4">
                {apps
                  .filter((app): app is typeof app & { id: string } => Boolean(app.id))
                  .slice(0, 4)
                  .map((app) => (
                    <Button
                      key={app.id}
                      size="sm"
                      variant="outline"
                      onClick={() => addWlMutation.mutate(app.id)}
                    >
                      + Watch {app.name}
                    </Button>
                  ))}
              </div>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
