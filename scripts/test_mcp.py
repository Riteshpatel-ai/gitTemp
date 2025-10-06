"""Simple end-to-end test for MCP tool servers (currency_server and flight_server).

Usage (PowerShell):
  .\.venv\Scripts\Activate.ps1
  python scripts\test_mcp.py

The script sends POST requests to the servers and prints a neat report.
"""
import requests
import json
import sys
from datetime import datetime

SERVICES = [
    {
        "name": "currency",
        "url": "http://127.0.0.1:8001/convert_currency",
        "payload": {"amount": 100, "from_currency": "USD", "to_currency": "INR"},
    },
    {
        "name": "flight",
        "url": "http://127.0.0.1:8002/get_flight",
        "payload": {"origin": "DEL", "destination": "BOM", "date": "2025-10-05"},
    },
]

TIMEOUT = 5


def test_service(svc):
    name = svc["name"]
    url = svc["url"]
    payload = svc["payload"]
    try:
        r = requests.post(url, json=payload, timeout=TIMEOUT)
    except requests.exceptions.RequestException as e:
        return {"name": name, "ok": False, "error": f"Connection error: {e}"}
    try:
        data = r.json()
    except Exception:
        data = r.text
    return {"name": name, "ok": r.status_code == 200, "status_code": r.status_code, "response": data}


def main():
    started_at = datetime.now()
    header = "MCP Servers smoke test"
    print("=" * len(header))
    print(header)
    print("=" * len(header))
    print("Run at:", started_at.isoformat())

    results = []
    for svc in SERVICES:
        print(f"\nTesting {svc['name']}  ->  {svc['url']}")
        res = test_service(svc)
        results.append(res)
        if res.get("ok"):
            print("  ✅  OK (200)")
            print("  Response:")
            print(json.dumps(res["response"], indent=2) if isinstance(res["response"], (dict, list)) else res["response"])
        else:
            print("  ❌  FAIL")
            print("  Details:", res.get("error") or f"HTTP {res.get('status_code')}")

    # Summary
    ok_count = sum(1 for r in results if r.get("ok"))
    print("\nSummary:")
    print(f"  {ok_count}/{len(results)} services OK")

    # persist log
    finished_at = datetime.now()
    log = {
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "results": results,
    }
    # ensure logs dir exists
    try:
        from pathlib import Path

        Path("logs").mkdir(exist_ok=True)
        fname = f"logs/mcp_smoke_test_{started_at.strftime('%Y%m%d_%H%M%S')}.json"
        with open(fname, "w", encoding="utf-8") as fh:
            json.dump(log, fh, indent=2)
        print(f"Detailed log written to: {fname}")
    except Exception as e:
        print("Failed to write log:", e)

    if ok_count != len(results):
        sys.exit(2)

if __name__ == '__main__':
    main()
