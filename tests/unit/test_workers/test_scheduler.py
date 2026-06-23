"""Unit tests for sleep reminder scheduler (FR-08)."""
from unittest.mock import patch

from app.workers import scheduler as scheduler_module


@patch.object(scheduler_module, "sched")
def test_start_scheduler_registers_jobs(mock_sched):
    """Scheduler startup registers denorm and reminder jobs."""
    scheduler_module.start_scheduler()
    assert mock_sched.add_job.call_count == 2
    mock_sched.start.assert_called_once()


@patch.object(
    scheduler_module,
    "dispatch_due_reminders",
    return_value={"checked": 1, "sent": 1, "skipped": 0, "errors": 0},
)
def test_send_sleep_reminders_delegates_to_dispatch(mock_dispatch):
    """Scheduler job calls shared dispatch logic."""
    scheduler_module.send_sleep_reminders()
    mock_dispatch.assert_called_once()
