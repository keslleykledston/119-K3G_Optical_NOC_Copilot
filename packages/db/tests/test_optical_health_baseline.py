from db.optical_health_rules import compute_baseline


def test_baseline_prefers_24h_window():
    result = compute_baseline([1.0], hours_24=[-10.0, -11.0, -10.5, -10.2], hours_2=[-5.0, -6.0])
    assert result.status == "ok"
    assert result.window_hours == 24.0
    assert result.sample_count == 4
    assert abs(result.value - (-10.425)) < 0.01


def test_baseline_falls_back_to_2h():
    result = compute_baseline([1.0], hours_24=[-10.0], hours_2=[-8.0, -9.0, -8.5])
    assert result.status == "ok"
    assert result.window_hours == 2.0
    assert result.sample_count == 3


def test_baseline_unknown_when_insufficient_data():
    result = compute_baseline([-10.0, -11.0], hours_24=[], hours_2=[])
    assert result.status == "unknown"
    assert result.window_hours is None
