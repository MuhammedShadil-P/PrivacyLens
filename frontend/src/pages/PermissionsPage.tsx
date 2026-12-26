import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { KeyRound, Search } from 'lucide-react';
import { fetchPermissionCatalog } from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { PageHeader } from '@/components/shared/PageHeader';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Badge } from '@/components/ui/Badge';
import { Input } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { ExpandablePermissionCard } from '@/components/permissions/ExpandablePermissionCard';
import { ExperienceModeToggle } from '@/components/navigation/ExperienceModeToggle';

export function PermissionsPage() {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');

  const query = useQuery({
    queryKey: ['permission-catalog', category, search],
    queryFn: () =>
      fetchPermissionCatalog({
        category: category === 'All' ? undefined : category,
        q: search.trim() || undefined,
      }),
  });

  const categories = ['All', ...(query.data?.categories ?? [])];
  const items = query.data?.items ?? [];

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow={<Badge variant="accent">Permission Intelligence · Phase 3</Badge>}
        title="Android Permission Library"
        description="Plain-language and technical explanations for Android permissions. Expand any card to learn what it enables, legitimate purposes, privacy notes, and what to check."
        actions={<ExperienceModeToggle />}
      />

      <div className="space-y-3">
        <div className="relative max-w-lg">
          <Search className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search permission name, capability, or category…"
            className="pl-10"
            aria-label="Search permission library"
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
        <div className="space-y-3">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-20 w-full" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-border py-14 text-center">
          <KeyRound className="mx-auto h-7 w-7 text-muted-foreground/70" />
          <p className="mt-2 text-sm font-medium text-foreground">No matching permissions found</p>
        </div>
      ) : (
        <div className="space-y-3">
          <p className="text-xs text-muted-foreground">
            Showing {items.length} permission reference card(s). {query.data?.note}
          </p>
          {items.map((item) => (
            <ExpandablePermissionCard key={item.permission_name} knowledge={item} />
          ))}
        </div>
      )}
    </div>
  );
}
