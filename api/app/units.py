"""Unit handling for the engineering formula engine.

Every quantity is converted to a canonical SI unit before a formula runs, and
results are reported in that canonical unit. Conversions here are exact
definitions (1 in = 25.4 mm, 1 lbf = 4.4482216152605 N, ...) so that a solved
value can be traced back to the formula and the substituted numbers.
"""
from __future__ import annotations

from typing import Dict, Tuple

# unit -> (dimension, factor to canonical SI unit)
_UNITS: Dict[str, Tuple[str, float]] = {
    # length (m)
    "m": ("length", 1.0),
    "mm": ("length", 1e-3),
    "cm": ("length", 1e-2),
    "km": ("length", 1e3),
    "in": ("length", 0.0254),
    "ft": ("length", 0.3048),
    # area (m^2)
    "m2": ("area", 1.0),
    "mm2": ("area", 1e-6),
    "cm2": ("area", 1e-4),
    "in2": ("area", 6.4516e-4),
    # second moment of area (m^4)
    "m4": ("second_moment", 1.0),
    "mm4": ("second_moment", 1e-12),
    "cm4": ("second_moment", 1e-8),
    "in4": ("second_moment", 4.162314256e-7),
    # force (N)
    "N": ("force", 1.0),
    "kN": ("force", 1e3),
    "MN": ("force", 1e6),
    "lbf": ("force", 4.4482216152605),
    "kgf": ("force", 9.80665),
    # moment (N*m)
    "Nm": ("moment", 1.0),
    "kNm": ("moment", 1e3),
    "Nmm": ("moment", 1e-3),
    # pressure / stress (Pa)
    "Pa": ("stress", 1.0),
    "kPa": ("stress", 1e3),
    "MPa": ("stress", 1e6),
    "GPa": ("stress", 1e9),
    "bar": ("stress", 1e5),
    "psi": ("stress", 6894.757293168),
    "ksi": ("stress", 6894757.293168),
    # density (kg/m^3)
    "kg/m3": ("density", 1.0),
    "g/cm3": ("density", 1e3),
    "kg/m^3": ("density", 1.0),
    # dynamic viscosity (Pa*s)
    "Pa.s": ("viscosity", 1.0),
    "Pa*s": ("viscosity", 1.0),
    "mPa.s": ("viscosity", 1e-3),
    "cP": ("viscosity", 1e-3),
    # velocity (m/s)
    "m/s": ("velocity", 1.0),
    "mm/s": ("velocity", 1e-3),
    "km/h": ("velocity", 1e-3 / 3.6),
    # volumetric flow (m^3/s)
    "m3/s": ("flow", 1.0),
    "L/s": ("flow", 1e-3),
    "L/min": ("flow", 1e-3 / 60.0),
    "m3/h": ("flow", 1.0 / 3600.0),
    # power (W)
    "W": ("power", 1.0),
    "kW": ("power", 1e3),
    "MW": ("power", 1e6),
    "hp": ("power", 745.6998715823),
    # energy (J)
    "J": ("energy", 1.0),
    "kJ": ("energy", 1e3),
    "kWh": ("energy", 3.6e6),
    # temperature difference (K) -- deltas only, no offset
    "K": ("delta_temperature", 1.0),
    "degC": ("delta_temperature", 1.0),
    "C": ("delta_temperature", 1.0),
    # temperature coefficient (1/K)
    "1/K": ("expansion_coefficient", 1.0),
    "1/C": ("expansion_coefficient", 1.0),
    # electrical
    "V": ("voltage", 1.0),
    "A": ("current", 1.0),
    "mA": ("current", 1e-3),
    "ohm": ("resistance", 1.0),
    "kohm": ("resistance", 1e3),
    "MOhm": ("resistance", 1e6),
    # rotational speed (rev/s)
    "rpm": ("angular_speed", 1.0 / 60.0),
    "rev/s": ("angular_speed", 1.0),
    # dimensionless
    "": ("dimensionless", 1.0),
    "-": ("dimensionless", 1.0),
    "1": ("dimensionless", 1.0),
    # line load (N/m)
    "N/m": ("line_load", 1.0),
    "kN/m": ("line_load", 1e3),
    "lbf/ft": ("line_load", 14.5939029372),
    # section modulus (m^3)
    "m3": ("section_modulus", 1.0),
    "mm3": ("section_modulus", 1e-9),
    "cm3": ("section_modulus", 1e-6),
    "in3": ("section_modulus", 1.6387064e-5),
    # thermal conductivity (W/(m.K))
    "W/m.K": ("conductivity", 1.0),
    "W/mK": ("conductivity", 1.0),
    "W/m2.K": ("htc", 1.0),
    "W/m2K": ("htc", 1.0),
    "BTU/h.ft2.F": ("htc", 5.678263),
    # mass (kg)
    "kg": ("mass", 1.0),
    "g": ("mass", 1e-3),
    "t": ("mass", 1e3),
    # acceleration
    "m/s2": ("acceleration", 1.0),
    "m/s^2": ("acceleration", 1.0),
}


class UnitError(ValueError):
    """Raised when a unit is unknown or does not match the expected dimension."""


def dimension(unit: str) -> str:
    key = (unit or "").strip()
    if key not in _UNITS:
        raise UnitError(f"Unknown unit '{unit}'. Supported units: {', '.join(sorted(k for k in _UNITS if k))}")
    return _UNITS[key][0]


def to_canonical(value: float, unit: str, expected_dimension: str) -> float:
    """Convert `value` expressed in `unit` to the canonical SI value."""
    key = (unit or "").strip()
    if key not in _UNITS:
        raise UnitError(f"Unknown unit '{unit}'.")
    dim, factor = _UNITS[key]
    if dim != expected_dimension:
        raise UnitError(
            f"Unit '{unit}' is a {dim} unit but this variable needs a {expected_dimension} unit."
        )
    return float(value) * factor


def from_canonical(value: float, unit: str, expected_dimension: str) -> float:
    key = (unit or "").strip()
    dim, factor = _UNITS[key]
    if dim != expected_dimension:
        raise UnitError(f"Unit '{unit}' is a {dim} unit but this variable needs a {expected_dimension} unit.")
    return float(value) / factor


def supported_units() -> Dict[str, str]:
    return {u: d for u, (d, _f) in sorted(_UNITS.items()) if u}
