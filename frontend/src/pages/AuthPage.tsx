import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { LogIn, UserPlus } from 'lucide-react';
import { loginUser, registerUser } from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { PageHeader } from '@/components/shared/PageHeader';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

export function AuthPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [password, setPassword] = useState('');
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const authMutation = useMutation({
    mutationFn: () =>
      tab === 'login'
        ? loginUser({ email: email.trim(), password })
        : registerUser({ email: email.trim(), display_name: displayName.trim(), password }),
    onSuccess: () => {
      setErrMsg(null);
      queryClient.invalidateQueries({ queryKey: ['auth-me'] });
      queryClient.invalidateQueries({ queryKey: ['watchlists'] });
      navigate('/settings');
    },
    onError: (err) => setErrMsg(extractApiErrorMessage(err)),
  });

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    authMutation.mutate();
  };

  return (
    <div className="mx-auto max-w-md space-y-6">
      <PageHeader
        eyebrow={<Badge variant="accent">Hybrid Accounts · Phase 6</Badge>}
        title={tab === 'login' ? 'Sign in to PrivacyLens' : 'Create your account'}
        description="Accounts are optional — guest mode supports APK uploads, analysis, comparisons, PDF reports, and Ask PrivacyLens without registering."
      />

      <Card>
        <CardHeader className="pb-4">
          <div className="grid grid-cols-2 gap-1.5 rounded-xl bg-surface-muted p-1">
            <button
              type="button"
              onClick={() => { setTab('login'); setErrMsg(null); }}
              className={`rounded-lg py-2 text-xs font-medium transition-colors ${
                tab === 'login'
                  ? 'bg-surface text-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => { setTab('register'); setErrMsg(null); }}
              className={`rounded-lg py-2 text-xs font-medium transition-colors ${
                tab === 'register'
                  ? 'bg-surface text-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              Register
            </button>
          </div>
          <CardTitle className="pt-3 text-base">
            {tab === 'login' ? 'Welcome back' : 'Register for Watchlists'}
          </CardTitle>
          <CardDescription>
            Sessions use secure HttpOnly cookies backed by scrypt password hashes in PostgreSQL.
          </CardDescription>
        </CardHeader>
        <CardContent>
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
            {errMsg && <ErrorBanner message={errMsg} />}
            <Button type="submit" className="w-full" disabled={authMutation.isPending}>
              {tab === 'login' ? <LogIn className="h-4 w-4" /> : <UserPlus className="h-4 w-4" />}
              {authMutation.isPending
                ? 'Please wait…'
                : tab === 'login'
                  ? 'Sign In'
                  : 'Create Account'}
            </Button>
          </form>
          <p className="mt-4 text-center text-xs text-muted-foreground">
            Prefer not to sign in?{' '}
            <Link to="/dashboard" className="font-medium text-violet-600 hover:underline dark:text-violet-300">
              Continue as Guest
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
