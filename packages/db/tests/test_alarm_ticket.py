"""Alarm ticket number display tests."""

from db.alarm_display import ticket_alarm_line


def test_ticket_line_prefix():
    line = ticket_alarm_line(
        1234,
        "Proteção Óptica do Módulo A Habilitado — OPS #1079 · OPS MNS > PFG/PFG",
    )
    assert line.startswith("[1234] ")
    assert "Proteção Óptica" in line
    assert "MAJOR" not in line
    assert "MINOR" not in line


def test_ticket_line_treated_marker():
    line = ticket_alarm_line(99, "LOS — OPS #100", treated=True)
    assert line.startswith("[99·tratado]")
