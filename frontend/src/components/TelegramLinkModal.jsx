import React, { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { useLanguage } from '../contexts/LanguageContext'
import { useAppLayout } from '../contexts/AppLayoutContext'
import api from '../utils/api'
import '../shared/ui/AppModal.css'

function TelegramLinkModal() {
  const { t } = useLanguage()
  const { telegramModalOpen, closeTelegramModal, refreshMe } = useAppLayout()
  const [telegramLink, setTelegramLink] = useState(null)
  const [telegramError, setTelegramError] = useState(null)
  const [telegramLoading, setTelegramLoading] = useState(false)

  useEffect(() => {
    if (!telegramModalOpen) {
      setTelegramLink(null)
      setTelegramError(null)
      setTelegramLoading(false)
    }
  }, [telegramModalOpen])

  useEffect(() => {
    if (!telegramModalOpen) return undefined
    const onKey = (e) => {
      if (e.key === 'Escape') closeTelegramModal()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [telegramModalOpen, closeTelegramModal])

  const createTelegramLink = async () => {
    setTelegramError(null)
    setTelegramLoading(true)
    try {
      const { data } = await api.post('/auth/bot-link')
      setTelegramLink(data)
    } catch {
      setTelegramError(t('telegramLinkError'))
    } finally {
      setTelegramLoading(false)
    }
  }

  const telegramBotBase = (import.meta.env.VITE_TELEGRAM_BOT_URL || 'https://t.me').replace(/\/$/, '')
  const telegramDeepLink = telegramLink
    ? `${telegramBotBase}?start=${encodeURIComponent(telegramLink.code)}`
    : null

  if (!telegramModalOpen) return null

  return createPortal(
    <div
      className="app-modal-overlay"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) closeTelegramModal()
      }}
    >
      <div
        className="app-modal-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="telegram-modal-title"
      >
        <div className="app-modal-header">
          <h2 id="telegram-modal-title">{t('telegramConnectTitle')}</h2>
          <button
            type="button"
            className="app-modal-close"
            onClick={closeTelegramModal}
            aria-label={t('closeModal')}
          >
            ×
          </button>
        </div>
        <div className="app-modal-body">
          <p className="telegram-modal-desc">{t('telegramConnectDesc')}</p>
          <div className="telegram-modal-actions">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={createTelegramLink}
              disabled={telegramLoading}
            >
              {telegramLoading ? t('loading') : t('telegramGenerateCode')}
            </button>
            {telegramDeepLink ? (
              <a className="btn btn-primary" href={telegramDeepLink} target="_blank" rel="noreferrer">
                {t('telegramOpenBot')}
              </a>
            ) : null}
          </div>
          {telegramLink ? (
            <p className="telegram-modal-code-hint">
              {t('telegramCodeHint')}
              <code className="telegram-modal-code">{telegramLink.code}</code>
            </p>
          ) : null}
          {telegramError ? <p className="telegram-modal-error">{telegramError}</p> : null}
          <p className="telegram-modal-code-hint" style={{ marginTop: '12px' }}>
            <button type="button" className="link-btn" onClick={() => refreshMe()}>
              {t('telegramRefreshStatus')}
            </button>
          </p>
        </div>
      </div>
    </div>,
    document.body
  )
}

export default TelegramLinkModal
