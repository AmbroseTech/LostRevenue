"use client";

import React, { useEffect, useState } from "react";
import { Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function MonitoringPage() {
  const [websites, setWebsites] = useState<any[]>([]);
  const [rules, setRules] = useState<any[]>([]);
  const [websiteId, setWebsiteId] = useState("");
  const [frequency, setFrequency] = useState("weekly");
  const [dropThreshold, setDropThreshold] = useState(5);

  const load = () => {
    apiFetch<{ items: any[] }>("/websites").then((d) => {
      setWebsites(d.items || []);
      if (!websiteId && d.items?.length) setWebsiteId(d.items[0].id);
    }).catch(() => {});
    apiFetch<{ items: any[] }>("/monitoring/rules").then((d) => setRules(d.items || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const createRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!websiteId) return;
    await apiFetch("/monitoring/rules", {
      method: "POST",
      body: JSON.stringify({ website_id: websiteId, frequency, alert_on_score_drop: dropThreshold }),
    });
    load();
  };

  const removeRule = async (id: string) => {
    await apiFetch(`/monitoring/rules/${id}`, { method: "DELETE" });
    load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Website Monitoring</h1>
        <p className="text-sm text-slate-500">Schedule recurring audits and receive deduplicated alerts when conversion health drops.</p>
      </div>

      <form onSubmit={createRule} className="glass-card grid gap-3 p-5 md:grid-cols-12">
        <select
          value={websiteId}
          onChange={(e) => setWebsiteId(e.target.value)}
          required
          className="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-4"
        >
          <option value="">Select website</option>
          {websites.map((w) => (
            <option key={w.id} value={w.id}>{w.domain}</option>
          ))}
        </select>
        <select
          value={frequency}
          onChange={(e) => setFrequency(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-3"
        >
          <option value="daily">Daily</option>
          <option value="weekly">Weekly</option>
          <option value="monthly">Monthly</option>
        </select>
        <input
          type="number"
          min={1}
          max={50}
          value={dropThreshold}
          onChange={(e) => setDropThreshold(Number(e.target.value))}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-3"
          placeholder="Alert on drop >= pts"
        />
        <button type="submit" className="rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 md:col-span-2">
          Add Rule
        </button>
      </form>

      <div className="space-y-3">
        {rules.length === 0 ? (
          <div className="glass-card p-6 text-sm text-slate-500">No monitoring rules configured yet.</div>
        ) : (
          rules.map((r) => (
            <div key={r.id} className="glass-card flex items-center justify-between p-4">
              <div>
                <div className="font-semibold">{r.website_domain}</div>
                <div className="text-xs text-slate-500 capitalize">
                  {r.frequency} scan &bull; Alert on score drop &ge; {r.alert_on_score_drop} pts
                </div>
              </div>
              <button
                type="button"
                onClick={() => removeRule(r.id)}
                className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-950"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
