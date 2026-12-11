#!/usr/bin/env python3
"""prometheus_mcp.py -- minimal read-only MCP server over the Prometheus HTTP API.

For the Week 1 Docker stack, which runs Prometheus without an MCP front end.
Standard library only: no install step, no supply chain.

Exposes exactly two tools, both reads:
  - query        instant query at a point in time
  - query_range  range query over a window

There is deliberately no write path. The read-only posture in STACK.md is
enforced here at the server, which is the layer that holds even if the
permission allowlist is misconfigured.

Configure in .mcp.json:

    "northwind-metrics": {
      "type": "stdio",
      "command": "python3",
      "args": ["${CLAUDE_PLUGIN_ROOT}/servers/prometheus_mcp.py"],
      "env": { "PROM_URL": "http://localhost:9090", "MAX_SERIES": "50" }
    }
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

PROM_URL = os.environ.get("PROM_URL", "http://localhost:9090").rstrip("/")
TOKEN = os.environ.get("PROM_TOKEN", "")
MAX_SERIES = int(os.environ.get("MAX_SERIES", "50"))
TIMEOUT = int(os.environ.get("PROM_TIMEOUT", "20"))

TOOLS = [
    {
        "name": "query",
        "description": (
            "Run an instant PromQL query. Use for 'what is the value now' "
            "questions. Returns at most "
            f"{MAX_SERIES} series."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "PromQL expression"},
                "time": {"type": "string", "description": "RFC3339 or unix ts; defaults to now"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "query_range",
        "description": (
            "Run a PromQL range query over a window. Use this to pin an onset "
            "minute or see a trend -- it is the tool that answers 'when did this "
            "start', which is the most discriminating fact in any incident."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "PromQL expression"},
                "start": {"type": "string", "description": "RFC3339 or unix ts"},
                "end": {"type": "string", "description": "RFC3339 or unix ts"},
                "step": {"type": "string", "description": "e.g. 15s, 1m", "default": "1m"},
            },
            "required": ["query", "start", "end"],
        },
    },
]


def prom_get(path: str, params: dict) -> dict:
    url = f"{PROM_URL}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url)
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read())


def summarise(payload: dict) -> str:
    """Compact the response. Raw Prometheus JSON will blow the context budget."""
    if payload.get("status") != "success":
        return f"Query failed: {payload.get('error', 'unknown error')}"

    result = payload.get("data", {}).get("result", [])
    if not result:
        return ("No data. This is a finding, not a blank -- state it explicitly "
                "rather than inferring the metric is healthy (CLAUDE.md rule 8).")

    lines = [f"{len(result)} series" + (f" (showing {MAX_SERIES})" if len(result) > MAX_SERIES else "")]
    for series in result[:MAX_SERIES]:
        labels = series.get("metric", {})
        name = labels.pop("__name__", "")
        label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        head = f"{name}{{{label_str}}}" if label_str else name or "value"

        if "value" in series:
            lines.append(f"  {head} = {series['value'][1]}")
        else:
            values = series.get("values", [])
            if not values:
                continue
            # First, min, max, last -- enough to see shape without the raw samples.
            nums = [(ts, float(v)) for ts, v in values]
            lo = min(nums, key=lambda p: p[1])
            hi = max(nums, key=lambda p: p[1])
            lines.append(
                f"  {head}: first={nums[0][1]:.4g} last={nums[-1][1]:.4g} "
                f"min={lo[1]:.4g}@{int(lo[0])} max={hi[1]:.4g}@{int(hi[0])} "
                f"({len(nums)} points)"
            )
    return "\n".join(lines)


def call_tool(name: str, args: dict) -> str:
    try:
        if name == "query":
            params = {"query": args["query"]}
            if args.get("time"):
                params["time"] = args["time"]
            return summarise(prom_get("/api/v1/query", params))

        if name == "query_range":
            return summarise(prom_get("/api/v1/query_range", {
                "query": args["query"],
                "start": args["start"],
                "end": args["end"],
                "step": args.get("step", "1m"),
            }))

        return f"Unknown tool: {name}"
    except urllib.error.URLError as exc:
        return (f"Could not reach the metrics binding at {PROM_URL}: {exc}. "
                "Report this as a capability gap rather than concluding the "
                "metric is healthy.")
    except KeyError as exc:
        return f"Missing required argument: {exc}"


def respond(req_id, result=None, error=None) -> None:
    msg = {"jsonrpc": "2.0", "id": req_id}
    if error:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue

        method, req_id = req.get("method"), req.get("id")

        if method == "initialize":
            respond(req_id, {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "northwind-metrics", "version": "1.0.0"},
            })
        elif method == "tools/list":
            respond(req_id, {"tools": TOOLS})
        elif method == "tools/call":
            params = req.get("params", {})
            text = call_tool(params.get("name", ""), params.get("arguments", {}))
            respond(req_id, {"content": [{"type": "text", "text": text}]})
        elif method and method.startswith("notifications/"):
            continue
        elif req_id is not None:
            respond(req_id, error={"code": -32601, "message": f"Method not found: {method}"})
    return 0


if __name__ == "__main__":
    sys.exit(main())
