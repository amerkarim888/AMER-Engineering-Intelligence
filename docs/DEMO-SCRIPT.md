# Demo script (about three minutes)

Screen recording, English, 1440×900. Start both services first.

**0:00 — Landing page.** "This is a working engineering workspace, not a mockup. Six modules run locally; the rest is labelled planned." Scroll past the capability grid to the mapping table. "Azure services are mapped to their local equivalents and marked planned, because none of them is connected."

**0:30 — Assistant.** Workspace → Assistant → click the beam example. Point at the result (9.379 mm), the substituted SI values, the assumptions, the Roark reference and the confidence. "The number comes from arithmetic against a sourced formula, and every step is on screen." Then ask something unsupported, e.g. *"what is the best colour for a bridge"*. "It refuses instead of inventing an answer."

**1:10 — Calculator.** Calculator tab, choose *Simply supported beam, central point load*, solve for `delta`, enter F=12 kN, L=4 m, E=200 GPa, I=8.53e-6 m4. "Units are converted to SI before the maths runs; give a length where a force belongs and it is rejected." Show the converter with kN → lbf.

**1:40 — Documents.** Upload `docs/demo/pump-station-spec.pdf`. Read out what the analysis found: 2 pages, ISO 9906, ASME B31.3, ACI 318, 17 quantities, 4 TBD flags. "This is extracted from the file, not typed in by me."

**2:10 — Knowledge.** Search "design flow total head duty pumps". Show the citations: document, page, score, matched terms, confidence. "Every claim points at the page it came from."

**2:30 — Projects.** Open the seeded project, add a note, show the calculation history, delete the note. "Memory is local, and deleting it is real deletion."

**2:50 — Close.** "What is not here: model calls, Azure services, Fabric dashboards. They are listed as planned or blocked with their dependency in the repository. The tests and CI are in the repo too."
