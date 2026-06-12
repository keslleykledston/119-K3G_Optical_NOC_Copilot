#!/usr/bin/env python3
"""Generate DWDM_ABSTRACTION_AUDIT.md and HERMES_READINESS_REPORT.md from live DB."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from db.repositories.abstraction_audit import AbstractionAuditRepository  # noqa: E402
from db.session import SessionLocal  # noqa: E402


def _render_audit_md(audit: dict) -> str:
    lines = [
        "# DWDM Abstraction Audit",
        "",
        f"**Tenant:** {audit['tenant_id']}  ",
        f"**Gerado em:** {audit['generated_at']}  ",
        f"**Cobertura geral:** {audit['coverage_percentage']}%",
        "",
        "## Sites",
        "",
    ]
    for s in audit["sites"]:
        lines.append(f"- **{s['code']}** — {s['name']}")

    lines.extend(["", "## Subracks", ""])
    for site in audit["subracks"]:
        lines.append(f"### {site['site_code']} — {site['site_name']}")
        lines.append("")
        if site["subracks"]:
            lines.append("| Subrack | Descrição |")
            lines.append("|---------|-----------|")
            for sr in site["subracks"]:
                lines.append(f"| {sr['name']} | {sr.get('description') or '—'} |")
            lines.append("")
        if site["boards"]:
            lines.append("| Subrack | Slot | Placa | Modelo | Tipo | Função | Dependências |")
            lines.append("|---------|------|-------|--------|------|--------|--------------|")
            for b in site["boards"]:
                dep_count = len(b.get("dependencies") or [])
                lines.append(
                    f"| {b.get('subrack') or '—'} | {b.get('slot') or '—'} | "
                    f"{b['board_id']} | {b.get('board_model') or '—'} | "
                    f"{b.get('type') or '—'} | {b.get('role') or '—'} | {dep_count} |"
                )
        else:
            lines.append("*Sem inventário de placas*")
        lines.append("")

    lines.extend(["## Board Types", ""])
    lines.append("| Tipo | Encontradas | Sem função | Sem dependência |")
    lines.append("|------|-------------|------------|-----------------|")
    for bt in audit["board_types"]:
        lines.append(
            f"| {bt['type']} | {bt['found']} | {bt['without_role']} | {bt['without_dependency']} |"
        )

    lines.extend(["", "## Dependências", ""])
    lines.append("| Origem | Destino | Tipo | Confiança | Impacto |")
    lines.append("|--------|---------|------|-----------|---------|")
    for d in audit["dependencies"]:
        lines.append(
            f"| {d['source']} | {d['target']} | {d['type']} | {d['confidence']} | "
            f"{d.get('impact_description', '—')} |"
        )

    lines.extend(["", "## Alarm Mapping", ""])
    for m in audit["alarm_mappings"]:
        lines.extend(
            [
                f"### {m['alarm_type']}",
                "",
                f"- **Site:** {m.get('sample_site') or m.get('sample_site_name') or '—'}",
                f"- **Placa associada:** {m.get('associated_board') or '—'} (slot {m.get('board_slot') or '—'})",
                f"- **Função operacional:** {m.get('operational_role') or '—'}",
                f"- **Correlação:** {m.get('correlation_type')}",
                f"- **Runbook:** {m.get('recommended_runbook')} — {m.get('recommended_runbook_title') or '—'}",
                f"- **Mapeado:** {'Sim' if m.get('mapped') else 'Não'}",
                "",
            ]
        )
        if m.get("expected_impact"):
            lines.append("**Impacto esperado:**")
            for imp in m["expected_impact"][:5]:
                lines.append(f"- {imp}")
            lines.append("")
        if m.get("dependencies"):
            lines.append("**Dependências:**")
            for dep in m["dependencies"][:3]:
                lines.append(
                    f"- {dep['source_board']} → {dep['target_board']} ({dep['dependency_type']})"
                )
            lines.append("")

    gaps = audit["gaps"]
    lines.extend(
        [
            "## Gaps",
            "",
            f"- **Boards sem função:** {', '.join(gaps['boards_without_role']) or '—'}",
            f"- **Boards sem slot:** {', '.join(gaps['boards_without_slot']) or '—'}",
            f"- **Boards sem site:** {', '.join(gaps['boards_without_site']) or '—'}",
            f"- **Boards sem dependências:** {', '.join(gaps['boards_without_dependencies']) or '—'}",
            f"- **Sites sem inventário:** {', '.join(gaps['sites_without_inventory']) or '—'}",
            f"- **Tipos de board ausentes:** {', '.join(gaps['missing_board_types']) or '—'}",
            f"- **Alarmes sem mapeamento:** {', '.join(gaps['unmapped_alarm_types']) or '—'}",
            "",
            "## Cobertura",
            "",
        ]
    )
    cov = audit["coverage"]
    for key in ("inventory", "dependencies", "alarms", "runbooks", "topology", "roles"):
        lines.append(f"- **{key}:** {cov.get(key, 0)}%")
    lines.append("")
    return "\n".join(lines)


def _render_hermes_md(readiness: dict) -> str:
    lines = [
        "# Hermes Readiness Report",
        "",
        f"**Tenant:** {readiness['tenant_id']}  ",
        f"**Gerado em:** {readiness['generated_at']}  ",
        f"**Pronto para produção:** {'SIM' if readiness['production_ready'] else 'NÃO'}",
        "",
        "## Capacidades do Hermes",
        "",
        "| Capacidade | Disponível | Cobertura | Notas |",
        "|------------|------------|-----------|-------|",
    ]
    for c in readiness["checks"]:
        lines.append(
            f"| {c['capability']} | {c['available']} | {c['coverage_pct']}% | {c['notes']} |"
        )

    lines.extend(["", "## Resumo de cobertura da abstração", ""])
    for k, v in readiness["audit_summary"].items():
        lines.append(f"- **{k}:** {v}%")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tenant", default="default")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        repo = AbstractionAuditRepository(db)
        audit = repo.run_audit(args.tenant)
        readiness = repo.hermes_readiness(args.tenant)
    finally:
        db.close()

    docs = ROOT / "docs"
    (docs / "DWDM_ABSTRACTION_AUDIT.md").write_text(_render_audit_md(audit), encoding="utf-8")
    (docs / "HERMES_READINESS_REPORT.md").write_text(_render_hermes_md(readiness), encoding="utf-8")
    print(f"Generated docs/DWDM_ABSTRACTION_AUDIT.md (coverage {audit['coverage_percentage']}%)")
    print(f"Generated docs/HERMES_READINESS_REPORT.md (ready={readiness['production_ready']})")


if __name__ == "__main__":
    main()
