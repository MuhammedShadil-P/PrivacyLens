import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Blocks, ExternalLink, Search } from 'lucide-react';
import { fetchSdkCatalog } from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { useExperienceMode } from '@/hooks/useExperienceMode';
import { PageHeader } from '@/components/shared/PageHeader';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { ExperienceModeToggle } from '@/components/navigation/ExperienceModeToggle';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';

export function SDKIntelligencePage() {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const { isAdvanced } = useExperienceMode();

  const query = useQuery({
    queryKey: ['sdk-catalog', category, search],
    queryFn: () =>
      fetchSdkCatalog({
        category: category === 'All' ? undefined : category,
        q: search.trim() || undefined,
      }),
  });

  const categories = ['All', ...(query.data?.categories ?? [])];
  const items = query.data?.items ?? [];

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow={<Badge variant="accent">SDK Intelligence · Phase 4</Badge>}
        title="SDK &amp; Library Signature Catalog"
        description="Neutral reference catalog of analytics, advertising, crash reporting, attribution, networking, and social SDKs matched statically from DEX packages."
        actions={<ExperienceModeToggle />}
      />

      <div className="space-y-3">
        <div className="relative max-w-lg">
          <Search className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search SDK name, vendor, or package prefix…"
            className="pl-10"
            aria-label="Search SDK catalog"
          />
        </div>
        <div className="flex flex-wrap gap-2">
          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                category === cat
                  ? 'border-violet-500/40 bg-accent-soft text-violet-700 dark:text-violet-300'
                  : 'border-border bg-surface text-muted-foreground hover:bg-surface-muted hover:text-foreground'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {query.isError && (
        <ErrorBanner message={extractApiErrorMessage(query.error)} onRetry={() => query.refetch()} />
      )}

      {query.isLoading ? (
        <div className="grid gap-4 md:grid-cols-2">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-32 w-full" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-border py-14 text-center">
          <Blocks className="mx-auto h-7 w-7 text-muted-foreground/70" />
          <p className="mt-2 text-sm font-medium text-foreground">No matching SDK signatures</p>
        </div>
      ) : (
        <div className="space-y-3">
          <p className="text-xs text-muted-foreground">
            Showing {items.length} SDK signature(s). {query.data?.note}
          </p>
          <div className="grid gap-4 md:grid-cols-2">
            {items.map((sdk) => (
              <Card key={sdk.sdk_id}>
                <CardContent className="space-y-2.5 p-5">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-semibold text-foreground">{sdk.sdk_name}</h3>
                      <p className="text-xs text-muted-foreground">{sdk.vendor}</p>
                    </div>
                    <Badge variant="accent">{sdk.category}</Badge>
                  </div>
                  <p className="text-xs leading-relaxed text-muted-foreground">{sdk.purpose_note}</p>
                  {isAdvanced && (
                    <div className="flex flex-wrap gap-1.5">
                      {sdk.prefixes.map((prefix) => (
                        <code
                          key={prefix}
                          className="rounded-md bg-surface-muted px-2 py-0.5 text-[10px] text-foreground"
                        >
                          {prefix}
                        </code>
                      ))}
                    </div>
                  )}
                  <a
                    href={sdk.doc_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-[11px] font-medium text-violet-600 hover:underline dark:text-violet-300"
                  >
                    Official documentation
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
