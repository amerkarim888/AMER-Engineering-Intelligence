"use client";

import { useEffect, useMemo, useState } from "react";
import { api, formatNumber } from "@/lib/api";
import type { Formula } from "@/lib/types";
import { BeamCurve } from "./charts";
import { Empty, ErrorNote, Panel } from "./ui";

type SolveResponse = {
  formula: Formula;
  target: string;
  result: { value: number; unit: string; display: string };
  inputs: Record<string, number>;
  source: string;
  assumptions: string[];
};

type ConvertResponse = {
  value: number;
  display: string;
  dimension: string;
};

export default function CalculatorPanel({ apiKey }: { apiKey: string }) {
  const [formulas, setFormulas] = useState<Formula[]>([]);
  const [units, setUnits] = useState<Record<string, string>>({});
  const [formulaId, setFormulaId] = useState("");
  const [target, setTarget] = useState("");
  const [values, setValues] = useState<Record<string, string>>({});
  const [unitChoice, setUnitChoice] = useState<Record<string, string>>({});
  const [solution, setSolution] = useState<SolveResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const [convertValue, setConvertValue] = useState("1");
  const [fromUnit, setFromUnit] = useState("kN");
  const [toUnit, setToUnit] = useState("lbf");
  const [converted, setConverted] = useState<ConvertResponse | null>(null);
  const [convertError, setConvertError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const [f, u] = await Promise.all([
          api<{ formulas: Formula[] }>("/api/formulas"),
          api<{ units: Record<string, string> }>("/api/units"),
        ]);
        if (!alive) return;
        setFormulas(f.formulas);
        setUnits(u.units);
        if (f.formulas.length > 0) {
          setFormulaId(f.formulas[0].id);
        }
      } catch (err) {
        if (alive) setError(err instanceof Error ? err.message : "Could not load the formula catalogue");
      }
    })();
    return () => {
      alive = false;
    };
  }, []);

  const formula = useMemo(() => formulas.find((f) => f.id === formulaId), [formulas, formulaId]);

  useEffect(() => {
    if (!formula) return;
    setTarget(formula.variables[0]?.key ?? "");
    setValues({});
    setUnitChoice({});
    setSolution(null);
  }, [formula]);

  const unitOptions = (canonical: string) => {
    const dimension = units[canonical];
    const options = Object.entries(units)
      .filter(([, dim]) => dim === dimension)
      .map(([unit]) => unit);
    return options.length > 0 ? options : [canonical];
  };

  async function solve() {
    if (!formula) return;
    setLoading(true);
    setError(null);
    setSolution(null);
    try {
      const inputs: Record<string, number> = {};
      const unitMap: Record<string, string> = {};
      for (const variable of formula.variables) {
        if (variable.key === target) continue;
        const raw = values[variable.key];
        if (raw === undefined || raw.trim() === "") {
          throw new Error(`Enter a value for ${variable.symbol} (${variable.name}).`);
        }
        const numeric = Number(raw);
        if (!Number.isFinite(numeric)) {
          throw new Error(`${variable.symbol} must be a number.`);
        }
        inputs[variable.key] = numeric;
        unitMap[variable.key] = unitChoice[variable.key] ?? variable.unit;
      }
      const data = await api<SolveResponse>("/api/calculator/solve", {
        method: "POST",
        key: apiKey,
        body: { formula_id: formula.id, target, inputs, units: unitMap },
      });
      setSolution(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Calculation failed");
    } finally {
      setLoading(false);
    }
  }

  async function convert() {
    setConvertError(null);
    try {
      const data = await api<ConvertResponse>("/api/convert", {
        method: "POST",
        key: apiKey,
        body: { value: Number(convertValue), from_unit: fromUnit, to_unit: toUnit },
      });
      setConverted(data);
    } catch (err) {
      setConverted(null);
      setConvertError(err instanceof Error ? err.message : "Conversion failed");
    }
  }

  const domains = Array.from(new Set(formulas.map((f) => f.domain)));

  return (
    <div className="space-y-5">
      <Panel
        title="Engineering calculator"
        description="Pick a formula, choose the variable to solve for, and enter the rest in the units you work in. Values are converted to SI before the calculation."
      >
        {error ? <ErrorNote message={error} /> : null}
        {formulas.length === 0 && !error ? <Empty>Loading the formula catalogue…</Empty> : null}

        {formula ? (
          <>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block">
                <span className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Formula</span>
                <select
                  id="formula-select"
                  value={formulaId}
                  onChange={(e) => setFormulaId(e.target.value)}
                  className="field mt-2"
                >
                  {domains.map((domain) => (
                    <optgroup key={domain} label={domain}>
                      {formulas
                        .filter((f) => f.domain === domain)
                        .map((f) => (
                          <option key={f.id} value={f.id}>
                            {f.name}
                          </option>
                        ))}
                    </optgroup>
                  ))}
                </select>
              </label>
              <label className="block">
                <span className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Solve for</span>
                <select id="target-select" value={target} onChange={(e) => setTarget(e.target.value)} className="field mt-2">
                  {formula.variables.map((v) => (
                    <option key={v.key} value={v.key}>
                      {v.symbol} — {v.name} ({v.unit})
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <div className="mt-4 rounded-xl border border-white/10 bg-black/20 p-4">
              <p className="mono text-sm text-emerald-bright">{formula.equation}</p>
              <p className="mt-2 text-xs leading-relaxed text-pearl-dim">{formula.description}</p>
            </div>

            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              {formula.variables
                .filter((v) => v.key !== target)
                .map((v) => (
                  <div key={v.key} className="rounded-xl border border-white/10 bg-black/20 p-3">
                    <label htmlFor={`input-${v.key}`} className="block text-xs text-pearl-dim">
                      <span className="mono text-pearl">{v.symbol}</span> — {v.name}
                    </label>
                    <div className="mt-2 flex gap-2">
                      <input
                        id={`input-${v.key}`}
                        inputMode="decimal"
                        value={values[v.key] ?? ""}
                        onChange={(e) => setValues((prev) => ({ ...prev, [v.key]: e.target.value }))}
                        placeholder="0"
                        className="field"
                      />
                      <select
                        aria-label={`Unit for ${v.name}`}
                        value={unitChoice[v.key] ?? v.unit}
                        onChange={(e) => setUnitChoice((prev) => ({ ...prev, [v.key]: e.target.value }))}
                        className="field max-w-[110px]"
                      >
                        {unitOptions(v.unit).map((u) => (
                          <option key={u} value={u}>
                            {u || "—"}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                ))}
            </div>

            <button type="button" className="btn btn-primary mt-5" onClick={solve} disabled={loading}>
              {loading ? "Calculating…" : "Calculate"}
            </button>

            {solution ? (
              <div className="mt-5 rounded-xl border border-emerald-bright/25 bg-emerald/5 p-5">
                {solution.formula.id === "beam-deflection-point" || solution.formula.id === "beam-deflection-udl" || solution.formula.id === "cantilever-deflection" ? (
                  <BeamCurve
                    kind={
                      solution.formula.id === "beam-deflection-point"
                        ? "ss-point"
                        : solution.formula.id === "beam-deflection-udl"
                          ? "ss-udl"
                          : "cantilever"
                    }
                    L={Number(solution.inputs.L ?? 0)}
                    E={Number(solution.inputs.E ?? 0)}
                    I={Number(solution.inputs.I ?? 0)}
                    F={Number(solution.inputs.F ?? 0)}
                    w={Number(solution.inputs.w ?? 0)}
                  />
                ) : null}
                <p className="text-xs uppercase tracking-[0.16em] text-emerald-bright">Result</p>
                <p className="mono mt-2 text-3xl text-pearl">{solution.result.display}</p>
                <p className="mono mt-1 text-xs text-pearl-dim">
                  {formatNumber(solution.result.value)} {solution.result.unit}
                </p>
                <p className="mt-3 text-xs text-pearl-dim">{solution.source}</p>
                <ul className="mt-3 space-y-1 text-xs text-pearl-dim">
                  {solution.assumptions.map((a) => (
                    <li key={a}>· {a}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </>
        ) : null}
      </Panel>

      <Panel title="Unit converter" description="Exact definitions, dimension checked. A mass unit cannot be converted to a length.">
        <div className="grid gap-3 sm:grid-cols-[1fr_1fr_1fr_auto] sm:items-end">
          <label className="block">
            <span className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Value</span>
            <input
              value={convertValue}
              onChange={(e) => setConvertValue(e.target.value)}
              inputMode="decimal"
              className="field mt-2"
            />
          </label>
          <label className="block">
            <span className="text-xs uppercase tracking-[0.14em] text-pearl-dim">From</span>
            <select value={fromUnit} onChange={(e) => setFromUnit(e.target.value)} className="field mt-2">
              {Object.keys(units).map((u) => (
                <option key={u} value={u}>
                  {u}
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="text-xs uppercase tracking-[0.14em] text-pearl-dim">To</span>
            <select value={toUnit} onChange={(e) => setToUnit(e.target.value)} className="field mt-2">
              {Object.keys(units).map((u) => (
                <option key={u} value={u}>
                  {u}
                </option>
              ))}
            </select>
          </label>
          <button type="button" className="btn btn-ghost" onClick={convert}>
            Convert
          </button>
        </div>
        {converted ? <p className="mono mt-4 text-lg text-pearl">{converted.display}</p> : null}
        {convertError ? <ErrorNote message={convertError} /> : null}
      </Panel>
    </div>
  );
}
