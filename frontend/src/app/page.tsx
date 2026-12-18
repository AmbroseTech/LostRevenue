"use client";

import React from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  BarChart3,
  Building2,
  CheckCircle2,
  FileText,
  Gauge,
  Globe,
  Layers,
  Moon,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Sun,
  Target,
  Zap,
} from "lucide-react";
import { RevenueCalculatorWidget } from "@/components/RevenueCalculatorWidget";
import { useTheme } from "@/components/ThemeProvider";

const PROBLEMS = [
  {
    icon: Target,
    title: "Value Proposition & Messaging",
    desc: "Detects generic headlines, buried benefits, and unclear positioning that cause visitors to bounce.",
  },
  {
    icon: Zap,
    title: "CTA & Conversion Friction",
    desc: "Flags competing buttons, vague labels ('Click here', 'Submit'), and missing above-the-fold actions.",
  },
  {
    icon: ShieldCheck,
    title: "Trust & Pricing Clarity",
    desc: "Checks for missing proof points, hidden billing cadence, unclear plan differentiation, and policy gaps.",
  },
  {
    icon: Smartphone,
    title: "Mobile Usability & Overflow",
    desc: "Inspects viewport configuration, horizontal overflow, form usability, and tap-target friction on mobile.",
  },
  {
    icon: Gauge,
    title: "Technical & Performance Health",
    desc: "Measures load responsiveness, HTTPS enforcement, compression headers, metadata, and broken structure.",
  },
  {
    icon: Layers,
    title: "Forms, Navigation & Accessibility",
    desc: "Counts high-friction form fields, missing labels, navigation overload, and automated accessibility barriers.",
  },
];

const PLANS = [
  {
    name: "Free",
    price: "$0",
    period: "/month",
    desc: "Validate conversion barriers on your own site.",
    features: [
      "Up to 2 websites & 5 audits/month",
      "Conversion Health Score (0–100)",
      "Evidence-backed UX & technical findings",
      "Interactive Revenue Scenario Calculator",
      "PDF & Markdown report export",
    ],
    cta: "Start Free",
    highlight: false,
  },
  {
    name: "Pro",
    price: "$19",
    period: "/month",
    desc: "For SaaS founders, e-commerce teams & marketers.",
    features: [
      "Up to 10 websites & 40 audits/month",
      "Multi-page crawling & full recommendations",
      "Historical score tracking & monitoring",
      "Landing Page Experiment Lab",
      "Competitor side-by-side comparisons",
    ],
    cta: "Choose Pro",
    highlight: true,
  },
  {
    name: "Agency",
    price: "$79",
    period: "/month",
    desc: "Turn conversion audits into client acquisition.",
    features: [
      "Up to 50 client websites & 200 audits/month",
      "Client workspaces & team collaboration",
      "White-label branded prospect reports",
      "Custom agency notes on findings",
      "Public shareable report links & badges",
    ],
    cta: "Choose Agency",
    highlight: false,
  },
  {
    name: "Business",
    price: "$149",
    period: "/month",
    desc: "For high-volume teams & growth departments.",
    features: [
      "Up to 150 websites & 600 audits/month",
      "Up to 50 team members",
      "Advanced CSV/JSON analytics ingestion",
      "Scheduled daily monitoring & alerts",
      "Full REST API access",
    ],
    cta: "Choose Business",
    highlight: false,
  },
];

const FAQS = [
  {
    q: "Does LostRevenue guess how much money my website is losing?",
    a: "No. A website scan alone cannot know your revenue or traffic. LostRevenue strictly separates directly observed technical issues and heuristic UX findings from financial scenarios calculated using numbers you supply.",
  },
  {
    q: "Do I need to pay for third-party AI API keys?",
    a: "No. Core conversion audits, scoring, evidence extraction, and deterministic recommendations run with zero external paid AI keys. Optional local inference via Ollama can be enabled on self-hosted instances.",
  },
  {
    q: "Can agencies share reports with prospective clients?",
    a: "Yes. Every audit can be exported as PDF or Markdown, or published as an opt-in shareable opportunity report link (with optional password protection, expiration, and white-label branding on eligible plans).",
  },
  {
    q: "Is the website scanner safe to run on public sites?",
    a: "Yes. Inspections are passive and non-destructive — the scanner never submits forms, creates accounts, or initiates purchases, and enforces strict SSRF protections against private and internal networks.",
  },
];

export default function LandingPage() {
  const { dark, toggle } = useTheme();

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/85 backdrop-blur dark:border-slate-800/80 dark:bg-slate-950/85">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white shadow-sm">
              <Activity className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight">LostRevenue</span>
          </Link>

          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 dark:text-slate-300 md:flex">
            <a href="#how-it-works" className="hover:text-slate-900 dark:hover:text-white">How It Works</a>
            <a href="#problems" className="hover:text-slate-900 dark:hover:text-white">What We Detect</a>
            <a href="#calculator" className="hover:text-slate-900 dark:hover:text-white">Calculator</a>
            <Link href="/audit/acme-cloud-demo" className="hover:text-slate-900 dark:hover:text-white">Sample Report</Link>
            <a href="#pricing" className="hover:text-slate-900 dark:hover:text-white">Pricing</a>
          </nav>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggle}
              aria-label="Toggle color theme"
              className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link
              href="/login"
              className="hidden rounded-xl px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800 sm:inline-block"
            >
              Sign in
            </Link>
            <Link
              href="/register"
              className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700"
            >
              Analyze your website
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-200/70 bg-gradient-to-b from-white to-slate-50 py-16 dark:border-slate-800/70 dark:from-slate-950 dark:to-slate-900/50 sm:py-24">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-12 lg:px-8">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-3.5 py-1 text-xs font-semibold text-blue-700 dark:border-blue-900 dark:bg-blue-950/60 dark:text-blue-300">
              <Sparkles className="h-3.5 w-3.5" />
              Evidence-Based Website Conversion Intelligence
            </div>
            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-5xl lg:text-[3.35rem] lg:leading-[1.1]">
              Your website might be losing customers. Find out why.
            </h1>
            <p className="mt-5 max-w-2xl text-lg text-slate-600 dark:text-slate-300">
              Discover conversion barriers, understand website friction, and uncover concrete opportunities to improve your customer experience — without invented metrics or black-box guesses.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <Link
                href="/register"
                className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-3.5 text-sm font-semibold text-white shadow-md shadow-blue-600/20 transition hover:bg-blue-700"
              >
                Analyze your website
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-6 py-3.5 text-sm font-semibold text-slate-800 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:bg-slate-800"
              >
                See how it works
              </a>
              <Link
                href="/audit/acme-cloud-demo"
                className="inline-flex items-center gap-1.5 px-3 py-2 text-sm font-semibold text-blue-600 hover:underline dark:text-blue-400"
              >
                View Sample Opportunity Report
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
            <p className="mt-5 text-xs text-slate-500 dark:text-slate-400">
              Stop losing customers. Find the leaks. Fix the experience. &bull; Passive, non-destructive website inspection.
            </p>
          </div>

          {/* Live Audit Preview Card */}
          <div className="lg:col-span-5">
            <div className="glass-card p-6 shadow-xl shadow-slate-200/60 dark:shadow-black/40">
              <div className="flex items-center justify-between border-b border-slate-200 pb-4 dark:border-slate-800">
                <div className="flex items-center gap-2">
                  <Globe className="h-4 w-4 text-blue-600" />
                  <span className="text-sm font-semibold">Live Audit Inspection Pipeline</span>
                </div>
                <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
                  Demo Preview
                </span>
              </div>
              <ul className="mt-4 space-y-3 text-sm">
                {[
                  { label: "Website reachable & SSRF validated", status: "Completed", done: true },
                  { label: "Desktop & mobile viewport inspection", status: "Completed", done: true },
                  { label: "Technical & accessibility checks", status: "Completed", done: true },
                  { label: "Conversion & revenue leak analysis", status: "Completed", done: true },
                  { label: "Prioritized recommendations & report", status: "Ready", done: true },
                ].map((step) => (
                  <li key={step.label} className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5 dark:bg-slate-950/60">
                    <span className="flex items-center gap-2.5 font-medium text-slate-700 dark:text-slate-200">
                      <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                      {step.label}
                    </span>
                    <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">{step.status}</span>
                  </li>
                ))}
              </ul>
              <div className="mt-5 flex items-center justify-between rounded-xl bg-slate-900 p-4 text-white dark:bg-slate-800/80">
                <div>
                  <div className="text-xs text-slate-400">Sample Demo Site</div>
                  <div className="font-semibold">demo.lostrevenue.local</div>
                </div>
                <Link
                  href="/audit/acme-cloud-demo"
                  className="rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-500"
                >
                  Open Full Report
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Honest Methodology */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="glass-card p-8">
          <div className="grid gap-8 lg:grid-cols-3">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-blue-600">Our Core Standard</span>
              <h2 className="mt-2 text-2xl font-bold">Honest conversion intelligence — never fabricated losses.</h2>
            </div>
            <div className="text-sm text-slate-600 dark:text-slate-300">
              <p>
                Most website graders invent alarming dollar losses after a 3-second homepage ping. LostRevenue strictly separates{" "}
                <strong className="text-slate-900 dark:text-white">directly observed technical issues</strong>,{" "}
                <strong className="text-slate-900 dark:text-white">heuristic UX findings</strong>, and{" "}
                <strong className="text-slate-900 dark:text-white">hypothetical financial models</strong> driven by your actual numbers.
              </p>
            </div>
            <div className="space-y-2 text-sm">
              <div className="flex items-center gap-2 font-medium"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Every finding includes observed proof & location</div>
              <div className="flex items-center gap-2 font-medium"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Transparent 5-factor priority scoring</div>
              <div className="flex items-center gap-2 font-medium"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Built-in experiment significance guardrails</div>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="text-center">
          <h2 className="text-3xl font-bold tracking-tight">How LostRevenue Works</h2>
          <p className="mt-2 text-slate-600 dark:text-slate-400">From URL submission to prioritized fixes and measurable experiments.</p>
        </div>
        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {[
            {
              step: "01",
              title: "Inspect Your Live Pages",
              desc: "Enter a public website URL. Our SSRF-hardened scanner renders and inspects headings, CTAs, forms, pricing clarity, trust signals, mobile layout, and technical health.",
            },
            {
              step: "02",
              title: "Prioritize Revenue Leaks",
              desc: "Each issue is backed by concrete evidence, severity, confidence, and implementation effort — ranked transparently so your team fixes what matters first.",
            },
            {
              step: "03",
              title: "Model, Experiment & Share",
              desc: "Pair findings with your own traffic data in the Revenue Calculator, track A/B experiments with statistical guardrails, and export PDF or shareable client reports.",
            },
          ].map((item) => (
            <div key={item.step} className="glass-card p-6">
              <div className="text-xs font-bold uppercase tracking-widest text-blue-600">Step {item.step}</div>
              <h3 className="mt-2 text-lg font-bold">{item.title}</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Problems Detected */}
      <section id="problems" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <h2 className="text-3xl font-bold tracking-tight">What LostRevenue Detects</h2>
          <p className="mt-2 text-slate-600 dark:text-slate-400">
            Independent analyzers evaluate technical health, UX clarity, mobile responsiveness, and conversion friction across your site.
          </p>
        </div>
        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {PROBLEMS.map((p) => {
            const Icon = p.icon;
            return (
              <div key={p.title} className="glass-card p-6">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600/10 text-blue-600 dark:bg-blue-500/15 dark:text-blue-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-bold">{p.title}</h3>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{p.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Interactive Calculator */}
      <section id="calculator" className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <RevenueCalculatorWidget compact />
      </section>

      {/* Agencies & SaaS */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-6 md:grid-cols-2">
          <div className="glass-card p-8">
            <Building2 className="h-7 w-7 text-blue-600" />
            <h3 className="mt-4 text-xl font-bold">Built for Agencies & Consultants</h3>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              Manage multiple client workspaces, add your own strategic recommendations to findings, and send white-label prospect audits that win retainers.
            </p>
            <Link href="/audit/acme-cloud-demo" className="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-blue-600 hover:underline">
              Inspect a sample shareable report <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="glass-card p-8">
            <BarChart3 className="h-7 w-7 text-emerald-600" />
            <h3 className="mt-4 text-xl font-bold">Built for SaaS & E-commerce Teams</h3>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              Compare landing pages against competitors, import CSV/JSON analytics to keep real metrics separate from heuristics, and validate fixes in the Experiment Lab.
            </p>
            <Link href="/register" className="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-emerald-600 hover:underline">
              Create your free workspace <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="text-center">
          <h2 className="text-3xl font-bold tracking-tight">Simple, Transparent Pricing</h2>
          <p className="mt-2 text-slate-600 dark:text-slate-400">Start free and upgrade when you need multi-client workspaces, monitoring, or white-label exports.</p>
        </div>
        <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          {PLANS.map((plan) => (
            <div
              key={plan.name}
              className={`glass-card flex flex-col justify-between p-6 ${
                plan.highlight ? "ring-2 ring-blue-600 dark:ring-blue-500" : ""
              }`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-bold">{plan.name}</h3>
                  {plan.highlight && (
                    <span className="rounded-full bg-blue-600 px-2.5 py-0.5 text-[11px] font-semibold text-white">Popular</span>
                  )}
                </div>
                <div className="mt-3 flex items-baseline gap-1">
                  <span className="text-3xl font-extrabold">{plan.price}</span>
                  <span className="text-sm text-slate-500">{plan.period}</span>
                </div>
                <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">{plan.desc}</p>
                <ul className="mt-5 space-y-2.5 text-sm text-slate-700 dark:text-slate-300">
                  {plan.features.map((f) => (
                    <li key={f} className="flex items-start gap-2">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <Link
                href="/register"
                className={`mt-6 block rounded-xl py-2.5 text-center text-sm font-semibold transition ${
                  plan.highlight
                    ? "bg-blue-600 text-white hover:bg-blue-700"
                    : "border border-slate-300 text-slate-800 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-100 dark:hover:bg-slate-800"
                }`}
              >
                {plan.cta}
              </Link>
            </div>
          ))}
        </div>
      </section>

      {/* FAQ */}
      <section className="mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
        <h2 className="text-center text-2xl font-bold">Frequently Asked Questions</h2>
        <div className="mt-8 space-y-4">
          {FAQS.map((item) => (
            <div key={item.q} className="glass-card p-5">
              <h3 className="font-semibold text-slate-900 dark:text-white">{item.q}</h3>
              <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300">{item.a}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Final CTA */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="rounded-3xl bg-slate-900 px-6 py-12 text-center text-white dark:bg-blue-950/60 sm:px-12">
          <h2 className="text-3xl font-bold tracking-tight">Ready to uncover what is holding back conversions?</h2>
          <p className="mx-auto mt-3 max-w-xl text-sm text-slate-300">
            Run your first evidence-backed conversion audit in minutes or explore our live demonstration opportunity report.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-3.5">
            <Link
              href="/register"
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white hover:bg-blue-500"
            >
              Analyze your website
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/audit/acme-cloud-demo"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800 px-6 py-3 text-sm font-semibold text-white hover:bg-slate-700"
            >
              <FileText className="h-4 w-4" />
              View Sample Report
            </Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 py-8 text-center text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
        &copy; {new Date().getFullYear()} LostRevenue. Stop losing customers. Find the leaks. Fix the experience.
      </footer>
    </div>
  );
}
