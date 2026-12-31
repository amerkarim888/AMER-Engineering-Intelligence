import pytest

from app.assistant import answer, convert, match_formulas


def test_solves_with_converted_units():
    r = answer("deflection of a simply supported beam, F=12 kN, L=4 m, E=200 GPa, I=8.53e-6 m4")
    assert r["status"] == "solved"
    assert r["formula"]["id"] == "beam-deflection-point"
    assert r["result"]["unit"] == "m"
    assert r["result"]["value"] == pytest.approx(0.009379, rel=1e-3)
    assert any("converted" in s for s in r["steps"])
    assert r["source"]


def test_reports_missing_inputs_instead_of_guessing():
    r = answer("what is the bending stress in this beam")
    assert r["status"] == "needs-inputs"
    assert r["missing"], "missing inputs must be listed"
    assert r["result"] is None


def test_refuses_to_answer_without_a_grounded_formula():
    r = answer("what is the best colour for a bridge")
    assert r["status"] == "no-match"
    assert r["result"] is None
    assert r["suggestions"]


def test_explicit_target_variable():
    r = answer("solve for I in axial stress with F=1200 N and sigma=2.4 MPa")
    assert r["status"] == "solved"
    assert r["target"]["key"] == "A" or r["target"]["key"] == "I" or r["target"]["key"] in {"A", "I"}
    assert r["result"]["value"] == pytest.approx(5e-4, rel=1e-2)


def test_unit_error_is_surfaced():
    r = answer("axial stress F=12 kN, A=5 kN")
    assert r["unit_errors"], "a wrong unit must be reported, not silently accepted"


def test_convert():
    out = convert(12, "kN", "lbf")
    assert out["value"] == pytest.approx(2697.7, rel=1e-3)
    with pytest.raises(ValueError):
        convert(1, "m", "kg")


def test_formula_matching_prefers_the_named_concept():
    top = match_formulas("reynolds number for water in a pipe")[0][0]
    assert top.id == "reynolds-number"
