import React, { useState, useEffect, useRef } from 'react'
import { useLanguage } from '../contexts/LanguageContext'
import { useAppLayout } from '../contexts/AppLayoutContext'
import api from '../utils/api'
import { SESSIONS_CHANGED_EVENT } from '../utils/appEvents'
import { format } from 'date-fns'
import './Sessions.css'

function Sessions() {
  const { t } = useLanguage()
  const { openAddSessionModal } = useAppLayout()
  const [sessions, setSessions] = useState([])
  const [pagination, setPagination] = useState({
    page: 1,
    pageSize: 50,
    total: 0,
    pages: 0
  })
  const [loading, setLoading] = useState(true)
  const fetchSessionsRef = useRef(async () => {})

  const fetchSessions = async () => {
    try {
      const response = await api.get(`/sessions?page=${pagination.page}&page_size=${pagination.pageSize}`)
      if (response.data.items) {
        setSessions(response.data.items)
        setPagination({
          ...pagination,
          total: response.data.total,
          pages: response.data.pages
        })
      } else {
        setSessions(response.data)
      }
    } catch (error) {
      console.error('Error fetching sessions:', error)
    } finally {
      setLoading(false)
    }
  }

  fetchSessionsRef.current = fetchSessions

  useEffect(() => {
    fetchSessions()
  }, [pagination.page, pagination.pageSize])

  useEffect(() => {
    const onSessionsChanged = () => {
      fetchSessionsRef.current()
    }
    window.addEventListener(SESSIONS_CHANGED_EVENT, onSessionsChanged)
    return () => window.removeEventListener(SESSIONS_CHANGED_EVENT, onSessionsChanged)
  }, [])

  const exportToCSV = () => {
    const headers = [t('startDate'), t('endDate'), t('durationMin'), t('quality'), t('notes')]
    const rows = sessions.map(s => [
      format(new Date(s.start), 'yyyy-MM-dd HH:mm'),
      format(new Date(s.end), 'yyyy-MM-dd HH:mm'),
      s.duration_minutes,
      s.quality || 'N/A',
      s.notes || ''
    ])

    const csv = [
      headers.join(','),
      ...rows.map(row => row.map(cell => `"${cell}"`).join(','))
    ].join('\n')

    const blob = new Blob([csv], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `sleep_sessions_${format(new Date(), 'yyyy-MM-dd')}.csv`
    a.click()
  }

  if (loading) {
    return <div className="container"><div className="loading">{t('loading')}</div></div>
  }

  return (
    <div className="container sessions">
      <div className="page-header">
        <div>
          <h1>{t('sleepSessionsTitle')}</h1>
          <p>{t('allSessions')}</p>
        </div>
        <div className="header-actions">
          <button onClick={exportToCSV} className="btn btn-secondary">
            {t('exportCSV')}
          </button>
          <button type="button" onClick={openAddSessionModal} className="btn btn-primary">
            {t('addSleep')}
          </button>
        </div>
      </div>

      <div className="card">
        <div className="page-header">
          <h2>{t('allSessions')}</h2>
          {pagination.total > 0 && (
            <div className="pagination-info">
              {t('shown')} {((pagination.page - 1) * pagination.pageSize) + 1}-
              {Math.min(pagination.page * pagination.pageSize, pagination.total)} {t('of')} {pagination.total}
            </div>
          )}
        </div>
        
        {sessions.length === 0 ? (
          <div className="empty-state-with-action">
            <p className="empty-state">{t('noSessions')}</p>
            <button type="button" onClick={openAddSessionModal} className="btn btn-primary">
              {t('addNewSession')}
            </button>
          </div>
        ) : (
          <>
            <div className="table-wrap">
            <table className="table" data-testid="sessions-table">
              <thead>
                <tr>
                  <th>{t('startDate')}</th>
                  <th>{t('endDate')}</th>
                  <th>{t('duration')}</th>
                  <th>{t('quality')}</th>
                  <th>{t('notes')}</th>
                </tr>
              </thead>
              <tbody>
                {sessions.map(session => (
                  <tr key={session.id}>
                    <td data-label={t('startDate')}>{format(new Date(session.start), 'yyyy-MM-dd HH:mm')}</td>
                    <td data-label={t('endDate')}>{format(new Date(session.end), 'yyyy-MM-dd HH:mm')}</td>
                    <td data-label={t('duration')}>{Math.floor(session.duration_minutes / 60)} {t('hours')} {session.duration_minutes % 60} {t('min')}</td>
                    <td data-label={t('quality')}>{session.quality || '-'}</td>
                    <td data-label={t('notes')}>{session.notes || '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
            
            {pagination.pages > 1 && (
              <div className="pagination">
                <button
                  onClick={() => setPagination({...pagination, page: pagination.page - 1})}
                  disabled={pagination.page === 1}
                  className="btn btn-secondary"
                >
                  {t('prev')}
                </button>
                <span className="pagination-page">
                  {t('page')} {pagination.page} {t('ofPages')} {pagination.pages}
                </span>
                <button
                  onClick={() => setPagination({...pagination, page: pagination.page + 1})}
                  disabled={pagination.page >= pagination.pages}
                  className="btn btn-secondary"
                >
                  {t('next')}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default Sessions
