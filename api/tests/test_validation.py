"""The validation module must stay honest: errors small, convergence real."""
import pytest

from app import validation


def test_all_validation_checks_pass():
    report = validation.validate()
    assert report["all_passed"] is True
    for case in report["beam_cases"]:
        assert case["error_percent"] <= case["tolerance_percent"], case


def test_numerical_error_shrinks_with_a_finer_grid():
    coarse = validation.fd_simply_supported(4.0, 2e11, 8.53e-6, F=12_000.0, n=20)
    fine = validation.fd_simply_supported(4.0, 2e11, 8.53e-6, F=12_000.0, n=160)
    closed = 0.0093787
    assert abs(fine - closed) < abs(coarse - closed), "refining the grid must reduce the error"


def test_published_distribution_checks_are_exact():
    report = validation.validate()
    for check in report["distribution_checks"]:
        assert check["passed"] is True
        assert check["error_percent"] < 1e-6


def test_validation_cites_its_sources():
    report = validation.validate()
    assert "Roark" in report["references"]["roark"]
    assert "eng.libretexts.org" in report["references"]["libretexts"]
    assert report["note"]
