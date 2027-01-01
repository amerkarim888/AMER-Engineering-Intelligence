"""Verified engineering formula library.

Every formula here is a closed-form relation from a standard reference. Each
entry declares its variables, their SI dimension, a solver for every variable
(forward and inverse), the assumptions under which it holds, and the reference
it comes from. Nothing in this module calls a language model: results are
computed by arithmetic, so the same inputs always produce the same answer.

Canonical SI units are used internally (m, N, Pa, kg/m3, W, ...). Conversion to
and from those units is handled by `units.py`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, Tuple

G = 9.80665  # standard gravity, m/s^2 (ISO 80000-3)


@dataclass(frozen=True)
class Variable:
    key: str
    symbol: str
    name: str
    unit: str
    dimension: str


@dataclass(frozen=True)
class Formula:
    id: str
    name: str
    domain: str
    equation: str
    description: str
    variables: Tuple[Variable, ...]
    solvers: Dict[str, Callable[..., float]]
    source: str
    tags: Tuple[str, ...] = ()
    assumptions: Tuple[str, ...] = ()
    notes: str = ""

    def variable(self, key: str) -> Variable:
        for v in self.variables:
            if v.key == key:
                return v
        raise KeyError(f"Formula '{self.id}' has no variable '{key}'")

    def solve(self, target: str, values: Dict[str, float]) -> float:
        """Solve for `target` from the remaining canonical-SI values."""
        if target not in self.solvers:
            raise KeyError(
                f"'{target}' cannot be solved for in {self.id}. "
                f"Solvable: {', '.join(sorted(self.solvers))}"
            )
        required = [
            v.key for v in self.variables if v.key != target and v.key not in _CONSTANTS
        ]
        missing = [k for k in required if k not in values]
        if missing:
            raise ValueError(
                "Missing input(s): "
                + ", ".join(f"{self.variable(k).symbol} ({self.variable(k).name})" for k in missing)
            )
        args = {k: float(values[k]) for k in required}
        try:
            result = float(self.solvers[target](**args))
        except ZeroDivisionError as exc:
            raise ValueError(
                "This input makes the equation singular (division by zero). Check that no "
                "denominator quantity is zero."
            ) from exc
        if not math.isfinite(result):
            raise ValueError("Result is not a finite number; check the inputs (division by zero?)")
        return result


# Keys provided by the formula library itself, never asked from the user.
_CONSTANTS = {"g"}


def _f(*args, **kwargs) -> float:
    raise NotImplementedError


FORMULAS: Tuple[Formula, ...] = (
    # ------------------------------------------------------------------ structural
    Formula(
        id="axial-stress",
        name="Axial stress",
        domain="Structural",
        equation="sigma = F / A",
        description="Uniform normal stress in a member carrying an axial force through its centroid.",
        variables=(
            Variable("sigma", "sigma", "Axial stress", "Pa", "stress"),
            Variable("F", "F", "Axial force", "N", "force"),
            Variable("A", "A", "Cross-section area", "m2", "area"),
        ),
        solvers={"sigma": lambda F, A: F / A, "F": lambda sigma, A: sigma * A, "A": lambda sigma, F: F / sigma},
        source="Gere & Goodno, Mechanics of Materials, 9th ed., ch. 1 (normal stress)",
        tags=("stress", "axial", "tension", "compression", "force", "area", "normal"),
        assumptions=("Prismatic member", "Load applied through the centroid", "Uniform stress distribution away from the ends"),
    ),
    Formula(
        id="bending-stress",
        name="Bending stress (flexure formula)",
        domain="Structural",
        equation="sigma = M * c / I",
        description="Normal stress at distance c from the neutral axis of a beam in pure bending.",
        variables=(
            Variable("sigma", "sigma", "Bending stress", "Pa", "stress"),
            Variable("M", "M", "Bending moment", "Nm", "moment"),
            Variable("c", "c", "Distance from neutral axis", "m", "length"),
            Variable("I", "I", "Second moment of area", "m4", "second_moment"),
        ),
        solvers={
            "sigma": lambda M, c, I: M * c / I,
            "M": lambda sigma, c, I: sigma * I / c,
            "I": lambda M, c, sigma: M * c / sigma,
            "c": lambda sigma, I, M: sigma * I / M,
        },
        source="Gere & Goodno, Mechanics of Materials, 9th ed., ch. 5 (flexure formula)",
        tags=("bending", "beam", "stress", "moment", "flexure", "section"),
        assumptions=("Linear elastic material", "Small deflections", "Symmetric section about the bending axis", "Pure bending"),
    ),
    Formula(
        id="beam-deflection-point",
        name="Simply supported beam, central point load",
        domain="Structural",
        equation="delta = F * L^3 / (48 * E * I)",
        description="Midspan deflection of a simply supported beam with a point load at midspan.",
        variables=(
            Variable("delta", "delta", "Deflection", "m", "length"),
            Variable("F", "F", "Point load", "N", "force"),
            Variable("L", "L", "Span", "m", "length"),
            Variable("E", "E", "Elastic modulus", "Pa", "stress"),
            Variable("I", "I", "Second moment of area", "m4", "second_moment"),
        ),
        solvers={
            "delta": lambda F, L, E, I: F * L ** 3 / (48 * E * I),
            "F": lambda delta, L, E, I: 48 * E * I * delta / L ** 3,
            "E": lambda F, L, delta, I: F * L ** 3 / (48 * I * delta),
            "I": lambda F, L, E, delta: F * L ** 3 / (48 * E * delta),
            "L": lambda F, E, I, delta: (48 * E * I * delta / F) ** (1 / 3),
        },
        source="Roark's Formulas for Stress and Strain, 8th ed., table 8.1",
        tags=("deflection", "beam", "simply supported", "point load", "midspan", "stiffness"),
        assumptions=("Euler-Bernoulli beam theory", "Uniform E and I", "Small deflections", "Load at midspan"),
    ),
    Formula(
        id="beam-deflection-udl",
        name="Simply supported beam, uniform load",
        domain="Structural",
        equation="delta = 5 * w * L^4 / (384 * E * I)",
        description="Midspan deflection of a simply supported beam under a uniformly distributed load.",
        variables=(
            Variable("delta", "delta", "Deflection", "m", "length"),
            Variable("w", "w", "Uniform load", "N/m", "line_load"),
            Variable("L", "L", "Span", "m", "length"),
            Variable("E", "E", "Elastic modulus", "Pa", "stress"),
            Variable("I", "I", "Second moment of area", "m4", "second_moment"),
        ),
        solvers={
            "delta": lambda w, L, E, I: 5 * w * L ** 4 / (384 * E * I),
            "w": lambda delta, L, E, I: 384 * E * I * delta / (5 * L ** 4),
            "E": lambda w, L, delta, I: 5 * w * L ** 4 / (384 * I * delta),
            "I": lambda w, L, E, delta: 5 * w * L ** 4 / (384 * E * delta),
            "L": lambda w, E, I, delta: (384 * E * I * delta / (5 * w)) ** 0.25,
        },
        source="Roark's Formulas for Stress and Strain, 8th ed., table 8.1",
        tags=("deflection", "beam", "uniform load", "udl", "midspan"),
        assumptions=("Euler-Bernoulli beam theory", "Load spread over the full span", "Small deflections"),
    ),
    Formula(
        id="cantilever-deflection",
        name="Cantilever beam, end point load",
        domain="Structural",
        equation="delta = F * L^3 / (3 * E * I)",
        description="Tip deflection of a cantilever with a point load at the free end.",
        variables=(
            Variable("delta", "delta", "Tip deflection", "m", "length"),
            Variable("F", "F", "End load", "N", "force"),
            Variable("L", "L", "Cantilever length", "m", "length"),
            Variable("E", "E", "Elastic modulus", "Pa", "stress"),
            Variable("I", "I", "Second moment of area", "m4", "second_moment"),
        ),
        solvers={
            "delta": lambda F, L, E, I: F * L ** 3 / (3 * E * I),
            "F": lambda delta, L, E, I: 3 * E * I * delta / L ** 3,
            "E": lambda F, L, delta, I: F * L ** 3 / (3 * I * delta),
            "I": lambda F, L, E, delta: F * L ** 3 / (3 * E * delta),
            "L": lambda F, E, I, delta: (3 * E * I * delta / F) ** (1 / 3),
        },
        source="Roark's Formulas for Stress and Strain, 8th ed., table 8.1",
        tags=("deflection", "cantilever", "beam", "point load", "tip"),
        assumptions=("Euler-Bernoulli beam theory", "Load at the free end", "Small deflections"),
    ),
    Formula(
        id="euler-buckling",
        name="Euler column buckling load",
        domain="Structural",
        equation="Pcr = pi^2 * E * I / (K * L)^2",
        description="Elastic critical buckling load of a slender column.",
        variables=(
            Variable("Pcr", "Pcr", "Critical buckling load", "N", "force"),
            Variable("E", "E", "Elastic modulus", "Pa", "stress"),
            Variable("I", "I", "Second moment of area", "m4", "second_moment"),
            Variable("L", "L", "Column length", "m", "length"),
            Variable("K", "K", "Effective length factor", "", "dimensionless"),
        ),
        solvers={
            "Pcr": lambda E, I, L, K: math.pi ** 2 * E * I / (K * L) ** 2,
            "E": lambda Pcr, I, L, K: Pcr * (K * L) ** 2 / (math.pi ** 2 * I),
            "I": lambda Pcr, E, L, K: Pcr * (K * L) ** 2 / (math.pi ** 2 * E),
            "L": lambda Pcr, E, I, K: math.sqrt(math.pi ** 2 * E * I / Pcr) / K,
        },
        source="Euler buckling; Gere & Goodno, Mechanics of Materials, 9th ed., ch. 11",
        tags=("buckling", "column", "euler", "critical load", "stability", "slender"),
        assumptions=("Slender column, elastic buckling governs", "Centrally loaded", "K = 1.0 pinned-pinned, 0.5 fixed-fixed, 0.7 fixed-pinned, 2.0 fixed-free"),
    ),
    Formula(
        id="rect-second-moment",
        name="Second moment of area, solid rectangle",
        domain="Structural",
        equation="I = b * h^3 / 12",
        description="Second moment of area of a solid rectangle about its centroidal axis parallel to b.",
        variables=(
            Variable("I", "I", "Second moment of area", "m4", "second_moment"),
            Variable("b", "b", "Width", "m", "length"),
            Variable("h", "h", "Depth", "m", "length"),
        ),
        solvers={
            "I": lambda b, h: b * h ** 3 / 12,
            "b": lambda I, h: 12 * I / h ** 3,
            "h": lambda I, b: (12 * I / b) ** (1 / 3),
        },
        source="Gere & Goodno, Mechanics of Materials, 9th ed., appendix D (section properties)",
        tags=("section", "moment of inertia", "rectangle", "area"),
        assumptions=("Solid homogeneous rectangle", "Bending about centroidal axis parallel to b"),
    ),
    Formula(
        id="rect-section-modulus",
        name="Section modulus, solid rectangle",
        domain="Structural",
        equation="Z = b * h^2 / 6",
        description="Elastic section modulus of a solid rectangle, used with M = sigma * Z.",
        variables=(
            Variable("Z", "Z", "Section modulus", "m3", "section_modulus"),
            Variable("b", "b", "Width", "m", "length"),
            Variable("h", "h", "Depth", "m", "length"),
        ),
        solvers={
            "Z": lambda b, h: b * h ** 2 / 6,
            "b": lambda Z, h: 6 * Z / h ** 2,
            "h": lambda Z, b: math.sqrt(6 * Z / b),
        },
        source="Gere & Goodno, Mechanics of Materials, 9th ed., appendix D",
        tags=("section modulus", "rectangle", "bending", "section"),
        assumptions=("Solid homogeneous rectangle", "Elastic range"),
    ),
    Formula(
        id="rect-max-shear",
        name="Maximum shear stress, solid rectangle",
        domain="Structural",
        equation="tau = 3 * V / (2 * A)",
        description="Peak transverse shear stress at the neutral axis of a solid rectangular section.",
        variables=(
            Variable("tau", "tau", "Maximum shear stress", "Pa", "stress"),
            Variable("V", "V", "Shear force", "N", "force"),
            Variable("A", "A", "Cross-section area", "m2", "area"),
        ),
        solvers={
            "tau": lambda V, A: 3 * V / (2 * A),
            "V": lambda tau, A: 2 * tau * A / 3,
            "A": lambda tau, V: 3 * V / (2 * tau),
        },
        source="Gere & Goodno, Mechanics of Materials, 9th ed., ch. 6 (shear stress in beams)",
        tags=("shear", "stress", "rectangle", "beam", "transverse"),
        assumptions=("Solid rectangular section", "Elastic range", "Shear uniformly distributed across the width"),
    ),
    Formula(
        id="thermal-expansion",
        name="Thermal expansion of a bar",
        domain="Structural",
        equation="dL = alpha * L * dT",
        description="Free (unrestrained) length change of a bar under a uniform temperature change.",
        variables=(
            Variable("dL", "dL", "Length change", "m", "length"),
            Variable("alpha", "alpha", "Coefficient of thermal expansion", "1/K", "expansion_coefficient"),
            Variable("L", "L", "Original length", "m", "length"),
            Variable("dT", "dT", "Temperature change", "K", "delta_temperature"),
        ),
        solvers={
            "dL": lambda alpha, L, dT: alpha * L * dT,
            "alpha": lambda dL, L, dT: dL / (L * dT),
            "L": lambda dL, alpha, dT: dL / (alpha * dT),
            "dT": lambda dL, alpha, L: dL / (alpha * L),
        },
        source="Incropera et al., Fundamentals of Heat and Mass Transfer, 8th ed., ch. 4 (thermal stress)",
        tags=("thermal", "expansion", "temperature", "deformation", "bar"),
        assumptions=("Unrestrained bar", "Constant alpha over the temperature range", "Uniform temperature change"),
    ),
    # ------------------------------------------------------------------ fluid
    Formula(
        id="reynolds-number",
        name="Reynolds number",
        domain="Fluid",
        equation="Re = rho * v * D / mu",
        description="Ratio of inertial to viscous forces; sets laminar, transitional or turbulent pipe flow.",
        variables=(
            Variable("Re", "Re", "Reynolds number", "", "dimensionless"),
            Variable("rho", "rho", "Fluid density", "kg/m3", "density"),
            Variable("v", "v", "Mean velocity", "m/s", "velocity"),
            Variable("D", "D", "Pipe diameter", "m", "length"),
            Variable("mu", "mu", "Dynamic viscosity", "Pa.s", "viscosity"),
        ),
        solvers={
            "Re": lambda rho, v, D, mu: rho * v * D / mu,
            "v": lambda Re, rho, D, mu: Re * mu / (rho * D),
            "D": lambda Re, rho, v, mu: Re * mu / (rho * v),
            "mu": lambda Re, rho, v, D: rho * v * D / Re,
            "rho": lambda Re, v, D, mu: Re * mu / (v * D),
        },
        source="White, Fluid Mechanics, 8th ed., ch. 6 (pipe flow)",
        tags=("reynolds", "fluid", "pipe", "laminar", "turbulent", "viscosity"),
        assumptions=("Fully developed internal flow", "Newtonian fluid", "D is the hydraulic diameter for non-circular ducts"),
        notes="Re < 2300 laminar, 2300-4000 transitional, > 4000 turbulent (pipe flow).",
    ),
    Formula(
        id="darcy-weisbach",
        name="Darcy-Weisbach head loss",
        domain="Fluid",
        equation="hf = f * (L / D) * v^2 / (2 * g)",
        description="Friction head loss in a pipe of length L and diameter D.",
        variables=(
            Variable("hf", "hf", "Friction head loss", "m", "length"),
            Variable("f", "f", "Darcy friction factor", "", "dimensionless"),
            Variable("L", "L", "Pipe length", "m", "length"),
            Variable("D", "D", "Pipe diameter", "m", "length"),
            Variable("v", "v", "Mean velocity", "m/s", "velocity"),
        ),
        solvers={
            "hf": lambda f, L, D, v: f * (L / D) * v ** 2 / (2 * G),
            "f": lambda hf, L, D, v: hf * 2 * G * D / (L * v ** 2),
            "v": lambda hf, f, L, D: math.sqrt(2 * G * hf * D / (f * L)),
            "L": lambda hf, f, D, v: hf * 2 * G * D / (f * v ** 2),
            "D": lambda hf, f, L, v: f * L * v ** 2 / (2 * G * hf),
        },
        source="White, Fluid Mechanics, 8th ed., eq. 6.10 (Darcy-Weisbach); g = 9.80665 m/s^2",
        tags=("head loss", "friction", "pipe", "darcy", "weisbach", "pressure drop"),
        assumptions=("Constant density", "Fully developed flow", "f from Moody chart or Colebrook-White"),
    ),
    Formula(
        id="continuity",
        name="Continuity (flow rate)",
        domain="Fluid",
        equation="Q = A * v",
        description="Volumetric flow rate through a section of area A at mean velocity v.",
        variables=(
            Variable("Q", "Q", "Volumetric flow rate", "m3/s", "flow"),
            Variable("A", "A", "Flow area", "m2", "area"),
            Variable("v", "v", "Mean velocity", "m/s", "velocity"),
        ),
        solvers={"Q": lambda A, v: A * v, "A": lambda Q, v: Q / v, "v": lambda Q, A: Q / A},
        source="White, Fluid Mechanics, 8th ed., ch. 3 (conservation of mass)",
        tags=("flow", "continuity", "discharge", "velocity", "area"),
        assumptions=("Incompressible fluid", "Uniform velocity profile"),
    ),
    Formula(
        id="pump-power",
        name="Pump shaft power",
        domain="Fluid",
        equation="P = rho * g * Q * H / eta",
        description="Shaft power required to raise a volumetric flow Q through head H at efficiency eta.",
        variables=(
            Variable("P", "P", "Shaft power", "W", "power"),
            Variable("rho", "rho", "Fluid density", "kg/m3", "density"),
            Variable("Q", "Q", "Volumetric flow rate", "m3/s", "flow"),
            Variable("H", "H", "Total head", "m", "length"),
            Variable("eta", "eta", "Pump efficiency", "", "dimensionless"),
        ),
        solvers={
            "P": lambda rho, Q, H, eta: rho * G * Q * H / eta,
            "Q": lambda P, rho, H, eta: P * eta / (rho * G * H),
            "H": lambda P, rho, Q, eta: P * eta / (rho * G * Q),
            "eta": lambda P, rho, Q, H: rho * G * Q * H / P,
            "rho": lambda P, Q, H, eta: P * eta / (G * Q * H),
        },
        source="White, Fluid Mechanics, 8th ed., ch. 11 (turbomachinery); g = 9.80665 m/s^2",
        tags=("pump", "power", "head", "efficiency", "flow"),
        assumptions=("Steady flow", "Efficiency includes hydraulic, volumetric and mechanical losses"),
    ),
    Formula(
        id="hydrostatic-pressure",
        name="Hydrostatic pressure",
        domain="Fluid",
        equation="p = rho * g * h",
        description="Gauge pressure at depth h below a free surface.",
        variables=(
            Variable("p", "p", "Gauge pressure", "Pa", "stress"),
            Variable("rho", "rho", "Fluid density", "kg/m3", "density"),
            Variable("h", "h", "Depth below surface", "m", "length"),
        ),
        solvers={
            "p": lambda rho, h: rho * G * h,
            "h": lambda p, rho: p / (rho * G),
            "rho": lambda p, h: p / (G * h),
        },
        source="White, Fluid Mechanics, 8th ed., ch. 2 (fluid statics)",
        tags=("pressure", "hydrostatic", "depth", "tank", "water"),
        assumptions=("Static fluid", "Constant density", "Gauge pressure (add atmospheric for absolute)"),
    ),
    Formula(
        id="manning-flow",
        name="Manning open-channel flow",
        domain="Civil",
        equation="Q = (1/n) * A * R^(2/3) * S^(1/2)",
        description="Uniform flow rate in an open channel (SI form of Manning's equation).",
        variables=(
            Variable("Q", "Q", "Flow rate", "m3/s", "flow"),
            Variable("n", "n", "Manning roughness coefficient", "", "dimensionless"),
            Variable("A", "A", "Flow area", "m2", "area"),
            Variable("R", "R", "Hydraulic radius", "m", "length"),
            Variable("S", "S", "Channel slope", "", "dimensionless"),
        ),
        solvers={
            "Q": lambda n, A, R, S: (1 / n) * A * R ** (2 / 3) * math.sqrt(S),
            "A": lambda Q, n, R, S: Q * n / (R ** (2 / 3) * math.sqrt(S)),
            "R": lambda Q, n, A, S: (Q * n / (A * math.sqrt(S))) ** 1.5,
            "S": lambda Q, n, A, R: (Q * n / (A * R ** (2 / 3))) ** 2,
            "n": lambda Q, A, R, S: A * R ** (2 / 3) * math.sqrt(S) / Q,
        },
        source="Chow, Open-Channel Hydraulics (1959); SI Manning form",
        tags=("open channel", "manning", "flow", "drainage", "sewer", "hydraulic radius"),
        assumptions=("Uniform flow", "Roughness coefficient n from tabulated values", "SI units only"),
    ),
    # ------------------------------------------------------------------ thermal
    Formula(
        id="conduction-plane-wall",
        name="Conduction through a plane wall",
        domain="Thermal",
        equation="Q = k * A * dT / L",
        description="Steady one-dimensional heat transfer through a plane wall.",
        variables=(
            Variable("Q", "Q", "Heat transfer rate", "W", "power"),
            Variable("k", "k", "Thermal conductivity", "W/m.K", "conductivity"),
            Variable("A", "A", "Wall area", "m2", "area"),
            Variable("dT", "dT", "Temperature difference", "K", "delta_temperature"),
            Variable("L", "L", "Wall thickness", "m", "length"),
        ),
        solvers={
            "Q": lambda k, A, dT, L: k * A * dT / L,
            "k": lambda Q, A, dT, L: Q * L / (A * dT),
            "A": lambda Q, k, dT, L: Q * L / (k * dT),
            "dT": lambda Q, k, A, L: Q * L / (k * A),
            "L": lambda Q, k, A, dT: k * A * dT / Q,
        },
        source="Incropera et al., Fundamentals of Heat and Mass Transfer, 8th ed., eq. 1.2 / 3.6",
        tags=("heat", "conduction", "wall", "thermal", "insulation", "u-value"),
        assumptions=("Steady state", "One-dimensional", "Constant k", "No internal generation"),
    ),
    Formula(
        id="convection-newton",
        name="Newton's law of cooling (convection)",
        domain="Thermal",
        equation="Q = h * A * dT",
        description="Convective heat transfer rate from a surface to a fluid.",
        variables=(
            Variable("Q", "Q", "Heat transfer rate", "W", "power"),
            Variable("h", "h", "Convective coefficient", "W/m2.K", "htc"),
            Variable("A", "A", "Surface area", "m2", "area"),
            Variable("dT", "dT", "Surface-to-fluid temperature difference", "K", "delta_temperature"),
        ),
        solvers={
            "Q": lambda h, A, dT: h * A * dT,
            "h": lambda Q, A, dT: Q / (A * dT),
            "A": lambda Q, h, dT: Q / (h * dT),
            "dT": lambda Q, h, A: Q / (h * A),
        },
        source="Incropera et al., Fundamentals of Heat and Mass Transfer, 8th ed., eq. 1.3a",
        tags=("convection", "heat", "cooling", "thermal", "surface"),
        assumptions=("Newtonian cooling", "h uniform over the surface", "Radiation neglected"),
    ),
    # ------------------------------------------------------------------ electrical
    Formula(
        id="ohms-law",
        name="Ohm's law",
        domain="Electrical",
        equation="V = I * R",
        description="Voltage across a linear resistor carrying current I.",
        variables=(
            Variable("V", "V", "Voltage", "V", "voltage"),
            Variable("I", "I", "Current", "A", "current"),
            Variable("R", "R", "Resistance", "ohm", "resistance"),
        ),
        solvers={"V": lambda I, R: I * R, "I": lambda V, R: V / R, "R": lambda V, I: V / I},
        source="IEC 60050 / any electrical engineering fundamentals text (Ohm's law)",
        tags=("ohm", "voltage", "current", "resistance", "electrical", "circuit"),
        assumptions=("Linear resistive element", "DC or instantaneous AC values"),
    ),
    Formula(
        id="dc-power",
        name="DC electrical power",
        domain="Electrical",
        equation="P = V * I",
        description="Power dissipated or delivered by a DC element.",
        variables=(
            Variable("P", "P", "Power", "W", "power"),
            Variable("V", "V", "Voltage", "V", "voltage"),
            Variable("I", "I", "Current", "A", "current"),
        ),
        solvers={"P": lambda V, I: V * I, "V": lambda P, I: P / I, "I": lambda P, V: P / V},
        source="Electrical engineering fundamentals (DC power)",
        tags=("power", "electrical", "dc", "watt", "current", "voltage"),
        assumptions=("DC or unity power factor"),
    ),
    Formula(
        id="three-phase-power",
        name="Three-phase real power",
        domain="Electrical",
        equation="P = sqrt(3) * VL * IL * PF",
        description="Real power in a balanced three-phase system from line voltage, line current and power factor.",
        variables=(
            Variable("P", "P", "Real power", "W", "power"),
            Variable("VL", "VL", "Line-to-line voltage", "V", "voltage"),
            Variable("IL", "IL", "Line current", "A", "current"),
            Variable("PF", "PF", "Power factor", "", "dimensionless"),
        ),
        solvers={
            "P": lambda VL, IL, PF: math.sqrt(3) * VL * IL * PF,
            "IL": lambda P, VL, PF: P / (math.sqrt(3) * VL * PF),
            "VL": lambda P, IL, PF: P / (math.sqrt(3) * IL * PF),
            "PF": lambda P, VL, IL: P / (math.sqrt(3) * VL * IL),
        },
        source="IEEE Std 141 (Red Book), three-phase power relations",
        tags=("three phase", "power", "electrical", "power factor", "motor", "panel"),
        assumptions=("Balanced three-phase load", "Sinusoidal supply"),
    ),
    Formula(
        id="voltage-divider",
        name="Resistive voltage divider",
        domain="Electrical",
        equation="Vout = Vin * R2 / (R1 + R2)",
        description="Output voltage of an unloaded two-resistor divider.",
        variables=(
            Variable("Vout", "Vout", "Output voltage", "V", "voltage"),
            Variable("Vin", "Vin", "Input voltage", "V", "voltage"),
            Variable("R1", "R1", "Upper resistor", "ohm", "resistance"),
            Variable("R2", "R2", "Lower resistor", "ohm", "resistance"),
        ),
        solvers={
            "Vout": lambda Vin, R1, R2: Vin * R2 / (R1 + R2),
            "Vin": lambda Vout, R1, R2: Vout * (R1 + R2) / R2,
            "R2": lambda Vout, Vin, R1: Vout * R1 / (Vin - Vout),
            "R1": lambda Vout, Vin, R2: R2 * (Vin - Vout) / Vout,
        },
        source="Electrical engineering fundamentals (potential divider)",
        tags=("divider", "resistor", "voltage", "sensor", "circuit"),
        assumptions=("No load on the output", "Ideal resistors"),
    ),
    Formula(
        id="parallel-resistors",
        name="Two resistors in parallel",
        domain="Electrical",
        equation="Req = R1 * R2 / (R1 + R2)",
        description="Equivalent resistance of two parallel resistors.",
        variables=(
            Variable("Req", "Req", "Equivalent resistance", "ohm", "resistance"),
            Variable("R1", "R1", "First resistor", "ohm", "resistance"),
            Variable("R2", "R2", "Second resistor", "ohm", "resistance"),
        ),
        solvers={
            "Req": lambda R1, R2: R1 * R2 / (R1 + R2),
            "R1": lambda Req, R2: Req * R2 / (R2 - Req),
            "R2": lambda Req, R1: Req * R1 / (R1 - Req),
        },
        source="Electrical engineering fundamentals (parallel networks)",
        tags=("parallel", "resistor", "equivalent", "circuit", "resistance"),
        assumptions=("Two resistors only", "Ideal resistors"),
    ),
    # ------------------------------------------------------------------ mechanical
    Formula(
        id="shaft-power-torque",
        name="Power, torque and speed",
        domain="Mechanical",
        equation="T = P / (2 * pi * n)",
        description="Torque transmitted by a shaft from power and rotational speed (n in revolutions per second).",
        variables=(
            Variable("T", "T", "Torque", "Nm", "moment"),
            Variable("P", "P", "Power", "W", "power"),
            Variable("n", "n", "Rotational speed", "rev/s", "angular_speed"),
        ),
        solvers={
            "T": lambda P, n: P / (2 * math.pi * n),
            "P": lambda T, n: 2 * math.pi * n * T,
            "n": lambda P, T: P / (2 * math.pi * T),
        },
        source="Shigley's Mechanical Engineering Design, 11th ed., ch. 7 (shaft power)",
        tags=("torque", "power", "shaft", "speed", "rpm", "motor"),
        assumptions=("Steady rotation", "Losses neglected", "n in rev/s: divide rpm by 60"),
    ),
    Formula(
        id="solid-shaft-torsion",
        name="Torsional shear stress, solid shaft",
        domain="Mechanical",
        equation="tau = 16 * T / (pi * d^3)",
        description="Maximum shear stress at the surface of a solid circular shaft in torsion.",
        variables=(
            Variable("tau", "tau", "Shear stress", "Pa", "stress"),
            Variable("T", "T", "Torque", "Nm", "moment"),
            Variable("d", "d", "Shaft diameter", "m", "length"),
        ),
        solvers={
            "tau": lambda T, d: 16 * T / (math.pi * d ** 3),
            "T": lambda tau, d: tau * math.pi * d ** 3 / 16,
            "d": lambda tau, T: (16 * T / (math.pi * tau)) ** (1 / 3),
        },
        source="Shigley's Mechanical Engineering Design, 11th ed., eq. 3-32",
        tags=("torsion", "shaft", "shear", "stress", "torque"),
        assumptions=("Solid circular section", "Elastic range", "Pure torsion, no axial load"),
    ),
    Formula(
        id="polar-moment",
        name="Polar second moment, solid circular shaft",
        domain="Mechanical",
        equation="J = pi * d^4 / 32",
        description="Polar second moment of area of a solid circular section.",
        variables=(
            Variable("J", "J", "Polar second moment", "m4", "second_moment"),
            Variable("d", "d", "Diameter", "m", "length"),
        ),
        solvers={
            "J": lambda d: math.pi * d ** 4 / 32,
            "d": lambda J: (32 * J / math.pi) ** 0.25,
        },
        source="Shigley's Mechanical Engineering Design, 11th ed., appendix A-18",
        tags=("polar moment", "shaft", "torsion", "section"),
        assumptions=("Solid circular section"),
    ),
    Formula(
        id="gear-ratio",
        name="Gear ratio (speed)",
        domain="Mechanical",
        equation="n2 = n1 * d1 / d2",
        description="Output speed of a gear pair from pitch diameters and input speed.",
        variables=(
            Variable("n1", "n1", "Input speed", "rev/s", "angular_speed"),
            Variable("d1", "d1", "Input pitch diameter", "m", "length"),
            Variable("n2", "n2", "Output speed", "rev/s", "angular_speed"),
            Variable("d2", "d2", "Output pitch diameter", "m", "length"),
        ),
        solvers={
            "n2": lambda n1, d1, d2: n1 * d1 / d2,
            "n1": lambda n2, d1, d2: n2 * d2 / d1,
            "d2": lambda n1, d1, n2: n1 * d1 / n2,
            "d1": lambda n2, d2, n1: n2 * d2 / n1,
        },
        source="Shigley's Mechanical Engineering Design, 11th ed., ch. 13 (gears)",
        tags=("gear", "ratio", "speed", "transmission", "torque"),
        assumptions=("Ideal meshing", "No slip", "Pitch diameters used"),
        notes="Torque ratio is the inverse of the speed ratio for an ideal pair.",
    ),
)


FORMULA_INDEX: Dict[str, Formula] = {f.id: f for f in FORMULAS}


def get_formula(formula_id: str) -> Formula:
    try:
        return FORMULA_INDEX[formula_id]
    except KeyError:
        raise KeyError(f"Unknown formula '{formula_id}'. Available: {', '.join(sorted(FORMULA_INDEX))}")


def domains() -> Tuple[str, ...]:
    return tuple(sorted({f.domain for f in FORMULAS}))
