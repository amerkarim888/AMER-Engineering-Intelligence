import Link from "next/link";
import { DomainBars } from "@/components/charts";

const COVERAGE = [
  { domain: "Structural", count: 10 },
  { domain: "Fluid", count: 5 },
  { domain: "Electrical", count: 5 },
  { domain: "Mechanical", count: 4 },
  { domain: "Thermal", count: 2 },
  { domain: "Civil", count: 1 },
];

const PALETTE = [
  { name: "Obsidian", hex: "#08070B", note: "18.2:1 body text" },
  { name: "Burgundy", hex: "#6E2038", note: "9.9:1 with pearl text" },
  { name: "Emerald", hex: "#34D399", note: "10.5:1 on obsidian" },
  { name: "Pearl", hex: "#F7F3EE", note: "primary ink" },
];

const CAPABILITIES = [
  {
    title: "Verified formula engine",
    detail:
      "27 closed-form relations across six engineering domains. Every answer shows the formula, the substituted SI values, the assumptions and the reference it comes from.",
    metric: "27 formulas",
  },
  {
    title: "Engineering assistant",
    detail:
      "A question is matched to a formula, its quantities are parsed and converted, and the unknown is solved. Unsupported questions are refused, not answered loosely.",
    metric: "steps + source",
  },
  {
    title: "Document analysis",
    detail:
      "Upload a PDF and get extraction you can audit: headings, standards such as ISO and ASME, quantities with units, equations and open-item flags.",
    metric: "PDF · TXT · MD",
  },
  {
    title: "Beam lab",
    detail:
      "Move the span, load, section or material and the shear, moment and deflected shape redraw from the engine, with the governing values and their positions marked.",
    metric: "live · 3 cases",
  },
  {
    title: "Cited retrieval",
    detail:
      "BM25 ranking over your documents and notes, returning the page and chunk behind every hit, plus a confidence signal you can read instead of trust.",
    metric: "BM25 + citations",
  },
  {
    title: "Persistent project memory",
    detail:
      "Projects, notes and calculation history in a local database. Any note can be deleted by you, and every write is audited.",
    metric: "SQLite · audited",
  },
  {
    title: "Local-first security",
    detail:
      "Hashed API keys, three roles gating every write, per-key rate limiting and an audit trail. No cloud identity provider is involved.",
    metric: "3 roles · rate limit",
  },
];

const MAPPING: [string, string, string][] = [
  ["Azure AI Search (hybrid semantic + vector)", "Local BM25 index with query expansion and citations", "Planned"],
  ["Azure Functions / Container Apps", "FastAPI on uvicorn, single process, local SQLite", "Planned"],
  ["Microsoft Entra ID + managed identity", "Hashed API keys with viewer / engineer / admin roles", "Planned"],
  ["Azure Database for PostgreSQL", "SQLite file with a PostgreSQL-shaped schema", "Planned"],
  ["Application Insights", "Local audit table plus structured logs", "Planned"],
  ["Microsoft Foundry / Azure OpenAI", "No model calls at runtime — arithmetic only", "Not started"],
  ["Microsoft Fabric / Power BI", "Not implemented; no dashboard claims", "Not started"],
];

const PLANNED = [
  "Multimodal assistant (drawings, photos, CAD geometry)",
  "Neural embeddings and Azure AI Search hybrid ranking",
  "MCP server and AK MCP Hub tool registry",
  "Interactive engineering canvas and report export",
  "Browser, Edge and VS Code extensions",
  "Microsoft Entra ID, Fabric, Foundry and Power BI",
];

function Mark() {
  return (
    <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-emerald-bright/35 bg-gradient-to-br from-emerald/20 to-wine-2/30">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M4 19L12 4l8 15" stroke="#34d399" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M8.2 14h7.6" stroke="#f7f3ee" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    </span>
  );
}

export default function Home() {
  return (
    <div className="relative overflow-hidden">
      <div className="mesh" aria-hidden="true" />

      <header className="sticky top-0 z-30 border-b border-white/[0.07] bg-ink/70 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-3.5 sm:px-8">
          <Link href="/" className="flex items-center gap-3" aria-label="AMER Engineering Intelligence home">
            <Mark />
            <span className="text-[13px] font-semibold tracking-[0.2em] text-pearl">
              AMER<span className="text-emerald-bright"> / </span>ENGINEERING INTELLIGENCE
            </span>
          </Link>
          <nav className="hidden items-center gap-8 text-sm text-pearl-dim lg:flex" aria-label="Primary">
            {[
              ["Capabilities", "#capabilities"],
              ["Coverage", "#coverage"],
              ["Architecture", "#architecture"],
              ["Status", "#status"],
            ].map(([label, href]) => (
              <a key={href} href={href} className="relative transition hover:text-pearl after:absolute after:-bottom-1.5 after:left-0 after:h-px after:w-0 after:bg-emerald-bright after:transition-all hover:after:w-full">
                {label}
              </a>
            ))}
          </nav>
          <Link href="/workspace" className="btn btn-primary px-5 py-2.5 text-[13px]">
            Open workspace
          </Link>
        </div>
      </header>

      <main id="main">
        {/* -------------------------------------------------------------- hero */}
        <section className="relative z-10 grain">
          <div className="tech-grid" aria-hidden="true" />
          <div className="mx-auto grid max-w-6xl gap-14 px-5 pb-24 pt-16 sm:px-8 lg:grid-cols-[1.08fr_0.92fr] lg:items-center lg:pt-24">
            <div className="reveal">
              <span className="pill pill-live">
                <span className="live-dot" aria-hidden="true" />
                Phase 1 · running locally
              </span>

              <h1 className="display mt-7 text-[2.75rem] font-semibold sm:text-6xl lg:text-[4.25rem]">
                <span className="metal-text">An engineering workspace</span>
                <br />
                <span className="metal-text">that </span>
                <span className="serif-accent text-[#f0d8dc]">shows its work.</span>
              </h1>

              <p className="mt-7 max-w-xl text-[15px] leading-relaxed text-pearl-dim">
                Calculations you can check, documents you can audit, and retrieval that cites the page
                it came from. Every answer is arithmetic against a sourced formula library — not a
                confident-sounding guess. Built by Amer Karim for engineers who have to defend a number.
              </p>

              <div className="mt-9 flex flex-wrap items-center gap-3">
                <Link href="/workspace" className="btn btn-primary">
                  Launch the workspace
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                    <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </Link>
                <a href="#capabilities" className="btn btn-ghost">
                  See what runs today
                </a>
              </div>

              <dl className="mt-11 grid max-w-lg grid-cols-3 gap-4 border-t border-white/10 pt-7">
                {[
                  ["27", "verified formulas"],
                  ["79", "automated tests"],
                  ["0", "paid services"],
                ].map(([value, label]) => (
                  <div key={label}>
                    <dt className="mono text-[26px] text-pearl">{value}</dt>
                    <dd className="mt-1 text-[10px] uppercase tracking-[0.16em] text-pearl-dim">{label}</dd>
                  </div>
                ))}
              </dl>
            </div>

            <div className="reveal relative" style={{ animationDelay: "140ms" }}>
              <div className="float-soft relative mx-auto max-w-[360px]">
                <div className="ring-orbit" aria-hidden="true" />
                <div className="portrait-frame">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src="/assets/portrait-founder.webp"
                    alt="Portrait of Amer Karim, founder of AMER Engineering Intelligence"
                    width={800}
                    height={800}
                    className="h-auto w-full object-cover"
                    loading="eager"
                  />
                  <div className="absolute inset-x-0 bottom-0 z-10 p-5">
                    <p className="text-[15px] font-semibold text-pearl">Amer Karim</p>
                    <p className="mt-1 text-[10px] uppercase tracking-[0.2em] text-[#8df0c8]">
                      Founder · Civil engineering · Builder
                    </p>
                  </div>
                </div>

                <div className="glass-static absolute -bottom-8 -left-6 hidden w-[230px] p-4 sm:block">
                  <p className="text-[9px] uppercase tracking-[0.2em] text-pearl-dim">Verified answer</p>
                  <p className="mono mt-2 text-[13px] text-emerald-bright">0.009379 m</p>
                  <p className="mt-1 text-[10px] leading-relaxed text-pearl-dim">
                    F·L³/48EI · Roark 8th ed. · SI substituted
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ------------------------------------------------------------ palette */}
        <section className="relative z-10 border-y border-white/[0.07] bg-ink-2/60">
          <div className="mx-auto max-w-6xl px-5 py-10 sm:px-8">
            <div className="flex flex-wrap items-end justify-between gap-6">
              <div>
                <p className="eyebrow">Visual identity</p>
                <h2 className="mt-2 text-xl font-semibold text-pearl">Black hoodie, burgundy lining, emerald thread</h2>
              </div>
              <p className="max-w-md text-xs leading-relaxed text-pearl-dim">
                Burgundy carries the depth, emerald the signal, pearl the words. Contrast is measured,
                not assumed: burgundy stays in surfaces and large graphics because it cannot carry
                small text, and every text pair below clears WCAG AA.
              </p>
            </div>
            <ul className="mt-7 grid grid-cols-2 gap-4 sm:grid-cols-4">
              {PALETTE.map((c) => (
                <li key={c.name} className="glass-static overflow-hidden">
                  <div className="h-16 w-full" style={{ backgroundColor: c.hex }} aria-hidden="true" />
                  <div className="p-3">
                    <p className="text-xs font-medium text-pearl">{c.name}</p>
                    <p className="mono mt-0.5 text-[10px] text-pearl-dim">{c.hex}</p>
                    <p className="mt-1 text-[10px] text-pearl-dim">{c.note}</p>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* ------------------------------------------------------- capabilities */}
        <section id="capabilities" className="relative z-10">
          <div className="mx-auto max-w-6xl px-5 py-24 sm:px-8">
            <div className="max-w-2xl">
              <p className="eyebrow">What runs today</p>
              <h2 className="mt-3 text-3xl font-semibold tracking-tight text-pearl sm:text-[2.6rem]">
                Seven working modules, each one inspectable
              </h2>
              <p className="mt-4 text-sm leading-relaxed text-pearl-dim">
                Implemented, tested and running in the repository you are looking at. Anything that
                needs a paid cloud service is listed as planned, not hidden behind a switch that does
                nothing.
              </p>
            </div>

            <ul className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {CAPABILITIES.map((c) => (
                <li key={c.title} className="glass card-lift p-6">
                  <div className="flex items-center justify-between gap-3">
                    <span className="pill pill-live">Live</span>
                    <span className="mono text-[10px] uppercase tracking-[0.12em] text-pearl-dim">{c.metric}</span>
                  </div>
                  <h3 className="mt-5 text-[17px] font-semibold text-pearl">{c.title}</h3>
                  <p className="mt-3 text-sm leading-relaxed text-pearl-dim">{c.detail}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* ----------------------------------------------------------- coverage */}
        <section id="coverage" className="relative z-10 border-t border-white/[0.07] bg-ink-2/50">
          <div className="mx-auto grid max-w-6xl gap-14 px-5 py-24 sm:px-8 lg:grid-cols-[0.95fr_1.05fr] lg:items-center">
            <div>
              <p className="eyebrow">Coverage</p>
              <h2 className="mt-3 text-3xl font-semibold tracking-tight text-pearl sm:text-[2.6rem]">
                Real formulas, not a feature list
              </h2>
              <p className="mt-4 text-sm leading-relaxed text-pearl-dim">
                Each formula is a closed-form relation with a named reference, assumptions and a
                solver for every variable — forward and inverse. Add one entry and the API, the
                calculator and the assistant pick it up.
              </p>
              <div className="mt-7 flex flex-wrap gap-2">
                {["Euler buckling", "Darcy-Weisbach", "Reynolds", "Three-phase power", "Manning", "Torsional shear"].map((t) => (
                  <span key={t} className="pill">{t}</span>
                ))}
              </div>
            </div>
            <div className="glass-static p-7">
              <DomainBars data={COVERAGE} />
              <div className="divider-glow my-6" />
              <p className="text-xs leading-relaxed text-pearl-dim">
                Every value is converted to SI before the mathematics runs, and a quantity of the
                wrong dimension is rejected rather than quietly accepted.
              </p>
            </div>
          </div>
        </section>

        {/* ----------------------------------------------------------- workflow */}
        <section className="relative z-10 border-t border-white/[0.07]">
          <div className="mx-auto max-w-6xl px-5 py-24 sm:px-8">
            <div className="grid gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:items-start">
              <div>
                <p className="eyebrow">How an answer is produced</p>
                <h2 className="mt-3 text-3xl font-semibold tracking-tight text-pearl sm:text-[2.6rem]">
                  Deterministic by design
                </h2>
                <p className="mt-4 text-sm leading-relaxed text-pearl-dim">
                  The assistant is a matcher over a verified library, not a language model writing
                  prose about engineering. When it cannot ground a question it says so. That limit is
                  the feature: a wrong number delivered smoothly is worse than no number.
                </p>
              </div>
              <ol className="space-y-4">
                {[
                  ["01", "Match", "The question is matched to a formula by domain, name and tags. The match and its score come back with the answer."],
                  ["02", "Parse and convert", "Quantities are read with their units and converted to SI. A unit of the wrong dimension is rejected."],
                  ["03", "Solve", "The requested variable is solved, forward or inverse. Missing inputs are named, never assumed."],
                  ["04", "Explain", "The response carries the equation, substituted values, assumptions, reference and confidence."],
                ].map(([n, title, body]) => (
                  <li key={n} className="glass card-lift flex gap-5 p-5">
                    <span className="mono shrink-0 bg-gradient-to-b from-emerald-bright to-wine-3 bg-clip-text text-sm text-transparent">{n}</span>
                    <div>
                      <p className="text-sm font-semibold text-pearl">{title}</p>
                      <p className="mt-1 text-sm leading-relaxed text-pearl-dim">{body}</p>
                    </div>
                  </li>
                ))}
              </ol>
            </div>
          </div>
        </section>

        {/* ------------------------------------------------------- architecture */}
        <section id="architecture" className="relative z-10 border-t border-white/[0.07] bg-ink-2/50">
          <div className="mx-auto max-w-6xl px-5 py-24 sm:px-8">
            <p className="eyebrow">Architecture</p>
            <h2 className="mt-3 max-w-2xl text-3xl font-semibold tracking-tight text-pearl sm:text-[2.6rem]">
              Three layers, no hidden services
            </h2>

            <div className="mt-12 grid gap-4 lg:grid-cols-3">
              {[
                {
                  layer: "Interface",
                  tech: "Next.js 15 · React 19 · TypeScript · Tailwind",
                  points: ["Server-rendered landing page", "Five-tool client workspace", "Accessible, reduced-motion aware"],
                },
                {
                  layer: "Service",
                  tech: "Python 3.10+ · FastAPI · Pydantic",
                  points: ["Formula engine with unit algebra", "Document extraction and analysis", "BM25, roles, rate limiting, audit"],
                },
                {
                  layer: "Storage",
                  tech: "SQLite (PostgreSQL-shaped schema)",
                  points: ["Projects, notes, calculation history", "Document text and retrieval chunks", "Hashed keys and audit trail"],
                },
              ].map((l, i) => (
                <div key={l.layer} className="glass p-6">
                  <div className="flex items-center justify-between">
                    <span className="mono text-[10px] uppercase tracking-[0.2em] text-pearl-dim">Layer {i + 1}</span>
                    <span className="pill pill-live">Local</span>
                  </div>
                  <h3 className="mt-4 text-lg font-semibold text-pearl">{l.layer}</h3>
                  <p className="mt-1 text-[11px] text-emerald-bright/90">{l.tech}</p>
                  <ul className="mt-4 space-y-2 text-sm text-pearl-dim">
                    {l.points.map((p) => (
                      <li key={p} className="flex gap-2">
                        <span className="mt-[7px] h-1 w-1 shrink-0 rounded-full bg-wine-3" aria-hidden="true" />
                        {p}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>

            <div className="glass-static mt-6 p-6">
              <p className="text-sm font-semibold text-pearl">Microsoft technology mapping</p>
              <p className="mt-1 text-sm text-pearl-dim">
                The brief asks for an Azure-native platform. This phase implements the local
                equivalent of each layer and states plainly what is not built yet.
              </p>
              <div className="mt-5 overflow-x-auto scroll-thin">
                <table className="w-full min-w-[640px] text-left text-sm">
                  <thead>
                    <tr className="text-[10px] uppercase tracking-[0.14em] text-pearl-dim">
                      <th className="border-b border-white/10 pb-3 pr-4 font-medium">Specified service</th>
                      <th className="border-b border-white/10 pb-3 pr-4 font-medium">What exists here</th>
                      <th className="border-b border-white/10 pb-3 font-medium">State</th>
                    </tr>
                  </thead>
                  <tbody>
                    {MAPPING.map(([service, local, state]) => (
                      <tr key={service} className="align-top">
                        <td className="border-b border-white/5 py-3 pr-4 text-pearl">{service}</td>
                        <td className="border-b border-white/5 py-3 pr-4 text-pearl-dim">{local}</td>
                        <td className="border-b border-white/5 py-3">
                          <span className={state === "Planned" ? "pill pill-planned" : "pill"}>{state}</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </section>

        {/* ------------------------------------------------------------- status */}
        <section id="status" className="relative z-10 border-t border-white/[0.07]">
          <div className="mx-auto max-w-6xl px-5 py-24 sm:px-8">
            <div className="grid gap-12 lg:grid-cols-2">
              <div>
                <p className="eyebrow">Honest scope</p>
                <h2 className="mt-3 text-3xl font-semibold tracking-tight text-pearl sm:text-[2.6rem]">
                  Implemented, and not yet implemented
                </h2>
                <p className="mt-4 text-sm leading-relaxed text-pearl-dim">
                  The specification behind this platform is far larger than phase 1. Everything on the
                  right is architecture and intent, and it is labelled that way in the repository too.
                </p>

                <div className="glass-static mt-8 p-6">
                  <p className="text-[10px] uppercase tracking-[0.2em] text-pearl-dim">Verification</p>
                  <ul className="mt-4 space-y-3 text-sm text-pearl-dim">
                    {[
                      "79 pytest tests: formula values, unit algebra, beam load cases, boundary values, retrieval ranking, document analysis, API auth and audit.",
                      "GitHub Actions CI runs the Python suite and a production Next.js build on every push.",
                      "Keyboard navigation, visible focus rings, labelled controls and reduced-motion support.",
                    ].map((t) => (
                      <li key={t} className="flex items-start gap-3">
                        <span className="pill pill-live shrink-0">Pass</span>
                        <span>{t}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <div className="glass-static p-6">
                <p className="text-[10px] uppercase tracking-[0.2em] text-pearl-dim">Planned for later phases</p>
                <ul className="mt-4 space-y-3">
                  {PLANNED.map((p) => (
                    <li key={p} className="flex items-start gap-3 text-sm text-pearl-dim">
                      <span className="pill pill-planned shrink-0">Planned</span>
                      <span>{p}</span>
                    </li>
                  ))}
                </ul>
                <p className="mt-6 border-t border-white/10 pt-4 text-xs leading-relaxed text-pearl-dim">
                  No paid resource is provisioned by this project, and nothing here claims a Microsoft
                  certification or program eligibility.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* ---------------------------------------------------------------- cta */}
        <section className="relative z-10 border-t border-white/[0.07]">
          <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8">
            <div className="glass-strong grain relative flex flex-col items-start justify-between gap-6 overflow-hidden p-9 sm:flex-row sm:items-center">
              <div>
                <h2 className="text-2xl font-semibold text-pearl">Run it on your own machine</h2>
                <p className="mt-2 max-w-xl text-sm text-pearl-dim">
                  Two commands start the API and the interface. No account, no key, no cloud bill.
                </p>
              </div>
              <Link href="/workspace" className="btn btn-primary shrink-0">
                Open the workspace
              </Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="relative z-10 border-t border-white/[0.07]">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-5 py-10 text-sm text-pearl-dim sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <p>AMER Engineering Intelligence · Built by Amer Karim</p>
          <div className="flex flex-wrap items-center gap-5">
            <a href="mailto:amerkarimahmed114@gmail.com" className="transition hover:text-pearl">
              amerkarimahmed114@gmail.com
            </a>
            <a href="https://github.com/amerkarim888" className="transition hover:text-pearl" rel="noopener">
              GitHub
            </a>
            <a href="https://eng-amer-karim.pages.dev" className="transition hover:text-pearl" rel="noopener">
              Portfolio
            </a>
            <span className="mono text-[10px] uppercase tracking-[0.16em]">MIT licensed</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
