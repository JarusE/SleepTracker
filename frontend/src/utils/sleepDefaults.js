/**
 * Default sleep window for "last night" — mirrors app/bot/handlers/sleep.py quick_sleep_last_night.
 * Yesterday 23:00 → today 07:00.
 */
export function getLastNightDefaults(now = new Date()) {
  const today = new Date(now)
  today.setHours(0, 0, 0, 0)
  const yesterday = new Date(today)
  yesterday.setDate(yesterday.getDate() - 1)

  const start = new Date(yesterday)
  start.setHours(23, 0, 0, 0)

  const end = new Date(today)
  end.setHours(7, 0, 0, 0)

  return { start, end }
}
