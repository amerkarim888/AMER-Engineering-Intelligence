# MCP interface

A local Model Context Protocol server exposes the engine to an AI assistant, so the assistant can run a calculation and read back the engine's own numbers instead of writing them.

The rule this server enforces: **a tool either returns a value the engine computed, with its formula, assumptions and reference, or it returns an error.** There is no path that returns generated prose dressed as a result.

## Run

```bash
cd api
python -m app.mcp_server
```

It speaks JSON-RPC 2.0 over stdin/stdout, one message per line. No dependency beyond the standard library, no network, no credentials.

## Tools

| Tool | Arguments | Returns |
| --- | --- | --- |
| `engineering_solve` | `query` — a question with quantities and units | The solved value in SI, worked steps, assumptions, reference, confidence. An ungrounded question returns `isError: true` with the reason. |
| `engineering_formulas` | `domain` (optional) | The formula catalogue with equations and sources. |
| `beam_analyse` | `case`, `length_m`, `e_pa`, `i_m4`, `force_n` or `load_n_per_m`, `depth_m` | Reactions, shear, moment, deflection and extreme-fibre stress, with governing positions, assumptions and reference. |

## Client configuration

Any MCP client that can start a stdio server works. Example for a desktop client:

```json
{
  "mcpServers": {
    "amer-engineering-intelligence": {
      "command": "python",
      "args": ["-m", "app.mcp_server"],
      "cwd": "/absolute/path/to/api"
    }
  }
}
```

## Example exchange

Request:

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"engineering_solve","arguments":{"query":"reynolds number rho=998 kg/m3, v=2 m/s, D=50 mm, mu=0.001 Pa.s"}}}
```

Response (trimmed): `status: solved`, `result.value: 99800`, `formula.id: reynolds-number`, the substitution in SI, the assumptions and the source.

An assistant that asks `what colour should the bridge be` gets `isError: true` and no number.

## Limits

- Local only: no authentication, because it runs as a child process of the client with the same permissions.
- No streaming and no prompts/resources, only tools.
- The same modelling limits as the rest of the platform apply, and they travel with every answer: see [LIMITS.md](LIMITS.md). Educational and simulation use only; not a design check.
