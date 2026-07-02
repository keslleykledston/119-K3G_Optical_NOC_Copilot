#!/usr/bin/env python3
"""Compare Smart API alarm endpoints vs DB — diagnostic script."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from collections import Counter

from smartapi_client.client import ALARM_SEVERITY_LEVELS, SmartAPIClient, extract_alarm_total
from smartapi_client.config import SmartAPIConfig


async def main() -> int:
    cfg = SmartAPIConfig(
        SMARTAPI_URL=os.getenv("SMARTAPI_URL", ""),
        SMARTAPI_TOKEN=os.getenv("SMARTAPI_TOKEN", ""),
        SMARTAPI_MOCK=os.getenv("SMARTAPI_MOCK", "false").lower() == "true",
    )
    if not cfg.base_url or not cfg.smartapi_token:
        print("ERROR: SMARTAPI_URL / SMARTAPI_TOKEN not set", file=sys.stderr)
        return 1

    client = SmartAPIClient(cfg)
    await client.login()

    summary = await client.get_alarm_summary()
    count = await client.get_alarm_count()
    summary_total = extract_alarm_total(summary)
    count_total = extract_alarm_total(count)

    default_page = await client._fetch_alarm_state_page()
    severity_pages: dict[str, list] = {}
    for sev in ALARM_SEVERITY_LEVELS:
        severity_pages[sev] = await client._fetch_alarm_state_page({"alarmSeverity": sev})

    all_merged = client._merge_alarm_pages([default_page, *severity_pages.values()])
    full_fetch = await client._fetch_all_active_alarms()

    def sev_counts(items: list) -> dict:
        return dict(Counter((a.get("alarmSeverity") or a.get("severity") or "?") for a in items))

    def alarm_key(a: dict) -> str:
        return str(a.get("alarmUid") or a.get("id") or "")

    def uids(items: list) -> set[str]:
        return {alarm_key(a) for a in items if alarm_key(a)}

    print("=== SMART API TOTALS ===")
    print(f"summary TOTAL: {summary_total}")
    print(f"count total:   {count_total}")
    print(f"summary:       {json.dumps(summary, ensure_ascii=False)}")
    print(f"count:         {json.dumps(count, ensure_ascii=False)}")
    print()
    print("=== /alarm/state PAGES ===")
    print(f"default (sem filtro): {len(default_page)} — {sev_counts(default_page)}")
    for sev, page in severity_pages.items():
        only_this = uids(page) - uids(default_page)
        print(f"  alarmSeverity={sev:8}: {len(page):3} total, {len(only_this):3} exclusivos vs default")
    print(f"merge completo:       {len(all_merged)} — {sev_counts(all_merged)}")
    print(f"_fetch_all_active:    {len(full_fetch)}")
    print()

    default_ids = uids(default_page)
    merged_ids = uids(all_merged)
    full_ids = uids(full_fetch)
    by_id = {alarm_key(a): a for a in all_merged}

    extra = merged_ids - default_ids
    print(f"=== ALARMES SÓ COM FILTRO DE SEVERIDADE ({len(extra)}) ===")
    for uid in sorted(extra):
        a = by_id[uid]
        print(
            f"  {uid} | {a.get('alarmSeverity','?'):8} | "
            f"{(a.get('alarmName') or '')[:55]} | site={a.get('locationSite')} | "
            f"device={(a.get('cardName') or '')[:35]}"
        )

    if summary_total is not None:
        print()
        print("=== DISCREPÂNCIA vs /alarm/summary ===")
        print(f"summary TOTAL={summary_total}, merge={len(all_merged)}, diff={summary_total - len(all_merged)}")
        if summary_total > len(all_merged):
            print("NOTA: merge ainda menor que summary — possível paginação, alarmes cleared, ou filtro API")

    # Compare early-exit bug: if default >= expected, skip severity fetch
    expected = summary_total or count_total
    if expected is not None and len(default_page) >= expected:
        print()
        print("!!! BUG POTENCIAL: default_page >= expected — severity merge NÃO seria executado !!!")
        print(f"    default={len(default_page)} expected={expected}")

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
