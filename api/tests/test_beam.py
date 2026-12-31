"""Beam analysis: reactions, governing values and agreement with the formula library."""
import pytest

from app import beam
from app.formulas import get_formula

E = 2.0e11
I = 8.53e-6


def test_simply_supported_point_load_governing_values():
    r = beam.analyse("ss-point", L=4.0, E=E, I=I, F=12_000.0)
    assert r.reaction_left == pytest.approx(6_000.0)
    assert r.reaction_right == pytest.approx(6_000.0)
    # Mmax = FL/4 at midspan, Vmax = F/2 at the supports
    assert r.moment_max[1] == pytest.approx(12_000.0 * 4.0 / 4.0)
    assert r.moment_max[0] == pytest.approx(2.0)
    assert abs(r.shear_max[1]) == pytest.approx(6_000.0)


def test_simply_supported_udl_governing_values():
    w, L = 5_000.0, 6.0
    r = beam.analyse("ss-udl", L=L, E=E, I=I, w=w)
    assert r.reaction_left == pytest.approx(w * L / 2)
    assert r.moment_max[1] == pytest.approx(w * L ** 2 / 8)
    assert r.moment_max[0] == pytest.approx(3.0)


def test_cantilever_governing_values():
    F, L = 4_000.0, 2.5
    r = beam.analyse("cantilever", L=L, E=E, I=I, F=F)
    assert r.moment_max[1] == pytest.approx(-F * L)
    assert r.moment_max[0] == pytest.approx(0.0)
    assert r.deflection_max[0] == pytest.approx(L), "peak deflection sits at the free end"


def test_deflection_matches_the_formula_library():
    for case, kwargs, formula_id, keys in (
        ("ss-point", {"F": 12_000.0}, "beam-deflection-point", {"F": 12_000.0, "L": 4.0, "E": E, "I": I}),
        ("ss-udl", {"w": 5_000.0}, "beam-deflection-udl", {"w": 5_000.0, "L": 6.0, "E": E, "I": I}),
        ("cantilever", {"F": 4_000.0}, "cantilever-deflection", {"F": 4_000.0, "L": 2.5, "E": E, "I": I}),
    ):
        length = keys["L"]
        r = beam.analyse(case, L=length, E=E, I=I, **kwargs)
        closed_form = get_formula(formula_id).solve("delta", keys)
        # the library reports a positive magnitude, the diagram uses the downward sign
        assert abs(r.deflection_max[1]) == pytest.approx(closed_form, rel=1e-9)


def test_zero_load_gives_zero_everywhere():
    r = beam.analyse("ss-point", L=4.0, E=E, I=I, F=0.0)
    assert all(s["shear"] == 0 and s["moment"] == 0 and s["deflection"] == 0 for s in r.samples)


def test_invalid_inputs_are_rejected():
    with pytest.raises(ValueError):
        beam.analyse("ss-point", L=0.0, E=E, I=I, F=1000.0)
    with pytest.raises(ValueError):
        beam.analyse("ss-point", L=4.0, E=-1.0, I=I, F=1000.0)
    with pytest.raises(ValueError):
        beam.analyse("nope", L=4.0, E=E, I=I, F=1000.0)


def test_summary_reports_stress_when_depth_is_given():
    r = beam.analyse("ss-point", L=4.0, E=E, I=I, F=12_000.0)
    s = beam.summary(r, E, I, depth=0.3)
    expected = (12_000.0 * 4.0 / 4.0) * 0.15 / I
    assert s["stress_max"]["value_pa"] == pytest.approx(expected)


def test_samples_span_the_whole_length():
    r = beam.analyse("ss-udl", L=5.0, E=E, I=I, w=1000.0, points=21)
    assert r.samples[0]["x"] == 0.0
    assert r.samples[-1]["x"] == pytest.approx(5.0)
    assert len(r.samples) == 21
