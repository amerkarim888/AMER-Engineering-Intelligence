"""Engineering assistant: intent matching plus verified computation.

The assistant is deliberately not a language model. It maps a question onto one
formula from the verified library, parses the quantities the user supplied,
converts them to SI, solves the requested variable, and shows every step. When
it cannot ground a question in the library it says so and lists what it can do,
instead of writing plausible-sounding prose.

That is the honest version of "engineering AI assistant" for this phase: the
mathematics is real and checkable; the natural-language layer is a deterministic
matcher whose limits are visible in the response.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from .formulas import FORMULAS, Formula, get_formula
from .units import UnitError, dimension, from_canonical, to_canonical

_ASSIGN_RE = re.compile(
    r"(?<![A-Za-z0-9])([A-Za-zσδταΔ][A-Za-z0-9_]{0,5})\s*(?:=|:|\bis\b)\s*(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*([A-Za-z0-9/^.\-·°%]*)"
)
_TARGET_RES = (
    re.compile(r"(?:solve|calculate|compute|find|work out)\s+(?:for\s+)?(?:the\s+)?([A-Za-zσδταΔ][A-Za-z0-9_]{0,5})", re.IGNORECASE),
    re.compile(r"what\s+is\s+(?:the\s+)?([A-Za-zσδταΔ][A-Za-z0-9_]{0,5})\b", re.IGNORECASE),
)
_SYMBOL_ALIASES = {
    "σ": "sigma", "δ": "delta", "τ": "tau", "α": "alpha", "Δ": "dT", "Δl": "dL", "δl": "dL",
    "deflection": "delta", "stress": "sigma", "shear": "tau", "force": "F", "moment": "M",
}

STOP = {"solve", "for", "the", "a", "an", "what", "is", "calculate", "compute", "find", "of", "with", "in", "and"}


def _fmt(value: float) -> str:
    if value == 0:
        return "0"
    magnitude = abs(value)
    if magnitude >= 1e6 or magnitude < 1e-3:
        return f"{value:.4e}"
    if magnitude >= 1000:
        return f"{value:,.1f}"
    if magnitude >= 10:
        return f"{value:.2f}"
    return f"{value:.4g}"


def _resolve_symbol(formula: Formula, token: str) -> Optional[str]:
    t = token.strip()
    lowered = t.lower()
    for v in formula.variables:
        if lowered in (v.key.lower(), v.symbol.lower()):
            return v.key
    if lowered in _SYMBOL_ALIASES:
        candidate = _SYMBOL_ALIASES[lowered]
        if any(v.key == candidate for v in formula.variables):
            return candidate
    return None


def parse_inputs(query: str, formula: Formula) -> Tuple[Dict[str, float], List[dict], List[str]]:
    """Extract `symbol = value unit` pairs for the variables of `formula`."""
    values: Dict[str, float] = {}
    parsed: List[dict] = []
    errors: List[str] = []
    for token, number, unit in _ASSIGN_RE.findall(query):
        key = _resolve_symbol(formula, token)
        if not key:
            continue
        var = formula.variable(key)
        try:
            canonical = to_canonical(float(number), unit, var.dimension)
        except UnitError as exc:
            errors.append(f"{var.symbol}: {exc}")
            continue
        values[key] = canonical
        parsed.append(
            {
                "key": key,
                "symbol": var.symbol,
                "name": var.name,
                "given": float(number),
                "given_unit": unit or var.unit,
                "canonical": canonical,
                "canonical_unit": var.unit,
            }
        )
    return values, parsed, errors


def match_formulas(query: str, limit: int = 3) -> List[Tuple[Formula, float]]:
    q_tokens = [t.lower() for t in re.findall(r"[A-Za-z][A-Za-z0-9\-]+", query) if t.lower() not in STOP]
    q_set = set(q_tokens)
    scored: List[Tuple[Formula, float]] = []
    for f in FORMULAS:
        haystack = set()
        for tag in f.tags:
            haystack.update(tag.lower().split())
        haystack.update(f.name.lower().split())
        haystack.add(f.domain.lower())
        haystack.update(f.id.split("-"))
        overlap = q_set & haystack
        if not overlap:
            continue
        score = sum(2.0 if len(tok) > 4 else 1.0 for tok in overlap)
        # exact phrase bonus
        if f.name.lower() in query.lower():
            score += 6.0
        if f.id.replace("-", " ") in query.lower():
            score += 6.0
        if f.domain.lower() in query.lower():
            score += 1.0
        scored.append((f, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]


def _result_unit(formula: Formula, target: str) -> str:
    return formula.variable(target).unit


def solve(formula_id: str, target: str, inputs: Dict[str, float]) -> dict:
    """Solve one formula with canonical-SI inputs. Raises ValueError on bad input."""
    formula = get_formula(formula_id)
    var = formula.variable(target)
    missing = [
        formula.variable(v.key)
        for v in formula.variables
        if v.key != target and v.key not in inputs and v.key != "g"
    ]
    if missing:
        raise ValueError("Missing input(s): " + ", ".join(f"{m.symbol} ({m.name})" for m in missing))
    result = formula.solve(target, inputs)
    return {
        "formula": formula,
        "target": var,
        "value": result,
        "unit": var.unit,
        "display": f"{_fmt(result)} {var.unit}".strip(),
    }


def answer(query: str) -> dict:
    """Answer an engineering question with a verified formula, or explain why not."""
    if not query or not query.strip():
        raise ValueError("Empty query.")

    # 1. Target variable, if the user named one.
    target_token = None
    for rx in _TARGET_RES:
        m = rx.search(query)
        if m:
            target_token = m.group(1)
            break

    candidates = match_formulas(query)
    if not candidates:
        return {
            "status": "no-match",
            "answer": (
                "I could not ground this question in the verified formula library. "
                "I only answer with formulas that are defined, sourced and unit-checked, "
                "so I will not guess. Pick a formula below, or rephrase with the quantity "
                "you need (for example: 'deflection of a simply supported beam, F=12 kN, L=4 m')."
            ),
            "formula": None,
            "result": None,
            "steps": [],
            "inputs": [],
            "missing": [],
            "assumptions": [],
            "source": None,
            "confidence": 0.0,
            "suggestions": [
                {"id": f.id, "name": f.name, "domain": f.domain, "equation": f.equation}
                for f in FORMULAS[:6]
            ],
        }

    formula, match_score = candidates[0]
    values, parsed_inputs, unit_errors = parse_inputs(query, formula)

    # 2. Choose the target: explicit request, else the one unknown the formula can solve.
    target = None
    if target_token:
        target = _resolve_symbol(formula, target_token)
    if not target:
        unknown = [v.key for v in formula.variables if v.key not in values and v.key not in ("g",)]
        if len(unknown) == 1:
            target = unknown[0]
    if not target:
        target = next((v.key for v in formula.variables if v.key not in values), formula.variables[0].key)

    var = formula.variable(target)
    missing = [
        formula.variable(v.key)
        for v in formula.variables
        if v.key != target and v.key not in values and v.key != "g"
    ]

    steps = [
        f"Matched formula: {formula.name} ({formula.equation}).",
    ]
    for p in parsed_inputs:
        if p["given_unit"] != p["canonical_unit"]:
            steps.append(
                f"{p['symbol']} = {_fmt(p['given'])} {p['given_unit']} converted to {_fmt(p['canonical'])} {p['canonical_unit']}."
            )
        else:
            steps.append(f"{p['symbol']} = {_fmt(p['given'])} {p['given_unit']}.")

    if missing:
        names = ", ".join(f"{m.symbol} ({m.name}, {m.unit})" for m in missing)
        return {
            "status": "needs-inputs",
            "answer": (
                f"I can solve this with {formula.name}, but I need {names}. "
                f"Give the missing values with units, for example 'F=12 kN, L=4 m'."
            ),
            "formula": _formula_dict(formula),
            "result": None,
            "steps": steps,
            "inputs": parsed_inputs,
            "missing": [{"symbol": m.symbol, "name": m.name, "unit": m.unit} for m in missing],
            "assumptions": list(formula.assumptions),
            "source": formula.source,
            "confidence": round(min(0.9, 0.4 + 0.1 * len(parsed_inputs)), 3),
            "unit_errors": unit_errors,
            "candidates": [{"id": f.id, "name": f.name, "score": round(s, 2)} for f, s in candidates],
        }

    try:
        result = formula.solve(target, values)
    except (ValueError, ZeroDivisionError) as exc:
        return {
            "status": "error",
            "answer": f"The calculation could not be completed: {exc}",
            "formula": _formula_dict(formula),
            "result": None,
            "steps": steps,
            "inputs": parsed_inputs,
            "missing": [],
            "assumptions": list(formula.assumptions),
            "source": formula.source,
            "confidence": 0.3,
            "unit_errors": unit_errors,
        }

    steps.append(f"Substitute in SI units: {formula.equation} with " + ", ".join(
        f"{formula.variable(k).symbol}={_fmt(v)}" for k, v in values.items() if k != "g"
    ) + ".")
    steps.append(f"{var.symbol} = {_fmt(result)} {var.unit}.")

    confidence = min(0.95, 0.45 + 0.08 * len(parsed_inputs) + min(0.2, match_score / 30))
    return {
        "status": "solved",
        "answer": f"{var.name}: {_fmt(result)} {var.unit} ({formula.name}).",
        "formula": _formula_dict(formula),
        "target": {"key": var.key, "symbol": var.symbol, "name": var.name, "unit": var.unit},
        "result": {"value": result, "unit": var.unit, "display": f"{_fmt(result)} {var.unit}".strip()},
        "steps": steps,
        "inputs": parsed_inputs,
        "missing": [],
        "assumptions": list(formula.assumptions),
        "source": formula.source,
        "confidence": round(confidence, 3),
        "unit_errors": unit_errors,
        "candidates": [{"id": f.id, "name": f.name, "score": round(s, 2)} for f, s in candidates],
    }


def _formula_dict(f: Formula) -> dict:
    return {
        "id": f.id,
        "name": f.name,
        "domain": f.domain,
        "equation": f.equation,
        "description": f.description,
        "variables": [
            {"key": v.key, "symbol": v.symbol, "name": v.name, "unit": v.unit, "dimension": v.dimension}
            for v in f.variables
        ],
        "tags": list(f.tags),
        "assumptions": list(f.assumptions),
        "source": f.source,
        "notes": f.notes,
    }


def convert(value: float, from_unit: str, to_unit: str) -> dict:
    dim = dimension(from_unit)
    if dimension(to_unit) != dim:
        raise ValueError(f"Cannot convert {from_unit} to {to_unit}: different dimensions.")
    canonical = to_canonical(value, from_unit, dim)
    converted = from_canonical(canonical, to_unit, dim)
    return {
        "value": converted,
        "from": {"value": value, "unit": from_unit},
        "to": {"value": converted, "unit": to_unit},
        "dimension": dim,
        "display": f"{_fmt(value)} {from_unit} = {_fmt(converted)} {to_unit}",
    }
