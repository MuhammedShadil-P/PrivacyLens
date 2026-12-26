import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Blocks,
  Calculator,
  Camera,
  Eye,
  FileSearch,
  FlaskConical,
  GitCompare,
  KeyRound,
  Link2,
  Lock,
  Navigation,
  ScanSearch,
  Search,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import { DemoBadge } from '@/components/shared/DemoBadge';

const FEATURES = [
  {
    icon: ScanSearch,
    title: 'Permission Intelligence',
    description:
      'Translate Android manifest declarations into plain-language and technical explanations with version notes.',
    phase: 'Live · Phase 3',
  },
  {
    icon: ShieldCheck,
    title: 'Explainable Risk & Purpose Engine',
    description:
      'Deterministic, configurable prioritization heuristics with confidence scores and missing-evidence disclosures.',
    phase: 'Live · Phase 3',
  },
  {
    icon: Blocks,
    title: 'DEX & SDK Detection',
    description:
      'Identify analytics, advertising, attribution, and diagnostic SDKs and sensitive API references.',
    phase: 'Planned · Phase 4',
  },
  {
    icon: Eye,
    title: 'App Identity & Clone Watch',
    description:
      'Compare package identifiers, signing certificates, and developer metadata to surface anomalies.',
    phase: 'Planned · Phase 4',
  },
  {
    icon: GitCompare,
    title: 'Comparison Studio & Timeline',
    description:
      'Compare two apps or historical builds side by side to spot permission and certificate changes.',
    phase: 'Planned · Phase 5',
  },
  {
    icon: FileSearch,
    title: 'Ask PrivacyLens AI & PDF Reports',
    description:
      'Evidence-grounded explanations and printable PDF privacy briefs with guest and saved accounts.',
    phase: 'Planned · Phase 5–6',
  },
];

const SAMPLE_CARDS = [
  {
    icon: Calculator,
    name: 'Simple Calculator',
    note: 'Illustrates an unexpected contacts permission (DEMO)',
  },
  {
    icon: Camera,
    name: 'Photo Editor',
    note: 'Illustrates relevant camera & media access (DEMO)',
  },
  {
    icon: Navigation,
    name: 'Navigation Application',
    note: 'Illustrates GPS & foreground service access (DEMO)',
  },
];

export function LandingPage() {
  return (
    <div className="bg-lavender-radial">
      {/* Hero */}
      <section className="mx-auto max-w-6xl px-4 pb-16 pt-16 text-center sm:px-6 sm:pt-24">
        <div className="inline-flex items-center gap-2 rounded-full border border-violet-500/20 bg-surface/80 px-3.5 py-1.5 text-xs font-medium text-muted-foreground shadow-sm backdrop-blur">
          <Sparkles className="h-3.5 w-3.5 text-accent" />
          <span>Phase 3 Privacy Intelligence Live</span>
          <span className="h-1 w-1 rounded-full bg-border" />
          <span className="text-violet-600 dark:text-violet-300">Android Privacy Intelligence</span>
        </div>

        <h1 className="mx-auto mt-7 max-w-3xl text-4xl font-semibold tracking-tight text-foreground sm:text-6xl sm:leading-[1.08]">
          Know what&apos;s inside{' '}
          <span className="bg-gradient-to-r from-violet-500 via-purple-500 to-indigo-500 bg-clip-text text-transparent">
            your apps.
          </span>
        </h1>

        <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-muted-foreground sm:text-lg">
          Understand Android permissions, explore evidence-based privacy findings, and make
          informed decisions with PrivacyLens — simple on the surface, rigorous underneath.
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-3.5">
          <Link to="/upload">
            <Button size="lg">
              <Upload className="h-4 w-4" />
              Analyze an APK
            </Button>
          </Link>
          <Link to="/permissions">
            <Button variant="outline" size="lg">
              <KeyRound className="h-4 w-4" />
              Permission Library
            </Button>
          </Link>
          <Link to="/reports">
            <Button variant="ghost" size="lg">
              Explore sample reports
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>

        {/* 4 Prominent Analysis Entry Cards (Master Spec) */}
        <div className="mx-auto mt-14 grid max-w-5xl gap-5 text-left sm:grid-cols-2 lg:grid-cols-4">
          <Link to="/upload" className="group">
            <Card className="flex h-full flex-col justify-between p-5 transition-all hover:-translate-y-0.5 hover:border-violet-400/60 hover:shadow-soft">
              <div>
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
                  <Upload className="h-5 w-5" />
                </div>
                <h2 className="mt-4 text-sm font-semibold text-foreground">Upload APK</h2>
                <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
                  Drag-and-drop an Android <code className="font-mono">.apk</code> for isolated
                  static parsing, SHA-256 hashing, and permission intelligence.
                </p>
              </div>
              <span className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-violet-600 dark:text-violet-300">
                Open uploader <ArrowRight className="h-3 w-3 transition-transform group-hover:translate-x-0.5" />
              </span>
            </Card>
          </Link>

          <Link to="/search" className="group">
            <Card className="flex h-full flex-col justify-between p-5 transition-all hover:-translate-y-0.5 hover:border-violet-400/60 hover:shadow-soft">
              <div>
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
                  <Search className="h-5 w-5" />
                </div>
                <h2 className="mt-4 text-sm font-semibold text-foreground">Search by App Name</h2>
                <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
                  Look up indexed apps by name, developer, or Android package identifier (never
                  relying on display name alone).
                </p>
              </div>
              <span className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-violet-600 dark:text-violet-300">
                Search catalog <ArrowRight className="h-3 w-3 transition-transform group-hover:translate-x-0.5" />
              </span>
            </Card>
          </Link>

          <Link to="/search" className="group">
            <Card className="flex h-full flex-col justify-between p-5 transition-all hover:-translate-y-0.5 hover:border-violet-400/60 hover:shadow-soft">
              <div>
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
                  <Link2 className="h-5 w-5" />
                </div>
                <h2 className="mt-4 text-sm font-semibold text-foreground">Google Play URL</h2>
                <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
                  Validate a Play Store link and extract its package ID — with honest guidance that
                  a store URL is not an APK binary.
                </p>
              </div>
              <span className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-violet-600 dark:text-violet-300">
                Inspect URL <ArrowRight className="h-3 w-3 transition-transform group-hover:translate-x-0.5" />
              </span>
            </Card>
          </Link>

          <Link to="/reports" className="group">
            <Card className="flex h-full flex-col justify-between p-5 transition-all hover:-translate-y-0.5 hover:border-violet-400/60 hover:shadow-soft">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
                    <FlaskConical className="h-5 w-5" />
                  </div>
                  <DemoBadge />
                </div>
                <h2 className="mt-4 text-sm font-semibold text-foreground">Sample Reports</h2>
                <ul className="mt-2 space-y-1 text-[11px] text-muted-foreground">
                  {SAMPLE_CARDS.map(({ icon: Icon, name }) => (
                    <li key={name} className="flex items-center gap-1.5">
                      <Icon className="h-3 w-3 text-accent" />
                      <span>{name}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <span className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-violet-600 dark:text-violet-300">
                View samples <ArrowRight className="h-3 w-3 transition-transform group-hover:translate-x-0.5" />
              </span>
            </Card>
          </Link>
        </div>
      </section>

      {/* Sample Highlight Strip */}
      <section className="mx-auto max-w-6xl px-4 pb-12 sm:px-6">
        <div className="rounded-3xl border border-border/80 bg-surface/90 p-6 shadow-glow sm:p-7">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/70 pb-4">
            <div>
              <h2 className="text-sm font-semibold text-foreground">
                Illustrative Purpose-Matching Examples
              </h2>
              <p className="text-xs text-muted-foreground">
                Examples powered by the deterministic Phase 3 rule engine — never proof of malice.
              </p>
            </div>
            <DemoBadge label="DEMO ILLUSTRATION" />
          </div>
          <div className="mt-5 grid gap-4 md:grid-cols-3">
            {SAMPLE_CARDS.map(({ icon: Icon, name, note }) => (
              <div
                key={name}
                className="flex items-start gap-3 rounded-2xl border border-border/70 bg-surface-muted/50 p-4"
              >
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-accent-soft text-accent">
                  <Icon className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-foreground">{name}</p>
                  <p className="mt-0.5 text-xs text-muted-foreground">{note}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="max-w-2xl">
          <Badge variant="accent">Platform Capabilities</Badge>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight text-foreground">
            Complex technology underneath. Simple explanations on the surface.
          </h2>
        </div>

        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, description, phase }) => (
            <Card key={title} className="p-6 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-soft">
              <div className="flex items-center justify-between gap-2">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft text-accent">
                  <Icon className="h-5 w-5" />
                </div>
                <span className="text-[11px] font-medium text-muted-foreground">{phase}</span>
              </div>
              <h3 className="mt-4 text-base font-semibold text-foreground">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{description}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="border-y border-border/70 bg-surface/50 py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
            How PrivacyLens works
          </h2>
          <div className="mt-8 grid gap-6 md:grid-cols-3">
            {[
              {
                num: '01',
                title: 'Safe Intake & Queueing',
                desc: 'Validates extension, size, ZIP integrity, anti-traversal, and SHA-256 before queueing via Celery/Redis.',
              },
              {
                num: '02',
                title: 'Isolated Static Parsing',
                desc: 'A non-root worker (`read_only`, internal network, no DB creds in subprocess) extracts manifest, components, and certificates.',
              },
              {
                num: '03',
                title: 'Explainable Privacy Intelligence',
                desc: 'Matches declared permissions to our catalog and context rules — switching seamlessly between Simple and Advanced views.',
              },
            ].map((step) => (
              <div key={step.num} className="rounded-2xl border border-border/80 bg-surface p-6 shadow-card">
                <span className="font-mono text-xs font-semibold text-accent">{step.num}</span>
                <h3 className="mt-3 text-base font-semibold text-foreground">{step.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{step.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Security */}
      <section id="security" className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="grid gap-8 rounded-3xl border border-violet-500/20 bg-gradient-to-br from-accent-soft/70 via-surface to-surface p-8 shadow-soft md:grid-cols-[1.2fr_1fr] md:p-12">
          <div>
            <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-violet-500/15 text-accent">
              <Lock className="h-5 w-5" />
            </div>
            <h2 className="mt-5 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
              Security-first &amp; evidence-backed.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
              Uploaded APKs are never installed, launched, or executed. Every finding separates
              verified manifest evidence from heuristic interpretation and clearly lists missing
              information.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link to="/upload">
                <Button>Analyze an APK</Button>
              </Link>
              <Link to="/dashboard">
                <Button variant="outline">Open Dashboard</Button>
              </Link>
            </div>
          </div>
          <ul className="space-y-2.5 text-sm text-foreground">
            {[
              'Non-root Celery worker with read-only APK mount and no internet egress.',
              'Deterministic, configurable risk weights (not proof of malice).',
              'Demo records strictly separated from real static APK analyses.',
              'Switch between Simple Mode and Advanced Mode anywhere.',
            ].map((item) => (
              <li
                key={item}
                className="flex items-start gap-2.5 rounded-xl border border-border/70 bg-surface/80 p-3.5"
              >
                <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}
