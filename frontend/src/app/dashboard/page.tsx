"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowRight,
  Globe,
  Play,
  ShieldAlert,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { apiFetch } from "@/lib/api";

interface OverviewData {
  websites_monitored: number;
  total_scans: number;
  completed_scans: number;
  average_conversion_score: number | null;
  critical_findings: number;
  high_priority_findings: number;
  score_trend: { date: string; score: number; domain: string }[];
  recent_audits: any[];
  top_findings: any[];
}

export default function DashboardOverviewPage() {
  const router = useRouter();
  const [data, setData] = useState<OverviewData | null>(null);
  const [url, setUrl] = useState("");
  const [businessModel, setBusinessModel] = useState("saas");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    apiFetch<OverviewData>("/audits/overview").then(setData).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const runAudit = async (payload: Record<string, any>) => {
    setError(null);
    setSubmitting(true);
    try {
      const created = await apiFetch("/audits", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      router.push(`/dashboard/audits/${created.id}`);
    } catch (err: any) {
      setError(err.message || "Failed to start audit.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleQuickAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    await runAudit({ url: url.trim(), business_model: businessModel, max_pages: 3 });
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Conversion Intelligence Overview</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Real audit telemetry across your monitored websites — never hardcoded statistics.
          </p>
        </div>
        <button
          type="button"
          disabled={submitting}
          onClick={() => runAudit({ use_demo: true })}
          className="inline-flex items-center gap-2 rounded-xl border border-blue-200 bg-blue-50 px-4 py-2.5 text-sm font-semibold text-blue-700 hover:bg-blue-100 dark:border-blue-900 dark:bg-blue-950/60 dark:text-blue-300"
        >
          <Sparkles className="h-4 w-4" />
          Run Instant Demo Website Audit
        </button>
      </div>

      {/* Quick Analyze Bar */}
      <form onSubmit={handleQuickAnalyze} className="glass-card p-5">
        <div className="mb-3 text-sm font-semibold">Analyze a Website</div>
        <div className="flex flex-wrap gap-3">
          <input
            type="text"
            required
            placeholder="https://yourwebsite.com"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="min-w-[240px] flex-1 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950"
          />
          <select
            value={businessModel}
            onChange={(e) => setBusinessModel(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950"
          >
            <option value="saas">SaaS</option>
            <option value="ecommerce">E-commerce</option>
            <option value="agency">Agency</option>
            <option value="lead_generation">Lead Generation</option>
            <option value="service">Service Business</option>
          </select>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {submitting ? "Starting..." : "Start Audit"}
          </button>
        </div>
        {error && <p className="mt-2.5 text-xs font-medium text-red-600">{error}</p>}
      </form>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="glass-card p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Websites Monitored</span>
            <Globe className="h-4 w-4 text-blue-600" />
          </div>
          <div className="mt-2 text-3xl font-bold">{data?.websites_monitored ?? 0}</div>
        </div>
        <div className="glass-card p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Avg. Health Score</span>
            <TrendingUp className="h-4 w-4 text-emerald-600" />
          </div>
          <div className="mt-2 text-3xl font-bold">
            {data?.average_conversion_score != null ? `${data.average_conversion_score}/100` : "—"}
          </div>
        </div>
        <div className="glass-card p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Critical Findings</span>
            <ShieldAlert className="h-4 w-4 text-red-600" />
          </div>
          <div className="mt-2 text-3xl font-bold text-red-600">{data?.critical_findings ?? 0}</div>
        </div>
        <div className="glass-card p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>High-Priority Leaks</span>
            <AlertTriangle className="h-4 w-4 text-amber-500" />
          </div>
          <div className="mt-2 text-3xl font-bold text-amber-600">{data?.high_priority_findings ?? 0}</div>
        </div>
      </div>

      {/* Empty state or Charts & Lists */}
      {data && data.total_scans === 0 ? (
        <div className="glass-card p-10 text-center">
          <Globe className="mx-auto h-10 w-10 text-blue-600" />
          <h2 className="mt-3 text-lg font-bold">No website audits yet</h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">
            Enter a public URL above or click &ldquo;Run Instant Demo Website Audit&rdquo; to see a live evidence-backed conversion report.
          </p>
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="glass-card p-6 lg:col-span-7">
            <h2 className="text-base font-bold">Conversion Health Score Trend</h2>
            <div className="mt-4 h-64">
              {data && data.score_trend.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.score_trend}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                    <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="score" stroke="#2563eb" strokeWidth={2.5} dot={{ r: 4 }} />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-full items-center justify-center text-sm text-slate-400">
                  Complete an audit to populate trend history.
                </div>
              )}
            </div>
          </div>

          <div className="glass-card p-6 lg:col-span-5">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold">Recent Audits</h2>
              <Link href="/dashboard/audits" className="text-xs font-semibold text-blue-600 hover:underline">
                View all
              </Link>
            </div>
            <div className="mt-4 space-y-3">
              {(data?.recent_audits || []).map((a) => (
                <Link
                  key={a.id}
                  href={`/dashboard/audits/${a.id}`}
                  className="flex items-center justify-between rounded-xl border border-slate-200 p-3 hover:border-blue-400 dark:border-slate-800"
                >
                  <div className="min-w-0">
                    <div className="truncate text-sm font-semibold">{a.domain || a.target_url}</div>
                    <div className="text-xs capitalize text-slate-500">{a.status} &bull; {a.pages_scanned} page(s)</div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold">
                      {a.overall_score != null ? `${a.overall_score}/100` : "—"}
                    </span>
                    <ArrowRight className="h-4 w-4 text-slate-400" />
                  </div>
                </Link>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
