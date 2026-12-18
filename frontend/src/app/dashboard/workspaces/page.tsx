"use client";

import React, { useEffect, useState } from "react";
import { Building2, Users } from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function WorkspacesPage() {
  const [workspaces, setWorkspaces] = useState<any[]>([]);
  const [name, setName] = useState("");
  const [brandName, setBrandName] = useState("");
  const [wsType, setWsType] = useState("agency");

  const load = () => {
    apiFetch<{ items: any[] }>("/workspaces").then((d) => setWorkspaces(d.items || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const createWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/workspaces", {
      method: "POST",
      body: JSON.stringify({ name, workspace_type: wsType, brand_name: brandName || undefined }),
    });
    setName("");
    setBrandName("");
    load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Team &amp; Agency Workspaces</h1>
        <p className="text-sm text-slate-500">Organize client audits into isolated workspaces with custom agency branding.</p>
      </div>

      <form onSubmit={createWorkspace} className="glass-card grid gap-3 p-5 md:grid-cols-12">
        <input
          type="text"
          required
          placeholder="Client or Team Workspace Name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-4"
        />
        <input
          type="text"
          placeholder="White-Label Brand Name (optional)"
          value={brandName}
          onChange={(e) => setBrandName(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-4"
        />
        <select
          value={wsType}
          onChange={(e) => setWsType(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-950 md:col-span-2"
        >
          <option value="agency">Agency Client</option>
          <option value="team">Internal Team</option>
          <option value="personal">Personal</option>
        </select>
        <button type="submit" className="rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 md:col-span-2">
          Create
        </button>
      </form>

      <div className="grid gap-4 md:grid-cols-2">
        {workspaces.map((w) => (
          <div key={w.id} className="glass-card flex items-center justify-between p-5">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600/10 text-blue-600">
                <Building2 className="h-5 w-5" />
              </div>
              <div>
                <div className="font-bold">{w.name}</div>
                <div className="text-xs capitalize text-slate-500">
                  {w.workspace_type} workspace {w.brand_name ? `• Brand: ${w.brand_name}` : ""}
                </div>
              </div>
            </div>
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <Users className="h-4 w-4" />
              {w.member_count}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
