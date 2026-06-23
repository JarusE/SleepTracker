"""Unit tests for sleep chart aggregation helpers."""

from datetime import date

from app.services.chart_data import build_chart_series, chart_period


def test_chart_period_includes_today():
    start, end = chart_period(7)
    assert end == date.today()
    assert (end - start).days == 6


def test_build_chart_series_fills_missing_days():
    rows = [
        (date(2026, 6, 7), 420, 4),
        (date(2026, 6, 9), 480, 3),
    ]
    start = date(2026, 6, 7)
    end = date(2026, 6, 9)

    data = build_chart_series(rows, start, end)

    assert len(data) == 3
    assert data[0]["date"] == "2026-06-07"
    assert data[0]["hours"] == 7.0
    assert data[1]["date"] == "2026-06-08"
    assert data[1]["hours"] is None
    assert data[2]["date"] == "2026-06-09"
    assert data[2]["hours"] == 8.0
