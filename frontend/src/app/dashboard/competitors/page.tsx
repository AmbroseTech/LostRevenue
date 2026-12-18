"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

export default function CompetitorsPage() {
  const [websites, setWebsites] = useState<any[]>([]);
  const [competitors, setCompetitors] = useState<any[]>([]);
  const [websiteId, setWebsiteId] = useState("");
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [scanningId, setScanningId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    apiFetch<{ items: any[] }>("/websites").then((d) => {
      setWebsites(d.items || []);
      if (!websiteId && d.items?.length) setWebsiteId(d.items[0].id);
    }).catch(() => {});
    apiFetch<{ items: any[] }>("/competitors").then((d) => setCompetitors(d.items || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const addCompetitor = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/competitors", { method: "POST", body: JSON.stringify({ website_id: websiteId, name, url }) });
      setName("");
      setUrl("");
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const scanComp = async (id: string) => {
    setScanningId(id);
    setError(null);
    try {
      await apiFetch(`/competitors/${id}/scan`, { method: "POST" });
      load();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setScanningId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Competitor Comparison</h1>
        <p className="text-sm text-slate-500">Compare public headlines, CTAs, pricing presentation, and trust signals side-by-side.</p>
      </div>

      <form onSubmit={addCompetitor} className="glass-card grid gap-3 p-5 md:grid-cols-12">
        <select
          value={websiteId}
          onChange={(e) => setWebsiteId(e.target.value)}
          required
          className="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-3"
        >
          <option value="">Select your website</option>
          {websites.map((w) => (
            <option key={w.id} value={w.id}>{w.domain}</option>
          ))}
        </select>
        <input
          type="text"
          required
          placeholder="Competitor name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-3"
        />
        <input
          type="text"
          required
          placeholder="https://competitor.com"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-4"
        />
        <button type="submit" className="rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 md:col-span-2">
          Add
        </button>
        {error && <p className="text-xs text-red-600 md:col-span-12">{error}</p>}
      </form>

      <div className="grid gap-4 md:grid-cols-2">
        {competitors.map((c) => (
          <div key={c.id} className="glass-card p-5">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-bold">{c.name}</h3>
                <p className="text-xs text-slate-500">{c.url}</p>
              </div>
              <button
                type="button"
                disabled={scanningId === c.id}
                onClick={() => scanComp(c.id)}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                {scanningId === c.id ? "Scanning..." : "Scan Now"}
              </button>
            </div>
            {c.last_score != null && (
              <div className="mt-4 space-y-1 text-xs text-slate-600 dark:text-slate-300">
                <div><strong>Health Score:</strong> {c.last_score}/100</div>
                {c.comparison_data?.headline && <div><strong>Observed H1:</strong> &ldquo;{c.comparison_data.headline}&rdquo;</div>}
                <div><strong>CTAs Detected:</strong> {c.comparison_data?.cta_count ?? 0}</div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
