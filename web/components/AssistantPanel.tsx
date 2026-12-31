"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { AssistantResult, Project } from "@/lib/types";
import { Confidence, Empty, ErrorNote, Panel } from "./ui";

const EXAMPLES = [
  "Deflection of a simply supported beam, F=12 kN, L=4 m, E=200 GPa, I=8.53e-6 m4",
  "Bending stress with M=30 kNm, c=100 mm, I=8.53e-6 m4",
  "Reynolds number, rho=998 kg/m3, v=2 m/s, D=50 mm, mu=0.001 Pa.s",
  "Pump shaft power, rho=998 kg/m3, Q=180 L/s, H=42 m, eta=0.72",
];

export default function AssistantPanel({ apiKey, projects }: { apiKey: string; projects: Project[] }) {
  const [query, setQuery] = useState("");
  const [projectId, setProjectId] = useState("");
  const [result, setResult] = useState<AssistantResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function run(text: string) {
    const value = text.trim();
    if (value.length < 3) {
      setError("Write a question with at least one quantity, for example: F=12 kN, L=4 m.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await api<AssistantResult>("/api/assistant/query", {
        method: "POST",
        key: apiKey,
        body: { query: value, project_id: projectId || null },
      });
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-5">
      <Panel
        title="Engineering assistant"
        description="Ask a question with the values you know. The assistant matches a verified formula, converts every quantity to SI, solves the unknown and shows the steps, assumptions and reference."
      >
        <label htmlFor="assistant-query" className="text-xs uppercase tracking-[0.14em] text-pearl-dim">
          Question
        </label>
        <textarea
          id="assistant-query"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          rows={3}
          className="field mt-2 resize-y"
          placeholder="e.g. What is the deflection of a simply supported beam with F=12 kN, L=4 m, E=200 GPa, I=8.53e-6 m4?"
        />

        <div className="mt-3 flex flex-wrap items-center gap-3">
          <button type="button" className="btn btn-primary" onClick={() => run(query)} disabled={loading}>
            {loading ? "Solving…" : "Solve"}
          </button>
          {projects.length > 0 ? (
            <label className="flex items-center gap-2 text-xs text-pearl-dim">
              Save to project
              <select
                value={projectId}
                onChange={(e) => setProjectId(e.target.value)}
                className="field max-w-[220px] py-2 text-xs"
              >
                <option value="">Do not save</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
        </div>

        <div className="mt-5">
          <p className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Examples</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {EXAMPLES.map((ex) => (
              <button
                key={ex}
                type="button"
                onClick={() => {
                  setQuery(ex);
                  void run(ex);
                }}
                className="rounded-full border border-white/10 bg-white/[0.03] px-3 py-1.5 text-left text-xs text-pearl-dim transition hover:border-emerald-bright/40 hover:text-pearl"
              >
                {ex}
              </button>
            ))}
          </div>
        </div>

        {error ? <ErrorNote message={error} /> : null}
      </Panel>

      {result ? (
        <Panel
          title={result.status === "solved" ? "Answer" : "Response"}
          action={
            <span className={result.status === "solved" ? "pill pill-live" : "pill pill-planned"}>
              {result.status}
            </span>
          }
        >
          <p className="text-sm leading-relaxed text-pearl">{result.answer}</p>

          {result.result ? (
            <div className="mt-5 rounded-xl border border-emerald-bright/25 bg-emerald/5 p-5">
              <p className="text-xs uppercase tracking-[0.16em] text-emerald-bright">
                {result.target?.name ?? "Result"}
              </p>
              <p className="mono mt-2 text-3xl text-pearl">{result.result.display}</p>
              <p className="mono mt-1 text-xs text-pearl-dim">
                raw value {result.result.value} {result.result.unit}
              </p>
            </div>
          ) : null}

          {result.formula ? (
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-white/10 bg-black/20 p-4">
                <p className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Formula</p>
                <p className="mt-1 text-sm text-pearl">{result.formula.name}</p>
                <p className="mono mt-2 text-sm text-emerald-bright">{result.formula.equation}</p>
                <p className="mt-3 text-xs leading-relaxed text-pearl-dim">{result.formula.source}</p>
              </div>
              <div className="rounded-xl border border-white/10 bg-black/20 p-4">
                <Confidence value={result.confidence} />
                <p className="mt-3 text-xs leading-relaxed text-pearl-dim">
                  Confidence reflects how well the question matched the formula and how many inputs
                  were supplied. It is a ranking signal, not a probability.
                </p>
              </div>
            </div>
          ) : null}

          {result.steps.length > 0 ? (
            <div className="mt-5">
              <p className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Worked steps</p>
              <ol className="mt-2 space-y-2">
                {result.steps.map((step, i) => (
                  <li key={`${i}-${step.slice(0, 12)}`} className="flex gap-3 text-sm text-pearl-dim">
                    <span className="mono shrink-0 text-emerald-bright/80">{String(i + 1).padStart(2, "0")}</span>
                    <span>{step}</span>
                  </li>
                ))}
              </ol>
            </div>
          ) : null}

          {result.inputs.length > 0 ? (
            <div className="mt-5 overflow-x-auto scroll-thin">
              <table className="w-full min-w-[420px] text-left text-sm">
                <thead>
                  <tr className="text-xs uppercase tracking-[0.12em] text-pearl-dim">
                    <th className="border-b border-white/10 pb-2 pr-4 font-medium">Symbol</th>
                    <th className="border-b border-white/10 pb-2 pr-4 font-medium">Given</th>
                    <th className="border-b border-white/10 pb-2 font-medium">Used (SI)</th>
                  </tr>
                </thead>
                <tbody>
                  {result.inputs.map((i) => (
                    <tr key={i.key}>
                      <td className="border-b border-white/5 py-2 pr-4 text-pearl">{i.symbol}</td>
                      <td className="mono border-b border-white/5 py-2 pr-4 text-pearl-dim">
                        {i.given} {i.given_unit}
                      </td>
                      <td className="mono border-b border-white/5 py-2 text-pearl-dim">
                        {i.canonical} {i.canonical_unit}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}

          {result.missing.length > 0 ? (
            <div className="mt-5 rounded-xl border border-amber-300/25 bg-amber-400/5 p-4">
              <p className="text-xs uppercase tracking-[0.14em] text-amber-200">Still needed</p>
              <ul className="mt-2 space-y-1 text-sm text-pearl-dim">
                {result.missing.map((m) => (
                  <li key={m.symbol}>
                    <span className="mono text-pearl">{m.symbol}</span> — {m.name} ({m.unit})
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {result.assumptions.length > 0 ? (
            <div className="mt-5">
              <p className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Assumptions</p>
              <ul className="mt-2 space-y-1 text-sm text-pearl-dim">
                {result.assumptions.map((a) => (
                  <li key={a} className="flex gap-2">
                    <span className="mt-[7px] h-1 w-1 shrink-0 rounded-full bg-emerald-bright/70" aria-hidden="true" />
                    {a}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {result.unit_errors && result.unit_errors.length > 0 ? <ErrorNote message={result.unit_errors.join(" ")} /> : null}

          {result.suggestions && result.suggestions.length > 0 ? (
            <div className="mt-5">
              <p className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Available formulas</p>
              <ul className="mt-2 grid gap-2 sm:grid-cols-2">
                {result.suggestions.map((s) => (
                  <li key={s.id} className="rounded-lg border border-white/10 bg-black/20 p-3 text-sm">
                    <p className="text-pearl">{s.name}</p>
                    <p className="mono mt-1 text-xs text-emerald-bright">{s.equation}</p>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </Panel>
      ) : (
        <Panel title="No answer yet">
          <Empty>
            Answers appear here with the formula used, the substituted SI values, the assumptions and
            the reference. Questions outside the library are refused rather than answered loosely.
          </Empty>
        </Panel>
      )}
    </div>
  );
}
