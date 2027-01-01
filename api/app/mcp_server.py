"""A local Model Context Protocol server over stdio.

The point of this server is that a language model cannot invent a number here.
Every tool returns a value computed by the same engine the API uses, together
with the formula, the substituted SI values, the assumptions and the reference.
If a question cannot be grounded, the tool returns an error rather than prose.

Run:  python -m app.mcp_server        (from the api/ directory)

Protocol: JSON-RPC 2.0 over stdin/stdout, one message per line, implementing
`initialize`, `tools/list` and `tools/call`. No third-party dependency.
"""
from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional

from . import assistant as assistant_service
from . import beam as beam_service
from .formulas import FORMULAS

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "amer-engineering-intelligence", "version": "0.1.0"}

TOOLS: List[dict] = [
    {
        "name": "engineering_solve",
        "description": (
            "Solve an engineering question with a verified formula. Returns the value in SI, the "
            "worked steps, the assumptions and the reference. Refuses questions it cannot ground."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Question with quantities, e.g. 'bending stress M=30 kNm, c=100 mm, I=8.53e-6 m4'"}},
            "required": ["query"],
        },
    },
    {
        "name": "engineering_formulas",
        "description": "List the formulas the engine can solve, with their equations and domains.",
        "inputSchema": {"type": "object", "properties": {"domain": {"type": "string"}}},
    },
    {
        "name": "beam_analyse",
        "description": (
            "Analyse a beam: reactions, shear, bending moment, deflection and extreme-fibre stress, "
            "with the governing values and their positions. All values come from the engine."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "case": {"type": "string", "enum": ["ss-point", "ss-udl", "cantilever"]},
                "length_m": {"type": "number"},
                "e_pa": {"type": "number"},
                "i_m4": {"type": "number"},
                "force_n": {"type": "number"},
                "load_n_per_m": {"type": "number"},
                "depth_m": {"type": "number"},
            },
            "required": ["case", "length_m", "e_pa", "i_m4"],
        },
    },
]


def _text(payload: Any) -> dict:
    return {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}], "isError": False}


def _error(message: str) -> dict:
    return {"content": [{"type": "text", "text": message}], "isError": True}


def call_tool(name: str, arguments: Dict[str, Any]) -> dict:
    if name == "engineering_solve":
        query = str(arguments.get("query", "")).strip()
        if len(query) < 3:
            return _error("The query is empty. Give the question with its quantities and units.")
        result = assistant_service.answer(query)
        if result["status"] != "solved":
            return _error(result["answer"] + " No number is returned when the engine cannot ground the question.")
        return _text(result)

    if name == "engineering_formulas":
        domain = arguments.get("domain")
        items = [f for f in FORMULAS if not domain or f.domain.lower() == str(domain).lower()]
        return _text(
            {
                "count": len(items),
                "formulas": [
                    {"id": f.id, "name": f.name, "domain": f.domain, "equation": f.equation, "source": f.source}
                    for f in items
                ],
            }
        )

    if name == "beam_analyse":
        try:
            result = beam_service.analyse(
                str(arguments.get("case", "")),
                float(arguments.get("length_m", 0)),
                float(arguments.get("e_pa", 0)),
                float(arguments.get("i_m4", 0)),
                F=float(arguments.get("force_n", 0) or 0),
                w=float(arguments.get("load_n_per_m", 0) or 0),
            )
        except (ValueError, TypeError) as exc:
            return _error(f"The engine rejected these inputs: {exc}")
        depth = arguments.get("depth_m")
        return _text(beam_service.summary(result, float(arguments["e_pa"]), float(arguments["i_m4"]), float(depth) if depth else None))

    return _error(f"Unknown tool '{name}'. Available: {', '.join(t['name'] for t in TOOLS)}")


def handle(request: dict) -> Optional[dict]:
    """Handle one JSON-RPC message. Returns None for notifications."""
    method = request.get("method")
    rid = request.get("id")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = request.get("params") or {}
        result = call_tool(str(params.get("name", "")), params.get("arguments") or {})
        return {"jsonrpc": "2.0", "id": rid, "result": result}
    if method in ("ping",):
        return {"jsonrpc": "2.0", "id": rid, "result": {}}

    return {
        "jsonrpc": "2.0",
        "id": rid,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
