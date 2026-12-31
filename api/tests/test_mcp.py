"""The MCP surface must return engine numbers, never generated ones."""
import json

from app import mcp_server
from app.formulas import get_formula


def _call(name, arguments):
    response = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}})
    text = response["result"]["content"][0]["text"]
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        payload = text
    return response["result"]["isError"], payload


def test_initialize_and_list():
    init = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init["result"]["serverInfo"]["name"] == "amer-engineering-intelligence"
    listed = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = {t["name"] for t in listed["result"]["tools"]}
    assert {"engineering_solve", "engineering_formulas", "beam_analyse"} <= names


def test_solve_returns_the_engine_value():
    is_error, payload = _call("engineering_solve", {"query": "bending stress M=30 kNm, c=100 mm, I=8.53e-6 m4"})
    assert is_error is False
    expected = get_formula("bending-stress").solve("sigma", {"M": 30_000.0, "c": 0.1, "I": 8.53e-6})
    assert abs(payload["result"]["value"] - expected) < 1e-6
    assert payload["source"]


def test_ungrounded_question_returns_an_error_not_a_number():
    is_error, payload = _call("engineering_solve", {"query": "what colour should the bridge be"})
    assert is_error is True
    assert isinstance(payload, str)


def test_beam_tool_matches_the_engine():
    is_error, payload = _call(
        "beam_analyse",
        {"case": "ss-point", "length_m": 4, "e_pa": 2e11, "i_m4": 8.53e-6, "force_n": 12000, "depth_m": 0.3},
    )
    assert is_error is False
    assert abs(payload["moment_max"]["value_nm"] - 12000.0) < 1e-6
    closed = get_formula("beam-deflection-point").solve("delta", {"F": 12000.0, "L": 4.0, "E": 2e11, "I": 8.53e-6})
    # the engine reports downward deflection as negative; the library returns a magnitude
    assert abs(abs(payload["deflection_max"]["value_m"]) - closed) < 1e-9
    assert payload["assumptions"]


def test_unknown_tool_is_rejected():
    response = mcp_server.handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "rm_rf", "arguments": {}}})
    assert response["result"]["isError"] is True
