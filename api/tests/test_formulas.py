import math

import pytest

from app.formulas import FORMULAS, get_formula
from app.units import UnitError, to_canonical


def test_library_is_substantial():
    assert len(FORMULAS) >= 20
    ids = [f.id for f in FORMULAS]
    assert len(ids) == len(set(ids)), "formula ids must be unique"


def test_axial_stress():
    f = get_formula("axial-stress")
    sigma = f.solve("sigma", {"F": 1200.0, "A": 0.0005})
    assert sigma == pytest.approx(2_400_000.0)
    assert f.solve("F", {"sigma": 2_400_000.0, "A": 0.0005}) == pytest.approx(1200.0)


def test_simply_supported_deflection_matches_hand_calc():
    f = get_formula("beam-deflection-point")
    F, L, E, I = 12_000.0, 4.0, 2.0e11, 8.53e-6
    expected = F * L**3 / (48 * E * I)
    assert f.solve("delta", {"F": F, "L": L, "E": E, "I": I}) == pytest.approx(expected)
    # inverse solve returns the original load
    assert f.solve("F", {"delta": expected, "L": L, "E": E, "I": I}) == pytest.approx(F)


def test_euler_buckling():
    f = get_formula("euler-buckling")
    E, I, L, K = 2.0e11, 8.53e-6, 3.0, 1.0
    expected = math.pi**2 * E * I / (K * L) ** 2
    assert f.solve("Pcr", {"E": E, "I": I, "L": L, "K": K}) == pytest.approx(expected)


def test_reynolds_number_transition():
    f = get_formula("reynolds-number")
    Re = f.solve("Re", {"rho": 998.0, "v": 2.0, "D": 0.05, "mu": 1.002e-3})
    assert Re == pytest.approx(99_600.8, rel=1e-4)
    assert Re > 4000, "this case must land in the turbulent regime"


def test_darcy_weisbach_head_loss():
    f = get_formula("darcy-weisbach")
    hf = f.solve("hf", {"f": 0.02, "L": 100.0, "D": 0.1, "v": 2.0})
    assert hf == pytest.approx(0.02 * 1000 * 4 / (2 * 9.80665), rel=1e-9)


def test_ohms_law_and_three_phase_power():
    assert get_formula("ohms-law").solve("I", {"V": 230.0, "R": 46.0}) == pytest.approx(5.0)
    p = get_formula("three-phase-power").solve("P", {"VL": 400.0, "IL": 50.0, "PF": 0.85})
    assert p == pytest.approx(math.sqrt(3) * 400 * 50 * 0.85)


def test_thermal_expansion():
    f = get_formula("thermal-expansion")
    assert f.solve("dL", {"alpha": 12e-6, "L": 10.0, "dT": 30.0}) == pytest.approx(3.6e-3)


def test_missing_inputs_are_named():
    with pytest.raises(ValueError) as exc:
        get_formula("beam-deflection-point").solve("delta", {"F": 1000.0})
    assert "Missing input" in str(exc.value)


def test_unknown_target_rejected():
    with pytest.raises(KeyError):
        get_formula("ohms-law").solve("power", {"V": 1.0, "I": 1.0})


def test_unit_conversion_and_dimension_guard():
    assert to_canonical(1.0, "kN", "force") == pytest.approx(1000.0)
    assert to_canonical(25.4, "mm", "length") == pytest.approx(0.0254)
    with pytest.raises(UnitError):
        to_canonical(1.0, "kN", "length")
