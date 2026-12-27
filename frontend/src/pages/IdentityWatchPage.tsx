import { useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Fingerprint, Plus, ShieldAlert, ShieldCheck, Trash2 } from 'lucide-react';
import {
  compareAppIdentity,
  createIdentityReference,
  deleteIdentityReference,
  fetchIdentityReferences,
} from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { PageHeader } from '@/components/shared/PageHeader';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import type { IdentityComparisonPayload } from '@/types/api';

function identityTone(status: string): 'success' | 'warning' | 'outline' {
  if (status === 'matches_reference') return 'success';
  if (status === 'clone_indicator_review') return 'warning';
  return 'outline';
}

export function IdentityWatchPage() {
  const queryClient = useQueryClient();
  const refsQuery = useQuery({ queryKey: ['identity-references'], queryFn: fetchIdentityReferences });

  const [targetName, setTargetName] = useState('');
  const [targetPkg, setTargetPkg] = useState('');
  const [targetCert, setTargetCert] = useState('');
  const [refId, setRefId] = useState('');
  const [compareOut, setCompareOut] = useState<IdentityComparisonPayload | null>(null);
  const [compareError, setCompareError] = useState<string | null>(null);

  const [newName, setNewName] = useState('');
  const [newPkg, setNewPkg] = useState('');
  const [newCert, setNewCert] = useState('');
  const [refError, setRefError] = useState<string | null>(null);

  const compareMutation = useMutation({
    mutationFn: () =>
      compareAppIdentity({
        reference_id: refId || undefined,
        target_name: targetName.trim() || undefined,
        target_package: targetPkg.trim() || undefined,
        target_cert_sha256: targetCert.trim() || undefined,
      }),
    onSuccess: (data) => {
      setCompareError(null);
      if ('findings' in data.result) {
        setCompareOut(data.result);
      } else {
        setCompareOut(data.result.best_match);
      }
    },
    onError: (err) => setCompareError(extractApiErrorMessage(err)),
  });

  const addRefMutation = useMutation({
    mutationFn: () =>
      createIdentityReference({
        display_name: newName.trim(),
        package_name: newPkg.trim(),
        expected_cert_sha256: newCert.trim() || undefined,
      }),
    onSuccess: () => {
      setRefError(null);
      setNewName('');
      setNewPkg('');
      setNewCert('');
      queryClient.invalidateQueries({ queryKey: ['identity-references'] });
    },
    onError: (err) => setRefError(extractApiErrorMessage(err)),
  });

  const deleteRefMutation = useMutation({
    mutationFn: (id: string) => deleteIdentityReference(id),
    onSuccess: () => {
      setRefError(null);
      queryClient.invalidateQueries({ queryKey: ['identity-references'] });
    },
    onError: (err) => setRefError(extractApiErrorMessage(err)),
  });

  const onCompare = (e: FormEvent) => {
    e.preventDefault();
    compareMutation.mutate();
  };

  const onAddRef = (e: FormEvent) => {
    e.preventDefault();
    if (!newName.trim() || !newPkg.trim()) return;
    addRefMutation.mutate();
  };

  const refs = refsQuery.data?.items ?? [];

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow={<Badge variant="accent">App Identity &amp; Clone Watch</Badge>}
        title="App Identity &amp; Clone Watch"
        description="Compare display name, package identifier, and signing certificate SHA-256 fingerprint against reference identities. Similar names never prove an app is fake."
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Fingerprint className="h-4 w-4 text-accent" />
              Compare Candidate App
            </CardTitle>
            <CardDescription>
              Check a submitted app name, package ID, and optional certificate fingerprint.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={onCompare} className="space-y-3">
              <div>
                <label className="text-xs font-medium text-foreground">Display Name</label>
                <Input
                  value={targetName}
                  onChange={(e) => setTargetName(e.target.value)}
                  placeholder="e.g. Simple Calculator Pro"
                  className="mt-1"
                />
              </div>
              <div>
                <label className="text-xs font-medium text-foreground">Package Identifier</label>
                <Input
                  value={targetPkg}
                  onChange={(e) => setTargetPkg(e.target.value)}
                  placeholder="e.g. com.example.calc.clone"
                  className="mt-1 font-mono text-xs"
                />
              </div>
              <div>
                <label className="text-xs font-medium text-foreground">
                  Signing Cert SHA-256 (optional)
                </label>
                <Input
                  value={targetCert}
                  onChange={(e) => setTargetCert(e.target.value)}
                  placeholder="64-character hex fingerprint"
                  className="mt-1 font-mono text-xs"
                />
              </div>
              <div>
                <label className="text-xs font-medium text-foreground">Compare Against</label>
                <select
                  value={refId}
                  onChange={(e) => setRefId(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-border bg-surface px-3 py-2 text-xs text-foreground"
                >
                  <option value="">Auto-match against all registered references</option>
                  {refs.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.display_name} ({r.package_name}){r.is_demo ? ' [DEMO]' : ''}
                    </option>
                  ))}
                </select>
              </div>
              <Button type="submit" disabled={compareMutation.isPending}>
                {compareMutation.isPending ? 'Comparing…' : 'Compare Identity'}
              </Button>
            </form>

            {compareError && <ErrorBanner message={compareError} />}

            {compareOut && (
              <div className="space-y-3 rounded-2xl border border-border bg-surface-muted/40 p-4 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge variant={identityTone(compareOut.status)}>
                    {compareOut.status.replace(/_/g, ' ')}
                  </Badge>
                  <span className="text-muted-foreground">
                    Name sim: {Math.round(compareOut.name_similarity * 100)}% · Pkg sim:{' '}
                    {Math.round(compareOut.package_similarity * 100)}%
                  </span>
                </div>
                <ul className="space-y-1.5">
                  {compareOut.findings.map((f, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      {f.severity === 'attention' ? (
                        <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-500" />
                      ) : (
                        <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent" />
                      )}
                      <div>
                        <p className="font-medium text-foreground">{f.label}</p>
                        <p className="text-muted-foreground">{f.detail}</p>
                      </div>
                    </li>
                  ))}
                </ul>
                <p className="rounded-xl border border-violet-500/20 bg-accent-soft/50 p-2.5 text-[11px] text-muted-foreground">
                  {compareOut.uncertainty_note}
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Registered References ({refs.length})</CardTitle>
              <CardDescription>
                DEMO records are illustrative placeholders; add your own trusted fingerprints below.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {refsQuery.isError && (
                <ErrorBanner
                  message={extractApiErrorMessage(refsQuery.error)}
                  onRetry={() => refsQuery.refetch()}
                />
              )}
              {refs.map((r) => (
                <div key={r.id} className="rounded-xl border border-border/70 p-3 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-foreground">{r.display_name}</span>
                    <div className="flex items-center gap-1.5">
                      {r.is_demo && <DemoBadge label="DEMO" />}
                      <Badge variant="outline">{r.verification_status}</Badge>
                      {!r.is_demo && (
                        <button
                          type="button"
                          onClick={() => deleteRefMutation.mutate(r.id)}
                          disabled={deleteRefMutation.isPending}
                          className="rounded-lg p-1 text-muted-foreground transition-colors hover:bg-rose-500/10 hover:text-rose-600"
                          aria-label={`Delete reference ${r.display_name}`}
                          title="Delete your private reference"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                  <p className="mt-0.5 font-mono text-[11px] text-muted-foreground">
                    {r.package_name}
                  </p>
                  {r.expected_cert_sha256 && (
                    <p className="mt-1 truncate font-mono text-[10px] text-muted-foreground">
                      Cert: {r.expected_cert_sha256}
                    </p>
                  )}
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <Plus className="h-4 w-4 text-accent" />
                Add Local Reference Identity
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={onAddRef} className="space-y-2.5">
                <Input
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="Reference display name"
                  required
                />
                <Input
                  value={newPkg}
                  onChange={(e) => setNewPkg(e.target.value)}
                  placeholder="Reference package name (e.g. org.acme.app)"
                  className="font-mono text-xs"
                  required
                />
                <Input
                  value={newCert}
                  onChange={(e) => setNewCert(e.target.value)}
                  placeholder="Expected cert SHA-256 (optional, 64 hex chars)"
                  className="font-mono text-xs"
                />
                {refError && <ErrorBanner message={refError} />}
                <Button type="submit" size="sm" variant="secondary" disabled={addRefMutation.isPending}>
                  {addRefMutation.isPending ? 'Saving…' : 'Save Reference'}
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
