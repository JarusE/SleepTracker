import React, { useState, useEffect } from 'react'
import { useLanguage } from '../contexts/LanguageContext'
import api from '../utils/api'
import './Reminders.css'

function formatApiDetail(detail) {
  if (detail == null) return null
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((e) => (typeof e === 'object' && e != null ? e.msg || JSON.stringify(e) : String(e)))
      .join('; ')
  }
  if (typeof detail === 'object') return detail.msg || JSON.stringify(detail)
  return String(detail)
}

function Reminders() {
  const { t } = useLanguage()
  const browserTz = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'
  const [reminders, setReminders] = useState([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [formData, setFormData] = useState({
    time_local: '22:00',
    tz: browserTz,
    enabled: true
  })
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    fetchReminders()
  }, [])

  const fetchReminders = async () => {
    try {
      const response = await api.get('/reminders')
      setReminders(response.data)
    } catch (error) {
      console.error('Error fetching reminders:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')

    try {
      await api.post('/reminders', formData)
      setSuccess(t('reminderAdded'))
      setShowForm(false)
      setFormData({
        time_local: '22:00',
        tz: browserTz,
        enabled: true
      })
      fetchReminders()
    } catch (err) {
      const msg = formatApiDetail(err.response?.data?.detail)
      setError(msg || t('addReminderError'))
    }
  }

  const toggleReminder = async (id, enabled) => {
    try {
      await api.patch(`/reminders/${id}`, { enabled: !enabled })
      fetchReminders()
    } catch (error) {
      console.error('Error toggling reminder:', error)
    }
  }

  const deleteReminder = async (id) => {
    if (!window.confirm(t('deleteConfirm'))) {
      return
    }

    try {
      await api.delete(`/reminders/${id}`)
      fetchReminders()
    } catch (error) {
      console.error('Error deleting reminder:', error)
    }
  }

  if (loading) {
    return <div className="container"><div className="loading">{t('loading')}</div></div>
  }

  return (
    <div className="container reminders">
      <div className="page-header">
        <div>
          <h1>{t('remindersTitle')}</h1>
          <p>{t('myReminders')}</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="btn btn-primary">
          {showForm ? t('cancel') : t('addReminder')}
        </button>
      </div>

      {showForm && (
        <div className="card">
          <h2>{t('addNewReminder')}</h2>
          <div className="quick-actions">
            {['22:00', '23:00', '07:00'].map((time) => (
              <button
                key={time}
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setFormData({ ...formData, time_local: time })}
              >
                {time}
              </button>
            ))}
          </div>
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label>{t('reminderTime')}</label>
              <input
                type="time"
                value={formData.time_local}
                onChange={(e) => setFormData({ ...formData, time_local: e.target.value })}
                required
              />
            </div>

            <div className="form-group">
              <label>{t('timezone')}</label>
              <select
                className="select-control"
                value={formData.tz}
                onChange={(e) => setFormData({ ...formData, tz: e.target.value })}
              >
                <option value={browserTz}>{browserTz} ({t('defaultTimezone')})</option>
                <option value="Europe/Kyiv">Europe/Kyiv (UTC+2)</option>
                <option value="UTC">UTC</option>
                <option value="America/New_York">America/New_York (UTC-5)</option>
                <option value="Asia/Tokyo">Asia/Tokyo (UTC+9)</option>
              </select>
            </div>

            <div className="form-group">
              <label>
                <input
                  type="checkbox"
                  checked={formData.enabled}
                  onChange={(e) => setFormData({ ...formData, enabled: e.target.checked })}
                />
                {t('enabled')}
              </label>
            </div>

            {error && <div className="error">{error}</div>}
            {success && <div className="success">{success}</div>}

            <button type="submit" className="btn btn-primary">
              {t('save')}
            </button>
          </form>
        </div>
      )}

      <div className="card">
        <h2>{t('myReminders')}</h2>
        {reminders.length === 0 ? (
          <div className="empty-state-with-action">
            <p className="empty-state">{t('noReminders')}</p>
            <button onClick={() => setShowForm(true)} className="btn btn-primary">
              {t('addReminder')}
            </button>
          </div>
        ) : (
          <div className="table-wrap">
          <table className="table">
            <thead>
                <tr>
                  <th>{t('time')}</th>
                  <th>{t('timezone')}</th>
                  <th>{t('status')}</th>
                  <th>{t('lastSent')}</th>
                  <th>{t('actions')}</th>
                </tr>
            </thead>
            <tbody>
              {reminders.map(reminder => (
                <tr key={reminder.id}>
                  <td data-label={t('time')}>{reminder.time_local}</td>
                  <td data-label={t('timezone')}>{reminder.tz}</td>
                  <td data-label={t('status')}>
                    <span className={`status ${reminder.enabled ? 'enabled' : 'disabled'}`}>
                      {reminder.enabled ? t('enabled') : t('disabled')}
                    </span>
                  </td>
                  <td data-label={t('lastSent')}>
                    {reminder.last_sent_date
                      ? new Date(reminder.last_sent_date).toLocaleDateString('uk-UA')
                      : t('never')}
                  </td>
                  <td data-label={t('actions')}>
                    <div className="actions">
                      <button
                        onClick={() => toggleReminder(reminder.id, reminder.enabled)}
                        className="btn btn-secondary btn-sm"
                      >
                        {reminder.enabled ? t('disable') : t('enable')}
                      </button>
                      <button
                        onClick={() => deleteReminder(reminder.id)}
                        className="btn btn-danger btn-sm"
                      >
                        {t('delete')}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        )}
      </div>
    </div>
  )
}

export default Reminders
