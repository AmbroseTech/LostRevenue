"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Globe, Play, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function AuditsListPage() {
  const router = useRouter();
  const [audits, setAudits] = useState<any[]>([]);
  const [url, setUrl] = useState("");
  const [businessModel, setBusinessModel] = useState("saas");
  const [maxPages, setMaxPages] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    apiFetch<{ items: any[] }>("/audits").then((d) => setAudits(d.items || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const startAudit = async (payload: Record<string, any>) => {
    setError(null);
    setLoading(true);
    try {
      const created = await apiFetch("/audits", { method: "POST", body: JSON.stringify(payload) });
      router.push(`/dashboard/audits/${created.id}`);
    } catch (err: any) {
      setError(err.message || "Could not start audit.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Website Audits</h1>
          <p className="text-sm text-slate-500">Launch SSRF-protected inspections and track live audit timelines.</p>
        </div>
        <button
          type="button"
          disabled={loading}
          onClick={() => startAudit({ use_demo: true })}
          className="inline-flex items-center gap-2 rounded-xl border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700 hover:bg-blue-100 dark:border-blue-900 dark:bg-blue-950/50 dark:text-blue-300"
        >
          <Sparkles className="h-4 w-4" />
          Audit Demo Website
        </button>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (url.trim()) startAudit({ url: url.trim(), business_model: businessModel, max_pages: maxPages });
        }}
        className="glass-card grid gap-3 p-5 md:grid-cols-12"
      >
        <input
          type="text"
          required
          placeholder="https://example.com"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-5"
        />
        <select
          value={businessModel}
          onChange={(e) => setBusinessModel(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-3"
        >
          <option value="saas">SaaS</option>
          <option value="ecommerce">E-commerce</option>
          <option value="agency">Agency</option>
          <option value="lead_generation">Lead Generation</option>
          <option value="subscription">Subscription</option>
          <option value="service">Service Business</option>
        </select>
        <select
          value={maxPages}
          onChange={(e) => setMaxPages(Number(e.target.value))}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-2"
        >
          <option value={1}>1 page</option>
          <option value={3}>Up to 3 pages</option>
          <option value={5}>Up to 5 pages</option>
          <option value={10}>Up to 10 pages</option>
        </select>
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50 md:col-span-2"
        >
          <Play className="h-4 w-4" />
          Scan
        </button>
        {error && <p className="text-xs font-medium text-red-600 md:col-span-12">{error}</p>}
      </form>

      <div className="space-y-3">
        {audits.length === 0 ? (
          <div className="glass-card p-8 text-center text-sm text-slate-500">
            No audits yet. Enter a public website URL above or click &ldquo;Audit Demo Website&rdquo;.
          </div>
        ) : (
          audits.map((a) => (
            <Link
              key={a.id}
              href={`/dashboard/audits/${a.id}`}
              className="glass-card flex flex-wrap items-center justify-between gap-4 p-5 transition hover:border-blue-400"
            >
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600/10 text-blue-600">
                  <Globe className="h-5 w-5" />
                </div>
                <div>
                  <div className="font-semibold">{a.website_name || a.domain}</div>
                  <div className="text-xs text-slate-500">
                    {a.target_url} &bull; {new Date(a.created_at).toLocaleString()}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${
                    a.status === "completed"
                      ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                      : a.status === "failed"
                      ? "bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300"
                      : "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300"
                  }`}
                >
                  {a.status}
                </span>
                <div className="text-right">
                  <div className="text-lg font-bold">{a.overall_score != null ? `${a.overall_score}/100` : "—"}</div>
                  <div className="text-[11px] text-slate-500">{a.pages_scanned} page(s)</div>
                </div>
                <ArrowRight className="h-4 w-4 text-slate-400" />
              </div>
            </Link>
          ))
        )}
      </div>
    </div>
  );
}
