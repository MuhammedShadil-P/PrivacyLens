import { useEffect, useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { Send, Sparkles } from 'lucide-react';
import {
  askPrivacyLens,
  fetchAnalyses,
  fetchAssistantSuggestions,
  type AssistantResponse,
} from '@/services/privacylensApi';
import { extractApiErrorMessage } from '@/services/apiClient';
import { PageHeader } from '@/components/shared/PageHeader';
import { DemoBadge } from '@/components/shared/DemoBadge';
import { ErrorBanner } from '@/components/shared/ErrorBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';

export function AssistantPage() {
  const [params] = useSearchParams();
  const analysesQuery = useQuery({ queryKey: ['analyses'], queryFn: () => fetchAnalyses() });
  const suggQuery = useQuery({
    queryKey: ['assistant-suggestions'],
    queryFn: fetchAssistantSuggestions,
  });

  const [analysisId, setAnalysisId] = useState(params.get('analysis') ?? '');
  const [question, setQuestion] = useState('');
  const [history, setHistory] = useState<AssistantResponse[]>([]);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const analyses = analysesQuery.data?.items ?? [];
  useEffect(() => {
    if (!analysisId && analyses.length > 0) {
      setAnalysisId(analyses[0].id);
    }
  }, [analyses, analysisId]);

  const askMutation = useMutation({
    mutationFn: (qText: string) => askPrivacyLens({ analysis_id: analysisId, question: qText }),
    onSuccess: (res) => {
      setErrMsg(null);
      setHistory((prev) => [res, ...prev]);
      setQuestion('');
    },
    onError: (err) => setErrMsg(extractApiErrorMessage(err)),
  });

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!analysisId || question.trim().length < 2) return;
    askMutation.mutate(question.trim());
  };

  return (
    <div className="space-y-7">
      <PageHeader
        eyebrow={<Badge variant="accent">Ask PrivacyLens · Phase 6</Badge>}
        title="Ask PrivacyLens"
        description="Evidence-grounded Q&A powered strictly by stored analysis data. Uses a deterministic local engine when no external AI key is configured — never invents permissions or verdicts."
      />

      <Card>
        <CardHeader className="pb-4">
          <CardTitle className="flex items-center gap-2 text-base">
            <Sparkles className="h-4 w-4 text-accent" />
            Query an Analysis
          </CardTitle>
          <CardDescription>
            Choose a real or DEMO report below and ask about permissions, risk score, SDKs, DEX
            evidence, signing certificates, or missing data.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <label className="text-xs font-medium text-foreground">Selected Analysis</label>
            <select
              value={analysisId}
              onChange={(e) => setAnalysisId(e.target.value)}
              className="mt-1 w-full rounded-xl border border-border bg-surface px-3 py-2 text-xs text-foreground"
            >
              {analyses.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.app_label || a.original_filename || a.id} ({a.package_name || 'unknown'})
                  {a.is_demo ? ' [DEMO]' : ' [REAL]'}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-wrap gap-2">
            {(suggQuery.data?.questions ?? []).map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => analysisId && askMutation.mutate(q)}
                className="rounded-full border border-border bg-surface px-3 py-1 text-[11px] font-medium text-muted-foreground transition-colors hover:border-violet-400/50 hover:bg-accent-soft hover:text-violet-700 dark:hover:text-violet-300"
              >
                {q}
              </button>
            ))}
          </div>

          <form onSubmit={onSubmit} className="flex gap-2">
            <Input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a question grounded in this report…"
              className="flex-1"
            />
            <Button type="submit" disabled={askMutation.isPending || !analysisId}>
              <Send className="h-4 w-4" />
              Ask
            </Button>
          </form>

          {errMsg && <ErrorBanner message={errMsg} />}
        </CardContent>
      </Card>

      {history.length > 0 && (
        <div className="space-y-4">
          {history.map((item, idx) => (
            <Card key={idx}>
              <CardContent className="space-y-3 p-5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-semibold text-foreground">{item.question}</p>
                  <div className="flex items-center gap-1.5">
                    {item.is_demo && <DemoBadge label="DEMO" />}
                    <Badge variant="outline">{item.mode_label}</Badge>
                  </div>
                </div>
                <p className="whitespace-pre-line leading-relaxed text-foreground">{item.answer}</p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {item.citations.map((c, ci) => (
                    <span
                      key={ci}
                      className="rounded-md bg-surface-muted px-2 py-0.5 font-mono text-[10px] text-muted-foreground"
                    >
                      {c}
                    </span>
                  ))}
                </div>
                <p className="rounded-xl border border-violet-500/20 bg-accent-soft/40 p-2.5 text-[11px] text-muted-foreground">
                  {item.uncertainty_note}
                </p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
