import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Blocks,
  Eye,
  FileSearch,
  GitCompare,
  Lock,
  ScanSearch,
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
      'Translate cryptic Android manifest declarations into clear, plain-language explanations without fear-mongering.',
    phase: 'Planned · Phase 2',
  },
  {
    icon: Blocks,
    title: 'SDK & Tracker Visibility',
    description:
      'Identify analytics, advertising, attribution, and diagnostic SDKs bundled inside an Android package.',
    phase: 'Planned · Phase 2',
  },
  {
    icon: ShieldCheck,
    title: 'Explainable Risk Signals',
    description:
      'Understand why specific permission combinations merit review — because permissions alone never prove malice.',
    phase: 'Planned · Phase 3',
  },
  {
    icon: GitCompare,
    title: 'Version Timelines',
    description:
      'Compare historical releases to see when new permissions or third-party SDKs appear over time.',
    phase: 'Planned · Phase 3',
  },
  {
    icon: Eye,
    title: 'Identity & Clone Indicators',
    description:
      'Surface signing certificate and package-naming anomalies that help spot look-alike distributions.',
    phase: 'Planned · Phase 4',
  },
  {
    icon: FileSearch,
    title: 'AI Explanations & PDF Reports',
    description:
      'Turn structured technical findings into accessible summaries and shareable privacy briefs.',
    phase: 'Planned · Phase 4',
  },
];

const STEPS = [
  {
    number: '01',
    title: 'Provide an APK safely',
    description:
      'Upload an Android .apk file through our validated intake pipeline. Binaries are checked, hashed with SHA-256, and never executed.',
  },
  {
    number: '02',
    title: 'Static inspection (Phase 2)',
    description:
      'Isolated, resource-limited workers will inspect manifests, declared permissions, and SDK signatures without network access.',
  },
  {
    number: '03',
    title: 'Calm, explainable reports',
    description:
      'Review plain-language privacy briefs that separate facts from assumptions — explore our DEMO reports today.',
  },
];

export function LandingPage() {
  return (
    <div className="bg-lavender-radial">
      {/* Hero */}
      <section className="mx-auto max-w-6xl px-4 pb-20 pt-20 text-center sm:px-6 sm:pt-28">
        <div className="inline-flex items-center gap-2 rounded-full border border-violet-500/20 bg-surface/80 px-3.5 py-1.5 text-xs font-medium text-muted-foreground shadow-sm backdrop-blur">
          <Sparkles className="h-3.5 w-3.5 text-accent" />
          <span>Phase 2 Static Analyzer Live</span>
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
          PrivacyLens brings calm, transparent privacy intelligence to Android applications —
          helping you understand declared permissions, embedded SDKs, and privacy signals before
          you trust an app.
        </p>

        <div className="mt-9 flex flex-wrap items-center justify-center gap-3.5">
          <Link to="/upload">
            <Button size="lg">
              <Upload className="h-4 w-4" />
              Upload an APK
            </Button>
          </Link>
          <Link to="/dashboard">
            <Button variant="outline" size="lg">
              Explore Dashboard
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>

        {/* Hero Preview Card */}
        <div className="mx-auto mt-16 max-w-4xl rounded-3xl border border-border/80 bg-surface/90 p-5 text-left shadow-glow backdrop-blur sm:p-7">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/70 pb-4">
            <div className="flex items-center gap-2.5">
              <span className="h-2.5 w-2.5 rounded-full bg-violet-400" />
              <span className="text-sm font-semibold text-foreground">
                Sample Privacy Brief Preview
              </span>
            </div>
            <DemoBadge label="DEMO ILLUSTRATION" />
          </div>

          <div className="mt-5 grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-border/70 bg-surface-muted/60 p-4">
              <p className="text-xs font-medium text-muted-foreground">Example App</p>
              <p className="mt-1 text-base font-semibold text-foreground">WeatherFlow Demo</p>
              <p className="mt-0.5 font-mono text-[11px] text-muted-foreground">
                com.demo.weatherflow
              </p>
            </div>
            <div className="rounded-2xl border border-border/70 bg-surface-muted/60 p-4">
              <p className="text-xs font-medium text-muted-foreground">Declared Permissions</p>
              <p className="mt-1 text-2xl font-semibold text-foreground">5</p>
              <p className="mt-0.5 text-[11px] text-muted-foreground">
                3 sensitive declarations (DEMO)
              </p>
            </div>
            <div className="rounded-2xl border border-border/70 bg-surface-muted/60 p-4">
              <p className="text-xs font-medium text-muted-foreground">Bundled SDKs</p>
              <p className="mt-1 text-2xl font-semibold text-foreground">2</p>
              <p className="mt-0.5 text-[11px] text-muted-foreground">
                Analytics &amp; advertising (DEMO)
              </p>
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
            <span>
              Phase 1 stores validated uploads safely. Full static APK analysis starts in Phase 2.
            </span>
            <Link
              to="/reports"
              className="inline-flex items-center gap-1 font-medium text-violet-600 hover:underline dark:text-violet-300"
            >
              View sample reports
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <div className="max-w-2xl">
          <Badge variant="accent">Product Roadmap</Badge>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight text-foreground">
            Built for clarity, not alarmism.
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
            Every module in PrivacyLens is designed to explain evidence honestly. The modular
            foundation is live today, ready for each analytical capability below.
          </p>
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
      <section id="how-it-works" className="border-y border-border/70 bg-surface/50 py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="max-w-2xl">
            <Badge variant="outline">How it works</Badge>
            <h2 className="mt-3 text-3xl font-semibold tracking-tight text-foreground">
              Simple intake. Serious engineering.
            </h2>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {STEPS.map((step) => (
              <div
                key={step.number}
                className="rounded-2xl border border-border/80 bg-surface p-6 shadow-card"
              >
                <span className="font-mono text-xs font-semibold text-accent">{step.number}</span>
                <h3 className="mt-3 text-base font-semibold text-foreground">{step.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                  {step.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Security */}
      <section id="security" className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <div className="grid gap-8 rounded-3xl border border-violet-500/20 bg-gradient-to-br from-accent-soft/70 via-surface to-surface p-8 shadow-soft md:grid-cols-[1.2fr_1fr] md:p-12">
          <div>
            <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-violet-500/15 text-accent">
              <Lock className="h-5 w-5" />
            </div>
            <h2 className="mt-5 text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
              Security-first by architecture.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
              Untrusted Android binaries deserve strict boundaries. Phase 1 already enforces safe
              filename sanitization, path traversal blocking, extension checks, ZIP/APK magic
              header verification, upload size limits, and streaming SHA-256 hashing.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link to="/upload">
                <Button>Try Safe APK Intake</Button>
              </Link>
              <Link to="/search">
                <Button variant="outline">Search Demo Apps</Button>
              </Link>
            </div>
          </div>

          <ul className="space-y-3 text-sm text-foreground">
            {[
              'Uploaded APKs are never executed or installed.',
              'Stored outside web roots using random UUID filenames.',
              'Real Phase 2 parsers will run in isolated, restricted workers.',
              'Sample records are explicitly labeled DEMO — never disguised as live scans.',
              'Permissions lists alone are never presented as proof of malice.',
            ].map((item) => (
              <li
                key={item}
                className="flex items-start gap-2.5 rounded-xl border border-border/70 bg-surface/80 p-3.5"
              >
                <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
                <span className="leading-snug">{item}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}
