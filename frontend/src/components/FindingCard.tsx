"use client";

import React from "react";
import { AlertTriangle, CheckCircle2, Info, MapPin, ShieldAlert, Wrench } from "lucide-react";

export interface FindingItem {
  id: string;
  affected_page: string;
  location: string;
  category: string;
  finding_type: string;
  title: string;
  description: string;
  evidence: string;
  why_it_matters: string;
  affected_visitors: string;
  disrupted_action: string;
  recommended_fix: string;
  how_to_verify?: string;
  severity: string;
  confidence: string;
  implementation_difficulty: string;
  priority_score: number;
  suggested_priority: string;
  agency_note?: string | null;
}

const SEVERITY_STYLES: Record<string, string> = {
  critical: "bg-red-100 text-red-800 border-red-200 dark:bg-red-950/60 dark:text-red-300 dark:border-red-900",
  high: "bg-amber-100 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-900",
  medium: "bg-blue-100 text-blue-800 border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-900",
  low: "bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700",
  informational: "bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700",
};

export function FindingCard({ finding }: { finding: FindingItem }) {
  const sevStyle = SEVERITY_STYLES[finding.severity] || SEVERITY_STYLES.medium;

  return (
    <article className="glass-card p-5 transition hover:border-blue-300 dark:hover:border-blue-800">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase ${sevStyle}`}>
              {finding.severity === "critical" ? <ShieldAlert className="h-3.5 w-3.5" /> : <AlertTriangle className="h-3.5 w-3.5" />}
              {finding.severity}
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              {finding.category.replace(/_/g, " ")}
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              Confidence: <strong className="capitalize">{finding.confidence}</strong>
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              {finding.finding_type === "observed_technical" ? "Observed technical" : finding.finding_type === "accessibility" ? "Automated accessibility" : "Heuristic UX"}
            </span>
          </div>
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">{finding.title}</h3>
        </div>
        <div className="text-right">
          <span className="text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">Priority</span>
          <div className="text-lg font-bold text-slate-900 dark:text-white">{finding.priority_score}/100</div>
        </div>
      </div>

      <div className="mt-4 grid gap-3 text-sm md:grid-cols-2">
        <div className="rounded-xl bg-slate-50 p-3.5 dark:bg-slate-950/60">
          <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Info className="h-3.5 w-3.5 text-blue-600" />
            Observed Evidence
          </div>
          <p className="text-slate-700 dark:text-slate-300">{finding.evidence}</p>
          <div className="mt-2 flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
            <MapPin className="h-3.5 w-3.5" />
            <span>{finding.location}</span>
            <span>&bull;</span>
            <span className="truncate">{finding.affected_page}</span>
          </div>
        </div>

        <div className="rounded-xl bg-emerald-50/70 p-3.5 dark:bg-emerald-950/25">
          <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-emerald-700 dark:text-emerald-400">
            <Wrench className="h-3.5 w-3.5" />
            Recommended Fix ({finding.implementation_difficulty} effort)
          </div>
          <p className="text-slate-800 dark:text-slate-200">{finding.recommended_fix}</p>
          {finding.how_to_verify && (
            <div className="mt-2 flex items-start gap-1.5 text-xs text-emerald-800/80 dark:text-emerald-300/80">
              <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <span>Verify: {finding.how_to_verify}</span>
            </div>
          )}
        </div>
      </div>

      <p className="mt-3 text-xs text-slate-600 dark:text-slate-400">
        <strong className="text-slate-800 dark:text-slate-200">Why it matters:</strong> {finding.why_it_matters}
      </p>
    </article>
  );
}
