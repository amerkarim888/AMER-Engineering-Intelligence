"use client";

import { useEffect, useMemo, useState } from "react";
import { api, formatNumber } from "@/lib/api";
import { SeriesChart } from "./charts";
import { ErrorNote, Panel } from "./ui";

type CaseId = "ss-point" | "ss-udl" | "cantilever";

type Analysis = {
  case: CaseId;
  case_name: string;
  length_m: number;
  reactions_n: { left: number; right: number };
  shear_max: { value_n: number; position_m: number };
  moment_max: { value_nm: number; position_m: number };
  deflection_max: { value_m: number; position_m: number };
  stress_max?: { value_pa: number; position_m: number; depth_m: number };
  formula_id: string;
  reference: string;
  assumptions: string[];
  samples: { x: number; shear: number; moment: number; deflection: number }[];
};

const CASES: { id: CaseId; label: string; load: "point" | "uniform" }[] = [
  { id: "ss-point", label: "Simply supported · point load", load: "point" },
  { id: "ss-udl", label: "Simply supported · uniform load", load: "uniform" },
  { id: "cantilever", label: "Cantilever · end load", load: "point" },
];

const MATERIALS = [
  { name: "Steel", e: 200e9 },
  { name: "Concrete C30/37", e: 33e9 },
  { name: "Aluminium", e: 70e9 },
  { name: "Timber", e: 11e9 },
];

const FORMULA_TEXT: Record<CaseId, string> = {
  "ss-point": "delta_max = F · L³ / (48 · E · I)",
  "ss-udl": "delta_max = 5 · w · L⁴ / (384 · E · I)",
  cantilever: "delta_max = F · L³ / (3 · E · I)",
};

type ValidationReport = {
  beam_cases: {
    id: string;
    name: string;
    closed_form_m: number;
    numerical_m: number;
    error_percent: number;
    tolerance_percent: number;
    passed: boolean;
    reference: string;
  }[];
  distribution_checks: { id: string; name: string; engine: number; published: number; error_percent: number; passed: boolean }[];
  all_passed: boolean;
  references: Record<string, string>;
  note: string;
};

const LIMITS = [
  "Educational and simulation use only. This is not a design check and must not be used to approve a real structure.",
  "Linear elastic material, small deflections, Euler-Bernoulli beam theory: shear deformation and large-displacement effects are ignored.",
  "Prismatic, homogeneous section with constant E and I. No composite action, no cracking, no creep.",
  "No code checks: no safety factors, no deflection limits, no lateral-torsional or local buckling, no fatigue, no connection or shear-stud design.",
  "Static, in-plane loading only. No dynamics, seismic, wind or thermal loading.",
];

function unitSuffix(id: string) {
  return id.startsWith("moment") ? "m" : "";
}

export default function BeamLab({ apiKey }: { apiKey: string }) {
  const [mode, setMode] = useState<"guided" | "free">("free");
  const [step, setStep] = useState(0);
  const [caseId, setCaseId] = useState<CaseId>("ss-point");
  const [lengthM, setLengthM] = useState(4);
  const [forceKn, setForceKn] = useState(12);
  const [loadKnM, setLoadKnM] = useState(10);
  const [material, setMaterial] = useState(0);
  const [inertiaCm4, setInertiaCm4] = useState(853);
  const [depthMm, setDepthMm] = useState(300);
  const [result, setResult] = useState<Analysis | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [validation, setValidation] = useState<ValidationReport | null>(null);
  const [experiments, setExperiments] = useState<{ id: string; name: string; case_id: string; created_at: string; payload: Record<string, number | string> }[]>([]);
  const [saveName, setSaveName] = useState("");
  const [saveNote, setSaveNote] = useState<string | null>(null);

  const isPoint = CASES.find((c) => c.id === caseId)?.load === "point";

  const payload = useMemo(
    () => ({
      case: caseId,
      length_m: lengthM,
      e_pa: MATERIALS[material].e,
      i_m4: inertiaCm4 * 1e-8,
      force_n: isPoint ? forceKn * 1000 : 0,
      load_n_per_m: isPoint ? 0 : loadKnM * 1000,
      depth_m: depthMm / 1000,
      points: 81,
    }),
    [caseId, lengthM, material, inertiaCm4, isPoint, forceKn, loadKnM, depthMm],
  );

  useEffect(() => {
    let alive = true;
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const data = await api<Analysis>("/api/beam/analyse", { method: "POST", key: apiKey, body: payload });
        if (alive) {
          setResult(data);
          setError(null);
        }
      } catch (err) {
        if (alive) setError(err instanceof Error ? err.message : "Analysis failed");
      } finally {
        if (alive) setLoading(false);
      }
    }, 180);
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [payload, apiKey]);

  useEffect(() => {
    let alive = true;
    api<ValidationReport>("/api/validation")
      .then((data) => {
        if (alive) setValidation(data);
      })
      .catch(() => {
        /* the lab still works without the validation panel */
      });
    return () => {
      alive = false;
    };
  }, []);

  const loadExperiments = async () => {
    try {
      const data = await api<{ experiments: { id: string; name: string; case_id: string; created_at: string; payload: Record<string, number | string> }[] }>(
        "/api/experiments",
        { key: apiKey },
      );
      setExperiments(data.experiments);
    } catch {
      /* saving still works even if the list cannot be read */
    }
  };

  useEffect(() => {
    void loadExperiments();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [apiKey]);

  async function saveExperiment() {
    if (saveName.trim().length < 2) {
      setSaveNote("Give the experiment a name first.");
      return;
    }
    try {
      await api("/api/experiments", {
        method: "POST",
        key: apiKey,
        body: { name: saveName.trim(), case_id: caseId, payload: { ...payload, material, mode } },
      });
      setSaveName("");
      setSaveNote("Saved.");
      await loadExperiments();
    } catch (err) {
      setSaveNote(err instanceof Error ? err.message : "Could not save");
    }
  }

  function openExperiment(payload: Record<string, number | string>) {
    setCaseId((payload.case as CaseId) ?? "ss-point");
    setLengthM(Number(payload.length_m ?? 4));
    setMaterial(Number(payload.material ?? 0));
    setInertiaCm4(Math.round(Number(payload.i_m4 ?? 8.53e-6) * 1e8));
    setDepthMm(Math.round(Number(payload.depth_m ?? 0.3) * 1000));
    setForceKn(Number(payload.force_n ?? 12000) / 1000);
    setLoadKnM(Number(payload.load_n_per_m ?? 10000) / 1000);
    setMode((payload.mode as "free" | "guided") ?? "free");
    setStep(0);
    setSaveNote("Loaded.");
  }

  async function removeExperiment(id: string) {
    try {
      await api(`/api/experiments/${id}`, { method: "DELETE", key: apiKey });
      await loadExperiments();
    } catch {
      setSaveNote("Could not delete that experiment.");
    }
  }

  const xs = result?.samples.map((s) => s.x) ?? [];
  const deflectionMm = result?.samples.map((s) => s.deflection * 1000) ?? [];
  const shearKn = result?.samples.map((s) => s.shear / 1000) ?? [];
  const momentKnm = result?.samples.map((s) => s.moment / 1000) ?? [];

  const slider = (
    label: string,
    value: number,
    setValue: (v: number) => void,
    min: number,
    max: number,
    stepSize: number,
    unit: string,
  ) => (
    <label className="block">
      <span className="flex items-center justify-between text-[11px] tracking-[0.12em] text-pearl-dim">
        <span className="uppercase">{label}</span>
        <span className="mono normal-case text-pearl">
          {value} {unit}
        </span>
      </span>
      <input
        type="range"
        min={min}
        max={max}
        step={stepSize}
        value={value}
        onChange={(e) => setValue(Number(e.target.value))}
        className="mt-2 w-full accent-emerald-bright"
        aria-label={`${label} in ${unit}`}
      />
    </label>
  );

  const casePicker = (
    <div className="flex flex-wrap gap-2" role="group" aria-label="Support and load case">
      {CASES.map((c) => (
        <button
          key={c.id}
          type="button"
          onClick={() => setCaseId(c.id)}
          aria-pressed={caseId === c.id}
          className={`rounded-full px-4 py-2 text-xs transition ${
            caseId === c.id
              ? "bg-emerald/15 text-emerald-bright shadow-[inset_0_0_0_1px_rgba(52,211,153,0.4)]"
              : "text-pearl-dim hover:bg-white/5 hover:text-pearl"
          }`}
        >
          {c.label}
        </button>
      ))}
    </div>
  );

  const controls = {
    case: casePicker,
    span: slider("Span", lengthM, setLengthM, 1, 12, 0.1, "m"),
    section: (
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block">
          <span className="text-[11px] uppercase tracking-[0.12em] text-pearl-dim">Material</span>
          <select value={material} onChange={(e) => setMaterial(Number(e.target.value))} className="field mt-2" aria-label="Material">
            {MATERIALS.map((m, i) => (
              <option key={m.name} value={i}>
                {m.name} — E = {m.e / 1e9} GPa
              </option>
            ))}
          </select>
        </label>
        {slider("Second moment I", inertiaCm4, setInertiaCm4, 100, 60000, 10, "cm⁴")}
        {slider("Section depth", depthMm, setDepthMm, 100, 800, 10, "mm")}
      </div>
    ),
    load: isPoint ? slider("Point load", forceKn, setForceKn, 0, 100, 0.5, "kN") : slider("Uniform load", loadKnM, setLoadKnM, 0, 50, 0.5, "kN/m"),
  };

  const results = result ? (
    <>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {[
          ["Max deflection", `${Math.abs(result.deflection_max.value_m * 1000).toFixed(2)} mm`, `at ${result.deflection_max.position_m.toFixed(2)} m`],
          ["Max moment", `${formatNumber(Math.abs(result.moment_max.value_nm) / 1000)} kNm`, `at ${result.moment_max.position_m.toFixed(2)} m`],
          ["Max shear", `${formatNumber(Math.abs(result.shear_max.value_n) / 1000)} kN`, `at ${result.shear_max.position_m.toFixed(2)} m`],
          [
            "Max bending stress",
            result.stress_max ? `${(result.stress_max.value_pa / 1e6).toFixed(1)} MPa` : "—",
            result.stress_max ? `extreme fibre, d = ${(result.stress_max.depth_m * 1000).toFixed(0)} mm` : "set a depth",
          ],
        ].map(([label, value, note]) => (
          <div key={label} className="rounded-xl border border-white/10 bg-black/25 p-3">
            <p className="text-[10px] uppercase tracking-[0.12em] text-pearl-dim">{label}</p>
            <p className="mono mt-1 text-lg text-pearl">{value}</p>
            <p className="mt-0.5 text-[10px] text-pearl-dim">{note}</p>
          </div>
        ))}
      </div>

      <div className="mt-4 grid gap-3 lg:grid-cols-2">
        <SeriesChart title="Deflected shape" xs={xs} ys={deflectionMm} unit="mm" color="#34d399" markerLabel="max" />
        <SeriesChart title="Bending moment" xs={xs} ys={momentKnm} unit="kNm" color="#a63a56" markerLabel="max" />
        <SeriesChart title="Shear force" xs={xs} ys={shearKn} unit="kN" color="#eeb3c2" markerLabel="max" />
        <div className="rounded-xl border border-white/10 bg-black/25 p-4">
          <p className="text-[10px] uppercase tracking-[0.12em] text-pearl-dim">Engine output</p>
          <dl className="mt-2 space-y-1.5 text-xs text-pearl-dim">
            <div className="flex justify-between gap-3">
              <dt>Formula</dt>
              <dd className="mono max-w-[65%] text-right text-emerald-bright">{FORMULA_TEXT[result.case]}</dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt>Reactions</dt>
              <dd className="mono text-pearl">
                {(result.reactions_n.left / 1000).toFixed(2)} / {(result.reactions_n.right / 1000).toFixed(2)} kN
              </dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt>Reference</dt>
              <dd className="max-w-[60%] text-right text-pearl">{result.reference}</dd>
            </div>
          </dl>
          <p className="mt-3 text-[10px] leading-relaxed text-pearl-dim">{result.assumptions.join(" · ")}</p>
        </div>
      </div>
    </>
  ) : null;

  const guidedSteps = [
    {
      title: "1. Choose the structural model",
      body: "Each case is a standard, fully documented beam. The engine holds the closed-form solution; the diagrams are sampled from it.",
      control: controls.case,
    },
    {
      title: "2. Set the geometry",
      body: "Span drives the deflection to the third power for a point load and to the fourth power for a uniform load, so small changes matter.",
      control: controls.span,
    },
    {
      title: "3. Choose the material and section",
      body: "Stiffness is E · I. A deeper section raises I by the cube of the depth, which is why depth beats width.",
      control: controls.section,
    },
    {
      title: "4. Apply the load",
      body: "Deflection and stress scale linearly with the load in this model. Sign is preserved: an upward load deflects upward.",
      control: controls.load,
    },
    {
      title: "5. Read the solution",
      body: "Below is what the engine returned: governing values, their positions, the formula and the reference. Nothing here was computed in the browser.",
      control: results,
    },
  ];

  return (
    <div className="space-y-5">
      <Panel
        title="Beam lab"
        description="Move a control and the shear, moment and deflected shape recompute from the engine. Every number on this screen comes back from the API, including the positions of the governing values."
        action={
          <div className="flex items-center gap-2">
            <span className="pill pill-live">{loading ? "solving" : "live"}</span>
            <div className="flex rounded-full border border-white/12 p-0.5" role="group" aria-label="Mode">
              {(["free", "guided"] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => {
                    setMode(m);
                    setStep(0);
                  }}
                  aria-pressed={mode === m}
                  className={`rounded-full px-3 py-1 text-[11px] capitalize transition ${
                    mode === m ? "bg-white/10 text-pearl" : "text-pearl-dim hover:text-pearl"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>
        }
      >
        {mode === "free" ? (
          <>
            {casePicker}
            <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {controls.span}
              {controls.load}
              {slider("Second moment I", inertiaCm4, setInertiaCm4, 100, 60000, 10, "cm⁴")}
              {slider("Section depth", depthMm, setDepthMm, 100, 800, 10, "mm")}
              <label className="block">
                <span className="text-[11px] uppercase tracking-[0.12em] text-pearl-dim">Material</span>
                <select value={material} onChange={(e) => setMaterial(Number(e.target.value))} className="field mt-2" aria-label="Material">
                  {MATERIALS.map((m, i) => (
                    <option key={m.name} value={i}>
                      {m.name} — E = {m.e / 1e9} GPa
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </>
        ) : (
          <div>
            <div className="flex flex-wrap items-center gap-2" aria-label="Guided steps">
              {guidedSteps.map((s, i) => (
                <button
                  key={s.title}
                  type="button"
                  onClick={() => setStep(i)}
                  aria-current={step === i ? "step" : undefined}
                  className={`h-1.5 flex-1 rounded-full transition ${
                    i <= step ? "bg-gradient-to-r from-emerald to-wine-bright" : "bg-white/10"
                  }`}
                  aria-label={s.title}
                />
              ))}
            </div>
            <div className="mt-5">
              <p className="text-sm font-semibold text-pearl">{guidedSteps[step].title}</p>
              <p className="mt-1 max-w-2xl text-sm leading-relaxed text-pearl-dim">{guidedSteps[step].body}</p>
              <div className="mt-5">{guidedSteps[step].control}</div>
            </div>
            <div className="mt-6 flex items-center justify-between">
              <button
                type="button"
                className="btn btn-ghost px-4 py-2 text-xs"
                onClick={() => setStep((s) => Math.max(0, s - 1))}
                disabled={step === 0}
              >
                Back
              </button>
              <button
                type="button"
                className="btn btn-primary px-4 py-2 text-xs"
                onClick={() => setStep((s) => Math.min(guidedSteps.length - 1, s + 1))}
                disabled={step === guidedSteps.length - 1}
              >
                {step === guidedSteps.length - 2 ? "Solve" : "Next step"}
              </button>
            </div>
          </div>
        )}

        {error ? <ErrorNote message={error} /> : null}
      </Panel>

      {mode === "free" && result ? (
        <Panel title="Results" action={<span className="mono text-[10px] uppercase tracking-[0.12em] text-pearl-dim">{result.case_name}</span>}>
          {results}
        </Panel>
      ) : null}

      <Panel
        title="Saved experiments"
        description="Store the current beam setup and reopen it later, exactly as it was: case, geometry, section, material and load."
        action={<span className="pill pill-live">{experiments.length} saved</span>}
      >
        <div className="flex flex-wrap items-end gap-2">
          <label className="block flex-1">
            <span className="text-[11px] uppercase tracking-[0.12em] text-pearl-dim">Name</span>
            <input
              value={saveName}
              onChange={(e) => setSaveName(e.target.value)}
              placeholder="e.g. Six metre uniform load, steel"
              className="field mt-2"
              aria-label="Experiment name"
            />
          </label>
          <button type="button" className="btn btn-primary" onClick={saveExperiment}>
            Save current
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              const q = new URLSearchParams({
                case: caseId,
                L: String(lengthM),
                E: String(MATERIALS[material].e),
                I: String(inertiaCm4 * 1e-8),
                F: String(isPoint ? forceKn * 1000 : 0),
                w: String(isPoint ? 0 : loadKnM * 1000),
                d: String(depthMm / 1000),
              });
              window.open(`/report?${q.toString()}`, "_blank", "noopener");
            }}
          >
            Export PDF report
          </button>
        </div>
        {saveNote ? <p className="mt-2 text-xs text-pearl-dim">{saveNote}</p> : null}

        {experiments.length === 0 ? (
          <p className="mt-4 rounded-lg border border-dashed border-white/10 px-4 py-4 text-sm text-pearl-dim">
            Nothing saved yet. Set up a beam above, name it and save; it will be here next time.
          </p>
        ) : (
          <ul className="mt-4 divide-y divide-white/5">
            {experiments.map((e) => (
              <li key={e.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="text-sm text-pearl">{e.name}</p>
                  <p className="mono text-[11px] text-pearl-dim">
                    {e.case_id} · L = {Number(e.payload.length_m ?? 0).toFixed(1)} m · I ={" "}
                    {(Number(e.payload.i_m4 ?? 0) * 1e8).toFixed(0)} cm⁴
                  </p>
                </div>
                <div className="flex gap-2">
                  <button type="button" className="btn btn-ghost px-3 py-1.5 text-xs" onClick={() => openExperiment(e.payload)}>
                    Load
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost px-3 py-1.5 text-xs"
                    onClick={() => removeExperiment(e.id)}
                    aria-label={`Delete experiment ${e.name}`}
                  >
                    Delete
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Panel>

      {validation ? (
        <Panel
          title="Validation"
          description="The engine is checked against an independent finite-difference solution of the fourth-order beam equation, and its moment and shear against a published derivation. The error is measured, not asserted."
          action={<span className={validation.all_passed ? "pill pill-live" : "pill pill-planned"}>{validation.all_passed ? "all checks pass" : "check failed"}</span>}
        >
          <div className="overflow-x-auto scroll-thin">
            <table className="w-full min-w-[620px] text-left text-sm">
              <thead>
                <tr className="text-[10px] uppercase tracking-[0.12em] text-pearl-dim">
                  <th className="border-b border-white/10 pb-2 pr-4 font-medium">Check</th>
                  <th className="border-b border-white/10 pb-2 pr-4 font-medium">Published / closed form</th>
                  <th className="border-b border-white/10 pb-2 pr-4 font-medium">Independent</th>
                  <th className="border-b border-white/10 pb-2 pr-4 font-medium">Error</th>
                  <th className="border-b border-white/10 pb-2 font-medium">Result</th>
                </tr>
              </thead>
              <tbody>
                {validation.beam_cases.map((c) => (
                  <tr key={c.id}>
                    <td className="border-b border-white/5 py-2 pr-4 text-pearl">{c.name}</td>
                    <td className="mono border-b border-white/5 py-2 pr-4 text-pearl-dim">{(c.closed_form_m * 1000).toFixed(4)} mm</td>
                    <td className="mono border-b border-white/5 py-2 pr-4 text-pearl-dim">{(c.numerical_m * 1000).toFixed(4)} mm</td>
                    <td className="mono border-b border-white/5 py-2 pr-4 text-pearl">{c.error_percent.toFixed(4)} %</td>
                    <td className="border-b border-white/5 py-2">
                      <span className={c.passed ? "pill pill-live" : "pill pill-planned"}>{c.passed ? "pass" : "fail"}</span>
                    </td>
                  </tr>
                ))}
                {validation.distribution_checks.map((c) => (
                  <tr key={c.id}>
                    <td className="border-b border-white/5 py-2 pr-4 text-pearl">{c.name}</td>
                    <td className="mono border-b border-white/5 py-2 pr-4 text-pearl-dim">{(c.published / 1000).toFixed(2)} kN{unitSuffix(c.id)}</td>
                    <td className="mono border-b border-white/5 py-2 pr-4 text-pearl-dim">{(c.engine / 1000).toFixed(2)} kN{unitSuffix(c.id)}</td>
                    <td className="mono border-b border-white/5 py-2 pr-4 text-pearl">{c.error_percent.toFixed(4)} %</td>
                    <td className="border-b border-white/5 py-2">
                      <span className={c.passed ? "pill pill-live" : "pill pill-planned"}>{c.passed ? "pass" : "fail"}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-4 text-[11px] leading-relaxed text-pearl-dim">{validation.note}</p>
          <p className="mt-2 text-[11px] leading-relaxed text-pearl-dim">
            References: {validation.references.roark}; {validation.references.libretexts}.
          </p>
        </Panel>
      ) : null}

      <Panel title="Scope and limits" action={<span className="pill pill-planned">read before using</span>}>
        <ul className="space-y-2 text-sm text-pearl-dim">
          {LIMITS.map((l) => (
            <li key={l} className="flex gap-2">
              <span className="mt-[7px] h-1 w-1 shrink-0 rounded-full bg-wine-bright" aria-hidden="true" />
              {l}
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  );
}
