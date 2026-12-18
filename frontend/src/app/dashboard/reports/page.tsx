"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ExternalLink, FileText } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function ReportsPage() {
  const [reports, setReports] = useState<any[]>([]);

  useEffect(() => {
    apiFetch<{ items: any[] }>("/reports").then((d) => setReports(d.items || [])).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Shareable &amp; Exported Reports</h1>
          <p className="text-sm text-slate-500">Manage private exports, public shareable opportunity links, and agency white-label reports.</p>
        </div>
        <Link
          href="/audit/acme-cloud-demo"
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 px-4 py-2 text-xs font-semibold hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
        >
          View Sample Public Report
          <ExternalLink className="h-3.5 w-3.5" />
        </Link>
      </div>

      {reports.length === 0 ? (
        <div className="glass-card p-8 text-center text-sm text-slate-500">
          No reports generated yet. Open any completed audit and click &ldquo;Share Public Report&rdquo; or &ldquo;Export PDF&rdquo;.
        </div>
      ) : (
        <div className="space-y-3">
          {reports.map((r) => (
            <div key={r.id} className="glass-card flex flex-wrap items-center justify-between gap-4 p-5">
              <div className="flex items-center gap-3">
                <FileText className="h-5 w-5 text-blue-600" />
                <div>
                  <div className="font-semibold">{r.title}</div>
                  <div className="text-xs text-slate-500">
                    {r.domain} &bull; Score: {r.overall_score ?? "—"}/100 &bull; {r.is_public ? "Public" : "Private"} &bull; {r.view_count} views
                  </div>
                </div>
              </div>
              {r.is_public && (
                <Link
                  href={`/audit/${r.slug}`}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700"
                >
                  Open Public Link
                  <ExternalLink className="h-3.5 w-3.5" />
                </Link>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
