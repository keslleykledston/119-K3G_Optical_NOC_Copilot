"""Data Quality Engine — scan, score, findings."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models import AlarmState
from db.models_data_quality import DataQualityFinding, DataQualityRule, DataQualityScore
from db.models_topology import OpticalBoard, OpticalDependency, OpticalLink, OpticalSite
from db.repositories.audit import AuditRepository

DEFAULT_RULES = [
    ("alarm_without_site", "Alarmes sem site", "critical"),
    ("board_without_subrack", "Placas sem subrack", "warning"),
    ("link_without_endpoints", "Links sem endpoints", "error"),
    ("orphan_dependency", "Dependências órfãs", "warning"),
    ("inconsistent_site", "Sites inconsistentes", "warning"),
    ("inconsistent_board", "Placas inconsistentes", "warning"),
    ("divergent_name", "Nomes divergentes", "info"),
    ("invalid_topology", "Topologia inválida", "error"),
]

SEVERITY_PENALTY = {"critical": 15, "error": 10, "warning": 5, "info": 2}


class DataQualityRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def ensure_rules(self, tenant_id: str) -> None:
        for code, name, severity in DEFAULT_RULES:
            existing = self.db.scalar(
                select(DataQualityRule).where(
                    DataQualityRule.tenant_id == tenant_id,
                    DataQualityRule.rule_code == code,
                )
            )
            if not existing:
                self.db.add(
                    DataQualityRule(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        rule_code=code,
                        name=name,
                        severity=severity,
                        enabled=True,
                    )
                )
        self.db.flush()

    def latest_score(self, tenant_id: str) -> DataQualityScore | None:
        return self.db.scalar(
            select(DataQualityScore)
            .where(DataQualityScore.tenant_id == tenant_id)
            .order_by(DataQualityScore.created_at.desc())
            .limit(1)
        )

    def list_findings(
        self, tenant_id: str, *, status: str | None = None, offset: int = 0, limit: int = 100
    ) -> tuple[list[DataQualityFinding], int]:
        q = select(DataQualityFinding).where(DataQualityFinding.tenant_id == tenant_id)
        if status:
            q = q.where(DataQualityFinding.status == status)
        total = self.db.scalar(select(func.count()).select_from(q.subquery())) or 0
        items = list(
            self.db.scalars(q.order_by(DataQualityFinding.created_at.desc()).offset(offset).limit(limit)).all()
        )
        return items, total

    def run_scan(self, tenant_id: str, *, actor: str = "system") -> DataQualityScore:
        self.ensure_rules(tenant_id)
        scan_id = uuid.uuid4()
        now = datetime.now(timezone.utc)

        # Resolve previous open findings
        open_findings = list(
            self.db.scalars(
                select(DataQualityFinding).where(
                    DataQualityFinding.tenant_id == tenant_id,
                    DataQualityFinding.status == "open",
                )
            ).all()
        )
        for f in open_findings:
            f.status = "resolved"
            f.resolved_at = now

        findings: list[DataQualityFinding] = []
        findings.extend(self._check_alarms_without_site(tenant_id, scan_id))
        findings.extend(self._check_boards_without_subrack(tenant_id, scan_id))
        findings.extend(self._check_links_without_endpoints(tenant_id, scan_id))
        findings.extend(self._check_orphan_dependencies(tenant_id, scan_id))
        findings.extend(self._check_inconsistent_sites(tenant_id, scan_id))
        findings.extend(self._check_divergent_names(tenant_id, scan_id))

        for f in findings:
            self.db.add(f)

        breakdown: dict[str, int] = {}
        penalty = 0
        for f in findings:
            breakdown[f.finding_type] = breakdown.get(f.finding_type, 0) + 1
            penalty += SEVERITY_PENALTY.get(f.severity, 5)

        score = max(0, min(100, 100 - penalty))
        score_row = DataQualityScore(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            score=score,
            findings_open=len(findings),
            findings_total=len(findings),
            breakdown_json=breakdown,
            scan_id=scan_id,
        )
        self.db.add(score_row)
        self.audit.log(
            "data_quality_scan_completed",
            f"tenant:{tenant_id}",
            actor=actor,
            details={"score": score, "findings": len(findings), "scan_id": str(scan_id)},
        )
        self.db.commit()
        self.db.refresh(score_row)
        return score_row

    def _check_alarms_without_site(self, tenant_id: str, scan_id: uuid.UUID) -> list[DataQualityFinding]:
        rows = list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.tenant_id == tenant_id,
                    AlarmState.status == "ACTIVE",
                    (AlarmState.site_name.is_(None)) | (AlarmState.site_name == "") | (AlarmState.site_name == "UNKNOWN"),
                ).limit(50)
            ).all()
        )
        return [
            self._finding(tenant_id, scan_id, "alarm_without_site", "critical", "alarm", str(a.id),
                          f"Alarme {a.external_id} sem site válido", {"device": a.device_name})
            for a in rows
        ]

    def _check_boards_without_subrack(self, tenant_id: str, scan_id: uuid.UUID) -> list[DataQualityFinding]:
        rows = list(
            self.db.scalars(
                select(OpticalBoard).where(
                    OpticalBoard.tenant_id == tenant_id,
                    OpticalBoard.subrack_id.is_(None),
                ).limit(50)
            ).all()
        )
        return [
            self._finding(tenant_id, scan_id, "board_without_subrack", "warning", "board", b.board_id,
                          f"Placa {b.board_id} em {b.site} sem subrack", {"site": b.site})
            for b in rows
        ]

    def _check_links_without_endpoints(self, tenant_id: str, scan_id: uuid.UUID) -> list[DataQualityFinding]:
        site_codes = {s.code for s in self.db.scalars(select(OpticalSite).where(OpticalSite.tenant_id == tenant_id)).all()}
        rows = list(self.db.scalars(select(OpticalLink).where(OpticalLink.tenant_id == tenant_id)).all())
        out = []
        for link in rows:
            if link.site_a not in site_codes or link.site_b not in site_codes:
                out.append(self._finding(
                    tenant_id, scan_id, "link_without_endpoints", "error", "link", str(link.id),
                    f"Link {link.site_a}-{link.site_b} com endpoint inválido",
                    {"site_a": link.site_a, "site_b": link.site_b},
                ))
        return out[:50]

    def _check_orphan_dependencies(self, tenant_id: str, scan_id: uuid.UUID) -> list[DataQualityFinding]:
        board_ids = {b.board_id for b in self.db.scalars(select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)).all()}
        rows = list(self.db.scalars(select(OpticalDependency)).all())
        out = []
        for dep in rows:
            if dep.source_board not in board_ids or dep.target_board not in board_ids:
                out.append(self._finding(
                    tenant_id, scan_id, "orphan_dependency", "warning", "dependency", str(dep.id),
                    f"Dependência órfã {dep.source_board} → {dep.target_board}",
                    {"source": dep.source_board, "target": dep.target_board},
                ))
        return out[:50]

    def _check_inconsistent_sites(self, tenant_id: str, scan_id: uuid.UUID) -> list[DataQualityFinding]:
        sites = list(self.db.scalars(select(OpticalSite).where(OpticalSite.tenant_id == tenant_id)).all())
        out = []
        for s in sites:
            if not s.code or len(s.code) > 8:
                out.append(self._finding(
                    tenant_id, scan_id, "inconsistent_site", "warning", "site", s.code,
                    f"Site {s.code} com código inválido", {"name": s.name},
                ))
        return out

    def _check_divergent_names(self, tenant_id: str, scan_id: uuid.UUID) -> list[DataQualityFinding]:
        sites = list(self.db.scalars(select(OpticalSite).where(OpticalSite.tenant_id == tenant_id)).all())
        by_code: dict[str, set[str]] = {}
        for s in sites:
            by_code.setdefault(s.code, set()).add(s.name.lower().strip())
        out = []
        for code, names in by_code.items():
            if len(names) > 1:
                out.append(self._finding(
                    tenant_id, scan_id, "divergent_name", "info", "site", code,
                    f"Site {code} com nomes divergentes: {', '.join(names)}",
                    {"names": list(names)},
                ))
        return out

    @staticmethod
    def _finding(
        tenant_id: str, scan_id: uuid.UUID, rule_code: str, severity: str,
        entity_type: str, entity_id: str, message: str, details: dict,
    ) -> DataQualityFinding:
        return DataQualityFinding(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            rule_code=rule_code,
            finding_type=rule_code,
            severity=severity,
            status="open",
            entity_type=entity_type,
            entity_id=entity_id,
            message=message,
            details_json=details,
            scan_id=scan_id,
        )

    def to_score_dict(self, s: DataQualityScore) -> dict:
        return {
            "id": str(s.id),
            "tenant_id": s.tenant_id,
            "score": s.score,
            "findings_open": s.findings_open,
            "findings_total": s.findings_total,
            "breakdown": s.breakdown_json,
            "scan_id": str(s.scan_id),
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }

    def to_finding_dict(self, f: DataQualityFinding) -> dict:
        return {
            "id": str(f.id),
            "tenant_id": f.tenant_id,
            "rule_code": f.rule_code,
            "finding_type": f.finding_type,
            "severity": f.severity,
            "status": f.status,
            "entity_type": f.entity_type,
            "entity_id": f.entity_id,
            "message": f.message,
            "details": f.details_json,
            "scan_id": str(f.scan_id) if f.scan_id else None,
            "created_at": f.created_at.isoformat() if f.created_at else None,
        }
