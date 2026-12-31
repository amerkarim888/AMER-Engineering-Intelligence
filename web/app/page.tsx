import Link from "next/link";

const CAPABILITIES = [
  {
    title: "Verified formula engine",
    detail:
      "27 closed-form relations across structural, fluid, thermal, electrical, mechanical and civil engineering. Every answer shows the formula, the substituted SI values, the assumptions and the reference it comes from.",
    metric: "27 formulas · 6 domains",
  },
  {
    title: "Document analysis",
    detail:
      "Upload a PDF or text file and get extraction you can audit: page count, detected headings, standards referenced (ISO, ASME, ACI, IEC), quantities with units, equations and open-item flags such as TBD or unverified assumptions.",
    metric: "PDF · TXT · MD · CSV",
  },
  {
    title: "Cited retrieval",
    detail:
      "BM25 ranking over your own documents and project notes, with the document, page and chunk behind every hit, plus a confidence signal you can read instead of trust blindly.",
    metric: "BM25 + query expansion",
  },
  {
    title: "Persistent project memory",
    detail:
      "Projects, notes and calculation history live in a local SQLite database. You can delete any note, and every write is recorded in an audit trail.",
    metric: "SQLite · user-controlled deletion",
  },
  {
    title: "Engineering calculator",
    detail:
      "Pick a formula, enter values in the units you actually use, and solve for any variable, forward or inverse. Millimetres, kilonewtons and megapascals are converted to SI before the maths runs.",
    metric: "Inverse solving · unit checks",
  },
  {
    title: "Local-first security",
    detail:
      "API keys are stored as salted hashes, roles gate every write, requests are rate limited and mutations are audited. No cloud identity provider is involved in this phase.",
    metric: "3 roles · rate limit · audit",
  },
];

const PLANNED = [
  "Multimodal assistant (drawings, photos, CAD geometry) — requires a hosted model provider",
  "Native CAD/DWG parsing — needs a licensed converter",
  "Neural embeddings and Azure AI Search hybrid ranking",
  "MCP server and AK MCP Hub tool registry",
  "Interactive engineering canvas and report export",
  "Browser, Edge and VS Code extensions",
  "Microsoft Entra ID, Fabric, Foundry and Power BI integrations",
];

const MAPPING = [
  ["Azure AI Search (hybrid semantic + vector)", "Local BM25 index with query expansion and citations", "Planned"],
  ["Azure Functions / Container Apps", "FastAPI on uvicorn, single process, local SQLite", "Planned"],
  ["Microsoft Entra ID + managed identity", "Hashed API keys with viewer / engineer / admin roles", "Planned"],
  ["Azure Database for PostgreSQL", "SQLite file with a PostgreSQL-shaped schema", "Planned"],
  ["Application Insights", "Local audit table plus structured logs", "Planned"],
  ["Microsoft Foundry / Azure OpenAI", "No model calls at runtime — arithmetic only", "Not started"],
  ["Microsoft Fabric / Power BI", "Not implemented; no dashboard claims", "Not started"],
];

function Mark() {
  return (
    <span className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-emerald-bright/40 bg-emerald/10">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M4 19L12 4l8 15" stroke="#34d399" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M8.2 14h7.6" stroke="#f4f7f5" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    </span>
  );
}

export default function Home() {
  return (
    <div className="relative overflow-hidden">
      <div className="aurora" aria-hidden="true" />

      <header className="relative z-20 border-b border-white/5">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-4 sm:px-8">
          <Link href="/" className="flex items-center gap-3" aria-label="AMER Engineering Intelligence home">
            <Mark />
            <span className="text-sm font-semibold tracking-[0.18em] text-pearl">
              AMER<span className="text-emerald-bright"> / </span>ENGINEERING INTELLIGENCE
            </span>
          </Link>
          <nav className="hidden items-center gap-7 text-sm text-pearl-dim md:flex" aria-label="Primary">
            <a href="#capabilities" className="transition hover:text-pearl">
              Capabilities
            </a>
            <a href="#architecture" className="transition hover:text-pearl">
              Architecture
            </a>
            <a href="#status" className="transition hover:text-pearl">
              Status
            </a>
            <Link href="/workspace" className="transition hover:text-pearl">
              Workspace
            </Link>
          </nav>
          <Link href="/workspace" className="btn btn-primary">
            Open workspace
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </Link>
        </div>
      </header>

      <main id="main">
        {/* ---------------------------------------------------------------- hero */}
        <section className="relative z-10">
          <div className="tech-grid" aria-hidden="true" />
          <div className="mx-auto grid max-w-6xl gap-14 px-5 pb-20 pt-16 sm:px-8 lg:grid-cols-[1.05fr_0.95fr] lg:items-center lg:pt-24">
            <div className="reveal">
              <span className="pill pill-live">
                <span className="live-dot" aria-hidden="true" />
                Phase 1 · running locally
              </span>
              <h1 className="mt-6 text-4xl font-semibold leading-[1.06] tracking-tight sm:text-5xl lg:text-[3.4rem]">
                <span className="metal-text">An engineering workspace</span>
                <br />
                <span className="metal-text">that shows its work.</span>
              </h1>
              <p className="mt-6 max-w-xl text-base leading-relaxed text-pearl-dim">
                Calculations you can check, documents you can audit and retrieval that cites its
                source. Every answer is arithmetic against a sourced formula library, not a
                confident-sounding guess. Built by Amer Karim for engineering teams that need to
                defend a number.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Link href="/workspace" className="btn btn-primary">
                  Launch the workspace
                </Link>
                <a href="#capabilities" className="btn btn-ghost">
                  See what runs today
                </a>
              </div>

              <dl className="mt-10 grid max-w-lg grid-cols-3 gap-4 border-t border-white/10 pt-6">
                {[
                  ["27", "verified formulas"],
                  ["36", "automated tests"],
                  ["0", "paid services"],
                ].map(([value, label]) => (
                  <div key={label}>
                    <dt className="mono text-2xl text-pearl">{value}</dt>
                    <dd className="mt-1 text-xs uppercase tracking-[0.14em] text-pearl-dim">{label}</dd>
                  </div>
                ))}
              </dl>
            </div>

            <div className="reveal relative" style={{ animationDelay: "120ms" }}>
              <div className="float-soft relative mx-auto max-w-sm">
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
                    <p className="text-sm font-semibold text-pearl">Amer Karim</p>
                    <p className="mt-1 text-xs uppercase tracking-[0.18em] text-emerald-bright/90">
                      Founder · Civil engineering student · Builder
                    </p>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
                  <span className="pill">SI enforced</span>
                  <span className="pill">Formula · steps · source</span>
                  <span className="pill">Local only</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* -------------------------------------------------------- capabilities */}
        <section id="capabilities" className="relative z-10 border-t border-white/5 bg-obsidian-800/40">
          <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
            <div className="max-w-2xl">
              <p className="mono text-xs uppercase tracking-[0.24em] text-emerald-bright">What runs today</p>
              <h2 className="mt-3 text-3xl font-semibold tracking-tight text-pearl sm:text-4xl">
                Six working modules, each one inspectable
              </h2>
              <p className="mt-4 text-sm leading-relaxed text-pearl-dim">
                These are implemented, tested and running in the repository you are looking at.
                Anything that needs a paid cloud service is listed further down as planned, not
                simulated behind a switch that does nothing.
              </p>
            </div>

            <ul className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {CAPABILITIES.map((c) => (
                <li key={c.title} className="glass group rounded-2xl p-6 transition hover:border-emerald-bright/30">
                  <div className="flex items-center justify-between">
                    <span className="pill pill-live">Live</span>
                    <span className="mono text-[10px] uppercase tracking-[0.14em] text-pearl-dim">{c.metric}</span>
                  </div>
                  <h3 className="mt-5 text-lg font-semibold text-pearl">{c.title}</h3>
                  <p className="mt-3 text-sm leading-relaxed text-pearl-dim">{c.detail}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* ---------------------------------------------------------- workflow */}
        <section className="relative z-10 border-t border-white/5">
          <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
            <div className="grid gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:items-start">
              <div>
                <p className="mono text-xs uppercase tracking-[0.24em] text-emerald-bright">How an answer is produced</p>
                <h2 className="mt-3 text-3xl font-semibold tracking-tight text-pearl">
                  Deterministic by design
                </h2>
                <p className="mt-4 text-sm leading-relaxed text-pearl-dim">
                  The assistant is a matcher over a verified library, not a language model writing
                  prose about engineering. When it cannot ground a question, it says so and lists
                  what it can compute. That limitation is the feature: a wrong number presented
                  smoothly is worse than no number.
                </p>
              </div>
              <ol className="space-y-4">
                {[
                  ["01", "Match", "The question is matched to a formula by domain, name and tags. The match and its score are returned with the answer."],
                  ["02", "Parse and convert", "Quantities are read with their units and converted to SI. A unit of the wrong dimension is rejected instead of quietly accepted."],
                  ["03", "Solve", "The requested variable is solved, forward or inverse, by arithmetic. Missing inputs are named rather than assumed."],
                  ["04", "Explain", "The response carries the equation, the substituted values, assumptions, the reference and a confidence value."],
                ].map(([n, title, body]) => (
                  <li key={n} className="glass flex gap-5 rounded-xl p-5">
                    <span className="mono text-sm text-emerald-bright">{n}</span>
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

        {/* -------------------------------------------------------- architecture */}
        <section id="architecture" className="relative z-10 border-t border-white/5 bg-obsidian-800/40">
          <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
            <p className="mono text-xs uppercase tracking-[0.24em] text-emerald-bright">Architecture</p>
            <h2 className="mt-3 max-w-2xl text-3xl font-semibold tracking-tight text-pearl sm:text-4xl">
              Three layers, no hidden services
            </h2>

            <div className="mt-12 grid gap-4 lg:grid-cols-3">
              {[
                {
                  layer: "Interface",
                  tech: "Next.js 15 · React 19 · TypeScript · Tailwind",
                  points: ["Server-rendered landing page", "Client workspace with five tools", "Accessible, reduced-motion aware"],
                },
                {
                  layer: "Service",
                  tech: "Python 3.10+ · FastAPI · Pydantic",
                  points: ["Formula engine with unit algebra", "Document extraction and analysis", "BM25 retrieval, roles, rate limiting, audit"],
                },
                {
                  layer: "Storage",
                  tech: "SQLite (PostgreSQL-shaped schema)",
                  points: ["Projects, notes, calculation history", "Document text and retrieval chunks", "Hashed keys and audit trail"],
                },
              ].map((l, i) => (
                <div key={l.layer} className="glass rounded-2xl p-6">
                  <div className="flex items-center justify-between">
                    <span className="mono text-[10px] uppercase tracking-[0.2em] text-pearl-dim">Layer {i + 1}</span>
                    <span className="pill pill-live">Local</span>
                  </div>
                  <h3 className="mt-4 text-lg font-semibold text-pearl">{l.layer}</h3>
                  <p className="mt-1 text-xs text-emerald-bright/90">{l.tech}</p>
                  <ul className="mt-4 space-y-2 text-sm text-pearl-dim">
                    {l.points.map((p) => (
                      <li key={p} className="flex gap-2">
                        <span className="mt-[7px] h-1 w-1 shrink-0 rounded-full bg-emerald-bright/70" aria-hidden="true" />
                        {p}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>

            <div className="glass mt-6 rounded-2xl p-6">
              <p className="text-sm font-semibold text-pearl">Microsoft technology mapping</p>
              <p className="mt-1 text-sm text-pearl-dim">
                The specification asks for an Azure-native platform. This phase implements the local
                equivalent of each layer and states plainly what is not built yet.
              </p>
              <div className="mt-5 overflow-x-auto scroll-thin">
                <table className="w-full min-w-[640px] border-collapse text-left text-sm">
                  <thead>
                    <tr className="text-xs uppercase tracking-[0.12em] text-pearl-dim">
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

        {/* -------------------------------------------------------------- status */}
        <section id="status" className="relative z-10 border-t border-white/5">
          <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
            <div className="grid gap-12 lg:grid-cols-2">
              <div>
                <p className="mono text-xs uppercase tracking-[0.24em] text-emerald-bright">Honest scope</p>
                <h2 className="mt-3 text-3xl font-semibold tracking-tight text-pearl">
                  Implemented, and not yet implemented
                </h2>
                <p className="mt-4 text-sm leading-relaxed text-pearl-dim">
                  The specification behind this platform is much larger than phase 1. Everything in
                  the right-hand list is architecture and intent, not a working integration, and it
                  is labelled that way in the repository too.
                </p>

                <div className="glass mt-8 rounded-2xl p-6">
                  <p className="mono text-[10px] uppercase tracking-[0.2em] text-pearl-dim">Verification</p>
                  <ul className="mt-4 space-y-3 text-sm text-pearl-dim">
                    <li className="flex items-start gap-3">
                      <span className="pill pill-live">Pass</span>
                      <span>36 pytest tests: formula values, unit algebra, retrieval ranking, document analysis, API auth and audit.</span>
                    </li>
                    <li className="flex items-start gap-3">
                      <span className="pill pill-live">Pass</span>
                      <span>GitHub Actions CI runs the Python suite and a production Next.js build on every push.</span>
                    </li>
                    <li className="flex items-start gap-3">
                      <span className="pill pill-live">Pass</span>
                      <span>Keyboard navigation, visible focus rings, labelled controls and reduced-motion support.</span>
                    </li>
                  </ul>
                </div>
              </div>

              <div className="glass rounded-2xl p-6">
                <p className="mono text-[10px] uppercase tracking-[0.2em] text-pearl-dim">Planned for later phases</p>
                <ul className="mt-4 space-y-3">
                  {PLANNED.map((p) => (
                    <li key={p} className="flex items-start gap-3 text-sm text-pearl-dim">
                      <span className="pill pill-planned shrink-0">Planned</span>
                      <span>{p}</span>
                    </li>
                  ))}
                </ul>
                <p className="mt-6 border-t border-white/10 pt-4 text-xs leading-relaxed text-pearl-dim">
                  No paid resource is provisioned by this project, and nothing here claims a
                  Microsoft certification or program eligibility.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* ----------------------------------------------------------------- cta */}
        <section className="relative z-10 border-t border-white/5 bg-obsidian-800/50">
          <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8">
            <div className="glass-strong flex flex-col items-start justify-between gap-6 rounded-2xl p-8 sm:flex-row sm:items-center">
              <div>
                <h2 className="text-2xl font-semibold text-pearl">Run it on your own machine</h2>
                <p className="mt-2 max-w-xl text-sm text-pearl-dim">
                  Two commands start the API and the interface. No account, no key, no cloud bill.
                  The README has the full setup and a demo dataset.
                </p>
              </div>
              <Link href="/workspace" className="btn btn-primary shrink-0">
                Open the workspace
              </Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="relative z-10 border-t border-white/5">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-5 py-10 text-sm text-pearl-dim sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <p>AMER Engineering Intelligence · Built by Amer Karim</p>
          <div className="flex flex-wrap items-center gap-5">
            <a
              href="mailto:amerkarimahmed114@gmail.com"
              className="transition hover:text-pearl"
            >
              amerkarimahmed114@gmail.com
            </a>
            <a href="https://github.com/amerkarim888" className="transition hover:text-pearl" rel="noopener">
              GitHub
            </a>
            <a href="https://eng-amer-karim.pages.dev" className="transition hover:text-pearl" rel="noopener">
              Portfolio
            </a>
            <span className="mono text-xs uppercase tracking-[0.14em]">MIT licensed</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
