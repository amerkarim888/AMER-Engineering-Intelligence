"""Beam analysis: reactions, shear, moment and deflected shape.

Three classical cases, all simply supported or cantilever, all elastic and
Euler-Bernoulli. The distributions here are the ones a first course derives, and
the maximum deflection returned by `analyse()` is checked against the closed-form
expressions in `formulas.py` by the test suite, so the diagram and the formula
library can never drift apart.

Sign convention: x runs from the left support, downward deflection is negative,
sagging moment is positive, shear is positive when the left-hand segment is
pushed up.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Dict, List, Literal, Tuple

Case = Literal["ss-point", "ss-udl", "cantilever"]

CASES: Dict[str, dict] = {
    "ss-point": {
        "name": "Simply supported, point load at midspan",
        "short": "Point load",
        "requires": ("F",),
        "formula_id": "beam-deflection-point",
        "reference": "Roark's Formulas for Stress and Strain, 8th ed., table 8.1",
    },
    "ss-udl": {
        "name": "Simply supported, uniformly distributed load",
        "short": "Uniform load",
        "requires": ("w",),
        "formula_id": "beam-deflection-udl",
        "reference": "Roark's Formulas for Stress and Strain, 8th ed., table 8.1",
    },
    "cantilever": {
        "name": "Cantilever, point load at the free end",
        "short": "Cantilever",
        "requires": ("F",),
        "formula_id": "cantilever-deflection",
        "reference": "Roark's Formulas for Stress and Strain, 8th ed., table 8.1",
    },
}

ASSUMPTIONS = (
    "Linear elastic material, small deflections",
    "Euler-Bernoulli beam theory (shear deformation neglected)",
    "Prismatic section, constant E and I",
    "Loads applied statically and in the plane of bending",
)


@dataclass
class BeamResult:
    case: str
    length: float
    samples: List[dict]
    reaction_left: float
    reaction_right: float
    shear_max: Tuple[float, float]
    moment_max: Tuple[float, float]
    deflection_max: Tuple[float, float]
    formula_id: str
    reference: str


def _check(case: str, L: float, E: float, I: float, F: float, w: float) -> None:
    if case not in CASES:
        raise ValueError(f"Unknown case '{case}'. Use one of: {', '.join(CASES)}")
    for name, value in (("L", L), ("E", E), ("I", I)):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a positive number.")
    if case in ("ss-point", "cantilever"):
        if not isfinite(F):
            raise ValueError("F must be a finite number.")
    else:
        if not isfinite(w):
            raise ValueError("w must be a finite number.")


def _shear_moment(case: str, x: float, L: float, F: float, w: float) -> Tuple[float, float]:
    if case == "ss-point":
        v = F / 2 if x < L / 2 else -F / 2
        m = F * x / 2 if x <= L / 2 else F * (L - x) / 2
        return v, m
    if case == "ss-udl":
        return w * (L / 2 - x), w * x * (L - x) / 2
    # cantilever, fixed at x = 0, load at the free end
    return F, -F * (L - x)


def _deflection(case: str, x: float, L: float, E: float, I: float, F: float, w: float) -> float:
    if case == "ss-point":
        xx = x if x <= L / 2 else L - x
        return -F * xx * (3 * L * L - 4 * xx * xx) / (48 * E * I)
    if case == "ss-udl":
        return -w * x * (L ** 3 - 2 * L * x * x + x ** 3) / (24 * E * I)
    return -F * x * x * (3 * L - x) / (6 * E * I)


def analyse(case: str, L: float, E: float, I: float, F: float = 0.0, w: float = 0.0, points: int = 61) -> BeamResult:
    """Sample the beam and return the governing values and their positions."""
    _check(case, L, E, I, F, w)
    points = max(11, min(points, 401))

    samples: List[dict] = []
    shear_peak = (0.0, 0.0)
    moment_peak = (0.0, 0.0)
    deflection_peak = (0.0, 0.0)

    for i in range(points):
        x = L * i / (points - 1)
        v, m = _shear_moment(case, x, L, F, w)
        y = _deflection(case, x, L, E, I, F, w)
        samples.append({"x": round(x, 6), "shear": round(v, 6), "moment": round(m, 6), "deflection": round(y, 9)})
        if abs(v) > abs(shear_peak[1]):
            shear_peak = (x, v)
        if abs(m) > abs(moment_peak[1]):
            moment_peak = (x, m)
        if abs(y) > abs(deflection_peak[1]):
            deflection_peak = (x, y)

    if case == "cantilever":
        reaction_left, reaction_right = F, 0.0
    elif case == "ss-point":
        reaction_left = reaction_right = F / 2
    else:
        reaction_left = reaction_right = w * L / 2

    return BeamResult(
        case=case,
        length=L,
        samples=samples,
        reaction_left=reaction_left,
        reaction_right=reaction_right,
        shear_max=shear_peak,
        moment_max=moment_peak,
        deflection_max=deflection_peak,
        formula_id=CASES[case]["formula_id"],
        reference=CASES[case]["reference"],
    )


def summary(result: BeamResult, E: float, I: float, depth: float | None = None) -> dict:
    """Renderable summary. Every value is derived from `analyse()`."""
    x_def, y_def = result.deflection_max
    x_m, m_max = result.moment_max
    x_v, v_max = result.shear_max
    out = {
        "case": result.case,
        "case_name": CASES[result.case]["name"],
        "length_m": result.length,
        "reactions_n": {"left": result.reaction_left, "right": result.reaction_right},
        "shear_max": {"value_n": v_max, "position_m": x_v},
        "moment_max": {"value_nm": m_max, "position_m": x_m},
        "deflection_max": {"value_m": y_def, "position_m": x_def},
        "formula_id": result.formula_id,
        "reference": result.reference,
        "assumptions": list(ASSUMPTIONS),
        "samples": result.samples,
    }
    if depth and depth > 0:
        # Elastic bending stress at the extreme fibre: sigma = M * c / I, c = depth / 2
        sigma = abs(m_max) * (depth / 2) / I
        out["stress_max"] = {"value_pa": sigma, "position_m": x_m, "depth_m": depth}
    return out
