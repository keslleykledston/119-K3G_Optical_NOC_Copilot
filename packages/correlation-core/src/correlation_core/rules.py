"""Deterministic correlation rules — MVP 2.1."""

from datetime import datetime, timedelta, timezone

from correlation_core.types import AlarmContext, CorrelationContext, CorrelationMatch

LOS_TYPES = frozenset({"LOS", "LOSS_OF_SIGNAL", "LOSS-OF-SIGNAL"})


def _parse_dt(value: str) -> datetime:
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    return datetime.fromisoformat(value)


def _is_los(alarm: AlarmContext) -> bool:
    t = alarm.alarm_type.upper()
    n = alarm.alarm_name.upper()
    return t in LOS_TYPES or "LOS" in t or "LOSS" in n


def _los_alarms(ctx: CorrelationContext) -> list[AlarmContext]:
    return [a for a in ctx.alarms if a.status == "ACTIVE" and _is_los(a)]


def rule_001_loss_of_signal(ctx: CorrelationContext) -> list[CorrelationMatch]:
    """LOS + RX_POWER = 0 on same device/port."""
    matches: list[CorrelationMatch] = []
    for alarm in _los_alarms(ctx):
        rx_zero = [
            m
            for m in ctx.measures
            if m.measure_type.upper() in ("RX_POWER", "RX-POWER", "RXPOWER")
            and m.device_uid == alarm.device_name
            and (not alarm.port or m.port == alarm.port)
            and m.value_numeric is not None
            and m.value_numeric <= 0
        ]
        if not rx_zero:
            continue
        matches.append(
            CorrelationMatch(
                rule_name="REGRA-001",
                correlation_type="LOSS_OF_SIGNAL",
                confidence=95.0,
                site_code=alarm.site_code,
                affected_sites=[alarm.site_code] if alarm.site_code else [],
                alarm_ids=[alarm.id],
                group_type="LOSS_OF_SIGNAL",
                evidence={
                    "rule": "REGRA-001",
                    "alarm_id": alarm.id,
                    "device_name": alarm.device_name,
                    "port": alarm.port,
                    "board": alarm.board,
                    "site_code": alarm.site_code,
                    "rx_power_samples": [m.value_numeric for m in rx_zero[:3]],
                    "topology_used": bool(alarm.site_code),
                },
                suggested_incident={
                    "title": f"Perda de sinal — {alarm.device_name}",
                    "priority": "P2",
                    "site_code": alarm.site_code,
                    "summary": "LOS com RX_POWER zerado (REGRA-001)",
                },
            )
        )
    return matches


def rule_002_site_failure(ctx: CorrelationContext) -> list[CorrelationMatch]:
    """3+ LOS on same site within 5 minutes."""
    now = datetime.now(timezone.utc)
    window = timedelta(minutes=5)
    by_site: dict[str, list[AlarmContext]] = {}

    for alarm in _los_alarms(ctx):
        if not alarm.site_code:
            continue
        seen_at = _parse_dt(alarm.last_seen_at)
        if now - seen_at > window:
            continue
        by_site.setdefault(alarm.site_code, []).append(alarm)

    matches: list[CorrelationMatch] = []
    for site_code, alarms in by_site.items():
        if len(alarms) < 3:
            continue
        matches.append(
            CorrelationMatch(
                rule_name="REGRA-002",
                correlation_type="SITE_FAILURE",
                confidence=90.0,
                site_code=site_code,
                affected_sites=[site_code],
                alarm_ids=[a.id for a in alarms],
                group_type="SITE_FAILURE",
                evidence={
                    "rule": "REGRA-002",
                    "site_code": site_code,
                    "los_count": len(alarms),
                    "window_minutes": 5,
                    "alarm_ids": [a.id for a in alarms],
                    "devices": [a.device_name for a in alarms],
                },
                suggested_incident={
                    "title": f"Falha de site — {site_code}",
                    "priority": "P1",
                    "site_code": site_code,
                    "summary": f"{len(alarms)} LOS em 5 min (REGRA-002)",
                },
            )
        )
    return matches


def rule_003_link_failure(ctx: CorrelationContext) -> list[CorrelationMatch]:
    """LOS on adjacent sites connected by optical_links."""
    los_by_site: dict[str, list[AlarmContext]] = {}
    for alarm in _los_alarms(ctx):
        if alarm.site_code:
            los_by_site.setdefault(alarm.site_code, []).append(alarm)

    matches: list[CorrelationMatch] = []
    seen_pairs: set[tuple[str, str]] = set()

    for link in ctx.links:
        a_los = los_by_site.get(link.site_a, [])
        b_los = los_by_site.get(link.site_b, [])
        if not a_los or not b_los:
            continue
        pair = tuple(sorted([link.site_a, link.site_b]))
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)

        alarm_ids = [a.id for a in a_los[:1]] + [b.id for b in b_los[:1]]
        matches.append(
            CorrelationMatch(
                rule_name="REGRA-003",
                correlation_type="LINK_FAILURE",
                confidence=85.0,
                site_code=link.site_a,
                affected_sites=[link.site_a, link.site_b],
                alarm_ids=alarm_ids,
                group_type="LINK_FAILURE",
                evidence={
                    "rule": "REGRA-003",
                    "link": {"site_a": link.site_a, "site_b": link.site_b, "distance_km": link.distance_km},
                    "topology_used": True,
                    "alarm_ids": alarm_ids,
                    "dependencies": [
                        {"source": d.source_board, "target": d.target_board, "type": d.dependency_type}
                        for d in ctx.dependencies
                        if d.source_board.startswith(link.site_a) or d.target_board.startswith(link.site_b)
                    ][:5],
                },
                suggested_incident={
                    "title": f"Falha de enlace — {link.site_a}↔{link.site_b}",
                    "priority": "P1",
                    "site_code": link.site_a,
                    "summary": f"LOS em sites adjacentes ({link.distance_km} km) (REGRA-003)",
                },
            )
        )
    return matches


def rule_004_flapping(ctx: CorrelationContext) -> list[CorrelationMatch]:
    """Same alarm raised 3+ times in 10 minutes."""
    now = datetime.now(timezone.utc)
    window = timedelta(minutes=10)
    counts: dict[tuple[str, str], list[str]] = {}

    for event in ctx.alarm_events:
        if event.event_type not in ("RAISED", "CLEARED"):
            continue
        at = _parse_dt(event.event_at)
        if now - at > window:
            continue
        key = (event.device_name, event.alarm_type.upper())
        counts.setdefault(key, []).append(event.event_at)

    matches: list[CorrelationMatch] = []
    for (device, alarm_type), timestamps in counts.items():
        if len(timestamps) < 3:
            continue
        related = [
            a
            for a in ctx.alarms
            if a.device_name == device and a.alarm_type.upper() == alarm_type
        ]
        if not related:
            continue
        alarm = related[0]
        matches.append(
            CorrelationMatch(
                rule_name="REGRA-004",
                correlation_type="FLAPPING",
                confidence=80.0,
                site_code=alarm.site_code,
                affected_sites=[alarm.site_code] if alarm.site_code else [],
                alarm_ids=[alarm.id],
                group_type="FLAPPING",
                evidence={
                    "rule": "REGRA-004",
                    "device_name": device,
                    "alarm_type": alarm_type,
                    "event_count": len(timestamps),
                    "window_minutes": 10,
                    "alarm_id": alarm.id,
                },
                suggested_incident={
                    "title": f"Flapping — {device} ({alarm_type})",
                    "priority": "P3",
                    "site_code": alarm.site_code,
                    "summary": f"{len(timestamps)} eventos em 10 min (REGRA-004)",
                },
            )
        )
    return matches


def rule_005_optical_degradation(ctx: CorrelationContext) -> list[CorrelationMatch]:
    """FEC rising before LOS — structure ready for when measure data exists."""
    matches: list[CorrelationMatch] = []
    for alarm in _los_alarms(ctx):
        fec_measures = sorted(
            [
                m
                for m in ctx.measures
                if m.device_uid == alarm.device_name
                and m.measure_type.upper() in ("FEC", "BER", "PRE-FEC", "PRE_FEC")
            ],
            key=lambda m: m.collected_at,
        )
        if len(fec_measures) < 2:
            continue
        values = [m.value_numeric for m in fec_measures if m.value_numeric is not None]
        if len(values) < 2:
            continue
        rising = all(values[i] <= values[i + 1] for i in range(len(values) - 1))
        if not rising:
            continue
        matches.append(
            CorrelationMatch(
                rule_name="REGRA-005",
                correlation_type="OPTICAL_DEGRADATION",
                confidence=75.0,
                site_code=alarm.site_code,
                affected_sites=[alarm.site_code] if alarm.site_code else [],
                alarm_ids=[alarm.id],
                group_type="OPTICAL_DEGRADATION",
                evidence={
                    "rule": "REGRA-005",
                    "alarm_id": alarm.id,
                    "device_name": alarm.device_name,
                    "fec_trend": values[-5:],
                    "board": alarm.board,
                    "site_code": alarm.site_code,
                    "note": "FEC crescente detectado antes de LOS",
                },
                suggested_incident={
                    "title": f"Degradação óptica — {alarm.device_name}",
                    "priority": "P3",
                    "site_code": alarm.site_code,
                    "summary": "FEC crescente antes de LOS (REGRA-005)",
                },
            )
        )
    return matches


RULE_EVALUATORS = [
    ("REGRA-002", rule_002_site_failure),
    ("REGRA-001", rule_001_loss_of_signal),
    ("REGRA-003", rule_003_link_failure),
    ("REGRA-004", rule_004_flapping),
    ("REGRA-005", rule_005_optical_degradation),
]


def evaluate_all(ctx: CorrelationContext, enabled_rules: set[str] | None = None) -> list[CorrelationMatch]:
    """Evaluate rules in catalog order. Deduplicate by alarm_ids+type."""
    results: list[CorrelationMatch] = []
    used_alarms: set[str] = set()

    for rule_name, evaluator in RULE_EVALUATORS:
        if enabled_rules is not None and rule_name not in enabled_rules:
            continue
        for match in evaluator(ctx):
            key_alarms = tuple(sorted(match.alarm_ids))
            if any(aid in used_alarms for aid in match.alarm_ids):
                if match.correlation_type != "SITE_FAILURE":
                    continue
            results.append(match)
            used_alarms.update(match.alarm_ids)

    return results


def evaluate_placeholder(alarms: list[dict]) -> list[dict]:
    """Backward-compatible placeholder."""
    if not alarms:
        return []
    return [{"rule": "CORR-PLACEHOLDER", "alarm_count": len(alarms), "incidents": []}]
