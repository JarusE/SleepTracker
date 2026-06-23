import React, { useState, useEffect } from 'react'
import { useLanguage } from '../contexts/LanguageContext'
import api from '../utils/api'
import './Goals.css'

function Goals() {
  const { t, language } = useLanguage()
  const [goal, setGoal] = useState(null)
  const [minHours, setMinHours] = useState(7)
  const [maxHours, setMaxHours] = useState(9)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    fetchGoal()
  }, [])

  const fetchGoal = async () => {
    try {
      const response = await api.get('/goals')
      if (response.data && response.data.length > 0) {
        const latestGoal = response.data[0]
        setGoal(latestGoal)
        setMinHours(latestGoal.min_hours)
        setMaxHours(latestGoal.max_hours)
      }
    } catch (error) {
      console.error('Error fetching goal:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')

    if (minHours >= maxHours) {
      setError(t('minMaxError'))
      return
    }

    try {
      await api.post('/goals', {
        min_hours: minHours,
        max_hours: maxHours
      })
      setSuccess(t('goalSetSuccess'))
      fetchGoal()
    } catch (err) {
      setError(err.response?.data?.detail || t('goalSetError'))
    }
  }

  if (loading) {
    return <div className="container"><div className="loading">{t('loading')}</div></div>
  }

  return (
    <div className="container goals">
      <div className="page-header">
        <div>
          <h1>{t('sleepGoals')}</h1>
          <p>{t('goalDescription')}</p>
        </div>
      </div>

      <div className="card">
        <h2>{t('setSleepGoal')}</h2>

        {goal && (
          <div className="current-goal">
            <h3>{t('currentGoalLabel')}</h3>
            <p>{goal.min_hours} - {goal.max_hours} {t('hoursPerNight')}</p>
            <p className="goal-date">
              {t('setOn')}: {new Date(goal.created_at).toLocaleDateString(language === 'uk' ? 'uk-UA' : 'en-US')}
            </p>
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-row">
            <div className="form-group">
              <label>{t('minHours')}</label>
              <input
                type="number"
                min="1"
                max="24"
                step="0.5"
                value={minHours}
                onChange={(e) => setMinHours(parseFloat(e.target.value))}
                required
              />
            </div>
            <div className="form-group">
              <label>{t('maxHours')}</label>
              <input
                type="number"
                min="1"
                max="24"
                step="0.5"
                value={maxHours}
                onChange={(e) => setMaxHours(parseFloat(e.target.value))}
                required
              />
            </div>
          </div>

          {error && <div className="error">{error}</div>}
          {success && <div className="success">{success}</div>}

          <button type="submit" className="btn btn-primary">
            {t('saveGoal')}
          </button>
        </form>
      </div>
    </div>
  )
}

export default Goals
