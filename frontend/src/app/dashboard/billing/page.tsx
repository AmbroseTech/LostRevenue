"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, CreditCard, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function BillingPage() {
  const [plans, setPlans] = useState<any[]>([]);
  const [billing, setBilling] = useState<any>(null);
  const [busyPlan, setBusyPlan] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    apiFetch<{ items: any[] }>("/billing/plans", { auth: false }).then((d) => setPlans(d.items || [])).catch(() => {});
    apiFetch("/billing/subscription").then(setBilling).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleSelectPlan = async (planCode: string) => {
    setBusyPlan(planCode);
    setError(null);
    setNotice(null);
    try {
      const res = await apiFetch("/billing/checkout", {
        method: "POST",
        body: JSON.stringify({ plan_code: planCode }),
      });
      if (res.checkout_url) {
        window.location.href = res.checkout_url;
        return;
      }
      setNotice(res.message || `Subscription updated to ${planCode.toUpperCase()}.`);
      load();
    } catch (err: any) {
      setError(err.message || "Unable to process subscription change.");
    } finally {
      setBusyPlan(null);
    }
  };

  const currentPlan = billing?.subscription?.plan_code || "free";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Subscription &amp; Billing</h1>
        <p className="text-sm text-slate-500">Manage your plan, monthly audit allowances, and billing history.</p>
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/60 dark:text-emerald-200">
          {notice}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/60 dark:text-red-300">
          {error}
        </div>
      )}

      {/* Current Plan & Usage */}
      <div className="glass-card flex flex-wrap items-center justify-between gap-6 p-6">
        <div className="flex items-center gap-3.5">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-600/10 text-blue-600">
            <CreditCard className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">Current Plan</div>
            <div className="text-xl font-bold capitalize">
              {billing?.subscription?.plan_name || "Free"} &bull; ${billing?.subscription?.price_monthly_usd ?? 0}/mo
            </div>
          </div>
        </div>
        <div className="text-sm">
          <div className="font-medium text-slate-700 dark:text-slate-300">
            Monthly Audits Used: <strong>{billing?.usage?.audits_used ?? 0}</strong> / {billing?.usage?.audits_limit ?? 5}
          </div>
          <div className="mt-1 flex items-center gap-1.5 text-xs text-slate-500">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" />
            Encrypted checkout &amp; automatic subscription reconciliation
          </div>
        </div>
      </div>

      {/* Plans Grid */}
      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
        {plans.map((p) => {
          const isCurrent = p.code === currentPlan;
          return (
            <div
              key={p.code}
              className={`glass-card flex flex-col justify-between p-5 ${isCurrent ? "ring-2 ring-blue-600" : ""}`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <h3 className="font-bold">{p.name}</h3>
                  {isCurrent && (
                    <span className="rounded-full bg-blue-100 px-2.5 py-0.5 text-[11px] font-semibold text-blue-700 dark:bg-blue-950 dark:text-blue-300">
                      Active
                    </span>
                  )}
                </div>
                <div className="mt-2 text-2xl font-extrabold">
                  ${p.price_monthly_usd}
                  <span className="text-xs font-normal text-slate-500">/mo</span>
                </div>
                <ul className="mt-4 space-y-2 text-xs text-slate-600 dark:text-slate-300">
                  {(p.features || []).map((f: string) => (
                    <li key={f} className="flex items-start gap-2">
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <button
                type="button"
                disabled={isCurrent || busyPlan === p.code}
                onClick={() => handleSelectPlan(p.code)}
                className={`mt-5 w-full rounded-xl py-2 text-xs font-semibold transition ${
                  isCurrent
                    ? "bg-slate-100 text-slate-400 dark:bg-slate-800"
                    : "bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50"
                }`}
              >
                {isCurrent ? "Current Plan" : busyPlan === p.code ? "Processing..." : `Switch to ${p.name}`}
              </button>
            </div>
          );
        })}
      </div>

      {/* Billing History */}
      <div className="glass-card p-6">
        <h2 className="text-base font-bold">Billing History</h2>
        {(billing?.history || []).length === 0 ? (
          <p className="mt-3 text-xs text-slate-500">No transactions recorded yet.</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                <tr>
                  <th className="py-2">Reference</th>
                  <th className="py-2">Plan</th>
                  <th className="py-2">Amount</th>
                  <th className="py-2">Status</th>
                  <th className="py-2">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(billing?.history || []).map((tx: any) => (
                  <tr key={tx.id}>
                    <td className="py-2.5 font-mono">{tx.reference}</td>
                    <td className="py-2.5 capitalize">{tx.plan_code}</td>
                    <td className="py-2.5">${tx.amount_usd} {tx.currency}</td>
                    <td className="py-2.5 capitalize">
                      {tx.status} {tx.is_development ? "(Dev mode)" : ""}
                    </td>
                    <td className="py-2.5">{new Date(tx.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
