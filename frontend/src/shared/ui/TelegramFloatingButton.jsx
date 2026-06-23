import React from 'react'

const TELEGRAM_BOT_URL = import.meta.env.VITE_TELEGRAM_BOT_URL

function TelegramFloatingButton() {
  if (!TELEGRAM_BOT_URL) return null

  return (
    <a
      href={TELEGRAM_BOT_URL}
      className="telegram-floating-button"
      target="_blank"
      rel="noopener noreferrer"
      aria-label="Open Telegram bot"
      title="Open Telegram bot"
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M20.45 3.55a1 1 0 0 0-1.04-.18L3.84 9.36a1 1 0 0 0 .06 1.88l3.72 1.24 1.26 4.02a1 1 0 0 0 1.73.35l2.1-2.57 3.87 2.87a1 1 0 0 0 1.57-.58l2.4-12.06a1 1 0 0 0-.1-.86ZM9.4 15.04l-.75-2.39 6.13-4.89-5.38 5.65Zm7.08.17-3.2-2.37 5.04-5.29-1.84 7.66Z"
          fill="currentColor"
        />
      </svg>
    </a>
  )
}

export default TelegramFloatingButton
