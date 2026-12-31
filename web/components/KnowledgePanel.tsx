"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { KBResult } from "@/lib/types";
import { Confidence, Empty, ErrorNote, Panel } from "./ui";

export default function KnowledgePanel({ apiKey }: { apiKey: string }) {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<KBResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function search(text: string) {
    if (text.trim().length < 2) {
      setError("Enter at least two characters.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await api<KBResult>("/api/kb/search", {
        method: "POST",
        key: apiKey,
        body: { query: text.trim(), top_k: 6 },
      });
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-5">
      <Panel
        title="Knowledge base"
        description="Search across uploaded documents and project notes. Every hit names the document, page and chunk it came from, and the confidence value explains how strong the match is."
      >
        <div className="flex flex-wrap gap-2">
          <input
            aria-label="Knowledge base query"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") void search(query);
            }}
            placeholder="e.g. design flow, head, pump duty"
            className="field flex-1"
          />
          <button type="button" className="btn btn-primary" onClick={() => search(query)} disabled={loading}>
            {loading ? "Searching…" : "Search"}
          </button>
        </div>
        {error ? <ErrorNote message={error} /> : null}
      </Panel>

      {result ? (
        <Panel
          title={`${result.hits.length} result(s)`}
          description={`${result.method} · ${result.corpus_size} chunks indexed`}
        >
          <Confidence value={result.confidence} note={result.confidence_note} />

          {result.hits.length === 0 ? (
            <div className="mt-5">
              <Empty>
                Nothing matched. Add the source document, or try the vocabulary the document uses
                (for example the equipment name instead of a description).
              </Empty>
            </div>
          ) : (
            <ul className="mt-5 space-y-3">
              {result.hits.map((hit) => (
                <li key={hit.chunk_id} className="rounded-xl border border-white/10 bg-black/20 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sm font-medium text-pearl">{hit.title}</p>
                    <span className="mono text-xs text-pearl-dim">
                      {hit.page > 0 ? `page ${hit.page}` : "note"} · score {hit.score}
                    </span>
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-pearl-dim">{hit.snippet}</p>
                  {hit.matched_terms.length > 0 ? (
                    <p className="mono mt-2 text-[11px] text-emerald-bright/80">
                      matched: {hit.matched_terms.join(", ")}
                    </p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </Panel>
      ) : null}
    </div>
  );
}
