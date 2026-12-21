"use client";

import React, { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Activity, AlertCircle, Loader2 } from "lucide-react";
import { apiFetch, saveAuthSession } from "@/lib/api";

function GoogleCallbackContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [error, setError] = useState<string | null>(null);
  const ranRef = useRef(false);

  useEffect(() => {
    if (ranRef.current) return;
    ranRef.current = true;

    const oauthError = searchParams.get("error");
    if (oauthError) {
      setError("Google sign-in was cancelled or denied. Please try again.");
      return;
    }

    const code = searchParams.get("code");
    const state = searchParams.get("state");
    if (!code || !state) {
      setError("Missing Google authorization parameters. Please restart sign-in.");
      return;
    }

    const expectedState = sessionStorage.getItem("lr_google_oauth_state");
    sessionStorage.removeItem("lr_google_oauth_state");
    if (!expectedState || expectedState !== state) {
      setError("Google sign-in session could not be verified in this browser. Please try signing in again.");
      return;
    }

    apiFetch("/auth/google/callback", {
      method: "POST",
      auth: false,
      body: JSON.stringify({ code, state }),
    })
      .then((data) => {
        saveAuthSession(data.access_token, data.refresh_token, data.user);
        router.replace("/dashboard");
      })
      .catch((err: any) => {
        setError(err.message || "Unable to complete Google sign-in.");
      });
  }, [router, searchParams]);

  return (
    <div className="glass-card p-8 text-center">
      {error ? (
        <>
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-red-50 text-red-600 dark:bg-red-950/60 dark:text-red-400">
            <AlertCircle className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-xl font-bold text-slate-900 dark:text-white">Google sign-in failed</h1>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">{error}</p>
          <div className="mt-6 flex justify-center gap-3">
            <Link
              href="/login"
              className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700"
            >
              Back to Sign in
            </Link>
          </div>
        </>
      ) : (
        <>
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-blue-50 text-blue-600 dark:bg-blue-950/60 dark:text-blue-400">
            <Loader2 className="h-6 w-6 animate-spin" />
          </div>
          <h1 className="mt-4 text-xl font-bold text-slate-900 dark:text-white">Signing you in with Google</h1>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Verifying your account and loading your LostRevenue workspace...
          </p>
        </>
      )}
    </div>
  );
}

export default function GoogleCallbackPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12 dark:bg-slate-950">
      <div className="w-full max-w-md">
        <Link href="/" className="mb-8 flex items-center justify-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white">
            <Activity className="h-5 w-5" />
          </div>
          <span className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">LostRevenue</span>
        </Link>
        <Suspense
          fallback={
            <div className="glass-card p-8 text-center">
              <Loader2 className="mx-auto h-6 w-6 animate-spin text-blue-600" />
              <p className="mt-3 text-sm text-slate-500">Completing sign-in...</p>
            </div>
          }
        >
          <GoogleCallbackContent />
        </Suspense>
      </div>
    </div>
  );
}
