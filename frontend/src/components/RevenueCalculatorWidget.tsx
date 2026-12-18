"use client";

import React, { useMemo, useState } from "react";
import { Calculator } from "lucide-react";

interface Props {
  compact?: boolean;
  onSaveScenario?: (payload: {
    name: string;
    business_model: string;
    monthly_visitors: number;
    current_conversion_rate: number;
    average_order_value: number;
    gross_margin_pct?: number;
  }) => Promise<void>;
}

export function RevenueCalculatorWidget({ compact = false, onSaveScenario }: Props) {
  const [businessModel, setBusinessModel] = useState("ecommerce");
  const [visitors, setVisitors] = useState(20000);
  const [convRate, setConvRate] = useState(2.0);
  const [aov, setAov] = useState(50);
  const [margin, setMargin] = useState<string>("");
  const [scenarioName, setScenarioName] = useState("");
  const [saving, setSaving] = useState(false);

  const computed = useMemo(() => {
    const v = Math.max(1, visitors || 0);
    const r = Math.max(0.01, Math.min(100, convRate || 0));
    const val = Math.max(1, aov || 0);
    const baseConv = v * (r / 100);
    const baseRev = baseConv * val;
    const targets = [
      { label: "Conservative (+10% relative)", rate: Number((r * 1.1).toFixed(2)) },
      { label: "Moderate (+25% relative)", rate: Number((r * 1.25).toFixed(2)) },
      { label: "Ambitious (+50% relative)", rate: Number((r * 1.5).toFixed(2)) },
    ];
    return {
      baseConv: Math.round(baseConv),
      baseRev,
      scenarios: targets.map((t) => {
        const projConv = v * (t.rate / 100);
        const projRev = projConv * val;
        const diff = projRev - baseRev;
        return {
          ...t,
          projConv: Math.round(projConv),
          projRev,
          monthlyDiff: diff,
          annualDiff: diff * 12,
        };
      }),
    };
  }, [visitors, convRate, aov]);

  const fmt = (n: number) =>
    new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!onSaveScenario || !scenarioName.trim()) return;
    setSaving(true);
    try {
      await onSaveScenario({
        name: scenarioName.trim(),
        business_model: businessModel,
        monthly_visitors: visitors,
        current_conversion_rate: convRate,
        average_order_value: aov,
        gross_margin_pct: margin ? Number(margin) : undefined,
      });
      setScenarioName("");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="glass-card p-6">
      <div className="mb-5 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600/10 text-blue-600 dark:bg-blue-500/20 dark:text-blue-400">
            <Calculator className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-slate-900 dark:text-white">
              Hypothetical Revenue Scenario Calculator
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Enter your own traffic and conversion numbers to model potential upside.
            </p>
          </div>
        </div>
        <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-[11px] font-medium text-amber-800 dark:border-amber-900 dark:bg-amber-950/50 dark:text-amber-300">
          Hypothetical Model
        </span>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <label className="block text-xs font-medium text-slate-600 dark:text-slate-300">
          Business Model
          <select
            value={businessModel}
            onChange={(e) => setBusinessModel(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          >
            <option value="ecommerce">E-commerce</option>
            <option value="saas">SaaS</option>
            <option value="lead_generation">Lead Generation</option>
            <option value="subscription">Subscription</option>
            <option value="service">Service Business</option>
          </select>
        </label>

        <label className="block text-xs font-medium text-slate-600 dark:text-slate-300">
          Monthly Visitors
          <input
            type="number"
            min={100}
            step={500}
            value={visitors}
            onChange={(e) => setVisitors(Number(e.target.value))}
            className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          />
        </label>

        <label className="block text-xs font-medium text-slate-600 dark:text-slate-300">
          Current Conversion Rate (%)
          <input
            type="number"
            min={0.1}
            max={100}
            step={0.1}
            value={convRate}
            onChange={(e) => setConvRate(Number(e.target.value))}
            className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          />
        </label>

        <label className="block text-xs font-medium text-slate-600 dark:text-slate-300">
          Avg. Order / Customer Value ($)
          <input
            type="number"
            min={1}
            step={5}
            value={aov}
            onChange={(e) => setAov(Number(e.target.value))}
            className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          />
        </label>
      </div>

      <div className="mt-5 rounded-xl bg-slate-900 p-4 text-white dark:bg-slate-950">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-xs uppercase tracking-wider text-slate-400">Current Baseline (User-Supplied)</div>
            <div className="mt-1 text-2xl font-bold">{fmt(computed.baseRev)} / mo</div>
          </div>
          <div className="text-right text-sm text-slate-300">
            <div>{computed.baseConv.toLocaleString()} estimated conversions/mo</div>
            <div className="text-xs text-slate-400">{fmt(computed.baseRev * 12)} annualized baseline</div>
          </div>
        </div>
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-3">
        {computed.scenarios.map((s) => (
          <div
            key={s.label}
            className="rounded-xl border border-slate-200 bg-slate-50/80 p-4 dark:border-slate-800 dark:bg-slate-900/60"
          >
            <div className="text-xs font-semibold text-slate-500 dark:text-slate-400">{s.label}</div>
            <div className="mt-1 text-sm text-slate-700 dark:text-slate-300">
              If conversion rate reaches <strong>{s.rate}%</strong>
            </div>
            <div className="mt-2 text-xl font-bold text-emerald-600 dark:text-emerald-400">
              +{fmt(s.monthlyDiff)}/mo
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400">
              +{fmt(s.annualDiff)}/yr ({s.projConv.toLocaleString()} conversions/mo)
            </div>
          </div>
        ))}
      </div>

      {!compact && onSaveScenario && (
        <form onSubmit={handleSave} className="mt-5 flex flex-wrap items-end gap-3 border-t border-slate-200 pt-4 dark:border-slate-800">
          <label className="flex-1 min-w-[200px] text-xs font-medium text-slate-600 dark:text-slate-300">
            Save Scenario Name
            <input
              type="text"
              required
              placeholder="e.g., Q1 Checkout Optimization Model"
              value={scenarioName}
              onChange={(e) => setScenarioName(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
            />
          </label>
          <label className="w-36 text-xs font-medium text-slate-600 dark:text-slate-300">
            Gross Margin % (opt)
            <input
              type="number"
              min={1}
              max={100}
              placeholder="e.g. 60"
              value={margin}
              onChange={(e) => setMargin(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
            />
          </label>
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-blue-600 px-5 py-2 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50"
          >
            {saving ? "Saving..." : "Save Scenario"}
          </button>
        </form>
      )}

      <p className="mt-4 text-[11px] text-slate-500 dark:text-slate-400">
        Disclaimer: All projected differences are hypothetical scenarios derived strictly from your supplied numbers, not guaranteed outcomes.
      </p>
    </div>
  );
}
