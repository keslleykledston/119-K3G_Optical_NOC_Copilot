from db.optical_health_rules import (
    BaselineResult,
    TrendResult,
    analyze_power_drop,
    compute_trend,
    evaluate_rules,
)


def test_rx_power_sustained_drop_generates_alert():
    values = [-10.0, -10.0, -10.55, -10.6, -10.65]
    trend = compute_trend(values)
    baseline = BaselineResult(-10.0, "ok", 10, 24.0)
    findings = evaluate_rules(
        metric_type="RX_POWER",
        current_value=-10.65,
        baseline=baseline,
        trend=trend,
        recent_values=values,
    )
    types = {f.alert_type for f in findings}
    assert "OPTICAL_POWER_DEGRADATION" in types
    assert any(f.severity == "warning" for f in findings)


def test_rx_power_oscillation_does_not_alert():
    values = [-10.0, -10.55, -10.05]
    trend = compute_trend(values)
    baseline = BaselineResult(-10.0, "ok", 10, 24.0)
    findings = evaluate_rules(
        metric_type="RX_POWER",
        current_value=-10.05,
        baseline=baseline,
        trend=trend,
        recent_values=values,
    )
    types = {f.alert_type for f in findings}
    assert "OPTICAL_POWER_DEGRADATION" not in types
    analysis = analyze_power_drop(values, baseline=baseline)
    assert not analysis.sustained
    assert analysis.pattern in ("oscillation", "stable")


def test_rx_power_single_dip_pending_confirmation():
    values = [-10.0, -10.0, -10.6]
    trend = compute_trend(values)
    baseline = BaselineResult(-10.0, "ok", 10, 24.0)
    findings = evaluate_rules(
        metric_type="RX_POWER",
        current_value=-10.6,
        baseline=baseline,
        trend=trend,
        recent_values=values,
    )
    types = {f.alert_type for f in findings}
    assert "OPTICAL_POWER_DEGRADATION" not in types
    assert any(f.check_status == "observing" for f in findings)
    analysis = analyze_power_drop(values, baseline=baseline)
    assert analysis.pattern == "pending_confirmation"


def test_rx_power_critical_sustained_drop():
    values = [-10.0, -10.0, -12.6, -12.8]
    trend = compute_trend(values)
    baseline = BaselineResult(-10.0, "ok", 10, 24.0)
    findings = evaluate_rules(
        metric_type="RX_POWER",
        current_value=-12.8,
        baseline=baseline,
        trend=trend,
        recent_values=values,
    )
    deg = [f for f in findings if f.alert_type == "OPTICAL_POWER_DEGRADATION"]
    assert deg
    assert deg[0].severity == "critical"


def test_rx_power_degradation_warning_slope_fallback_without_series():
    trend = TrendResult(-12, -10, -11, -0.2, "ok", 5)
    baseline = BaselineResult(-10.0, "ok", 10, 24.0)
    findings = evaluate_rules(
        metric_type="RX_POWER",
        current_value=-12.0,
        baseline=baseline,
        trend=trend,
        recent_values=None,
    )
    types = {f.alert_type for f in findings}
    assert "OPTICAL_POWER_DEGRADATION" in types


def test_fec_degradation():
    trend = TrendResult(1, 5, 3, 0.1, "ok", 5)
    baseline = BaselineResult(2.0, "ok", 10, 24.0)
    findings = evaluate_rules(
        metric_type="FEC",
        current_value=5.0,
        baseline=baseline,
        trend=trend,
    )
    assert any(f.alert_type == "FEC_DEGRADATION" for f in findings)


def test_ber_above_baseline():
    trend = compute_trend([1e-6, 1.2e-6, 1.5e-6])
    baseline = BaselineResult(1e-6, "ok", 10, 24.0)
    findings = evaluate_rules(
        metric_type="BER",
        current_value=1.5e-6,
        baseline=baseline,
        trend=trend,
    )
    assert any(f.alert_type == "BER_DEGRADATION" for f in findings)


def test_low_rx_power():
    trend = compute_trend([-26, -26.5, -27])
    baseline = BaselineResult(-15.0, "ok", 10, 24.0)
    findings = evaluate_rules(
        metric_type="RX_POWER",
        current_value=-27.0,
        baseline=baseline,
        trend=trend,
        recent_values=[-26, -26.5, -27],
    )
    assert any(f.alert_type == "LOW_RX_POWER" for f in findings)
