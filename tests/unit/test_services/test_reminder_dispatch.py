"""Unit tests for sleep reminder dispatch."""
from datetime import date, datetime, time, timezone
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

from app.domain.models import SleepReminder, User
from app.services import reminder_dispatch as dispatch_module


def test_is_due_within_grace_window():
    """Reminder is due up to GRACE_MINUTES after scheduled time."""
    tz = ZoneInfo("UTC")
    reminder_time = time(22, 0)
    now = datetime(2025, 6, 1, 22, 3, tzinfo=tz)
    assert dispatch_module._is_due(now, reminder_time) is True


def test_is_due_exactly_at_scheduled_time():
    tz = ZoneInfo("UTC")
    reminder_time = time(22, 0)
    now = datetime(2025, 6, 1, 22, 0, tzinfo=tz)
    assert dispatch_module._is_due(now, reminder_time) is True


def test_is_due_after_grace_window():
    tz = ZoneInfo("UTC")
    reminder_time = time(22, 0)
    now = datetime(2025, 6, 1, 22, 6, tzinfo=tz)
    assert dispatch_module._is_due(now, reminder_time) is False


def test_is_due_before_scheduled_time():
    tz = ZoneInfo("UTC")
    reminder_time = time(22, 0)
    now = datetime(2025, 6, 1, 21, 59, tzinfo=tz)
    assert dispatch_module._is_due(now, reminder_time) is False


@patch.object(dispatch_module, "_send_telegram", return_value=True)
@patch.object(dispatch_module, "Session")
def test_dispatch_sends_to_telegram_id(mock_session_cls, mock_send):
    """Reminder is sent to user.telegram_id, not internal user id."""
    user = User(
        id=10,
        email="u@example.com",
        hashed_password="x",
        telegram_id=424242,
        language="uk",
    )
    reminder = SleepReminder(
        id=1,
        user_id=10,
        time_local=time(22, 0),
        tz="UTC",
        enabled=True,
        last_sent_date=None,
    )
    mock_session = mock_session_cls.return_value.__enter__.return_value
    mock_session.exec.return_value.all.return_value = [reminder]
    mock_session.get.return_value = user

    fixed_now = datetime(2025, 6, 1, 22, 0, tzinfo=timezone.utc)
    with patch.object(dispatch_module, "datetime") as mock_dt:
        mock_dt.now.return_value = fixed_now
        mock_dt.utcnow.return_value = fixed_now.replace(tzinfo=None)
        result = dispatch_module.dispatch_due_reminders()

    mock_send.assert_called_once()
    assert mock_send.call_args[0][0] == 424242
    assert result["sent"] == 1
    assert result["checked"] == 1
    mock_session.commit.assert_called_once()


@patch.object(dispatch_module, "_send_telegram", return_value=True)
@patch.object(dispatch_module, "Session")
def test_dispatch_sends_within_grace_after_cold_start(mock_session_cls, mock_send):
    """Reminder fires 3 minutes after scheduled time (cold start tolerance)."""
    user = User(
        id=10,
        email="u@example.com",
        hashed_password="x",
        telegram_id=424242,
        language="uk",
    )
    reminder = SleepReminder(
        id=1,
        user_id=10,
        time_local=time(22, 0),
        tz="UTC",
        enabled=True,
        last_sent_date=None,
    )
    mock_session = mock_session_cls.return_value.__enter__.return_value
    mock_session.exec.return_value.all.return_value = [reminder]
    mock_session.get.return_value = user

    fixed_now = datetime(2025, 6, 1, 22, 3, tzinfo=timezone.utc)
    with patch.object(dispatch_module, "datetime") as mock_dt:
        mock_dt.now.return_value = fixed_now
        mock_dt.utcnow.return_value = fixed_now.replace(tzinfo=None)
        result = dispatch_module.dispatch_due_reminders()

    mock_send.assert_called_once()
    assert result["sent"] == 1


@patch.object(dispatch_module, "_send_telegram")
@patch.object(dispatch_module, "Session")
def test_dispatch_skips_when_already_sent_today(mock_session_cls, mock_send):
    """Reminder is not sent again on the same local calendar day."""
    user = User(
        id=10,
        email="u@example.com",
        hashed_password="x",
        telegram_id=424242,
        language="uk",
    )
    reminder = SleepReminder(
        id=1,
        user_id=10,
        time_local=time(22, 0),
        tz="UTC",
        enabled=True,
        last_sent_date=date(2025, 6, 1),
    )
    mock_session = mock_session_cls.return_value.__enter__.return_value
    mock_session.exec.return_value.all.return_value = [reminder]
    mock_session.get.return_value = user

    fixed_now = datetime(2025, 6, 1, 22, 0, tzinfo=timezone.utc)
    with patch.object(dispatch_module, "datetime") as mock_dt:
        mock_dt.now.return_value = fixed_now
        mock_dt.utcnow.return_value = fixed_now.replace(tzinfo=None)
        result = dispatch_module.dispatch_due_reminders()

    mock_send.assert_not_called()
    assert result["sent"] == 0
    assert result["skipped_already_sent"] == 1
    mock_session.commit.assert_called_once()
