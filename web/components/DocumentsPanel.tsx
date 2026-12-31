"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, timeAgo } from "@/lib/api";
import type { DocumentRecord, Project } from "@/lib/types";
import { Empty, ErrorNote, Panel } from "./ui";

export default function DocumentsPanel({ apiKey, projects }: { apiKey: string; projects: Project[] }) {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [projectId, setProjectId] = useState("");
  const [selected, setSelected] = useState<DocumentRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const load = useCallback(async () => {
    try {
      const data = await api<{ documents: DocumentRecord[] }>("/api/documents", { key: apiKey });
      setDocuments(data.documents);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load documents");
    }
  }, [apiKey]);

  useEffect(() => {
    void load();
  }, [load]);

  async function upload() {
    const file = inputRef.current?.files?.[0];
    if (!file) {
      setError("Choose a PDF or text file first.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      if (projectId) form.append("project_id", projectId);
      const data = await api<DocumentRecord>("/api/documents", { method: "POST", key: apiKey, form });
      setSelected(data);
      if (inputRef.current) inputRef.current.value = "";
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <Panel
        title="Document analysis"
        description="Upload a technical document. The extractor reports only what is actually in the file: pages, headings, standards, quantities with units, equations and open-item flags."
      >
        <div className="grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
          <label className="block">
            <span className="text-xs uppercase tracking-[0.14em] text-pearl-dim">File (PDF, TXT, MD, CSV)</span>
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,.txt,.md,.csv,.json,text/plain,application/pdf"
              className="field mt-2 file:mr-3 file:rounded-md file:border-0 file:bg-white/10 file:px-3 file:py-1.5 file:text-xs file:text-pearl"
            />
          </label>
          <label className="block">
            <span className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Attach to project</span>
            <select value={projectId} onChange={(e) => setProjectId(e.target.value)} className="field mt-2">
              <option value="">Default project</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
          <button type="button" className="btn btn-primary" onClick={upload} disabled={busy}>
            {busy ? "Analysing…" : "Upload and analyse"}
          </button>
        </div>
        {error ? <ErrorNote message={error} /> : null}
      </Panel>

      {selected ? (
        <Panel title={selected.filename} action={<span className="pill pill-live">analysed</span>}>
          <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
            {[
              ["Pages", selected.analysis.pages ?? selected.pages],
              ["Words", selected.analysis.words ?? 0],
              ["Quantities", selected.analysis.quantity_count ?? 0],
              ["Read time", `${selected.analysis.reading_minutes ?? 0} min`],
            ].map(([label, value]) => (
              <div key={String(label)} className="rounded-lg border border-white/10 bg-black/20 p-3">
                <dt className="text-[11px] uppercase tracking-[0.14em] text-pearl-dim">{label}</dt>
                <dd className="mono mt-1 text-lg text-pearl">{String(value)}</dd>
              </div>
            ))}
          </dl>

          {selected.analysis.standards && selected.analysis.standards.length > 0 ? (
            <div className="mt-5">
              <p className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Standards referenced</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {selected.analysis.standards.map((s) => (
                  <span key={s} className="pill">
                    {s}
                  </span>
                ))}
              </div>
            </div>
          ) : null}

          {selected.analysis.headings && selected.analysis.headings.length > 0 ? (
            <div className="mt-5">
              <p className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Detected headings</p>
              <ul className="mt-2 space-y-1 text-sm text-pearl-dim">
                {selected.analysis.headings.map((h) => (
                  <li key={h}>· {h}</li>
                ))}
              </ul>
            </div>
          ) : null}

          {selected.analysis.quantities && selected.analysis.quantities.length > 0 ? (
            <div className="mt-5">
              <p className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Quantities found</p>
              <p className="mono mt-2 text-sm text-pearl-dim">{selected.analysis.quantities.join(" · ")}</p>
            </div>
          ) : null}

          {selected.analysis.flags ? (
            <div className="mt-5 flex flex-wrap gap-2">
              {Object.entries(selected.analysis.flags).map(([flag, count]) => (
                <span key={flag} className={count > 0 ? "pill pill-live" : "pill pill-planned"}>
                  {flag}: {count}
                </span>
              ))}
            </div>
          ) : null}

          <p className="mt-5 text-xs text-pearl-dim">{selected.analysis.method}</p>
        </Panel>
      ) : null}

      <Panel title="Library" description="Everything indexed into the knowledge base.">
        {documents.length === 0 ? (
          <Empty>No documents yet. Upload one above to make it searchable with citations.</Empty>
        ) : (
          <ul className="divide-y divide-white/5">
            {documents.map((doc) => (
              <li key={doc.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="text-sm text-pearl">{doc.filename}</p>
                  <p className="text-xs text-pearl-dim">
                    {doc.pages} page(s) · {timeAgo(doc.created_at)}
                  </p>
                </div>
                <button type="button" className="btn btn-ghost px-3 py-1.5 text-xs" onClick={() => setSelected(doc)}>
                  View analysis
                </button>
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  );
}
