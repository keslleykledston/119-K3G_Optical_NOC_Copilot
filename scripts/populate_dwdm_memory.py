#!/usr/bin/env python3
"""Populate memory/context/dwdm/*.md from live inventory."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from db.dwdm_aliases import SITE_FRIENDLY  # noqa: E402
from db.dwdm_inventory_data import all_alarm_mappings, all_dwdm_boards, all_dwdm_dependencies  # noqa: E402
from db.session import SessionLocal  # noqa: E402
from db.repositories.dwdm_inventory import DwdmInventoryRepository  # noqa: E402

OUT = ROOT / "memory/context/dwdm"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        coverage = DwdmInventoryRepository(db).knowledge_coverage("default")
    finally:
        db.close()

    boards = all_dwdm_boards()
    sites = sorted({b["site"] for b in boards})

    site_md = ["# DWDM Site Inventory", ""]
    for code in sites:
        site_md.append(f"## {code} — {SITE_FRIENDLY.get(code, code)}")
        site_md.append("")
        for b in sorted([x for x in boards if x["site"] == code], key=lambda x: x.get("slot") or ""):
            site_md += [
                f"### {b['board_model']}",
                f"- **ID:** {b.get('physical_id') or '—'}",
                f"- **Slot:** {b.get('slot') or '—'}",
                f"- **Função:** {b.get('operational_function')}",
                f"- **Direção óptica:** {b.get('optical_direction')}",
                "",
            ]

    catalog_md = ["# DWDM Board Catalog", ""]
    by_model: dict[str, list] = {}
    for b in boards:
        by_model.setdefault(b["board_model"], []).append(b)
    for model, items in sorted(by_model.items()):
        catalog_md.append(f"## {model} ({len(items)} placas)")

    dep_md = ["# DWDM Dependency Graph", ""]
    for d in all_dwdm_dependencies():
        dep_md.append(f"- `{d['source_board']}` → `{d['target_board']}` ({d['dependency_type']})")

    alarm_md = ["# DWDM Alarm Interpretation", ""]
    for m in all_alarm_mappings():
        alarm_md += [
            f"## {m['alarm_pattern']}",
            f"- **Friendly:** {m['friendly_name']}",
            f"- **Placa provável:** {m.get('board_type') or '—'}",
            f"- **Impacto:** {m.get('impact_description')}",
            f"- **Runbook:** {m.get('recommended_runbook')}",
            "",
        ]

    impact_md = [
        "# DWDM Impact Model",
        "",
        f"Cobertura: {coverage['coverage_percentage']}%",
        "",
        "- **optical_span:** Perda de continuidade óptica no span downstream",
        "- **protection:** Falha de proteção — risco de interrupção no serviço protegido",
        "",
        "## Gaps",
        f"- Sites sem inventário: {coverage['gaps'].get('sites_without_inventory')}",
    ]

    (OUT / "DWDM_SITE_INVENTORY.md").write_text("\n".join(site_md), encoding="utf-8")
    (OUT / "DWDM_BOARD_CATALOG.md").write_text("\n".join(catalog_md), encoding="utf-8")
    (OUT / "DWDM_DEPENDENCY_GRAPH.md").write_text("\n".join(dep_md), encoding="utf-8")
    (OUT / "DWDM_ALARM_INTERPRETATION.md").write_text("\n".join(alarm_md), encoding="utf-8")
    (OUT / "DWDM_IMPACT_MODEL.md").write_text("\n".join(impact_md), encoding="utf-8")
    print(f"Populated {OUT} ({len(boards)} boards)")


if __name__ == "__main__":
    main()
