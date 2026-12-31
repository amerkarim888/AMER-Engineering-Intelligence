"use client";

export type BeamKind = "ss-point" | "ss-udl" | "cantilever";

/** Deflected shape of a beam, plotted from the same formulas the engine solves. */
export function BeamCurve({
  kind,
  L,
  E,
  I,
  F = 0,
  w = 0,
}: {
  kind: BeamKind;
  L: number;
  E: number;
  I: number;
  F?: number;
  w?: number;
}) {
  if (!(L > 0) || !(E > 0) || !(I > 0)) return null;

  const samples = 64;
  const points: { x: number; y: number }[] = [];
  let peak = 0;

  for (let i = 0; i <= samples; i += 1) {
    const x = (L * i) / samples;
    let y = 0;
    if (kind === "ss-point") {
      const xx = x <= L / 2 ? x : L - x;
      y = -(F * xx * (3 * L * L - 4 * xx * xx)) / (48 * E * I);
    } else if (kind === "ss-udl") {
      y = -(w * x * (L ** 3 - 2 * L * x * x + x ** 3)) / (24 * E * I);
    } else {
      y = -(F * x * x * (3 * L - x)) / (6 * E * I);
    }
    if (!Number.isFinite(y)) y = 0;
    points.push({ x, y });
    peak = Math.max(peak, Math.abs(y));
  }

  const W = 560;
  const H = 200;
  const padX = 34;
  const padY = 34;
  const sx = (x: number) => padX + (x / L) * (W - 2 * padX);
  const sy = (y: number) => H / 2 + (peak > 0 ? (y / peak) * (H / 2 - padY) : 0);
  const path = points.map((p, i) => `${i === 0 ? "M" : "L"}${sx(p.x).toFixed(1)} ${sy(p.y).toFixed(1)}`).join(" ");
  const mid = points[Math.floor(points.length / 2)];
  const peakMm = peak * 1000;

  return (
    <figure className="mt-4">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label={`Deflected shape, peak ${peakMm.toFixed(2)} millimetres`}>
        <defs>
          <linearGradient id="beamLine" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#a63a56" />
            <stop offset="55%" stopColor="#34d399" />
            <stop offset="100%" stopColor="#a63a56" />
          </linearGradient>
          <linearGradient id="beamFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="rgba(166,58,86,0.28)" />
            <stop offset="100%" stopColor="rgba(52,211,153,0.02)" />
          </linearGradient>
        </defs>

        <line x1={padX} y1={H / 2} x2={W - padX} y2={H / 2} stroke="rgba(255,255,255,0.18)" strokeDasharray="4 6" />
        <path d={`${path} L${sx(L)} ${H / 2} L${sx(0)} ${H / 2} Z`} fill="url(#beamFill)" opacity={0.7} />
        <path d={path} fill="none" stroke="url(#beamLine)" strokeWidth={2.5} strokeLinecap="round" />

        <circle cx={sx(mid.x)} cy={sy(mid.y)} r={4.5} fill="#34d399" />
        <text x={sx(mid.x)} y={sy(mid.y) + (mid.y < 0 ? 20 : -12)} textAnchor="middle" fill="#f7f3ee" fontSize="11" fontFamily="monospace">
          {peakMm.toFixed(2)} mm
        </text>
        <text x={padX} y={H - 8} fill="#cec6bd" fontSize="10" fontFamily="monospace">0</text>
        <text x={W - padX} y={H - 8} textAnchor="end" fill="#cec6bd" fontSize="10" fontFamily="monospace">L = {L.toFixed(2)} m</text>
      </svg>
      <figcaption className="mt-1 text-[11px] text-pearl-dim">
        Deflected shape computed in the browser from the same formula the engine solved.
      </figcaption>
    </figure>
  );
}

/** Formula coverage by domain, drawn from the live catalogue counts. */
export function DomainBars({ data }: { data: { domain: string; count: number }[] }) {
  const max = Math.max(...data.map((d) => d.count), 1);
  const total = data.reduce((sum, d) => sum + d.count, 0);
  return (
    <div role="img" aria-label={`Formula coverage: ${data.map((d) => `${d.domain} ${d.count}`).join(", ")}`}>
      <ul className="space-y-3">
        {data.map((d, i) => (
          <li key={d.domain} className="group grid grid-cols-[96px_1fr_34px] items-center gap-3">
            <span className="text-xs uppercase tracking-[0.12em] text-pearl-dim">{d.domain}</span>
            <span className="relative h-2.5 overflow-hidden rounded-full bg-white/[0.06]">
              <span
                className="absolute inset-y-0 left-0 rounded-full transition-all duration-700 ease-out group-hover:brightness-125"
                style={{
                  width: `${Math.max(6, (d.count / max) * 100)}%`,
                  background:
                    i % 2 === 0
                      ? "linear-gradient(90deg,#6e2038,#a63a56)"
                      : "linear-gradient(90deg,#047857,#34d399)",
                }}
              />
            </span>
            <span className="mono text-right text-xs text-pearl">{d.count}</span>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-[11px] uppercase tracking-[0.14em] text-pearl-dim">{total} formulas · 6 domains · all unit-checked</p>
    </div>
  );
}
