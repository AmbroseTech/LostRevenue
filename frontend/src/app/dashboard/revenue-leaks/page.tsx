"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { FindingCard, FindingItem } from "@/components/FindingCard";

export default function RevenueLeaksPage() {
  const [findings, setFindings] = useState<FindingItem[]>([]);
  const [severity, setSeverity] = useState("");
  const [category, setCategory] = useState("");

  useEffect(() => {
    const qs = new URLSearchParams();
    if (severity) qs.set("severity", severity);
    if (category) qs.set("category", category);
    apiFetch<{ items: FindingItem[] }>(`/audits/findings/all?${qs.toString()}`)
      .then((d) => setFindings(d.items || []))
      .catch(() => {});
  }, [severity, category]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Prioritized Revenue Leaks</h1>
          <p className="text-sm text-slate-500">All observed conversion barriers across your audited websites, ranked by priority score.</p>
        </div>
        <div className="flex gap-2.5">
          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="">All Categories</option>
            <option value="conversion_friction">Conversion Friction</option>
            <option value="messaging">Messaging</option>
            <option value="forms">Forms</option>
            <option value="pricing">Pricing</option>
            <option value="trust">Trust</option>
            <option value="mobile">Mobile</option>
            <option value="accessibility">Accessibility</option>
            <option value="technical">Technical</option>
            <option value="performance">Performance</option>
          </select>
        </div>
      </div>

      {findings.length === 0 ? (
        <div className="glass-card p-8 text-center text-sm text-slate-500">
          No findings match the current filter. Run a website audit to populate prioritized findings.
        </div>
      ) : (
        <div className="space-y-4">
          {findings.map((f) => (
            <FindingCard key={f.id} finding={f} />
          ))}
        </div>
      )}
    </div>
  );
}
