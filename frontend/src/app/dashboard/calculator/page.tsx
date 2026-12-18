"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { RevenueCalculatorWidget } from "@/components/RevenueCalculatorWidget";

export default function CalculatorPage() {
  const [scenarios, setScenarios] = useState<any[]>([]);

  const load = () => {
    apiFetch<{ items: any[] }>("/revenue/scenarios").then((d) => setScenarios(d.items || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleSave = async (payload: any) => {
    await apiFetch("/revenue/scenarios", { method: "POST", body: JSON.stringify(payload) });
    load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Revenue Scenario Calculator</h1>
        <p className="text-sm text-slate-500">Model hypothetical conversion improvements using your own verified traffic and revenue numbers.</p>
      </div>

      <RevenueCalculatorWidget onSaveScenario={handleSave} />

      <div className="space-y-3">
        <h2 className="text-base font-bold">Saved Financial Scenarios</h2>
        {scenarios.length === 0 ? (
          <div className="glass-card p-6 text-sm text-slate-500">No saved scenarios yet. Enter your assumptions above and save a model.</div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {scenarios.map((s) => (
              <div key={s.id} className="glass-card p-5">
                <div className="flex items-center justify-between">
                  <h3 className="font-semibold">{s.name}</h3>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs capitalize dark:bg-slate-800">{s.business_model}</span>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {s.monthly_visitors.toLocaleString()} visitors/mo &bull; {s.current_conversion_rate}% CR &bull; ${s.average_order_value} AOV
                </p>
                <div className="mt-3 text-sm font-semibold text-emerald-600 dark:text-emerald-400">
                  Baseline: ${Number(s.baseline?.estimated_monthly_revenue_usd || 0).toLocaleString()}/mo
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
