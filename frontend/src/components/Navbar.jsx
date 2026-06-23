import React from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useLanguage } from '../contexts/LanguageContext'
import LanguageSelector from './LanguageSelector'
import BrandLogo from '../shared/ui/BrandLogo'
import ThemeToggle from '../shared/ui/ThemeToggle'
import './Navbar.css'

function Navbar({ onLogout, isAdmin, onOpenTelegramModal, showTelegramNav }) {
  const location = useLocation()
  const { t } = useLanguage()

  const isActive = (path) => {
    return location.pathname === path ? 'active' : ''
  }

  return (
    <nav className="navbar">
      <div className="navbar-container">
        <div className="navbar-left">
          <Link to="/dashboard" className="navbar-brand">
            <BrandLogo />
          </Link>
          <div className="navbar-links">
            <Link to="/dashboard" className={isActive('/dashboard')}>
              {t('overview')}
            </Link>
            <Link to="/sessions" className={isActive('/sessions')}>
              {t('sessions')}
            </Link>
            <Link to="/goals" className={isActive('/goals')}>
              {t('goals')}
            </Link>
            <Link to="/reminders" className={isActive('/reminders')}>
              {t('reminders')}
            </Link>
            {isAdmin && (
              <Link to="/admin" className={isActive('/admin')}>
                {t('admin')}
              </Link>
            )}
          </div>
        </div>
        <div className="navbar-tools">
          {showTelegramNav && onOpenTelegramModal ? (
            <button
              type="button"
              className="navbar-telegram-btn"
              onClick={onOpenTelegramModal}
            >
              {t('telegramConnectNav')}
            </button>
          ) : null}
          <span className="tools-label">{t('settings')}</span>
          <ThemeToggle />
          <LanguageSelector />
          <button onClick={onLogout} className="logout-btn">
            {t('logout')}
          </button>
        </div>
      </div>
    </nav>
  )
}

export default Navbar
