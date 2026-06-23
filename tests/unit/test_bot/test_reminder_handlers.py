"""Unit tests for bot reminder handler state filters."""
from unittest.mock import MagicMock

from app.bot.handlers import goals as goals_module
from app.bot.handlers import reminders as reminders_module
from app.bot.utils.utils import user_states


def _make_message(uid: int, text: str = "22:00"):
    msg = MagicMock()
    msg.from_user.id = uid
    msg.text = text
    return msg


def test_awaiting_reminder_time_false_without_state():
    user_states.clear()
    assert reminders_module._awaiting_reminder_time(_make_message(123)) is False


def test_awaiting_reminder_time_true_when_state_set():
    user_states.clear()
    user_states[123] = {"state": "awaiting_reminder_time"}
    assert reminders_module._awaiting_reminder_time(_make_message(123)) is True
    user_states.clear()


def test_awaiting_goal_input_false_without_state():
    user_states.clear()
    assert goals_module._awaiting_goal_input(_make_message(456)) is False


def test_awaiting_goal_input_true_when_state_set():
    user_states.clear()
    user_states[456] = {"state": "awaiting_goal_input"}
    assert goals_module._awaiting_goal_input(_make_message(456)) is True
    user_states.clear()


def test_goal_filter_does_not_match_reminder_state():
    """Goals filter must not match when user is entering reminder time."""
    user_states.clear()
    user_states[789] = {"state": "awaiting_reminder_time"}
    assert goals_module._awaiting_goal_input(_make_message(789)) is False
    user_states.clear()
