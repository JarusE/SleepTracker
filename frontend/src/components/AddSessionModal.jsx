import React, { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import DatePicker, { registerLocale } from 'react-datepicker'
import { uk, enUS } from 'date-fns/locale'
import 'react-datepicker/dist/react-datepicker.css'
import { useLanguage } from '../contexts/LanguageContext'
import { useAppLayout } from '../contexts/AppLayoutContext'
import api from '../utils/api'
import { SESSIONS_CHANGED_EVENT } from '../utils/appEvents'
import { getLastNightDefaults } from '../utils/sleepDefaults'
import './DatePickerOverrides.css'
import './Sessions.css'
import '../shared/ui/AppModal.css'

registerLocale('uk', uk)
registerLocale('en', enUS)

function AddSessionModal() {
  const { t, language } = useLanguage()
  const { sessionModalOpen, closeAddSessionModal } = useAppLayout()
  const [goal, setGoal] = useState(null)
  const [formData, setFormData] = useState(() => {
    const { start, end } = getLastNightDefaults()
    return { start, end, quality: null, notes: '' }
  })
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [longSleepConfirmOpen, setLongSleepConfirmOpen] = useState(false)

  const localeCode = language === 'en' ? 'en' : 'uk'

  useEffect(() => {
    if (!sessionModalOpen) return undefined
    let cancelled = false
    ;(async () => {
      try {
        const response = await api.get('/goals')
        if (cancelled) return
        if (response.data && response.data.length > 0) {
          setGoal(response.data[0])
        } else {
          setGoal(null)
        }
      } catch {
        if (!cancelled) setGoal(null)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [sessionModalOpen])

  useEffect(() => {
    if (!sessionModalOpen) {
      const { start, end } = getLastNightDefaults()
      setFormData({ start, end, quality: null, notes: '' })
      setError('')
      setLongSleepConfirmOpen(false)
      setIsSubmitting(false)
    }
  }, [sessionModalOpen])

  useEffect(() => {
    if (!sessionModalOpen) return undefined
    const onKey = (e) => {
      if (e.key !== 'Escape') return
      if (longSleepConfirmOpen) {
        setLongSleepConfirmOpen(false)
        return
      }
      closeAddSessionModal()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [sessionModalOpen, longSleepConfirmOpen, closeAddSessionModal])

  const submitSession = async (confirmedLongSleep) => {
    setError('')

    if (formData.end <= formData.start) {
      setError(t('endBeforeStart'))
      return
    }

    const durationHours =
      (formData.end.getTime() - formData.start.getTime()) / (3600 * 1000)
    if (durationHours > 24 && !confirmedLongSleep) {
      setLongSleepConfirmOpen(true)
      return
    }

    setLongSleepConfirmOpen(false)

    try {
      setIsSubmitting(true)
      await api.post('/sessions', {
        start: formData.start.toISOString(),
        end: formData.end.toISOString(),
        quality: formData.quality || null,
        notes: formData.notes || null,
      })

      window.dispatchEvent(new CustomEvent(SESSIONS_CHANGED_EVENT))
      closeAddSessionModal()
    } catch (err) {
      const detail = err.response?.data?.detail
      const msg =
        typeof detail === 'string'
          ? detail
          : Array.isArray(detail)
            ? detail.map((d) => d.msg || d).join(' ')
            : t('addSessionError')
      setError(msg)
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    await submitSession(false)
  }

  const setNowAsSleep = () => {
    setFormData({ ...formData, start: new Date() })
  }

  const setNowAsWake = () => {
    setFormData({ ...formData, end: new Date() })
  }

  const setLastNight = () => {
    const { start, end } = getLastNightDefaults()
    setFormData({ ...formData, start, end })
  }

  const datePickerProps = {
    showTimeSelect: true,
    dateFormat: 'yyyy-MM-dd HH:mm',
    className: 'date-input',
    locale: localeCode,
    calendarStartDay: 1,
  }

  if (!sessionModalOpen) return null

  const longSleepConfirm =
    longSleepConfirmOpen &&
    createPortal(
      <div
        className="app-modal-overlay"
        style={{ zIndex: 1600 }}
        role="presentation"
        onClick={(e) => {
          if (e.target === e.currentTarget) setLongSleepConfirmOpen(false)
        }}
      >
        <div
          className="app-modal-panel"
          role="dialog"
          aria-modal="true"
          aria-labelledby="long-sleep-confirm-title"
        >
          <div className="app-modal-header">
            <h2 id="long-sleep-confirm-title">{t('longSleepConfirmTitle')}</h2>
            <button
              type="button"
              className="app-modal-close"
              onClick={() => setLongSleepConfirmOpen(false)}
              aria-label={t('closeModal')}
            >
              ×
            </button>
          </div>
          <div className="app-modal-body">
            <p>{t('longSleepConfirmMessage')}</p>
            <div className="form-row" style={{ marginTop: '1rem', gap: '0.75rem' }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setLongSleepConfirmOpen(false)}
              >
                {t('cancel')}
              </button>
              <button
                type="button"
                className="btn btn-primary"
                disabled={isSubmitting}
                onClick={() => submitSession(true)}
              >
                {isSubmitting ? t('loading') : t('longSleepConfirmSave')}
              </button>
            </div>
          </div>
        </div>
      </div>,
      document.body
    )

  return (
    <>
      {longSleepConfirm}
      {createPortal(
        <div
          className="app-modal-overlay"
          role="presentation"
          onClick={(e) => {
            if (e.target === e.currentTarget) closeAddSessionModal()
          }}
        >
          <div
            className="app-modal-panel app-modal-panel-wide"
            role="dialog"
            aria-modal="true"
            aria-labelledby="add-session-modal-title"
            data-testid="add-session-modal"
          >
            <div className="app-modal-header">
              <h2 id="add-session-modal-title">{t('addNewSession')}</h2>
              <button
                type="button"
                className="app-modal-close"
                onClick={closeAddSessionModal}
                aria-label={t('closeModal')}
              >
                ×
              </button>
            </div>
            <div className="app-modal-body">
              <div className="quick-actions">
                <button
                  type="button"
                  className="btn btn-secondary"
                  data-testid="quick-last-night"
                  onClick={setLastNight}
                >
                  {t('quickLastNight')}
                </button>
                <button type="button" className="btn btn-secondary" onClick={setNowAsSleep}>
                  {t('sleepNow')}
                </button>
                <button type="button" className="btn btn-secondary" onClick={setNowAsWake}>
                  {t('wakeNow')}
                </button>
              </div>
              {goal && (
                <p className="goal-hint">
                  {t('yourGoal')}: {goal.min_hours}-{goal.max_hours} {t('hoursPerNight')}
                </p>
              )}
              <form onSubmit={handleSubmit}>
                <div className="form-row">
                  <div className="form-group">
                    <label>{t('sleepTime')}</label>
                    <DatePicker
                      selected={formData.start}
                      onChange={(date) => setFormData({ ...formData, start: date })}
                      data-testid="session-start"
                      {...datePickerProps}
                    />
                  </div>
                  <div className="form-group">
                    <label>{t('wakeTime')}</label>
                    <DatePicker
                      selected={formData.end}
                      onChange={(date) => setFormData({ ...formData, end: date })}
                      data-testid="session-end"
                      {...datePickerProps}
                    />
                  </div>
                </div>

                <div className="form-group">
                  <label>{t('sleepQuality15')}</label>
                  <select
                    className="select-control"
                    value={formData.quality || ''}
                    onChange={(e) =>
                      setFormData({
                        ...formData,
                        quality: e.target.value ? parseInt(e.target.value, 10) : null,
                      })
                    }
                  >
                    <option value="">{t('notSpecified')}</option>
                    {[1, 2, 3, 4, 5].map((n) => (
                      <option key={n} value={n}>
                        {n}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label>{t('notes')}</label>
                  <textarea
                    value={formData.notes}
                    onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                    rows={3}
                  />
                </div>

                {error && <div className="error">{error}</div>}

                <button
                  type="submit"
                  className="btn btn-primary"
                  data-testid="session-save"
                  disabled={isSubmitting}
                >
                  {isSubmitting ? t('loading') : t('save')}
                </button>
              </form>
            </div>
          </div>
        </div>,
        document.body
      )}
    </>
  )
}

export default AddSessionModal
