"use client";

import React, { useEffect, useState } from "react";
import { apiFetch, AuthUser } from "@/lib/api";

export default function SettingsPage() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [referral, setReferral] = useState<any>(null);

  useEffect(() => {
    apiFetch<AuthUser>("/auth/me").then(setUser).catch(() => {});
    apiFetch("/referrals/me").then(setReferral).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Account &amp; Workspace Settings</h1>
        <p className="text-sm text-slate-500">Profile details, referral sharing, and AI engine status.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="glass-card p-6 space-y-3 text-sm">
          <h2 className="text-base font-bold">Profile</h2>
          <div><span className="text-slate-500">Name:</span> <strong>{user?.full_name || "—"}</strong></div>
          <div><span className="text-slate-500">Email:</span> <strong>{user?.email || "—"}</strong></div>
          <div><span className="text-slate-500">Company:</span> <strong>{user?.company_name || "—"}</strong></div>
          <div><span className="text-slate-500">Role / Plan:</span> <strong className="uppercase">{user?.plan_code || "free"}</strong></div>
        </div>

        <div className="glass-card p-6 space-y-3 text-sm">
          <h2 className="text-base font-bold">Referral Program</h2>
          <p className="text-xs text-slate-500">Share your referral code with founders or agencies to track signups.</p>
          <div className="rounded-xl bg-slate-100 px-4 py-3 font-mono text-base font-bold dark:bg-slate-900">
            {referral?.code || "—"}
          </div>
          <div className="text-xs text-slate-500">
            Signups tracked: <strong>{referral?.signups_count ?? 0}</strong> &bull; Conversions: <strong>{referral?.conversions_count ?? 0}</strong>
          </div>
        </div>
      </div>
    </div>
  );
}
