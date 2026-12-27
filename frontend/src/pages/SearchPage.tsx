import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useMutation } from '@tanstack/react-query';
import { ArrowRight, Info, Link2, Search, ShieldAlert } from 'lucide-react';
import { useApps } from '@/hooks/usePrivacyLens';
import { inspectPlayUrl, openCatalogApp } from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import {
  appSearchSchema,
  createZodResolver,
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
  'Communication',
  'Productivity',
  'Health & Fitness',
  'Tools',
];

const SOURCES = [
  { key: 'all', label: 'All Sources' },
  { key: 'google_play', label: 'Google Play' },
  { key: 'fdroid', label: 'F-Droid' },
] as const;

function evidenceBadgeLabel(level?: string | null): string {
  switch (level) {
    case 'play_store_disclosure':
      return 'Play Store disclosure';
    case 'fdroid_metadata':
      return 'F-Droid metadata';
    case 'apk_analysis':
      return 'APK analysis';
    default:
      return 'Catalog';
  }
}

export function SearchPage() {
  const navigate = useNavigate();
  const [appliedQuery, setAppliedQuery] = useState('');
  const [appliedCategory, setAppliedCategory] = useState('All');
  const [appliedSource, setAppliedSource] = useState<'all' | 'google_play' | 'fdroid'>('all');
  const [includeDemo, setIncludeDemo] = useState(false);
  const [openingPkg, setOpeningPkg] = useState<string | null>(null);
  const [openError, setOpenError] = useState<string | null>(null);
  const [playResult, setPlayResult] = useState<PlayUrlInspectResponse | null>(null);
  const [playError, setPlayError] = useState<string | null>(null);

  const searchForm = useForm<AppSearchFormValues>({
    resolver: createZodResolver(appSearchSchema),
    defaultValues: { query: '', category: 'All' },
  });

  const playForm = useForm<PlayUrlFormValues>({
    resolver: createZodResolver(playUrlSchema),
    defaultValues: { url: '' },
  });

  const appsQuery = useApps({
    q: appliedQuery,
    category: appliedCategory,
    source: appliedSource,
    include_demo: includeDemo,
  });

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

  const openMutation = useMutation({
    mutationFn: (payload: { package_name: string; source: 'google_play' | 'fdroid' | 'auto' }) =>
      openCatalogApp(payload),
    onMutate: (payload) => {
      setOpeningPkg(payload.package_name);
      setOpenError(null);
    },
    onSuccess: (res) => {
      setOpeningPkg(null);
      navigate(`/reports/${res.analysis_job_id}`);
    },
    onError: (err) => {
      setOpeningPkg(null);
      setOpenError(extractApiErrorMessage(err));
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
        eyebrow={<Badge variant="accent">Real App Discovery</Badge>}
        title="Search real Android apps or inspect a Play URL"
        description="Search live Google Play disclosures (cached 7 days) and imported F-Droid metadata. Open any app to inspect its evidence-labeled report — without pretending a store listing is an APK scan."
      />

      <div className="flex items-start gap-3 rounded-2xl border border-amber-500/25 bg-amber-500/10 p-4 text-sm text-foreground">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
        <p className="leading-relaxed">
          <strong className="font-semibold">Evidence transparency:</strong> Reports from Google
          Play show <strong>Play Store disclosure</strong> (groups &amp; descriptions, not exact
          manifest names), and F-Droid shows <strong>F-Droid metadata</strong> (exact permissions per
          version). Neither includes SDKs, trackers, DEX code, or certificates — upload an APK for{' '}
          <strong>APK analysis</strong>.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Search className="h-4 w-4 text-accent" />
              App Name or Package Search
            </CardTitle>
            <CardDescription>
              Demo apps are hidden by default. Live Play results are cached for 7 days in PostgreSQL.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={searchForm.handleSubmit(onSearchSubmit)} className="space-y-4">
              <div>
                <Input
                  placeholder="e.g. Signal, Firefox, or org.mozilla.firefox"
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
                {SOURCES.map((s) => (
                  <button
                    key={s.key}
                    type="button"
                    onClick={() => setAppliedSource(s.key)}
                    className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                      appliedSource === s.key
                        ? 'border-violet-500/40 bg-accent-soft text-violet-700 dark:text-violet-300'
                        : 'border-border bg-surface text-muted-foreground hover:bg-surface-muted hover:text-foreground'
                    }`}
                  >
                    {s.label}
                  </button>
                ))}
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

              <label className="flex items-center gap-2 text-xs text-muted-foreground">
                <input
                  type="checkbox"
                  checked={includeDemo}
                  onChange={(e) => setIncludeDemo(e.target.checked)}
                  className="rounded border-border"
                />
                Include illustrative DEMO apps
              </label>

              <div className="flex gap-2.5">
                <Button type="submit">Search</Button>
                {(appliedQuery || appliedCategory !== 'All' || appliedSource !== 'all' || includeDemo) && (
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={() => {
                      searchForm.reset({ query: '', category: 'All' });
                      setAppliedQuery('');
                      setAppliedCategory('All');
                      setAppliedSource('all');
                      setIncludeDemo(false);
                    }}
                  >
                    Reset
                  </Button>
                )}
              </div>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Link2 className="h-4 w-4 text-accent" />
              Google Play URL Inspector
            </CardTitle>
            <CardDescription>
              Extracts the package ID and fetches public Play Store disclosures on demand.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={playForm.handleSubmit(onPlaySubmit)} className="space-y-3">
              <div>
                <Input
                  placeholder="https://play.google.com/store/apps/details?id=org.mozilla.firefox"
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
              <div className="space-y-3 rounded-xl border border-border bg-surface-muted/60 p-4 text-xs leading-relaxed">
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
                <p className="text-muted-foreground">{playResult.explanation}</p>
                {playResult.valid_url && playResult.package_name && (
                  <Button
                    size="sm"
                    onClick={() =>
                      openMutation.mutate({
                        package_name: playResult.package_name!,
                        source: 'google_play',
                      })
                    }
                    disabled={openMutation.isPending}
                  >
                    {openingPkg === playResult.package_name
                      ? 'Fetching report…'
                      : 'Fetch & Open Play Report'}
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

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

        {appsQuery.data?.warning && (
          <div
            role="status"
            className="rounded-xl border border-amber-500/25 bg-amber-500/10 p-3 text-xs text-amber-700 dark:text-amber-300"
          >
            {appsQuery.data.warning}
          </div>
        )}

        {openError && <ErrorBanner title="Could not open report" message={openError} />}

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
              Search by app name or package ID (for example &ldquo;Signal&rdquo; or &ldquo;Firefox&rdquo;), or import a trimmed F-Droid catalog.
            </p>
          </Card>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {apps.map((app) => (
              <Card key={`${app.source_provider}-${app.package_name}`} className="flex flex-col justify-between gap-4 p-5">
                <div className="flex items-start gap-3.5">
                  {app.icon_url ? (
                    <img
                      src={app.icon_url}
                      alt=""
                      className="h-11 w-11 shrink-0 rounded-xl border border-border object-cover"
                      loading="lazy"
                    />
                  ) : (
                    <span
                      className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br text-base font-semibold text-white ${appAccentClass(app.icon_accent)}`}
                    >
                      {app.name.slice(0, 1)}
                    </span>
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-semibold text-foreground">{app.name}</h3>
                      {app.is_demo ? (
                        <DemoBadge />
                      ) : (
                        <Badge variant={app.source_provider === 'fdroid' ? 'success' : 'accent'}>
                          {evidenceBadgeLabel(app.evidence_level)}
                        </Badge>
                      )}
                    </div>
                    <p className="mt-0.5 truncate font-mono text-[11px] text-muted-foreground">
                      {app.package_name}
                    </p>
                    {app.description && (
                      <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-muted-foreground">
                        {app.description}
                      </p>
                    )}
                    <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground">
                      <Badge variant="outline">{app.category}</Badge>
                      <span>{app.developer_name}</span>
                      {app.latest_version_name && <span>· v{app.latest_version_name}</span>}
                      {app.permissions_status === 'unavailable' && (
                        <Badge variant="warning">Permissions unavailable</Badge>
                      )}
                    </div>
                  </div>
                </div>

                {!app.is_demo && (
                  <div className="flex justify-end">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        openMutation.mutate({
                          package_name: app.package_name,
                          source:
                            app.source_provider === 'fdroid' ? 'fdroid' : 'google_play',
                        })
                      }
                      disabled={openMutation.isPending}
                    >
                      {openingPkg === app.package_name ? 'Opening…' : 'Open Report'}
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                )}
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
