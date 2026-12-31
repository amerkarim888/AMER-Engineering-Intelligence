"use client";

import type { ReactNode } from "react";

export function StatusPill({ tone, children }: { tone: "live" | "planned" | "warn"; children: ReactNode }) {
  const cls = tone === "live" ? "pill pill-live" : tone === "planned" ? "pill pill-planned" : "pill";
  return <span className={cls}>{children}</span>;
}

export function Panel({
  title,
  description,
  children,
  action,
}: {
  title: string;
  description?: string;
  children: ReactNode;
  action?: ReactNode;
}) {
  return (
    <section className="glass rounded-2xl p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-pearl">{title}</h2>
          {description ? <p className="mt-1 max-w-2xl text-sm text-pearl-dim">{description}</p> : null}
        </div>
        {action}
      </div>
      <div className="mt-5">{children}</div>
    </section>
  );
}

export function ErrorNote({ message }: { message: string }) {
  return (
    <p
      role="alert"
      className="mt-4 rounded-lg border border-red-400/30 bg-red-500/10 px-4 py-3 text-sm text-red-200"
    >
      {message}
    </p>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="rounded-lg border border-dashed border-white/10 px-4 py-6 text-sm text-pearl-dim">{children}</p>;
}

export function Confidence({ value, note }: { value: number; note?: string }) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  return (
    <div>
      <div className="flex items-center justify-between text-xs text-pearl-dim">
        <span>Confidence</span>
        <span className="mono text-pearl">{pct}%</span>
      </div>
      <div
        className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/10"
        role="meter"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Retrieval confidence"
      >
        <div
          className="h-full rounded-full bg-gradient-to-r from-emerald-deep to-emerald-bright transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
      {note ? <p className="mt-2 text-[11px] leading-relaxed text-pearl-dim">{note}</p> : null}
    </div>
  );
}

export function KeyField({
  apiKey,
  onChange,
  onSave,
  connected,
}: {
  apiKey: string;
  onChange: (value: string) => void;
  onSave: () => void;
  connected: boolean;
}) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <label htmlFor="api-key" className="text-xs uppercase tracking-[0.14em] text-pearl-dim">
        API key
      </label>
      <input
        id="api-key"
        type="password"
        value={apiKey}
        onChange={(e) => onChange(e.target.value)}
        placeholder="amer-dev-admin-key"
        className="field max-w-[220px] py-2 text-xs"
        autoComplete="off"
      />
      <button type="button" onClick={onSave} className="btn btn-ghost px-3 py-2 text-xs">
        Save
      </button>
      <span className="flex items-center gap-2 text-xs text-pearl-dim">
        <span
          className={`h-2 w-2 rounded-full ${connected ? "bg-emerald-bright" : "bg-slate-500"}`}
          aria-hidden="true"
        />
        {connected ? "connected" : "not verified"}
      </span>
    </div>
  );
}
