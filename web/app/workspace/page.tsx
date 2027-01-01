"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import AssistantPanel from "@/components/AssistantPanel";
import BeamLab from "@/components/BeamLab";
import CalculatorPanel from "@/components/CalculatorPanel";
import DocumentsPanel from "@/components/DocumentsPanel";
import KnowledgePanel from "@/components/KnowledgePanel";
import ProjectsPanel from "@/components/ProjectsPanel";
import { KeyField } from "@/components/ui";
import { API_BASE, api } from "@/lib/api";
import type { Project, Stats } from "@/lib/types";

const TABS = [
  { id: "assistant", label: "Assistant" },
  { id: "calculator", label: "Calculator" },
  { id: "beam", label: "Beam lab" },
  { id: "documents", label: "Documents" },
  { id: "knowledge", label: "Knowledge" },
  { id: "projects", label: "Projects" },
] as const;

type TabId = (typeof TABS)[number]["id"];

export default function WorkspacePage() {
  const [tab, setTab] = useState<TabId>("assistant");
  const [apiKey, setApiKey] = useState("amer-dev-admin-key");
  const [keyDraft, setKeyDraft] = useState("amer-dev-admin-key");
  const [connected, setConnected] = useState(false);
  const [projects, setProjects] = useState<Project[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const stored = window.localStorage.getItem("amer.apiKey");
    if (stored) {
      setApiKey(stored);
      setKeyDraft(stored);
    }
  }, []);

  const loadProjects = useCallback(async () => {
    try {
      const data = await api<{ projects: Project[] }>("/api/projects", { key: apiKey });
      setProjects(data.projects);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load projects");
    }
  }, [apiKey]);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        await api("/api/health");
        const s = await api<Stats>("/api/stats", { key: apiKey });
        if (!alive) return;
        setConnected(true);
        setStats(s);
        setError(null);
      } catch (err) {
        if (!alive) return;
        setConnected(false);
        setError(err instanceof Error ? err.message : "API unreachable");
      }
    })();
    void loadProjects();
    return () => {
      alive = false;
    };
  }, [apiKey, loadProjects]);

  function saveKey() {
    setApiKey(keyDraft);
    window.localStorage.setItem("amer.apiKey", keyDraft);
  }

  return (
    <div className="relative min-h-screen">
      <div className="aurora" aria-hidden="true" />

      <header className="relative z-20 border-b border-white/5">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-4 sm:px-8">
          <div className="flex items-center gap-4">
            <Link href="/" className="flex items-center gap-2 text-sm text-pearl-dim transition hover:text-pearl">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M15 6l-6 6 6 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              Home
            </Link>
            <span className="text-sm font-semibold tracking-[0.16em] text-pearl">
              AMER<span className="text-emerald-bright"> / </span>WORKSPACE
            </span>
          </div>
          <KeyField apiKey={keyDraft} onChange={setKeyDraft} onSave={saveKey} connected={connected} />
        </div>
      </header>

      <main id="main" className="relative z-10 mx-auto max-w-6xl px-5 py-8 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight text-pearl">Engineering workspace</h1>
            <p className="mt-1 text-sm text-pearl-dim">
              Local API at <span className="mono text-pearl">{API_BASE}</span>
            </p>
          </div>
          {stats ? (
            <dl className="flex flex-wrap gap-5 text-xs text-pearl-dim">
              {[
                ["formulas", stats.formulas],
                ["documents", stats.documents],
                ["chunks", stats.chunks],
                ["calculations", stats.calculations],
              ].map(([label, value]) => (
                <div key={String(label)}>
                  <dt className="uppercase tracking-[0.14em]">{label}</dt>
                  <dd className="mono mt-1 text-base text-pearl">{value}</dd>
                </div>
              ))}
            </dl>
          ) : null}
        </div>

        <nav className="mt-6 flex flex-wrap gap-2 border-b border-white/5 pb-3" aria-label="Workspace tools">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              aria-current={tab === t.id ? "page" : undefined}
              className={`rounded-lg px-4 py-2 text-sm transition ${
                tab === t.id
                  ? "bg-emerald/10 text-emerald-bright shadow-[inset_0_0_0_1px_rgba(52,211,153,0.35)]"
                  : "text-pearl-dim hover:bg-white/5 hover:text-pearl"
              }`}
            >
              {t.label}
            </button>
          ))}
        </nav>

        {error ? (
          <p role="alert" className="mt-5 rounded-lg border border-amber-300/30 bg-amber-400/5 px-4 py-3 text-sm text-amber-100">
            {error}
          </p>
        ) : null}

        <div className="mt-6">
          {tab === "assistant" ? <AssistantPanel apiKey={apiKey} projects={projects} /> : null}
          {tab === "calculator" ? <CalculatorPanel apiKey={apiKey} /> : null}
          {tab === "beam" ? <BeamLab apiKey={apiKey} /> : null}
          {tab === "documents" ? <DocumentsPanel apiKey={apiKey} projects={projects} /> : null}
          {tab === "knowledge" ? <KnowledgePanel apiKey={apiKey} /> : null}
          {tab === "projects" ? (
            <ProjectsPanel apiKey={apiKey} projects={projects} onProjectsChanged={loadProjects} />
          ) : null}
        </div>
      </main>

      <footer className="relative z-10 mt-10 border-t border-white/5">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-5 py-6 text-xs text-pearl-dim sm:px-8">
          <p>AMER Engineering Intelligence · local phase 1</p>
          <p className="mono">No Azure, Fabric, Foundry or Power BI service is called by this build.</p>
        </div>
      </footer>
    </div>
  );
}
