import React, { useState } from 'react'
import { useLanguage } from '../contexts/LanguageContext'
import ThemeToggle from '../shared/ui/ThemeToggle'
import api from '../utils/api'
import './Login.css'

function Login({ onLogin }) {
  const { t } = useLanguage()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [isRegister, setIsRegister] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setMessage('')
    setLoading(true)

    try {
      if (isRegister) {
        const response = await api.post('/auth/register', { email, password })
        setMessage(response.data?.message || t('regSuccess'))
        setIsRegister(false)
        return
      }

      const form = new URLSearchParams()
      form.set('email', email)
      form.set('password', password)

      const response = await api.post('/auth/token', form, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      })

      if (response.data?.access_token) {
        onLogin(response.data.access_token, {
          is_admin: Boolean(response.data.is_admin),
          telegram_linked: Boolean(response.data.telegram_linked),
        })
      } else setError(t('authError'))
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.message || t('connectionError'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-container">
      <div className="login-card">
        <div className="login-card-toolbar">
          <ThemeToggle />
        </div>
        <div className="login-header">
          <h1>Sleep Tracker</h1>
          <p className="subtitle">{t('welcome')}</p>
          <p className="subtitle">{isRegister ? t('registerHint') : t('loginHint')}</p>
        </div>
        
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>{t('email')}</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              autoFocus
              placeholder="example@email.com"
              data-testid="login-email"
            />
          </div>
          
          <div className="form-group">
            <label>{t('password')}</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={8}
              placeholder={t('password')}
              data-testid="login-password"
            />
          </div>

          {error && <div className="error">{error}</div>}
          {message && <div className="success">{message}</div>}

          <button
            type="submit"
            className="btn btn-primary"
            data-testid="login-submit"
            disabled={loading}
          >
            {loading ? t('loading') : (isRegister ? t('register') : t('login'))}
          </button>
        </form>

        <div className="toggle-form">
          <button
            type="button"
            onClick={() => setIsRegister(!isRegister)}
            className="link-btn"
          >
            {isRegister ? t('haveAccount') : t('noAccount')}
          </button>
        </div>
      </div>
    </div>
  )
}

export default Login
