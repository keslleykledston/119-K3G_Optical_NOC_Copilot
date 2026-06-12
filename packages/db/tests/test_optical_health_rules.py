from db.optical_health_rules import (
    BaselineResult,
    TrendResult,
    compute_trend,
    evaluate_rules,
)


def test_rx_power_degradation_warning():
    trend = TrendResult(-12, -10, -11, -0.2, "ok", 5)
    baseline = BaselineResult(-10.0, "ok", 10, 24.0)
    findings = evaluate_rules(
        metric_type="RX_POWER",
        current_value=-12.0,
        baseline=baseline,
        trend=trend,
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
    )
    assert any(f.alert_type == "LOW_RX_POWER" for f in findings)
