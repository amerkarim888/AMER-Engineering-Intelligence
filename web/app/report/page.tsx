"use client";

import { useEffect, useState } from "react";
import { API_BASE, api, formatNumber } from "@/lib/api";

type Analysis = {
  case: string;
  case_name: string;
  length_m: number;
  reactions_n: { left: number; right: number };
  shear_max: { value_n: number; position_m: number };
  moment_max: { value_nm: number; position_m: number };
  deflection_max: { value_m: number; position_m: number };
  stress_max?: { value_pa: number; position_m: number; depth_m: number };
  reference: string;
  assumptions: string[];
  samples: { x: number; shear: number; moment: number; deflection: number }[];
};

const FORMULAS: Record<string, string> = {
  "ss-point": "delta_max = F · L³ / (48 · E · I);  M_max = F · L / 4;  V_max = F / 2",
  "ss-udl": "delta_max = 5 · w · L⁴ / (384 · E · I);  M_max = w · L² / 8;  V_max = w · L / 2",
  cantilever: "delta_max = F · L³ / (3 · E · I);  M_max = −F · L;  V_max = F",
};

function PrintChart({ xs, ys, label, unit, invert = false }: { xs: number[]; ys: number[]; label: string; unit: string; invert?: boolean }) {
  if (!xs.length) return null;
  const W = 520;
  const H = 120;
  const padX = 26;
  const padY = 18;
  const xMax = Math.max(...xs, 1e-9);
  const yAbs = Math.max(...ys.map((y) => Math.abs(y)), 1e-12);
  const sx = (x: number) => padX + (x / xMax) * (W - 2 * padX);
  const sy = (y: number) => H / 2 - (y / yAbs) * (H / 2 - padY);
  const path = ys.map((y, i) => `${i === 0 ? "M" : "L"}${sx(xs[i]).toFixed(1)} ${sy(y).toFixed(1)}`).join(" ");
  return (
    <figure style={{ margin: "10px 0 0" }}>
      <figcaption style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: "0.1em", color: "#555" }}>
        {label} ({unit})
      </figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label={`${label} diagram`}>
        <line x1={padX} y1={H / 2} x2={W - padX} y2={H / 2} stroke="#bbb" strokeDasharray="3 4" />
        <path d={path} fill="none" stroke="#6e2038" strokeWidth={1.8} />
      </svg>
    </figure>
  );
}

export default function ReportPage() {
  const [params, setParams] = useState<URLSearchParams | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [generated] = useState(() => new Date().toISOString().slice(0, 10));

  useEffect(() => {
    setParams(new URLSearchParams(window.location.search));
  }, []);

  useEffect(() => {
    if (!params) return;
    const key = window.localStorage.getItem("amer.apiKey") ?? "amer-dev-admin-key";
    const body = {
      case: params.get("case") ?? "ss-point",
      length_m: Number(params.get("L") ?? 4),
      e_pa: Number(params.get("E") ?? 2e11),
      i_m4: Number(params.get("I") ?? 8.53e-6),
      force_n: Number(params.get("F") ?? 12000),
      load_n_per_m: Number(params.get("w") ?? 0),
      depth_m: Number(params.get("d") ?? 0.3),
      points: 81,
    };
    api<Analysis>("/api/beam/analyse", { method: "POST", key, body })
      .then(setAnalysis)
      .catch((err) => setError(err instanceof Error ? err.message : "Could not build the report"));
  }, [params]);

  const rows: [string, string][] = analysis
    ? [
        ["Case", analysis.case_name],
        ["Span L", `${analysis.length_m.toFixed(2)} m`],
        ["Elastic modulus E", `${(Number(params?.get("E") ?? 2e11) / 1e9).toFixed(0)} GPa`],
        ["Second moment I", `${(Number(params?.get("I") ?? 8.53e-6) * 1e8).toFixed(0)} cm⁴`],
        ["Load", Number(params?.get("w") ?? 0) > 0 ? `${(Number(params?.get("w")) / 1000).toFixed(2)} kN/m` : `${(Number(params?.get("F") ?? 0) / 1000).toFixed(2)} kN point load`],
        ["Section depth", `${(Number(params?.get("d") ?? 0.3) * 1000).toFixed(0)} mm`],
      ]
    : [];

  const results: [string, string][] = analysis
    ? [
        ["Maximum deflection", `${Math.abs(analysis.deflection_max.value_m * 1000).toFixed(2)} mm at x = ${analysis.deflection_max.position_m.toFixed(2)} m`],
        ["Maximum bending moment", `${formatNumber(Math.abs(analysis.moment_max.value_nm) / 1000)} kNm at x = ${analysis.moment_max.position_m.toFixed(2)} m`],
        ["Maximum shear force", `${formatNumber(Math.abs(analysis.shear_max.value_n) / 1000)} kN at x = ${analysis.shear_max.position_m.toFixed(2)} m`],
        ["Maximum bending stress", analysis.stress_max ? `${(analysis.stress_max.value_pa / 1e6).toFixed(1)} MPa at the extreme fibre` : "not requested"],
        ["Reactions", `${(analysis.reactions_n.left / 1000).toFixed(2)} kN left / ${(analysis.reactions_n.right / 1000).toFixed(2)} kN right`],
      ]
    : [];

  return (
    <main style={{ background: "#fff", color: "#111", minHeight: "100vh", padding: "36px 0" }}>
      <div style={{ maxWidth: 760, margin: "0 auto", padding: "0 24px" }}>
        <header style={{ borderBottom: "2px solid #6e2038", paddingBottom: 12 }}>
          <p style={{ fontSize: 11, letterSpacing: "0.18em", textTransform: "uppercase", color: "#6e2038", margin: 0 }}>
            AMER Engineering Intelligence
          </p>
          <h1 style={{ fontSize: 24, margin: "6px 0 2px" }}>Beam calculation report</h1>
          <p style={{ fontSize: 12, color: "#555", margin: 0 }}>
            Generated {generated} · engine: local formula and beam service · {API_BASE}
          </p>
        </header>

        {error ? (
          <p style={{ color: "#a00", marginTop: 20 }}>{error}</p>
        ) : !analysis ? (
          <p style={{ color: "#555", marginTop: 20 }}>Building the report…</p>
        ) : (
          <>
            <section style={{ marginTop: 22 }}>
              <h2 style={{ fontSize: 14, textTransform: "uppercase", letterSpacing: "0.1em", color: "#6e2038" }}>Inputs</h2>
              <table style={{ width: "100%", fontSize: 13 }}>
                <tbody>
                  {rows.map(([k, v]) => (
                    <tr key={k}>
                      <td style={{ padding: "5px 0", color: "#555", width: "45%" }}>{k}</td>
                      <td style={{ padding: "5px 0", fontFamily: "monospace" }}>{v}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>

            <section style={{ marginTop: 22 }}>
              <h2 style={{ fontSize: 14, textTransform: "uppercase", letterSpacing: "0.1em", color: "#6e2038" }}>Results</h2>
              <table style={{ width: "100%", fontSize: 13 }}>
                <tbody>
                  {results.map(([k, v]) => (
                    <tr key={k}>
                      <td style={{ padding: "5px 0", color: "#555", width: "45%" }}>{k}</td>
                      <td style={{ padding: "5px 0", fontFamily: "monospace" }}>{v}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>

            <section style={{ marginTop: 22 }}>
              <h2 style={{ fontSize: 14, textTransform: "uppercase", letterSpacing: "0.1em", color: "#6e2038" }}>Equations</h2>
              <p style={{ fontFamily: "monospace", fontSize: 13 }}>{FORMULAS[analysis.case]}</p>
              <p style={{ fontSize: 12, color: "#555" }}>Reference: {analysis.reference}</p>
            </section>

            <section style={{ marginTop: 22 }}>
              <h2 style={{ fontSize: 14, textTransform: "uppercase", letterSpacing: "0.1em", color: "#6e2038" }}>Diagrams</h2>
              <PrintChart xs={analysis.samples.map((s) => s.x)} ys={analysis.samples.map((s) => s.deflection * 1000)} label="Deflected shape" unit="mm" invert />
              <PrintChart xs={analysis.samples.map((s) => s.x)} ys={analysis.samples.map((s) => s.moment / 1000)} label="Bending moment" unit="kNm" />
              <PrintChart xs={analysis.samples.map((s) => s.x)} ys={analysis.samples.map((s) => s.shear / 1000)} label="Shear force" unit="kN" />
            </section>

            <section style={{ marginTop: 22 }}>
              <h2 style={{ fontSize: 14, textTransform: "uppercase", letterSpacing: "0.1em", color: "#6e2038" }}>Assumptions and limits</h2>
              <ul style={{ fontSize: 12, color: "#333", paddingLeft: 18 }}>
                {analysis.assumptions.map((a) => (
                  <li key={a} style={{ marginBottom: 3 }}>{a}</li>
                ))}
                <li style={{ marginBottom: 3 }}>
                  Educational and simulation use only. This is not a design check and must not be used to approve a real structure: no partial safety factors, no code checks, no buckling or connection design.
                </li>
              </ul>
            </section>

            <footer style={{ marginTop: 26, borderTop: "1px solid #ddd", paddingTop: 10, fontSize: 11, color: "#666" }}>
              AMER Engineering Intelligence · built by Amer Karim · amerkarimahmed114@gmail.com · MIT licence
            </footer>

            <div className="no-print" style={{ marginTop: 20 }}>
              <button
                type="button"
                onClick={() => window.print()}
                style={{ background: "#6e2038", color: "#fff", border: 0, borderRadius: 8, padding: "10px 18px", fontSize: 14, cursor: "pointer" }}
              >
                Print or save as PDF
              </button>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
