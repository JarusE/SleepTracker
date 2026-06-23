import React, { useState, useEffect } from 'react'
import { useLanguage } from '../contexts/LanguageContext'
import api from '../utils/api'
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import './AdminPanel.css'

function AdminPanel() {
  const { t, language } = useLanguage()
  const [viewportWidth, setViewportWidth] = useState(window.innerWidth)
  const [overview, setOverview] = useState(null)
  const [users, setUsers] = useState([])
  const [sessionsStats, setSessionsStats] = useState([])
  const [activityStats, setActivityStats] = useState(null)
  const [activeTab, setActiveTab] = useState('overview')
  const [tabLoading, setTabLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    setTabLoading(true)

    const load = async () => {
      try {
        if (activeTab === 'overview') {
          const res = await api.get('/admin/stats/overview')
          if (!cancelled) {
            setOverview(res.data)
            setError('')
          }
        } else if (activeTab === 'users') {
          const res = await api.get('/admin/stats/users?page_size=50')
          if (!cancelled) setUsers(res.data?.items ?? res.data ?? [])
        } else if (activeTab === 'sessions') {
          const res = await api.get('/admin/stats/sessions?days=30')
          if (!cancelled) setSessionsStats(res.data ?? [])
        } else if (activeTab === 'activity') {
          const res = await api.get('/admin/stats/activity?days=30')
          if (!cancelled) setActivityStats(res.data)
        }
      } catch (err) {
        console.error('Error fetching admin data:', err)
        if (!cancelled) {
          if (activeTab === 'overview') {
            setOverview(null)
            if (err.response?.status === 429) setError(t('rateLimitExceeded'))
            else if (err.response?.status === 403) setError(t('adminAccessDenied'))
            else setError(t('adminLoadError'))
          } else {
            if (activeTab === 'users') setUsers([])
            if (activeTab === 'sessions') setSessionsStats([])
            if (activeTab === 'activity') setActivityStats(null)
          }
        }
      } finally {
        if (!cancelled) setTabLoading(false)
      }
    }
    load()
    return () => { cancelled = true }
  }, [activeTab])

  useEffect(() => {
    const onResize = () => setViewportWidth(window.innerWidth)
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  const sessionsChartHeight = viewportWidth <= 360 ? 220 : viewportWidth <= 768 ? 280 : viewportWidth <= 1024 ? 320 : viewportWidth >= 2560 ? 340 : 400
  const activityChartHeight = viewportWidth <= 360 ? 200 : viewportWidth <= 768 ? 250 : viewportWidth >= 2560 ? 260 : 300

  if (tabLoading && !overview && !error) {
    return <div className="container"><div className="loading">{t('loading')}</div></div>
  }

  if (error && !overview) {
    return (
      <div className="container">
        <div className="card">
          <h2>{t('accessError')}</h2>
          <p className="error">{error}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="container admin">
      <h1>{t('adminPanel')}</h1>

      <div className="admin-tabs">
        <button
          className={activeTab === 'overview' ? 'active' : ''}
          onClick={() => setActiveTab('overview')}
        >
          {t('overview')}
        </button>
        <button
          className={activeTab === 'users' ? 'active' : ''}
          onClick={() => setActiveTab('users')}
        >
          {t('users')}
        </button>
        <button
          className={activeTab === 'sessions' ? 'active' : ''}
          onClick={() => setActiveTab('sessions')}
        >
          {t('sessions')}
        </button>
        <button
          className={activeTab === 'activity' ? 'active' : ''}
          onClick={() => setActiveTab('activity')}
        >
          {t('activity')}
        </button>
      </div>

      {tabLoading && (
        <div className="card"><p className="empty-state">{t('loading')}</p></div>
      )}

      {activeTab === 'overview' && !tabLoading && (
        <div>
          {overview ? (
          <div className="stats-grid">
            <div className="stat-card admin-stat gradient">
              <h3>{t('totalUsers')}</h3>
              <div className="value">{overview.total_users}</div>
            </div>
            <div className="stat-card admin-stat">
              <h3>{t('activeUsers30')}</h3>
              <div className="value">{overview.active_users}</div>
            </div>
            <div className="stat-card admin-stat">
              <h3>{t('totalSessions')}</h3>
              <div className="value">{overview.total_sessions}</div>
            </div>
            <div className="stat-card admin-stat">
              <h3>{t('totalGoals')}</h3>
              <div className="value">{overview.total_goals}</div>
            </div>
            <div className="stat-card admin-stat">
              <h3>{t('totalReminders')}</h3>
              <div className="value">{overview.total_reminders}</div>
            </div>
            <div className="stat-card admin-stat">
              <h3>{t('avgSleepHours')}</h3>
              <div className="value">{overview.avg_sleep_hours} {t('hours')}</div>
            </div>
            <div className="stat-card admin-stat">
              <h3>{t('avgSleepQuality')}</h3>
              <div className="value">{overview.avg_sleep_quality}/5</div>
            </div>
          </div>
          ) : (
            <div className="card"><p className="empty-state">{t('noData')}</p></div>
          )}
        </div>
      )}

      {activeTab === 'users' && !tabLoading && (
        <div className="card">
          <h2>{t('usersTitle')}</h2>
          {users.length === 0 ? (
            <p className="empty-state">{t('noUsers')}</p>
          ) : (
            <div className="table-wrap">
            <table className="table admin-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Email</th>
                  <th>{t('admin')}</th>
                  <th>{t('regDate')}</th>
                  <th>{t('sessionsColumn')}</th>
                  <th>{t('avgSleep')}</th>
                  <th>{t('lastSession')}</th>
                </tr>
              </thead>
              <tbody>
                {users.map(user => (
                  <tr key={user.id}>
                    <td data-label="ID">{user.id}</td>
                    <td data-label="Email">{user.email}</td>
                    <td data-label={t('admin')}>{user.is_admin ? t('yes') : t('no')}</td>
                    <td data-label={t('regDate')}>{new Date(user.created_at).toLocaleDateString(language === 'uk' ? 'uk-UA' : 'en-US')}</td>
                    <td data-label={t('sessionsColumn')}>{user.total_sessions}</td>
                    <td data-label={t('avgSleep')}>{user.avg_sleep_hours} {t('hours')}</td>
                    <td data-label={t('lastSession')}>
                      {user.last_session
                        ? new Date(user.last_session).toLocaleDateString(language === 'uk' ? 'uk-UA' : 'en-US')
                        : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
          )}
        </div>
      )}

      {activeTab === 'sessions' && !tabLoading && (
        <div className="card">
          <h2>{t('sessionsStats30')}</h2>
          {sessionsStats.length === 0 ? (
            <p className="empty-state">{t('noData')}</p>
          ) : (
            <>
              <ResponsiveContainer width="100%" height={sessionsChartHeight}>
                <LineChart data={sessionsStats}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" />
                  <Tooltip />
                  <Legend />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="sessions_count"
                    stroke="#8b5cf6"
                    strokeWidth={2}
                    name={t('sessionsCount')}
                  />
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey="avg_hours"
                    stroke="#06b6d4"
                    strokeWidth={2}
                    name={t('avgHours')}
                  />
                </LineChart>
              </ResponsiveContainer>

              <div className="table-wrap">
              <table className="table admin-table" style={{ marginTop: '24px' }}>
                <thead>
                  <tr>
                    <th>{t('dateLabel')}</th>
                    <th>{t('sessionsCount')}</th>
                    <th>{t('avgHours')}</th>
                    <th>{t('avgQuality')}</th>
                  </tr>
                </thead>
                <tbody>
                  {sessionsStats.slice(-10).map((stat, idx) => (
                    <tr key={idx}>
                      <td data-label={t('dateLabel')}>{stat.date}</td>
                      <td data-label={t('sessionsCount')}>{stat.sessions_count}</td>
                      <td data-label={t('avgHours')}>{stat.avg_hours} {t('hours')}</td>
                      <td data-label={t('avgQuality')}>{stat.avg_quality || 'N/A'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              </div>
            </>
          )}
        </div>
      )}

      {activeTab === 'activity' && !tabLoading && (
        <div>
          {activityStats ? (
        <div>
          <div className="card">
            <h2>{t('newUsers30')}</h2>
            {activityStats.new_users && activityStats.new_users.length > 0 ? (
              <ResponsiveContainer width="100%" height={activityChartHeight}>
                <BarChart data={activityStats.new_users}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="count" fill="#8b5cf6" name={t('newUsersLabel')} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p className="empty-state">{t('noNewUsers')}</p>
            )}
          </div>

          <div className="card">
            <h2>{t('activitySessions30')}</h2>
            {activityStats.sessions && activityStats.sessions.length > 0 ? (
              <ResponsiveContainer width="100%" height={activityChartHeight}>
                <BarChart data={activityStats.sessions}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" />
                  <Tooltip />
                  <Legend />
                  <Bar
                    yAxisId="left"
                    dataKey="count"
                    fill="#8b5cf6"
                    name={t('sessionsCount')}
                  />
                  <Bar
                    yAxisId="right"
                    dataKey="active_users"
                    fill="#06b6d4"
                    name={t('activeUsersLabel')}
                  />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p className="empty-state">{t('noActivityData')}</p>
            )}
          </div>
        </div>
          ) : (
            <div className="card"><p className="empty-state">{t('noData')}</p></div>
          )}
        </div>
      )}
    </div>
  )
}

export default AdminPanel
