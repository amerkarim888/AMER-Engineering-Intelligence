# Scope and limits

This project is an engineering workspace for learning, checking and simulating. It is **not** a design tool and its output must not be used to approve a real structure. A licensed engineer remains responsible for any real design, and this project makes no certification, code-compliance or programme-eligibility claim.

## What the beam model actually is

Three classical cases, each solved in closed form and sampled for the diagrams:

| Case | Governing moment | Governing deflection |
| --- | --- | --- |
| Simply supported, point load at midspan | M = F·L/4 at midspan | δ = F·L³/(48·E·I) at midspan |
| Simply supported, uniform load | M = w·L²/8 at midspan | δ = 5·w·L⁴/(384·E·I) at midspan |
| Cantilever, end load | M = −F·L at the fixed end | δ = F·L³/(3·E·I) at the free end |

## Assumptions the results depend on

- Linear elastic material, with a constant modulus E.
- Small deflections: the geometry is assumed not to change as the beam bends.
- Euler-Bernoulli beam theory, so shear deformation is neglected. This is inaccurate for deep beams (span-to-depth ratios below about 10).
- Prismatic, homogeneous section with a constant second moment I about the bending axis.
- Static, in-plane loading. Loads are applied gradually and do not move.
- The section is assumed not to crack, creep, buckle or yield within the range used.

## What is not modelled

- Lateral-torsional buckling, local buckling, plate buckling and web crippling.
- Shear deformation, warping and torsion.
- Concrete cracking, creep, shrinkage and prestress. A constant E for concrete is a gross simplification.
- Composite action, connection design, anchorage, bearing and shear studs.
- Fatigue, fracture and dynamic amplification.
- Seismic, wind, thermal and settlement effects.
- Code checks of any kind: no partial safety factors, no deflection limits, no utilisation ratios.
- Second-order (P-Δ) effects and frame action: each member is analysed as an isolated beam.

## The rest of the platform

- The formula library computes single relations from standard references. It does not check that a formula applies to the geometry in front of you; that judgement stays with the engineer.
- The assistant refuses questions it cannot ground, but a grounded answer can still be the wrong model for the problem.
- Document analysis reports what it can detect in a file. It does not verify that the document is correct, current or applicable.
- Retrieval returns sources with confidence. A high score means the text matched, not that the source is right.

## What a real design workflow would add

Partial factors and load combinations to a design code, a full frame or finite-element analysis, buckling and second-order checks, connection design, detailing checks, an independent check by a second engineer, and a documented approval. None of that exists here, and the interface says so on every screen that produces a number.
