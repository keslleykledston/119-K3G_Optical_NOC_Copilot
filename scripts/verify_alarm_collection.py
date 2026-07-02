#!/usr/bin/env python3
"""CLI: verify Smart API alarm collection integrity (summary vs fetch vs DB)."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

from smartapi_client.alarm_integrity import fetch_active_alarms_resilient, mismatch_message, probe_alarm_totals
from smartapi_client.client import SmartAPIClient
from smartapi_client.config import SmartAPIConfig


async def run(*, auto_heal: bool) -> int:
    cfg = SmartAPIConfig(
        SMARTAPI_URL=os.getenv("SMARTAPI_URL", ""),
        SMARTAPI_TOKEN=os.getenv("SMARTAPI_TOKEN", ""),
        SMARTAPI_MOCK=os.getenv("SMARTAPI_MOCK", "false").lower() == "true",
    )
    if not cfg.base_url or not cfg.smartapi_token:
        print("ERROR: SMARTAPI_URL and SMARTAPI_TOKEN required", file=sys.stderr)
        return 1

    client = SmartAPIClient(cfg)
    await client.login()
    summary_total, count_total = await probe_alarm_totals(client)
    result = await fetch_active_alarms_resilient(client)
    msg = mismatch_message(
        fetched=result.fetched_count,
        summary_total=summary_total,
        count_total=count_total,
    )

    out = {
        "summary_total": summary_total,
        "count_total": count_total,
        "live_fetched": result.fetched_count,
        "retried": result.retried,
        "recovered": result.recovered,
        "mismatch_warning": msg is not None,
        "mismatch_message": msg,
        "auto_heal": auto_heal,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))

    if msg and auto_heal:
        print("TIP: run with API POST /api/v1/collector/verify-alarm-integrity?auto_heal=true", file=sys.stderr)

    return 1 if msg and not result.recovered else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify Smart API alarm collection integrity")
    parser.add_argument("--auto-heal", action="store_true", help="Hint to use API auto-heal endpoint")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(run(auto_heal=args.auto_heal)))


if __name__ == "__main__":
    main()
