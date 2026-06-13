"""Deterministic optical health rules (MVP 3.3). No LLM."""

from __future__ import annotations

from dataclasses import dataclass

TRACKED_METRICS = frozenset({"RX_POWER", "TX_POWER", "POUT", "FEC", "BER", "OSNR"})

LOW_RX_POWER_DBM = -25.0
TREND_WINDOW_MINUTES = 30
MIN_BASELINE_POINTS = 3
RX_SLOPE_WARNING = -0.15
RX_SLOPE_CRITICAL = -0.35
FEC_SLOPE_WARNING = 0.05
FEC_SLOPE_CRITICAL = 0.15
BER_DEVIATION_WARNING_PCT = 20.0
BER_DEVIATION_CRITICAL_PCT = 50.0

# Queda de potência: distinguir oscilação vs degradação real
RX_OSCILLATION_TOLERANCE_DBM = 0.3
RX_DROP_ATTENTION_DBM = 0.5
RX_DROP_CRITICAL_DBM = 2.0
RX_MAINTAIN_TOLERANCE_DBM = 0.25
RX_CONFIRM_SAMPLES = 2
RX_NOISE_FLOOR_DBM = 0.15


def normalize_metric_type(measure_type: str) -> str:
    mt = measure_type.upper()
    if mt == "POUT":
        return "TX_POWER"
    return mt


@dataclass
class BaselineResult:
    value: float | None
    status: str
    sample_count: int
    window_hours: float | None


@dataclass
class TrendResult:
    min_value: float | None
    max_value: float | None
    avg_value: float | None
    slope: float | None
    status: str
    sample_count: int


@dataclass
class RuleFinding:
    alert_type: str
    severity: str
    reason: str
    check_status: str


@dataclass
class PowerDropAnalysis:
    reference_dbm: float
    current_dbm: float
    drop_dbm: float
    pattern: str
    sustained: bool
    confirmation_samples: int
    reason: str | None = None


def compute_baseline(values: list[float], *, hours_24: list[float], hours_2: list[float]) -> BaselineResult:
    if len(hours_24) >= MIN_BASELINE_POINTS:
        return BaselineResult(
            value=sum(hours_24) / len(hours_24),
            status="ok",
            sample_count=len(hours_24),
            window_hours=24.0,
        )
    if len(hours_2) >= MIN_BASELINE_POINTS:
        return BaselineResult(
            value=sum(hours_2) / len(hours_2),
            status="ok",
            sample_count=len(hours_2),
            window_hours=2.0,
        )
    if values:
        return BaselineResult(
            value=sum(values) / len(values),
            status="unknown",
            sample_count=len(values),
            window_hours=None,
        )
    return BaselineResult(value=None, status="unknown", sample_count=0, window_hours=None)


def compute_trend(values: list[float]) -> TrendResult:
    if not values:
        return TrendResult(None, None, None, None, "unknown", 0)
    mn, mx = min(values), max(values)
    avg = sum(values) / len(values)
    if len(values) < 2:
        return TrendResult(mn, mx, avg, 0.0, "unknown", len(values))
    slope = (values[-1] - values[0]) / (len(values) - 1)
    status = "ok"
    return TrendResult(mn, mx, avg, slope, status, len(values))


def deviation_percent(current: float, baseline: float) -> float:
    if baseline == 0:
        return 0.0
    return round(((current - baseline) / abs(baseline)) * 100, 2)


def _reference_power_level(values: list[float], baseline: BaselineResult) -> float:
    if not values:
        return baseline.value or 0.0
    tail = min(len(values), RX_CONFIRM_SAMPLES + 2)
    if len(values) > tail:
        ref = max(values[:-tail])
    else:
        ref = values[0]
    if baseline.value is not None and baseline.status == "ok":
        ref = max(ref, baseline.value)
    return ref


def _is_oscillation_pattern(values: list[float], reference: float) -> tuple[bool, str | None]:
    if len(values) < 3:
        return False, None
    for i in range(len(values) - 2):
        before = values[i] if i == 0 else max(reference, values[i - 1], values[i])
        dip = values[i + 1]
        after = values[i + 2]
        ref_at = max(reference, before)
        dip_mag = ref_at - dip
        recovery = abs(after - ref_at)
        if dip_mag >= RX_DROP_ATTENTION_DBM and recovery <= RX_OSCILLATION_TOLERANCE_DBM:
            return True, (
                f"Oscilação: queda transitória de {dip_mag:.2f} dBm "
                f"(ref {ref_at:.2f} → {dip:.2f} → {after:.2f} dBm)"
            )
    a, b, c = values[-3], values[-2], values[-1]
    ref_use = max(reference, a)
    dip_mag = ref_use - b
    if dip_mag >= RX_DROP_ATTENTION_DBM and abs(c - ref_use) <= RX_OSCILLATION_TOLERANCE_DBM:
        return True, (
            f"Oscilação recente: {dip_mag:.2f} dBm abaixo do referencial "
            f"com retorno a {c:.2f} dBm"
        )
    return False, None


def analyze_power_drop(
    values: list[float],
    *,
    baseline: BaselineResult,
) -> PowerDropAnalysis:
    if not values:
        ref = baseline.value or 0.0
        return PowerDropAnalysis(ref, ref, 0.0, "unknown", False, 0)

    current = values[-1]
    reference = _reference_power_level(values, baseline)
    drop = reference - current

    if drop < RX_NOISE_FLOOR_DBM:
        return PowerDropAnalysis(
            reference, current, drop, "stable", False, len(values),
            reason="Nível estável em relação ao referencial",
        )

    if abs(current - reference) <= RX_OSCILLATION_TOLERANCE_DBM:
        return PowerDropAnalysis(
            reference, current, drop, "stable", False, len(values),
            reason="Potência no nível de referência",
        )

    is_osc, osc_reason = _is_oscillation_pattern(values, reference)
    if is_osc:
        return PowerDropAnalysis(
            reference, current, drop, "oscillation", False, len(values), reason=osc_reason
        )

    tail = values[-RX_CONFIRM_SAMPLES:] if len(values) >= RX_CONFIRM_SAMPLES else values
    depressed_samples = [
        v for v in tail if (reference - v) >= (RX_DROP_ATTENTION_DBM - RX_MAINTAIN_TOLERANCE_DBM)
    ]
    confirmation_count = len(depressed_samples)

    if confirmation_count >= RX_CONFIRM_SAMPLES and drop >= RX_DROP_ATTENTION_DBM:
        continuing = len(tail) < 2 or tail[-1] <= tail[-2] + RX_MAINTAIN_TOLERANCE_DBM
        level_stable = (
            len(tail) >= 2
            and abs(tail[-1] - tail[-2]) <= RX_MAINTAIN_TOLERANCE_DBM
        )
        if continuing or level_stable or tail[-1] < tail[-2]:
            return PowerDropAnalysis(
                reference,
                current,
                drop,
                "sustained_drop",
                True,
                confirmation_count,
                reason=(
                    f"Queda sustentada de {drop:.2f} dBm "
                    f"(ref {reference:.2f} → {current:.2f} dBm, "
                    f"{confirmation_count} coletas confirmadas)"
                ),
            )

    if drop >= RX_DROP_CRITICAL_DBM and confirmation_count >= 1:
        if len(values) >= 2 and (reference - values[-2]) < RX_DROP_ATTENTION_DBM:
            return PowerDropAnalysis(
                reference,
                current,
                drop,
                "abrupt_drop",
                True,
                1,
                reason=(
                    f"Queda abrupta de {drop:.2f} dBm — acima de {RX_DROP_CRITICAL_DBM} dBm; "
                    "monitorar recuperação nas próximas coletas"
                ),
            )
        return PowerDropAnalysis(
            reference,
            current,
            drop,
            "sustained_drop",
            True,
            confirmation_count,
            reason=f"Queda crítica sustentada de {drop:.2f} dBm",
        )

    if drop >= RX_DROP_ATTENTION_DBM:
        return PowerDropAnalysis(
            reference,
            current,
            drop,
            "pending_confirmation",
            False,
            confirmation_count,
            reason=(
                f"Queda de {drop:.2f} dBm detectada — aguardando "
                f"{max(0, RX_CONFIRM_SAMPLES - confirmation_count)} coleta(s) "
                "para confirmar (pode ser oscilação)"
            ),
        )

    return PowerDropAnalysis(
        reference, current, drop, "stable", False, confirmation_count
    )


def evaluate_rules(
    *,
    metric_type: str,
    current_value: float | None,
    baseline: BaselineResult,
    trend: TrendResult,
    recent_values: list[float] | None = None,
) -> list[RuleFinding]:
    if current_value is None:
        return []

    findings: list[RuleFinding] = []
    mt = normalize_metric_type(metric_type)

    if mt in ("RX_POWER", "TX_POWER") and recent_values and len(recent_values) >= 2:
        drop_analysis = analyze_power_drop(recent_values, baseline=baseline)
        if drop_analysis.pattern == "oscillation":
            findings.append(
                RuleFinding(
                    alert_type="OK",
                    severity="info",
                    reason=drop_analysis.reason or "Oscilação de potência — sem degradação confirmada",
                    check_status="ok",
                )
            )
        elif drop_analysis.pattern == "pending_confirmation":
            findings.append(
                RuleFinding(
                    alert_type="OK",
                    severity="info",
                    reason=drop_analysis.reason or "Aguardando confirmação de queda",
                    check_status="observing",
                )
            )
        elif drop_analysis.sustained and drop_analysis.drop_dbm >= RX_DROP_ATTENTION_DBM:
            severity = (
                "critical"
                if drop_analysis.drop_dbm >= RX_DROP_CRITICAL_DBM
                else "warning"
            )
            findings.append(
                RuleFinding(
                    alert_type="OPTICAL_POWER_DEGRADATION",
                    severity=severity,
                    reason=drop_analysis.reason
                    or f"{mt} com queda sustentada de {drop_analysis.drop_dbm:.2f} dBm",
                    check_status=severity,
                )
            )
    elif mt == "RX_POWER" and trend.slope is not None:
        if trend.slope <= RX_SLOPE_CRITICAL:
            findings.append(
                RuleFinding(
                    alert_type="OPTICAL_POWER_DEGRADATION",
                    severity="critical",
                    reason=f"{mt} caindo progressivamente (slope={trend.slope:.3f})",
                    check_status="critical",
                )
            )
        elif trend.slope <= RX_SLOPE_WARNING:
            findings.append(
                RuleFinding(
                    alert_type="OPTICAL_POWER_DEGRADATION",
                    severity="warning",
                    reason=f"{mt} em declínio (slope={trend.slope:.3f})",
                    check_status="warning",
                )
            )

    if mt == "FEC" and trend.slope is not None:
        if trend.slope >= FEC_SLOPE_CRITICAL:
            findings.append(
                RuleFinding(
                    alert_type="FEC_DEGRADATION",
                    severity="critical",
                    reason=f"FEC crescente (slope={trend.slope:.3f})",
                    check_status="critical",
                )
            )
        elif trend.slope >= FEC_SLOPE_WARNING:
            findings.append(
                RuleFinding(
                    alert_type="FEC_DEGRADATION",
                    severity="warning",
                    reason=f"FEC em aumento (slope={trend.slope:.3f})",
                    check_status="warning",
                )
            )

    if mt == "BER" and baseline.value is not None:
        dev = deviation_percent(current_value, baseline.value)
        if dev >= BER_DEVIATION_CRITICAL_PCT:
            findings.append(
                RuleFinding(
                    alert_type="BER_DEGRADATION",
                    severity="critical",
                    reason=f"BER {dev:.1f}% acima do baseline",
                    check_status="critical",
                )
            )
        elif dev >= BER_DEVIATION_WARNING_PCT:
            findings.append(
                RuleFinding(
                    alert_type="BER_DEGRADATION",
                    severity="warning",
                    reason=f"BER {dev:.1f}% acima do baseline",
                    check_status="warning",
                )
            )

    if mt == "RX_POWER" and current_value < LOW_RX_POWER_DBM:
        findings.append(
            RuleFinding(
                alert_type="LOW_RX_POWER",
                severity="critical" if current_value < LOW_RX_POWER_DBM - 3 else "warning",
                reason=f"RX_POWER {current_value:.2f} dBm abaixo do limite {LOW_RX_POWER_DBM}",
                check_status="critical" if current_value < LOW_RX_POWER_DBM - 3 else "warning",
            )
        )

    if not findings and baseline.status == "ok":
        findings.append(
            RuleFinding(
                alert_type="OK",
                severity="info",
                reason="Métrica dentro do esperado",
                check_status="ok",
            )
        )

    return findings
