import { useState } from 'react';
import { ChevronDown, ExternalLink, Info } from 'lucide-react';
import { useExperienceMode } from '@/hooks/useExperienceMode';
import { Badge } from '@/components/ui/Badge';
import type { PermissionCatalogItem } from '@/types/api';

function sensitivityVariant(tier: string): 'danger' | 'warning' | 'accent' | 'outline' | 'success' {
  switch (tier) {
    case 'critical':
      return 'danger';
    case 'high':
      return 'warning';
    case 'moderate':
      return 'accent';
    case 'low':
      return 'success';
    default:
      return 'outline';
  }
}

function purposeLabel(status?: string): { label: string; variant: 'success' | 'warning' | 'accent' | 'outline' } {
  switch (status) {
    case 'potentially_relevant':
      return { label: 'Potentially relevant', variant: 'success' };
    case 'unexpected_for_category':
      return { label: 'Review recommended', variant: 'warning' };
    case 'contextual_review':
      return { label: 'Contextual review', variant: 'accent' };
    default:
      return { label: 'Insufficient context', variant: 'outline' };
  }
}

export function ExpandablePermissionCard({
  knowledge,
  purposeMatch,
  occurrenceCount = 1,
  sourceElement,
  source = 'AndroidManifest.xml',
}: {
  knowledge: PermissionCatalogItem;
  purposeMatch?: {
    status: string;
    reasoning: string;
    evidence: string[];
    confidence: string;
    missing_information: string[];
    limitations: string;
  };
  occurrenceCount?: number;
  sourceElement?: string | null;
  source?: string;
}) {
  const [open, setOpen] = useState(false);
  const { isAdvanced } = useExperienceMode();
  const matchInfo = purposeMatch ? purposeLabel(purposeMatch.status) : null;

  return (
    <div className="rounded-2xl border border-border/80 bg-surface transition-colors hover:border-violet-400/40">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        className="flex w-full items-start justify-between gap-3 p-4 text-left"
      >
        <div className="min-w-0 flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm font-semibold text-foreground">{knowledge.human_name}</span>
            <Badge variant={sensitivityVariant(knowledge.sensitivity_tier)}>
              {knowledge.sensitivity_tier}
            </Badge>
            {matchInfo && <Badge variant={matchInfo.variant}>{matchInfo.label}</Badge>}
            {occurrenceCount > 1 && <Badge variant="outline">×{occurrenceCount} declared</Badge>}
          </div>
          {isAdvanced ? (
            <code className="block break-all text-[11px] text-muted-foreground">
              {knowledge.permission_name} · protection={knowledge.protection_level} · category=
              {knowledge.category}
            </code>
          ) : (
            <p className="text-xs leading-relaxed text-muted-foreground">
              {knowledge.simple_description}
            </p>
          )}
        </div>
        <ChevronDown
          className={`mt-1 h-4 w-4 shrink-0 text-muted-foreground transition-transform duration-200 ${
            open ? 'rotate-180' : ''
          }`}
        />
      </button>

      {open && (
        <div className="space-y-3 border-t border-border/60 bg-surface-muted/40 p-4 text-xs leading-relaxed">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <p className="font-semibold text-foreground">1. What does this permission mean?</p>
              <p className="mt-0.5 text-muted-foreground">
                {isAdvanced ? knowledge.technical_description : knowledge.simple_description}
              </p>
            </div>
            <div>
              <p className="font-semibold text-foreground">2. What can it enable?</p>
              <p className="mt-0.5 text-muted-foreground">{knowledge.what_it_enables}</p>
            </div>
            <div>
              <p className="font-semibold text-foreground">3. Why might an app need it?</p>
              <p className="mt-0.5 text-muted-foreground">
                {knowledge.legitimate_purposes.length > 0
                  ? knowledge.legitimate_purposes.join(', ')
                  : 'Depends on custom or vendor functionality.'}
              </p>
            </div>
            <div>
              <p className="font-semibold text-foreground">4. What did PrivacyLens find?</p>
              <p className="mt-0.5 text-muted-foreground">
                {purposeMatch
                  ? `${purposeMatch.reasoning} (Confidence: ${purposeMatch.confidence})`
                  : `Declared in ${source}${sourceElement ? ` (${sourceElement})` : ''}.`}
              </p>
            </div>
          </div>

          <div className="rounded-xl border border-border/70 bg-surface p-3">
            <p className="font-semibold text-foreground">5. What should you investigate?</p>
            <p className="mt-0.5 text-muted-foreground">{knowledge.user_investigation_tips}</p>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Privacy note: {knowledge.privacy_implications}
            </p>
          </div>

          {isAdvanced && (
            <div className="space-y-1.5 rounded-xl border border-violet-500/20 bg-accent-soft/40 p-3 text-[11px] text-muted-foreground">
              <p className="flex items-center gap-1.5 font-semibold text-foreground">
                <Info className="h-3.5 w-3.5 text-accent" />
                Technical evidence
              </p>
              <p className="font-mono break-all">Identifier: {knowledge.permission_name}</p>
              <p>
                Source: {source}
                {sourceElement ? ` (${sourceElement})` : ''}
              </p>
              {knowledge.min_api_note && <p>Android version note: {knowledge.min_api_note}</p>}
              {purposeMatch && purposeMatch.missing_information.length > 0 && (
                <p>Missing context: {purposeMatch.missing_information.join(' • ')}</p>
              )}
              {knowledge.doc_url && (
                <a
                  href={knowledge.doc_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 font-medium text-violet-600 hover:underline dark:text-violet-300"
                >
                  Android developer docs
                  <ExternalLink className="h-3 w-3" />
                </a>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
