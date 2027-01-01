"""Validation of the beam engine against independent methods.

Two independent checks, no invented numbers:

1. **Numerical solution of the governing equation.** The Euler-Bernoulli
   equation EI w'''' = q is solved on a fine grid by finite differences with a
   direct linear solve. It never calls the closed-form expression, so the
   difference between the two is a real discretisation error rather than a
   restatement of the same algebra.
2. **Moment and shear against a published derivation.** The bending moment and
   shear distributions for the simply supported point-load case are checked
   against the expressions derived in *Structural Mechanics* (Wierzbicki),
   section 4.3, Engineering LibreTexts.

The closed-form expressions themselves are cited to Roark's *Formulas for Stress
and Strain*, 8th edition, table 8.1. A numeric worked example with a published
answer is deliberately absent: none could be verified against its source while
this module was written, and a remembered number would be worse than no number.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from . import beam
from .formulas import get_formula

REFERENCES = {
    "roark": "Roark's Formulas for Stress and Strain, 8th ed., table 8.1",
    "libretexts": (
        "Wierzbicki, Structural Mechanics, section 4.3 'Statically Determined Beams', "
        "Engineering LibreTexts (eng.libretexts.org)"
    ),
    "numerical": "Independent finite-difference solution of EI w'''' = q on the same grid",
}


def _solve_linear(a: List[List[float]], b: List[float]) -> List[float]:
    """Gaussian elimination with partial pivoting, small dense systems only."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-14:
            raise ValueError("Singular system in the numerical check.")
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(col + 1, n):
            factor = m[r][col] / m[col][col]
            if factor:
                for c in range(col, n + 1):
                    m[r][c] -= factor * m[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        s = m[r][n] - sum(m[r][c] * x[c] for c in range(r + 1, n))
        x[r] = s / m[r][r]
    return x


def fd_simply_supported(L: float, E: float, I: float, F: float = 0.0, w: float = 0.0, n: int = 80) -> float:
    """Peak deflection from a finite-difference solution of EI w'''' = q.

    Boundary conditions: w = 0 and w'' = 0 at both ends, which is what the
    simply supported condition means in this formulation.
    """
    if n < 8:
        raise ValueError("n must be at least 8.")
    h = L / n
    nodes = n - 1  # unknowns w_1 .. w_{n-1}
    q = [0.0] * (n + 1)
    if F:
        mid = n // 2
        q[mid] += F / h  # point load smeared over one cell
    if w:
        for i in range(n + 1):
            q[i] += w

    a = [[0.0] * nodes for _ in range(nodes)]
    rhs = [0.0] * nodes
    ei = E * I
    for i in range(1, n):
        row = i - 1
        # coefficients for w_{i-2}, w_{i-1}, w_i, w_{i+1}, w_{i+2}
        coefs = {i - 2: 1.0, i - 1: -4.0, i: 6.0, i + 1: -4.0, i + 2: 1.0}
        for j, c in coefs.items():
            if j == 0 or j == n:
                continue
            if j == -1:
                a[row][0] += -c  # w_-1 = -w_1
                continue
            if j == n + 1:
                a[row][nodes - 1] += -c  # w_{n+1} = -w_{n-1}
                continue
            a[row][j - 1] += c
        rhs[row] = q[i] * h ** 4 / ei

    w_nodes = _solve_linear(a, rhs)
    return max(abs(v) for v in w_nodes)


def validate() -> Dict:
    """Run every check and return the numbers, the errors and the citations."""
    cases = [
        {
            "id": "ss-point",
            "name": "Simply supported, point load at midspan",
            "inputs": {"L": 4.0, "E": 2.0e11, "I": 8.53e-6, "F": 12_000.0},
            "closed_form": get_formula("beam-deflection-point").solve(
                "delta", {"F": 12_000.0, "L": 4.0, "E": 2.0e11, "I": 8.53e-6}
            ),
            "numerical": fd_simply_supported(4.0, 2.0e11, 8.53e-6, F=12_000.0),
            "method": "Finite-difference solution of EI w'''' = q against the closed form",
        },
        {
            "id": "ss-udl",
            "name": "Simply supported, uniform load",
            "inputs": {"L": 6.0, "E": 2.0e11, "I": 8.53e-6, "w": 5_000.0},
            "closed_form": get_formula("beam-deflection-udl").solve(
                "delta", {"w": 5_000.0, "L": 6.0, "E": 2.0e11, "I": 8.53e-6}
            ),
            "numerical": fd_simply_supported(6.0, 2.0e11, 8.53e-6, w=5_000.0),
            "method": "Finite-difference solution of EI w'''' = q against the closed form",
        },
    ]

    results = []
    for c in cases:
        error = abs(c["numerical"] - c["closed_form"]) / c["closed_form"] * 100
        results.append(
            {
                "id": c["id"],
                "name": c["name"],
                "inputs": c["inputs"],
                "closed_form_m": c["closed_form"],
                "numerical_m": c["numerical"],
                "error_percent": round(error, 4),
                "tolerance_percent": 1.0,
                "passed": error <= 1.0,
                "method": c["method"],
                "reference": REFERENCES["roark"],
            }
        )

    # Moment and shear against the published derivation (LibreTexts 4.3).
    L, F = 4.0, 12_000.0
    r = beam.analyse("ss-point", L=L, E=2.0e11, I=8.53e-6, F=F)
    checks = [
        {
            "id": "moment-midspan",
            "name": "Maximum moment at midspan equals P·L/4",
            "engine": abs(r.moment_max[1]),
            "published": F * L / 4,
            "position_engine": r.moment_max[0],
            "position_published": L / 2,
        },
        {
            "id": "shear-support",
            "name": "Shear at the support equals P/2",
            "engine": abs(r.shear_max[1]),
            "published": F / 2,
            "position_engine": r.shear_max[0],
            "position_published": 0.0,
        },
    ]
    for ch in checks:
        ch["error_percent"] = round(abs(ch["engine"] - ch["published"]) / abs(ch["published"]) * 100, 6)
        ch["passed"] = ch["error_percent"] < 1e-6
        ch["reference"] = REFERENCES["libretexts"]

    return {
        "beam_cases": results,
        "distribution_checks": checks,
        "all_passed": all(r["passed"] for r in results) and all(c["passed"] for c in checks),
        "references": REFERENCES,
        "note": (
            "The closed-form expressions are cited to Roark. The numerical column is an independent "
            "finite-difference solution, so the error is a real discretisation error. No numeric worked "
            "example from a textbook is included, because none could be verified against its source."
        ),
    }
