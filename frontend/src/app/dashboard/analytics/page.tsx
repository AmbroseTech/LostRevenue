"use client";

import React, { useEffect, useState } from "react";
import { Upload } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function AnalyticsPage() {
  const [data, setData] = useState<any>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    apiFetch("/analytics").then(setData).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setStatus(null);
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await apiFetch("/analytics/import", { method: "POST", body: form });
      setStatus(`Imported ${res.row_count} analytics rows.`);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Analytics Ingestion</h1>
        <p className="text-sm text-slate-500">
          Import observed traffic and revenue via CSV or JSON. Observed analytics stay strictly separate from heuristic scan findings.
        </p>
      </div>

      <div className="glass-card p-6">
        <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 p-8 text-center transition hover:border-blue-500 dark:border-slate-700">
          <Upload className="h-8 w-8 text-blue-600" />
          <span className="mt-2 text-sm font-semibold">Upload CSV or JSON Analytics</span>
          <span className="mt-1 text-xs text-slate-500">Required columns: sessions, conversions, revenue (optional: period_label, page_path, traffic_source, device_category)</span>
          <input type="file" accept=".csv,.json" onChange={handleUpload} className="hidden" />
        </label>
        {status && <p className="mt-3 text-xs font-semibold text-emerald-600">{status}</p>}
        {error && <p className="mt-3 text-xs font-semibold text-red-600">{error}</p>}
      </div>

      <div className="grid gap-4 sm:grid-cols-4">
        <div className="glass-card p-5">
          <div className="text-xs text-slate-500">Observed Sessions</div>
          <div className="mt-1 text-2xl font-bold">{(data?.summary?.total_sessions || 0).toLocaleString()}</div>
        </div>
        <div className="glass-card p-5">
          <div className="text-xs text-slate-500">Observed Conversions</div>
          <div className="mt-1 text-2xl font-bold">{(data?.summary?.total_conversions || 0).toLocaleString()}</div>
        </div>
        <div className="glass-card p-5">
          <div className="text-xs text-slate-500">Observed Conversion Rate</div>
          <div className="mt-1 text-2xl font-bold">{data?.summary?.conversion_rate_pct ?? 0}%</div>
        </div>
        <div className="glass-card p-5">
          <div className="text-xs text-slate-500">Observed Revenue</div>
          <div className="mt-1 text-2xl font-bold">${Number(data?.summary?.total_revenue_usd || 0).toLocaleString()}</div>
        </div>
      </div>
    </div>
  );
}
