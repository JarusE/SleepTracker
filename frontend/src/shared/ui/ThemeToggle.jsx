import React from 'react'
import { useTheme } from '../../contexts/ThemeContext'

function ThemeToggle() {
  const { theme, toggleTheme } = useTheme()
  const isLight = theme === 'light'

  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={toggleTheme}
      title={isLight ? 'Switch to dark theme' : 'Switch to light theme'}
      aria-label={isLight ? 'Switch to dark theme' : 'Switch to light theme'}
    >
      <span className="theme-toggle-icon" aria-hidden="true">
        {isLight ? '☀' : '☾'}
      </span>
    </button>
  )
}

export default ThemeToggle

