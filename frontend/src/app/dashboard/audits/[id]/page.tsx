"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  CheckCircle2,
  Clock,
  Download,
  ExternalLink,
  Loader2,
  Share2,
  XCircle,
} from "lucide-react";
import { apiFetch, getAccessToken, getApiBase } from "@/lib/api";
import { FindingCard, FindingItem } from "@/components/FindingCard";
import { ScoreRing } from "@/components/ScoreRing";

export default function AuditDetailPage() {
  const params = useParams<{ id: string }>();
  const auditId = params?.id;
  const [audit, setAudit] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [publishing, setPublishing] = useState(false);
  const [publishedSlug, setPublishedSlug] = useState<string | null>(null);

  useEffect(() => {
    if (!auditId) return;
    let active = true;

    const fetchAudit = async () => {
      try {
        const d = await apiFetch(`/audits/${auditId}`);
        if (!active) return;
        setAudit(d);
        if (d.status === "queued" || d.status === "running") {
          setTimeout(fetchAudit, 1200);
        }
      } catch (err: any) {
        if (active) setError(err.message || "Unable to load audit.");
      }
    };
    fetchAudit();
    return () => {
      active = false;
    };
  }, [auditId]);

  const publishPublicReport = async () => {
    if (!audit) return;
    setPublishing(true);
    try {
      const rep = await apiFetch("/reports", {
        method: "POST",
        body: JSON.stringify({
          scan_job_id: audit.id,
          is_public: true,
          title: `Conversion Opportunity Report — ${audit.domain}`,
        }),
      });
      setPublishedSlug(rep.slug);
    } finally {
      setPublishing(false);
    }
  };

  const downloadExport = async (fmt: "pdf" | "markdown") => {
    if (!audit) return;
    const rep = await apiFetch("/reports", {
      method: "POST",
      body: JSON.stringify({
        scan_job_id: audit.id,
        is_public: false,
        title: `Conversion Opportunity Report — ${audit.domain}`,
      }),
    });
    const token = getAccessToken();
    const res = await fetch(`${getApiBase()}/reports/${rep.id}/export?format=${fmt}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    const blob = await res.blob();
    const dlUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = dlUrl;
    a.download = `${audit.domain || "report"}.${fmt === "pdf" ? "pdf" : "md"}`;
    a.click();
    URL.revokeObjectURL(dlUrl);
  };

  if (error) {
    return <div className="glass-card p-6 text-sm text-red-600">{error}</div>;
  }

  if (!audit) {
    return <div className="p-8 text-sm text-slate-500">Loading audit inspection...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">Opportunity &amp; Conversion Audit</div>
          <h1 className="mt-1 text-2xl font-bold">{audit.website_name || audit.domain}</h1>
          <p className="text-xs text-slate-500">{audit.target_url}</p>
        </div>

        {audit.status === "completed" && (
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => downloadExport("pdf")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <Download className="h-3.5 w-3.5" />
              Export PDF
            </button>
            <button
              type="button"
              onClick={() => downloadExport("markdown")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <Download className="h-3.5 w-3.5" />
              Markdown
            </button>
            <button
              type="button"
              disabled={publishing}
              onClick={publishPublicReport}
              className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              <Share2 className="h-3.5 w-3.5" />
              {publishing ? "Publishing..." : "Share Public Report"}
            </button>
          </div>
        )}
      </div>

      {publishedSlug && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 px-5 py-3.5 text-sm text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-200">
          <span>Public shareable opportunity report is live!</span>
          <Link
            href={`/audit/${publishedSlug}`}
            className="inline-flex items-center gap-1.5 font-semibold underline"
          >
            Open /audit/{publishedSlug}
            <ExternalLink className="h-4 w-4" />
          </Link>
        </div>
      )}

      {/* Live Audit Timeline */}
      <section className="glass-card p-5">
        <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500">Live Inspection Timeline</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-5">
          {(audit.timeline || []).map((t: { step: string; status: string }) => (
            <div key={t.step} className="rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-950/60">
              <div className="flex items-center gap-1.5 font-semibold">
                {t.status === "completed" ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                ) : t.status === "processing" ? (
                  <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
                ) : t.status === "failed" ? (
                  <XCircle className="h-4 w-4 text-red-500" />
                ) : (
                  <Clock className="h-4 w-4 text-slate-400" />
                )}
                <span className="capitalize">{t.status}</span>
              </div>
              <div className="mt-1.5 text-slate-700 dark:text-slate-300">{t.step}</div>
            </div>
          ))}
        </div>
        {audit.error_message && (
          <div className="mt-4 rounded-xl bg-red-50 p-3 text-xs font-medium text-red-700 dark:bg-red-950/60 dark:text-red-300">
            Scan Error: {audit.error_message}
          </div>
        )}
      </section>

      {audit.status === "completed" && (
        <>
          {/* Score & Categories */}
          <section className="glass-card grid items-center gap-6 p-6 md:grid-cols-12">
            <div className="flex flex-col items-center md:col-span-4">
              <ScoreRing score={audit.overall_score || 0} size={156} />
              <div className="mt-2 text-xs text-slate-500">
                Confidence: <strong className="capitalize">{audit.score_confidence}</strong>
                {audit.score_delta != null && (
                  <span className={audit.score_delta >= 0 ? "ml-2 text-emerald-600" : "ml-2 text-red-600"}>
                    ({audit.score_delta >= 0 ? "+" : ""}
                    {audit.score_delta} vs previous)
                  </span>
                )}
              </div>
            </div>
            <div className="space-y-3 md:col-span-8">
              <h2 className="text-base font-bold">Executive Summary</h2>
              <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                {audit.ai_summary?.executive_summary}
              </p>
              <div className="grid gap-3 pt-2 sm:grid-cols-2 lg:grid-cols-3">
                {Object.entries(audit.category_scores || {}).map(([k, v]: [string, any]) => (
                  <div key={k} className="rounded-xl bg-slate-50 p-3 dark:bg-slate-950/60">
                    <div className="flex justify-between text-xs font-medium">
                      <span className="capitalize text-slate-500">{k.replace(/_/g, " ")}</span>
                      <span className="font-bold">{v}/100</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* Findings */}
          <section className="space-y-4">
            <h2 className="text-lg font-bold">Detected Conversion Barriers ({(audit.findings || []).length})</h2>
            {(audit.findings || []).map((f: FindingItem) => (
              <FindingCard key={f.id} finding={f} />
            ))}
          </section>
        </>
      )}
    </div>
  );
}
