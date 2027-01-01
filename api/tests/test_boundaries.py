"""Unit handling, load cases and boundary behaviour.

These tests exist because a formula library that is right for one number can
still be wrong at the edges: zero load, zero span, extreme stiffness, a
singular denominator, or a sign that flips silently.
"""
import math

import pytest

from app.assistant import answer, convert
from app.formulas import get_formula
from app.units import UnitError, from_canonical, to_canonical


# ------------------------------------------------------------------ unit algebra
@pytest.mark.parametrize(
    "value,unit,dimension,expected",
    [
        (1.0, "m", "length", 1.0),
        (25.4, "mm", "length", 0.0254),
        (100.0, "cm", "length", 1.0),
        (1.0, "in", "length", 0.0254),
        (1.0, "ft", "length", 0.3048),
        (1.0, "kN", "force", 1000.0),
        (1.0, "lbf", "force", 4.4482216152605),
        (1.0, "MPa", "stress", 1e6),
        (1.0, "GPa", "stress", 1e9),
        (1.0, "psi", "stress", 6894.757293168),
        (1.0, "kNm", "moment", 1e3),
        (1.0, "rpm", "angular_speed", 1.0 / 60.0),
        (1.0, "L/s", "flow", 1e-3),
        (1.0, "cP", "viscosity", 1e-3),
    ],
)
def test_exact_conversions(value, unit, dimension, expected):
    assert to_canonical(value, unit, dimension) == pytest.approx(expected)


def test_conversion_round_trip_is_lossless():
    for unit, dim in (("mm", "length"), ("kN", "force"), ("MPa", "stress"), ("L/s", "flow")):
        canonical = to_canonical(37.5, unit, dim)
        assert from_canonical(canonical, unit, dim) == pytest.approx(37.5)


@pytest.mark.parametrize(
    "value,unit,dimension",
    [(1.0, "kN", "length"), (1.0, "mm", "force"), (1.0, "MPa", "moment"), (1.0, "rpm", "length")],
)
def test_wrong_dimension_is_rejected(value, unit, dimension):
    with pytest.raises(UnitError):
        to_canonical(value, unit, dimension)


def test_unknown_unit_is_rejected():
    with pytest.raises(UnitError):
        to_canonical(1.0, "furlong", "length")


def test_cross_dimension_conversion_endpoint_refuses():
    with pytest.raises(ValueError):
        convert(1.0, "m", "kg")


# -------------------------------------------------------------------- load cases
def test_cantilever_is_sixteen_times_the_simply_supported_deflection():
    F, L, E, I = 5_000.0, 3.0, 2.1e11, 4.2e-6
    ss = get_formula("beam-deflection-point").solve("delta", {"F": F, "L": L, "E": E, "I": I})
    cant = get_formula("cantilever-deflection").solve("delta", {"F": F, "L": L, "E": E, "I": I})
    assert cant / ss == pytest.approx(16.0)


def test_uniform_load_equals_point_load_of_same_total():
    """5wL^4/384EI against FL^3/48EI with F = wL gives exactly 5*48/384 = 0.625."""
    w, L, E, I = 4_000.0, 6.0, 2.0e11, 1.2e-5
    udl = get_formula("beam-deflection-udl").solve("delta", {"w": w, "L": L, "E": E, "I": I})
    point = get_formula("beam-deflection-point").solve("delta", {"F": w * L, "L": L, "E": E, "I": I})
    assert udl / point == pytest.approx(0.625)


def test_load_cases_keep_their_sign():
    for formula_id, key in (("beam-deflection-point", "F"), ("cantilever-deflection", "F")):
        f = get_formula(formula_id)
        downward = f.solve("delta", {key: 1_000.0, "L": 2.0, "E": 2e11, "I": 1e-5})
        upward = f.solve("delta", {key: -1_000.0, "L": 2.0, "E": 2e11, "I": 1e-5})
        assert downward == pytest.approx(-upward)


def test_support_condition_changes_buckling_load():
    E, I, L = 2e11, 8.53e-6, 3.0
    pinned = get_formula("euler-buckling").solve("Pcr", {"E": E, "I": I, "L": L, "K": 1.0})
    fixed = get_formula("euler-buckling").solve("Pcr", {"E": E, "I": I, "L": L, "K": 0.5})
    assert fixed / pinned == pytest.approx(4.0)


# ---------------------------------------------------------------- boundary values
def test_zero_load_gives_zero_deflection():
    assert get_formula("beam-deflection-point").solve("delta", {"F": 0.0, "L": 4.0, "E": 2e11, "I": 8.53e-6}) == 0.0
    assert get_formula("beam-deflection-udl").solve("delta", {"w": 0.0, "L": 4.0, "E": 2e11, "I": 8.53e-6}) == 0.0


def test_zero_span_deflects_by_zero_and_buckling_is_singular():
    """A zero span carries no bending, so the deflection is genuinely zero.

    A zero span and a zero deflection are consistent: the inverse solve recovers
    a span of zero rather than dividing by zero. Buckling with no length has no
    finite answer and must be reported as singular.
    """
    assert get_formula("beam-deflection-point").solve("delta", {"F": 1000.0, "L": 0.0, "E": 2e11, "I": 8.53e-6}) == 0.0
    assert get_formula("beam-deflection-point").solve(
        "L", {"F": 1000.0, "E": 2e11, "I": 8.53e-6, "delta": 0.0}
    ) == 0.0
    with pytest.raises(ValueError):
        get_formula("euler-buckling").solve("Pcr", {"E": 2e11, "I": 8.53e-6, "L": 0.0, "K": 1.0})


def test_zero_area_and_zero_stiffness_are_singular():
    with pytest.raises(ValueError):
        get_formula("axial-stress").solve("sigma", {"F": 100.0, "A": 0.0})
    with pytest.raises(ValueError):
        get_formula("beam-deflection-point").solve("delta", {"F": 100.0, "L": 2.0, "E": 0.0, "I": 1e-5})


def test_extreme_but_valid_values_stay_finite():
    tiny = get_formula("beam-deflection-point").solve(
        "delta", {"F": 1e-3, "L": 1e-2, "E": 2.1e11, "I": 1e-12}
    )
    large = get_formula("beam-deflection-point").solve(
        "delta", {"F": 1e7, "L": 50.0, "E": 2.0e8, "I": 1e-2}
    )
    assert math.isfinite(tiny) and math.isfinite(large)
    assert tiny > 0 and large > 0


def test_resistor_division_by_zero_is_singular():
    with pytest.raises(ValueError):
        get_formula("parallel-resistors").solve("R1", {"Req": 10.0, "R2": 10.0})


def test_assistant_surfaces_singular_inputs_instead_of_a_number():
    result = answer("axial stress with F=1200 N and A=0 m2")
    assert result["status"] in {"error", "needs-inputs"}
    assert result["result"] is None
