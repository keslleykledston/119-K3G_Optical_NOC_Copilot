from collector.config import CollectorConfig, load_config


def test_load_config_defaults(monkeypatch):
    monkeypatch.setenv("SMARTAPI_MOCK", "true")
    monkeypatch.setenv("SMARTAPI_TOKEN", "")
    config = load_config()
    assert isinstance(config, CollectorConfig)
    assert config.read_only_mode is True
    assert config.smartapi_mock is True


def test_config_intervals():
    config = CollectorConfig(
        COLLECTOR_INTERVAL_ALARM_STATE=120,
        SMARTAPI_MOCK=True,
        SMARTAPI_TOKEN="",
    )
    assert config.interval_alarm_state == 120


def test_scheduler_placeholder():
    from collector.scheduler import SchedulerPlaceholder

    scheduler = SchedulerPlaceholder(60)
    scheduler.start()
    desc = scheduler.describe()
    assert desc["status"] == "placeholder"
    assert desc["running"] is True
    scheduler.stop()
    assert scheduler.running is False
