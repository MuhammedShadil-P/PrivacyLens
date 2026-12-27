import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation } from '@tanstack/react-query';
import { Link2, Info, Search, ShieldAlert } from 'lucide-react';
import { useApps } from '@/hooks/usePrivacyLens';
import { inspectPlayUrl } from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import {
  appSearchSchema,
  playUrlSchema,
  type AppSearchFormValues,
  type PlayUrlFormValues,
} from '@/schemas/validation';
import type { PlayUrlInspectResponse } from '@/types/api';
import { PageHeader } from '@/components/shared/PageHeader';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Skeleton } from '@/components/ui/Skeleton';
import { appAccentClass } from '@/lib/utils';

const CATEGORIES = [
  'All',
  'Calculator',
  'Photography',
  'Navigation',
  'Weather',
  'Productivity',
  'Health & Fitness',
  'Tools',
];

export function SearchPage() {
  const [appliedQuery, setAppliedQuery] = useState('');
  const [appliedCategory, setAppliedCategory] = useState('All');
  const [playResult, setPlayResult] = useState<PlayUrlInspectResponse | null>(null);
  const [playError, setPlayError] = useState<string | null>(null);

  const searchForm = useForm<AppSearchFormValues>({
    resolver: zodResolver(appSearchSchema),
    defaultValues: { query: '', category: 'All' },
  });

  const playForm = useForm<PlayUrlFormValues>({
    resolver: zodResolver(playUrlSchema),
    defaultValues: { url: '' },
  });

  const appsQuery = useApps({ q: appliedQuery, category: appliedCategory });

  const playMutation = useMutation({
    mutationFn: (url: string) => inspectPlayUrl(url),
    onSuccess: (data) => {
      setPlayResult(data);
      setPlayError(null);
    },
    onError: (err) => {
      setPlayError(extractApiErrorMessage(err));
    },
  });

  const onSearchSubmit = (values: AppSearchFormValues) => {
    setAppliedQuery(values.query);
    setAppliedCategory(values.category);
  };

  const onPlaySubmit = (values: PlayUrlFormValues) => {
    playMutation.mutate(values.url);
  };

  const apps = appsQuery.data?.items ?? [];

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={
          <>
            <Badge variant="accent">App Discovery</Badge>
            <DemoBadge label="Seed Records Are DEMO" />
          </>
        }
        title="Search apps or inspect a Play Store URL"
        description="Search indexed applications by name or Android package ID, or extract a package identifier from a Google Play Store link."
      />

      {/* Google Play URL honesty notice */}
      <div className="flex items-start gap-3 rounded-2xl border border-amber-500/25 bg-amber-500/10 p-4 text-sm text-foreground">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
        <p className="leading-relaxed">
          <strong className="font-semibold">Important:</strong> A Google Play Store URL does{' '}
          <strong>not</strong> automatically provide the APK binary for analysis. PrivacyLens can
          safely extract the package ID and check local records, while actual APK analysis requires
          uploading an APK binary directly.
        </p>
      </div>

      {/* Two forms */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* App name / package search */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Search className="h-4 w-4 text-accent" />
              App Name or Package Search
            </CardTitle>
            <CardDescription>
              Queries PostgreSQL via <code className="font-mono text-xs">GET /api/v1/apps</code>.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={searchForm.handleSubmit(onSearchSubmit)} className="space-y-4">
              <div>
                <Input
                  placeholder="e.g. WeatherFlow or com.demo.notespark"
                  aria-label="Search app name or package ID"
                  {...searchForm.register('query')}
                />
                {searchForm.formState.errors.query && (
                  <p className="mt-1.5 text-xs text-rose-600 dark:text-rose-400">
                    {searchForm.formState.errors.query.message}
                  </p>
                )}
              </div>

              <div className="flex flex-wrap gap-2">
                {CATEGORIES.map((category) => {
                  const selected = appliedCategory === category;
                  return (
                    <button
                      key={category}
                      type="button"
                      onClick={() => {
                        searchForm.setValue('category', category);
                        setAppliedCategory(category);
                      }}
                      className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                        selected
                          ? 'border-violet-500/40 bg-accent-soft text-violet-700 dark:text-violet-300'
                          : 'border-border bg-surface text-muted-foreground hover:bg-surface-muted hover:text-foreground'
                      }`}
                    >
                      {category}
                    </button>
                  );
                })}
              </div>

              <div className="flex gap-2.5">
                <Button type="submit">Search</Button>
                {(appliedQuery || appliedCategory !== 'All') && (
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={() => {
                      searchForm.reset({ query: '', category: 'All' });
                      setAppliedQuery('');
                      setAppliedCategory('All');
                    }}
                  >
                    Reset
                  </Button>
                )}
              </div>
            </form>
          </CardContent>
        </Card>

        {/* Google Play URL input */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Link2 className="h-4 w-4 text-accent" />
              Google Play URL Inspector
            </CardTitle>
            <CardDescription>
              Extracts the package ID via{' '}
              <code className="font-mono text-xs">POST /api/v1/apps/play-url-inspect</code>.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={playForm.handleSubmit(onPlaySubmit)} className="space-y-3">
              <div>
                <Input
                  placeholder="https://play.google.com/store/apps/details?id=com.demo.weatherflow"
                  aria-label="Google Play Store URL"
                  {...playForm.register('url')}
                />
                {playForm.formState.errors.url && (
                  <p className="mt-1.5 text-xs text-rose-600 dark:text-rose-400">
                    {playForm.formState.errors.url.message}
                  </p>
                )}
              </div>
              <Button type="submit" variant="secondary" disabled={playMutation.isPending}>
                {playMutation.isPending ? 'Inspecting…' : 'Inspect Play URL'}
              </Button>
            </form>

            {playError && <ErrorBanner title="Inspection failed" message={playError} />}

            {playResult && (
              <div className="rounded-xl border border-border bg-surface-muted/60 p-4 text-xs leading-relaxed">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={playResult.valid_url ? 'accent' : 'danger'}>
                    {playResult.valid_url ? 'URL valid' : 'Invalid URL'}
                  </Badge>
                  {playResult.package_name && (
                    <span className="font-mono font-medium text-foreground">
                      {playResult.package_name}
                    </span>
                  )}
                  <Badge variant="outline">Binary available: No</Badge>
                </div>
                <p className="mt-2 text-muted-foreground">{playResult.explanation}</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Results */}
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-lg font-semibold tracking-tight text-foreground">
            Results ({appsQuery.data?.total ?? 0})
          </h2>
          {appsQuery.data?.demo_notice && (
            <span className="hidden text-xs text-muted-foreground sm:inline">
              {appsQuery.data.demo_notice}
            </span>
          )}
        </div>

        {appsQuery.isError && (
          <ErrorBanner
            message={extractApiErrorMessage(appsQuery.error)}
            onRetry={() => appsQuery.refetch()}
          />
        )}

        {appsQuery.isLoading ? (
          <div className="grid gap-4 sm:grid-cols-2">
            <Skeleton className="h-32 w-full" />
            <Skeleton className="h-32 w-full" />
          </div>
        ) : apps.length === 0 ? (
          <Card className="py-12 text-center">
            <ShieldAlert className="mx-auto h-7 w-7 text-muted-foreground/70" />
            <p className="mt-2 text-sm font-medium text-foreground">No matching apps found</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Try searching for &ldquo;WeatherFlow&rdquo;, &ldquo;NoteSpark&rdquo;, or reset filters.
            </p>
          </Card>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {apps.map((app) => (
              <Card key={app.id} className="p-5">
                <div className="flex items-start gap-3.5">
                  <span
                    className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br text-base font-semibold text-white ${appAccentClass(app.icon_accent)}`}
                  >
                    {app.name.slice(0, 1)}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-semibold text-foreground">{app.name}</h3>
                      {app.is_demo && <DemoBadge />}
                    </div>
                    <p className="mt-0.5 truncate font-mono text-[11px] text-muted-foreground">
                      {app.package_name}
                    </p>
                    {app.description && (
                      <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                        {app.description}
                      </p>
                    )}
                    <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground">
                      <Badge variant="outline">{app.category}</Badge>
                      <span>{app.developer_name}</span>
                      <span>· v{app.latest_version_name ?? '—'}</span>
                    </div>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
