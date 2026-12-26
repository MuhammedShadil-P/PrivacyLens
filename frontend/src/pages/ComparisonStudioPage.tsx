import { useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { GitCompareArrows, Trash2 } from 'lucide-react';
import {
  createComparison,
  deleteComparison,
  fetchAnalyses,
  fetchComparisonById,
  fetchComparisons,
} from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { PageHeader } from '@/components/shared/PageHeader';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import type { ComparisonDiffPayload } from '@/types/api';

function DiffBadgeList({
  title,
  added,
  removed,
  unchangedCount,
}: {
  title: string;
  added: string[];
  removed: string[];
  unchangedCount: number;
}) {
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-sm">{title}</CardTitle>
        <CardDescription>
          +{added.length} added · −{removed.length} removed · {unchangedCount} unchanged
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-xs">
        {added.length > 0 && (
          <div className="space-y-1">
            <p className="font-semibold text-emerald-700 dark:text-emerald-300">Added in B</p>
            <div className="flex flex-wrap gap-1.5">
              {added.map((item) => (
                <code
                  key={item}
                  className="rounded-md border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] text-foreground break-all"
                >
                  + {item}
                </code>
              ))}
            </div>
          </div>
        )}
        {removed.length > 0 && (
          <div className="space-y-1">
            <p className="font-semibold text-rose-700 dark:text-rose-300">Removed from A</p>
            <div className="flex flex-wrap gap-1.5">
              {removed.map((item) => (
                <code
                  key={item}
                  className="rounded-md border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 text-[11px] text-foreground break-all"
                >
                  − {item}
                </code>
              ))}
            </div>
          </div>
        )}
        {added.length === 0 && removed.length === 0 && (
          <p className="text-muted-foreground">No differences detected between A and B.</p>
        )}
      </CardContent>
    </Card>
  );
}

export function ComparisonStudioPage() {
  const [params] = useSearchParams();
  const queryClient = useQueryClient();

  const analysesQuery = useQuery({ queryKey: ['analyses'], queryFn: () => fetchAnalyses() });
  const savedQuery = useQuery({ queryKey: ['comparisons'], queryFn: fetchComparisons });

  const [analysisA, setAnalysisA] = useState(params.get('a') ?? '');
  const [analysisB, setAnalysisB] = useState(params.get('b') ?? '');
  const [activeDiff, setActiveDiff] = useState<ComparisonDiffPayload | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const compareMutation = useMutation({
    mutationFn: () => createComparison({ analysis_a_id: analysisA, analysis_b_id: analysisB }),
    onSuccess: (res) => {
      setErrMsg(null);
      setActiveDiff(res.diff);
      queryClient.invalidateQueries({ queryKey: ['comparisons'] });
    },
    onError: (err) => setErrMsg(extractApiErrorMessage(err)),
  });

  const loadSavedMutation = useMutation({
    mutationFn: (id: string) => fetchComparisonById(id),
    onSuccess: (res) => {
      setErrMsg(null);
      setActiveDiff(res.diff);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => deleteComparison(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['comparisons'] }),
  });

  const options = analysesQuery.data?.items ?? [];
  const saved = savedQuery.data?.items ?? [];

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!analysisA || !analysisB) {
      setErrMsg('Select both a baseline (A) and target (B) analysis.');
      return;
    }
    compareMutation.mutate();
  };

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow={<Badge variant="accent">Comparison Studio · Phase 5</Badge>}
        title="Comparison Studio"
        description="Compare two apps, two versions, or two APK builds side by side. More permissions do not automatically mean higher risk."
      />

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <GitCompareArrows className="h-4 w-4 text-accent" />
            Select Analyses to Compare
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="grid gap-4 md:grid-cols-[1fr_1fr_auto] md:items-end">
            <div>
              <label className="text-xs font-medium text-foreground">Baseline (A)</label>
              <select
                value={analysisA}
                onChange={(e) => setAnalysisA(e.target.value)}
                className="mt-1 w-full rounded-xl border border-border bg-surface px-3 py-2 text-xs text-foreground"
              >
                <option value="">Choose analysis A…</option>
                {options.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.app_label || a.original_filename || a.id} ({a.package_name || 'unknown'})
                    {a.is_demo ? ' [DEMO]' : ' [REAL]'}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs font-medium text-foreground">Target (B)</label>
              <select
                value={analysisB}
                onChange={(e) => setAnalysisB(e.target.value)}
                className="mt-1 w-full rounded-xl border border-border bg-surface px-3 py-2 text-xs text-foreground"
              >
                <option value="">Choose analysis B…</option>
                {options.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.app_label || b.original_filename || b.id} ({b.package_name || 'unknown'})
                    {b.is_demo ? ' [DEMO]' : ' [REAL]'}
                  </option>
                ))}
              </select>
            </div>
            <Button type="submit" disabled={compareMutation.isPending}>
              {compareMutation.isPending ? 'Comparing…' : 'Compare & Save'}
            </Button>
          </form>
          {errMsg && <div className="mt-3"><ErrorBanner message={errMsg} /></div>}
        </CardContent>
      </Card>

      {activeDiff && (
        <div className="space-y-6">
          <div className="grid gap-4 md:grid-cols-3">
            <Card className="p-5">
              <div className="flex items-center justify-between gap-2">
                <p className="text-xs font-medium text-muted-foreground">Baseline (A)</p>
                {activeDiff.analysis_a.is_demo && <DemoBadge label="DEMO" />}
              </div>
              <p className="mt-1 text-base font-semibold text-foreground">{activeDiff.analysis_a.label}</p>
              <p className="font-mono text-[11px] text-muted-foreground">{activeDiff.analysis_a.package_name || 'unknown'}</p>
              <p className="mt-3 text-xs text-muted-foreground">
                Score: <strong className="text-foreground">{activeDiff.analysis_a.score ?? '—'}</strong> ·{' '}
                {activeDiff.analysis_a.permissions_count} perms · {activeDiff.analysis_a.sdks_count} SDKs
              </p>
            </Card>
            <Card className="flex flex-col justify-center p-5 text-center">
              <p className="text-xs text-muted-foreground">Score Delta (B − A)</p>
              <p className="mt-1 text-3xl font-semibold text-foreground">
                {activeDiff.score_delta !== null
                  ? `${activeDiff.score_delta > 0 ? '+' : ''}${activeDiff.score_delta}`
                  : '—'}
              </p>
              <p className="mt-1 text-[11px] text-muted-foreground">
                Certs: {activeDiff.certificates.status.replace(/_/g, ' ')}
              </p>
            </Card>
            <Card className="p-5">
              <div className="flex items-center justify-between gap-2">
                <p className="text-xs font-medium text-muted-foreground">Target (B)</p>
                {activeDiff.analysis_b.is_demo && <DemoBadge label="DEMO" />}
              </div>
              <p className="mt-1 text-base font-semibold text-foreground">{activeDiff.analysis_b.label}</p>
              <p className="font-mono text-[11px] text-muted-foreground">{activeDiff.analysis_b.package_name || 'unknown'}</p>
              <p className="mt-3 text-xs text-muted-foreground">
                Score: <strong className="text-foreground">{activeDiff.analysis_b.score ?? '—'}</strong> ·{' '}
                {activeDiff.analysis_b.permissions_count} perms · {activeDiff.analysis_b.sdks_count} SDKs
              </p>
            </Card>
          </div>

          <div className="grid gap-5 lg:grid-cols-3">
            <DiffBadgeList
              title="Declared Permissions"
              added={activeDiff.permissions.added}
              removed={activeDiff.permissions.removed}
              unchangedCount={activeDiff.permissions.unchanged.length}
            />
            <DiffBadgeList
              title="Detected SDKs"
              added={activeDiff.sdks.added}
              removed={activeDiff.sdks.removed}
              unchangedCount={activeDiff.sdks.unchanged.length}
            />
            <DiffBadgeList
              title="Static DEX Evidence"
              added={activeDiff.code_evidence.added}
              removed={activeDiff.code_evidence.removed}
              unchangedCount={activeDiff.code_evidence.unchanged.length}
            />
          </div>

          <p className="rounded-2xl border border-violet-500/20 bg-accent-soft/50 p-4 text-xs text-muted-foreground">
            {activeDiff.note} {activeDiff.certificates.note}
          </p>
        </div>
      )}

      {saved.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Saved Comparisons ({saved.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {saved.map((item) => (
              <div
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border/70 p-3"
              >
                <button
                  type="button"
                  onClick={() => loadSavedMutation.mutate(item.id)}
                  className="text-left font-medium text-foreground hover:text-violet-600 dark:hover:text-violet-300"
                >
                  {item.label}
                  <span className="ml-2 font-normal text-muted-foreground">
                    (+{item.added_permissions_count} / −{item.removed_permissions_count} perms)
                  </span>
                </button>
                <div className="flex items-center gap-2">
                  {item.is_demo && <DemoBadge label="DEMO" />}
                  <button
                    type="button"
                    onClick={() => deleteMutation.mutate(item.id)}
                    className="rounded-lg p-1.5 text-muted-foreground hover:bg-surface-muted hover:text-rose-600"
                    aria-label={`Delete comparison ${item.label}`}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
