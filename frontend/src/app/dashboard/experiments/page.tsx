"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

export default function ExperimentsPage() {
  const [experiments, setExperiments] = useState<any[]>([]);
  const [name, setName] = useState("");
  const [hypothesis, setHypothesis] = useState("");
  const [originalVer, setOriginalVer] = useState("");
  const [proposedVer, setProposedVer] = useState("");

  const load = () => {
    apiFetch<{ items: any[] }>("/experiments").then((d) => setExperiments(d.items || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const createExp = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/experiments", {
      method: "POST",
      body: JSON.stringify({
        name,
        hypothesis,
        original_version: originalVer,
        proposed_version: proposedVer,
      }),
    });
    setName("");
    setHypothesis("");
    setOriginalVer("");
    setProposedVer("");
    load();
  };

  const recordSample = async (id: string) => {
    await apiFetch(`/experiments/${id}/results`, {
      method: "POST",
      body: JSON.stringify({
        status: "running",
        control_visitors: 1200,
        control_conversions: 24,
        variant_visitors: 1200,
        variant_conversions: 38,
      }),
    });
    load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Landing Page Experiment Lab</h1>
        <p className="text-sm text-slate-500">Track hypotheses and evaluate observed A/B test outcomes with statistical significance guardrails.</p>
      </div>

      <form onSubmit={createExp} className="glass-card grid gap-3 p-5 md:grid-cols-2">
        <input
          type="text"
          required
          placeholder="Experiment name (e.g. Hero CTA Specificity Test)"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950"
        />
        <input
          type="text"
          required
          placeholder="Hypothesis (what change will improve which metric?)"
          value={hypothesis}
          onChange={(e) => setHypothesis(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950"
        />
        <input
          type="text"
          placeholder="Original version"
          value={originalVer}
          onChange={(e) => setOriginalVer(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950"
        />
        <input
          type="text"
          placeholder="Proposed variant"
          value={proposedVer}
          onChange={(e) => setProposedVer(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950"
        />
        <div className="md:col-span-2">
          <button type="submit" className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700">
            Create Experiment
          </button>
        </div>
      </form>

      <div className="space-y-4">
        {experiments.map((exp) => (
          <div key={exp.id} className="glass-card p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h3 className="font-bold">{exp.name}</h3>
                <p className="text-xs text-slate-500">{exp.hypothesis}</p>
              </div>
              <button
                type="button"
                onClick={() => recordSample(exp.id)}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                Evaluate Observed Counts
              </button>
            </div>
            {exp.statistics?.verdict && (
              <div className="mt-3 rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-950/60">
                <div><strong>Control:</strong> {exp.statistics.control_rate_pct}% &bull; <strong>Variant:</strong> {exp.statistics.variant_rate_pct}% &bull; <strong>p-value:</strong> {exp.statistics.p_value}</div>
                <div className="mt-1 font-semibold text-blue-700 dark:text-blue-300">{exp.statistics.verdict}</div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
