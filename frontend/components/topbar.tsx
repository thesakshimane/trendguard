"use client";

import { Search, Bell } from "lucide-react";

export function Topbar() {
  return (
    <header className="sticky top-0 z-30 border-b border-white/6 bg-bg/80 backdrop-blur-xl">
      <div className="flex items-center gap-4 px-4 py-4 sm:px-6 lg:px-8">
        <div className="min-w-0 flex-1">
          <p className="text-xs uppercase tracking-[0.32em] text-muted">TrendGuard Research Dashboard</p>
          <h1 className="mt-1 text-xl font-semibold text-white sm:text-2xl">Social Trend Intelligence</h1>
        </div>
        <div className="hidden min-w-[22rem] items-center gap-3 rounded-2xl border border-white/6 bg-white/[0.04] px-4 py-3 lg:flex">
          <Search className="h-4 w-4 text-muted" />
          <input
            aria-label="Search"
            placeholder="Search trends, users, hashtags, reports..."
            className="w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
          />
        </div>
        <button className="grid h-11 w-11 place-items-center rounded-2xl border border-white/6 bg-white/[0.04] text-muted transition hover:border-white/12 hover:text-white">
          <Bell className="h-4 w-4" />
        </button>
        <div className="flex h-11 items-center gap-3 rounded-2xl border border-white/6 bg-white/[0.04] px-3">
          <div className="grid h-8 w-8 place-items-center rounded-xl bg-gradient-to-br from-accent-500 to-teal-500 text-xs font-semibold text-white">
            AK
          </div>
          <div className="hidden sm:block">
            <p className="text-sm font-medium text-white">Analyst</p>
            <p className="text-xs text-muted">Research session</p>
          </div>
        </div>
      </div>
    </header>
  );
}

