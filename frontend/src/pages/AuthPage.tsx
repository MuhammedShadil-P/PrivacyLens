import { useState, type FormEvent } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { KeyRound, LogIn, UserPlus } from 'lucide-react';
import {
  confirmPasswordReset,
  fetchAuthCapabilities,
  loginUser,
  registerUser,
  requestPasswordReset,
} from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { PageHeader } from '@/components/shared/PageHeader';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

export function AuthPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const initialToken = searchParams.get('reset_token') ?? '';
  const capabilitiesQuery = useQuery({
    queryKey: ['auth-capabilities'],
    queryFn: fetchAuthCapabilities,
  });
  const passwordResetEnabled = Boolean(capabilitiesQuery.data?.password_reset_enabled);

  const [tab, setTab] = useState<'login' | 'register' | 'reset'>(
    initialToken ? 'reset' : 'login'
  );
  const [email, setEmail] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [password, setPassword] = useState('');
  const [resetToken, setResetToken] = useState(initialToken);
  const [newPassword, setNewPassword] = useState('');
  const [infoMsg, setInfoMsg] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const authMutation = useMutation({
    mutationFn: () =>
      tab === 'login'
        ? loginUser({ email: email.trim(), password })
        : registerUser({ email: email.trim(), display_name: displayName.trim(), password }),
    onSuccess: () => {
      setErrMsg(null);
      setInfoMsg(null);
      queryClient.invalidateQueries({ queryKey: ['auth-me'] });
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
      queryClient.invalidateQueries({ queryKey: ['settings'] });
      queryClient.invalidateQueries({ queryKey: ['uploads'] });
      queryClient.invalidateQueries({ queryKey: ['analyses'] });
      queryClient.invalidateQueries({ queryKey: ['comparisons'] });
      queryClient.invalidateQueries({ queryKey: ['identity-references'] });
      navigate('/settings');
    },
    onError: (err) => setErrMsg(extractApiErrorMessage(err)),
  });

  const resetReqMutation = useMutation({
    mutationFn: () => requestPasswordReset(email.trim()),
    onSuccess: (data) => {
      setErrMsg(null);
      setInfoMsg(data.message);
    },
    onError: (err) => setErrMsg(extractApiErrorMessage(err)),
  });

  const resetConfirmMutation = useMutation({
    mutationFn: () => confirmPasswordReset({ token: resetToken.trim(), new_password: newPassword }),
    onSuccess: (data) => {
      setErrMsg(null);
      setInfoMsg(data.message);
      setResetToken('');
      setNewPassword('');
      setTab('login');
    },
    onError: (err) => setErrMsg(extractApiErrorMessage(err)),
  });

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (tab === 'reset') {
      resetReqMutation.mutate();
      return;
    }
    authMutation.mutate();
  };

  const availableTabs: Array<'login' | 'register' | 'reset'> =
    passwordResetEnabled || initialToken ? ['login', 'register', 'reset'] : ['login', 'register'];

  return (
    <div className="mx-auto max-w-md space-y-6">
      <PageHeader
        eyebrow={<Badge variant="accent">Accounts</Badge>}
        title={
          tab === 'login'
            ? 'Sign in to PrivacyLens'
            : tab === 'register'
              ? 'Create your account'
              : 'Reset your password'
        }
        description="Accounts are optional. Any reports you uploaded as a guest move to your account automatically when you sign in or register."
      />

      <Card>
        <CardHeader className="pb-4">
          <div
            className={`grid gap-1.5 rounded-xl bg-surface-muted p-1 ${
              availableTabs.length === 3 ? 'grid-cols-3' : 'grid-cols-2'
            }`}
          >
            {availableTabs.map((key) => (
              <button
                key={key}
                type="button"
                onClick={() => {
                  setTab(key);
                  setErrMsg(null);
                  setInfoMsg(null);
                }}
                className={`rounded-lg py-2 text-xs font-medium transition-colors ${
                  tab === key
                    ? 'bg-surface text-foreground shadow-sm'
                    : 'text-muted-foreground hover:text-foreground'
                }`}
              >
                {key === 'login' ? 'Sign In' : key === 'register' ? 'Register' : 'Reset'}
              </button>
            ))}
          </div>
          <CardTitle className="pt-3 text-base">
            {tab === 'login'
              ? 'Welcome back'
              : tab === 'register'
                ? 'Register for Watchlists'
                : 'Reset password via email'}
          </CardTitle>
          <CardDescription>
            {tab === 'reset'
              ? 'Enter your account email to receive a single-use password reset link.'
              : 'Sessions use secure HttpOnly cookies backed by scrypt password hashes in PostgreSQL.'}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={onSubmit} className="space-y-3.5">
            {tab === 'register' && (
              <div>
                <label className="text-xs font-medium text-foreground">Display Name</label>
                <Input
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Your name"
                  className="mt-1"
                  required
                />
              </div>
            )}
            <div>
              <label className="text-xs font-medium text-foreground">Email</label>
              <Input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="mt-1"
                required
              />
            </div>
            {tab !== 'reset' && (
              <div>
                <label className="text-xs font-medium text-foreground">Password</label>
                <Input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={tab === 'register' ? 'At least 8 characters' : 'Your password'}
                  minLength={tab === 'register' ? 8 : 1}
                  className="mt-1"
                  required
                />
              </div>
            )}
            {infoMsg && (
              <div
                role="status"
                className="rounded-xl border border-emerald-500/25 bg-emerald-500/10 p-3 text-xs text-emerald-700 dark:text-emerald-300"
              >
                {infoMsg}
              </div>
            )}
            {errMsg && <ErrorBanner message={errMsg} />}
            <Button
              type="submit"
              className="w-full"
              disabled={authMutation.isPending || resetReqMutation.isPending}
            >
              {tab === 'login' ? (
                <LogIn className="h-4 w-4" />
              ) : tab === 'register' ? (
                <UserPlus className="h-4 w-4" />
              ) : (
                <KeyRound className="h-4 w-4" />
              )}
              {tab === 'login'
                ? authMutation.isPending
                  ? 'Please wait…'
                  : 'Sign In'
                : tab === 'register'
                  ? authMutation.isPending
                    ? 'Please wait…'
                    : 'Create Account'
                  : resetReqMutation.isPending
                    ? 'Sending…'
                    : 'Send Reset Link'}
            </Button>
          </form>

          {tab === 'reset' && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                resetConfirmMutation.mutate();
              }}
              className="space-y-3 border-t border-border/60 pt-4"
            >
              <p className="text-xs font-medium text-foreground">Have a reset token?</p>
              <Input
                value={resetToken}
                onChange={(e) => setResetToken(e.target.value)}
                placeholder="Paste reset token"
                required
              />
              <Input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="New password (min 8 chars)"
                minLength={8}
                required
              />
              <Button
                type="submit"
                variant="outline"
                className="w-full"
                disabled={resetConfirmMutation.isPending}
              >
                {resetConfirmMutation.isPending ? 'Resetting…' : 'Set New Password'}
              </Button>
            </form>
          )}

          <p className="text-center text-xs text-muted-foreground">
            Prefer not to sign in?{' '}
            <Link to="/dashboard" className="font-medium text-violet-600 hover:underline dark:text-violet-300">
              Continue as Guest
            </Link>
            {' · '}
            <Link to="/privacy" className="hover:underline">
              Privacy Policy
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
