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


def evaluate_rules(
    *,
    metric_type: str,
    current_value: float | None,
    baseline: BaselineResult,
    trend: TrendResult,
) -> list[RuleFinding]:
    if current_value is None:
        return []

    findings: list[RuleFinding] = []
    mt = normalize_metric_type(metric_type)

    if mt == "RX_POWER" and trend.slope is not None:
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
