import React, { useState, useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { useLanguage } from '../contexts/LanguageContext'
import { useTheme } from '../contexts/ThemeContext'
import { useAppLayout } from '../contexts/AppLayoutContext'
import api from '../utils/api'
import { SESSIONS_CHANGED_EVENT } from '../utils/appEvents'
import { format, parseISO } from 'date-fns'
import { AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, ReferenceLine } from 'recharts'
import AiExpandableBlock from '../shared/ui/AiExpandableBlock'
import './Dashboard.css'

function Dashboard() {
  const { t } = useLanguage()
  const { theme } = useTheme()
  const { openAddSessionModal } = useAppLayout()

  const [viewportWidth, setViewportWidth] = useState(window.innerWidth)
  const [chartData, setChartData] = useState([])
  const [summary, setSummary] = useState({
    total_sessions: 0,
    avg_sleep_hours: 0,
    avg_quality: null,
  })
  const [days, setDays] = useState(7)
  const [targetHours, setTargetHours] = useState(8)
  const [goal, setGoal] = useState(null)
  const [coachReport, setCoachReport] = useState(null)
  const [patternAnalysis, setPatternAnalysis] = useState(null)
  const [sleepPrediction, setSleepPrediction] = useState(null)
  const [loadingStats, setLoadingStats] = useState(true)
  const [loadingCoachReport, setLoadingCoachReport] = useState(true)
  const [loadingAiInsights, setLoadingAiInsights] = useState(true)
  const [aiInsightsError, setAiInsightsError] = useState(false)

  const fetchDashboardDataRef = useRef(async () => {})

  useEffect(() => {
    fetchDashboardData()
  }, [days])

  useEffect(() => {
    const onResize = () => setViewportWidth(window.innerWidth)
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  const fetchDashboardData = async () => {
    setLoadingStats(true)
    setAiInsightsError(false)
    try {
      const [chartRes, goalRes] = await Promise.all([
        api.get(`/stats/chart?days=${days}`),
        api.get('/goals'),
      ])

      setChartData(chartRes.data.data || [])
      setTargetHours(chartRes.data.target_hours ?? 8)
      setSummary(
        chartRes.data.summary || {
          total_sessions: 0,
          avg_sleep_hours: 0,
          avg_quality: null,
        }
      )
      if (goalRes.data && goalRes.data.length > 0) {
        setGoal(goalRes.data[0])
      } else {
        setGoal(null)
      }
    } catch (error) {
      console.error('Error fetching dashboard data:', error)
    } finally {
      setLoadingStats(false)
    }

    const loadAiSections = async () => {
      setLoadingCoachReport(true)
      setLoadingAiInsights(true)
      try {
        const [coachRes, patternsRes, predictionRes] = await Promise.allSettled([
          api.get('/coach/report'),
          api.get(`/ai-analysis/patterns?days=${days}`),
          api.get('/ai-analysis/prediction'),
        ])

        if (coachRes.status === 'fulfilled') {
          setCoachReport(coachRes.value.data)
        } else {
          setCoachReport(null)
        }

        if (patternsRes.status === 'fulfilled') {
          setPatternAnalysis(patternsRes.value.data)
        } else {
          setPatternAnalysis(null)
        }

        if (predictionRes.status === 'fulfilled') {
          setSleepPrediction(predictionRes.value.data)
        } else {
          setSleepPrediction(null)
        }

        const aiFailed =
          patternsRes.status === 'rejected' &&
          predictionRes.status === 'rejected'
        setAiInsightsError(aiFailed)
      } catch {
        setCoachReport(null)
        setPatternAnalysis(null)
        setSleepPrediction(null)
        setAiInsightsError(true)
      } finally {
        setLoadingCoachReport(false)
        setLoadingAiInsights(false)
      }
    }

    const scheduleAi =
      typeof requestIdleCallback === 'function'
        ? (cb) => requestIdleCallback(cb, { timeout: 2000 })
        : (cb) => setTimeout(cb, 0)
    scheduleAi(() => {
      loadAiSections()
    })
  }

  fetchDashboardDataRef.current = fetchDashboardData

  useEffect(() => {
    const onSessionsChanged = () => {
      fetchDashboardDataRef.current()
    }
    window.addEventListener(SESSIONS_CHANGED_EVENT, onSessionsChanged)
    return () => window.removeEventListener(SESSIONS_CHANGED_EVENT, onSessionsChanged)
  }, [])

  const chartDataFormatted = chartData.map(item => ({
    date: format(parseISO(item.date), 'dd.MM'),
    hours: item.hours,
    quality: item.quality
  }))
  const hasChartData = chartData.some(
    (item) => item.hours != null && Number(item.hours) > 0
  )

  const avgHours =
    summary.avg_sleep_hours != null
      ? Number(summary.avg_sleep_hours).toFixed(1)
      : '0'
  const chartLineColor = theme === 'dark' ? '#a38bda' : '#4a3c78'
  const lineChartHeight = viewportWidth <= 360 ? 230 : viewportWidth <= 768 ? 280 : viewportWidth <= 1024 ? 320 : 340
  const barChartHeight = viewportWidth <= 360 ? 220 : viewportWidth <= 768 ? 260 : viewportWidth <= 1024 ? 300 : 320
  const showLegend = viewportWidth > 360

  return (
    <div className="container dashboard">
      <div className="page-header">
        <div>
          <h1>{t('overview')}</h1>
          <p>{t('sleepDurationChart')}</p>
        </div>
        <div className="overview-cta">
          <button
            type="button"
            className="btn btn-primary"
            data-testid="add-session-btn"
            onClick={openAddSessionModal}
          >
            {t('addSleep')}
          </button>
          <Link className="btn btn-secondary" to="/reminders">{t('addReminder')}</Link>
        </div>
      </div>

      <div className="stats-grid">
        {loadingStats ? (
          <>
            <div className="stat-card gradient">
              <div className="coach-report-skeleton">
                <div className="skeleton-line skeleton-line-medium" />
                <div className="skeleton-line skeleton-line-long" />
              </div>
            </div>
            <div className="stat-card">
              <div className="coach-report-skeleton">
                <div className="skeleton-line skeleton-line-medium" />
                <div className="skeleton-line skeleton-line-long" />
              </div>
            </div>
            <div className="stat-card">
              <div className="coach-report-skeleton">
                <div className="skeleton-line skeleton-line-medium" />
                <div className="skeleton-line skeleton-line-long" />
              </div>
            </div>
          </>
        ) : (
          <>
            <div className="stat-card gradient">
              <h3>{t('avgSleepDurationKpi')}</h3>
              <div className="value">{avgHours} {t('hours')}</div>
            </div>
            <div className="stat-card">
              <h3>{t('totalSessions')}</h3>
              <div className="value">{summary.total_sessions ?? 0}</div>
            </div>
            <div className="stat-card">
              <h3>{t('avgQuality')}</h3>
              <div className="value">
                {summary.avg_quality != null ? `${Number(summary.avg_quality).toFixed(1)}/5` : 'N/A'}
              </div>
            </div>
          </>
        )}
      </div>

      {goal && (
        <div className="card goal-summary-card">
          <h2>{t('currentGoalLabel')}</h2>
          <p>{goal.min_hours}-{goal.max_hours} {t('hoursPerNight')}</p>
        </div>
      )}

      <div className="card">
        <div className="chart-controls">
          <h2>{t('sleepDurationChart')}</h2>
          <select value={days} onChange={(e) => setDays(parseInt(e.target.value, 10))} className="select-control">
            <option value={7}>{t('days7')}</option>
            <option value={14}>{t('days14')}</option>
            <option value={30}>{t('days30')}</option>
          </select>
        </div>
        {loadingStats ? (
          <div className="coach-report-skeleton dashboard-chart-skeleton">
            <div className="skeleton-line skeleton-line-long" />
            <div className="skeleton-line skeleton-line-long" />
            <div className="skeleton-line skeleton-line-medium" />
          </div>
        ) : hasChartData ? (
          <ResponsiveContainer width="100%" height={lineChartHeight}>
            <AreaChart data={chartDataFormatted}>
              <defs>
                <linearGradient id="dashboardChartGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={chartLineColor} stopOpacity={0.35} />
                  <stop offset="100%" stopColor={chartLineColor} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              {showLegend && <Legend />}
              <ReferenceLine y={targetHours} stroke="var(--goal-line)" strokeDasharray="5 5" label={{ value: `${t('goalLineLabel')} (${targetHours}h)`, position: 'right' }} />
              <Area
                type="monotone"
                dataKey="hours"
                stroke={chartLineColor}
                strokeWidth={3}
                strokeOpacity={1}
                fill="url(#dashboardChartGradient)"
                fillOpacity={1}
                dot={false}
                activeDot={{ r: 4 }}
                connectNulls
                name={t('hoursLabel')}
              />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div className="empty-state-with-action">
            <p className="empty-state">{t('noData')}</p>
            <button type="button" className="btn btn-primary" onClick={openAddSessionModal}>
              {t('addNewSession')}
            </button>
          </div>
        )}
      </div>

      <div className="card">
        <h2>{t('histogram')}</h2>
        {loadingStats ? (
          <div className="coach-report-skeleton dashboard-chart-skeleton">
            <div className="skeleton-line skeleton-line-long" />
            <div className="skeleton-line skeleton-line-long" />
          </div>
        ) : hasChartData ? (
          <ResponsiveContainer width="100%" height={barChartHeight}>
            <BarChart data={chartDataFormatted.filter((item) => item.quality != null)}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis domain={[0, 5]} />
              <Tooltip />
              {showLegend && <Legend />}
              <Bar dataKey="quality" fill="var(--chart-bar)" name={t('quality')} />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="empty-state-with-action">
            <p className="empty-state">{t('noData')}</p>
            <button type="button" className="btn btn-secondary" onClick={openAddSessionModal}>
              {t('addSleep')}
            </button>
          </div>
        )}
      </div>

      <div className="card">
        {loadingCoachReport ? (
          <>
            <h2>{t('coachReport')}</h2>
            <div className="coach-report-skeleton">
              <div className="skeleton-line skeleton-line-long" />
              <div className="skeleton-line" />
              <div className="skeleton-line skeleton-line-medium" />
            </div>
          </>
        ) : (
          coachReport && (
            <div className="coach-report">
              {coachReport.report &&
              coachReport.report_summary &&
              coachReport.report.trim() !== coachReport.report_summary.trim() ? (
                <AiExpandableBlock
                  panelHeader={<h2>{t('coachReport')}</h2>}
                  summary={coachReport.report_summary}
                  expandable
                >
                  <p>{coachReport.report}</p>
                </AiExpandableBlock>
              ) : (
                <>
                  <h2>{t('coachReport')}</h2>
                  <p>{coachReport.report}</p>
                </>
              )}
              {coachReport.goal_range && (
                <p className="goal-info">
                  {t('yourGoal')}: {coachReport.goal_range[0]}-{coachReport.goal_range[1]} {t('hoursPerNight')}
                </p>
              )}
            </div>
          )
        )}
      </div>

      <div className="ai-insights-grid">
        <div className="card">
          {loadingAiInsights ? (
            <>
              <h2>{t('aiPatternAnalysis')}</h2>
              <div className="coach-report-skeleton">
                <div className="skeleton-line skeleton-line-long" />
                <div className="skeleton-line" />
                <div className="skeleton-line skeleton-line-medium" />
              </div>
            </>
          ) : aiInsightsError || !patternAnalysis ? (
            <>
              <h2>{t('aiPatternAnalysis')}</h2>
              <p className="ai-status ai-status-warning">{t('aiDataUnavailable')}</p>
            </>
          ) : (
            <div className="ai-analysis">
              {patternAnalysis.ai_status === 'insufficient_data' && (
                <>
                  <h2>{t('aiPatternAnalysis')}</h2>
                  <p className="ai-status">{t('aiNeedMoreData')}</p>
                </>
              )}
              {(patternAnalysis.summary || patternAnalysis.insights) && patternAnalysis.ai_status !== 'insufficient_data' && (() => {
                const short = (patternAnalysis.summary || patternAnalysis.insights || '').trim()
                const hasDetail = Boolean(
                  patternAnalysis.trends ||
                  (patternAnalysis.patterns && patternAnalysis.patterns.length) ||
                  (patternAnalysis.recommendations && patternAnalysis.recommendations.length) ||
                  (patternAnalysis.insights &&
                    patternAnalysis.summary &&
                    patternAnalysis.insights.trim() !== patternAnalysis.summary.trim())
                )
                const detail = (
                  <>
                    {patternAnalysis.trends && (
                      <p><strong>{t('aiTrends')}:</strong> {patternAnalysis.trends}</p>
                    )}
                    {patternAnalysis.insights && <p>{patternAnalysis.insights}</p>}
                    {Array.isArray(patternAnalysis.patterns) && patternAnalysis.patterns.length > 0 && (
                      <ul>
                        {patternAnalysis.patterns.map((pattern, idx) => (
                          <li key={idx}>{pattern}</li>
                        ))}
                      </ul>
                    )}
                    {Array.isArray(patternAnalysis.recommendations) && patternAnalysis.recommendations.length > 0 && (
                      <>
                        <h3>{t('todayActions')}</h3>
                        <ul>
                          {patternAnalysis.recommendations.map((recommendation, idx) => (
                            <li key={idx}>{recommendation}</li>
                          ))}
                        </ul>
                      </>
                    )}
                  </>
                )
                const fallbackNotice =
                  patternAnalysis.ai_status === 'fallback' ? (
                    <p className="ai-status ai-status-warning">{t('aiFallbackNotice')}</p>
                  ) : null
                return hasDetail ? (
                  <AiExpandableBlock
                    panelHeader={<h2>{t('aiPatternAnalysis')}</h2>}
                    beforeBody={fallbackNotice}
                    summary={short}
                    expandable
                  >
                    {detail}
                  </AiExpandableBlock>
                ) : (
                  <>
                    <h2>{t('aiPatternAnalysis')}</h2>
                    {fallbackNotice}
                    <div className="ai-expandable-body">{short}</div>
                  </>
                )
              })()}
            </div>
          )}
        </div>

        <div className="card">
          {loadingAiInsights ? (
            <>
              <h2>{t('aiTonightPrediction')}</h2>
              <div className="coach-report-skeleton">
                <div className="skeleton-line skeleton-line-long" />
                <div className="skeleton-line" />
                <div className="skeleton-line skeleton-line-medium" />
              </div>
            </>
          ) : aiInsightsError || !sleepPrediction ? (
            <>
              <h2>{t('aiTonightPrediction')}</h2>
              <p className="ai-status ai-status-warning">{t('aiDataUnavailable')}</p>
            </>
          ) : (
            <div className="ai-analysis">
              {sleepPrediction.ai_status === 'insufficient_data' && !sleepPrediction.prediction && (
                <>
                  <h2>{t('aiTonightPrediction')}</h2>
                  <p className="ai-status">{sleepPrediction.message || t('aiNeedMoreData')}</p>
                </>
              )}
              {sleepPrediction.prediction ? (
                (() => {
                  const pred = sleepPrediction.prediction
                  const short = (pred.summary || pred.reasoning || '').trim()
                  const hasDetail = Boolean(
                    (pred.reasoning &&
                      pred.summary &&
                      pred.reasoning.trim() !== pred.summary.trim()) ||
                    (sleepPrediction.recommendations && sleepPrediction.recommendations.length > 0)
                  )
                  const detail = (
                    <>
                      {pred.reasoning && <p>{pred.reasoning}</p>}
                      {Array.isArray(sleepPrediction.recommendations) && sleepPrediction.recommendations.length > 0 && (
                        <>
                          <h3>{t('todayActions')}</h3>
                          <ul>
                            {sleepPrediction.recommendations.map((recommendation, idx) => (
                              <li key={idx}>{recommendation}</li>
                            ))}
                          </ul>
                        </>
                      )}
                    </>
                  )
                  const kpis = (
                    <div className="prediction-kpis">
                      <p><strong>{t('predictedQuality')}:</strong> {pred.quality ?? 'N/A'}/5</p>
                      <p><strong>{t('predictedHours')}:</strong> {pred.hours ?? 'N/A'} {t('hours')}</p>
                      <p><strong>{t('confidence')}:</strong> {pred.confidence || 'medium'}</p>
                    </div>
                  )
                  const fallbackNotice =
                    sleepPrediction.ai_status === 'fallback' ? (
                      <p className="ai-status ai-status-warning">{t('aiFallbackNotice')}</p>
                    ) : null
                  if (hasDetail && short) {
                    return (
                      <AiExpandableBlock
                        panelHeader={<h2>{t('aiTonightPrediction')}</h2>}
                        beforeBody={
                          <>
                            {fallbackNotice}
                            {kpis}
                          </>
                        }
                        summary={short}
                        expandable
                      >
                        {detail}
                      </AiExpandableBlock>
                    )
                  }
                  return (
                    <>
                      <h2>{t('aiTonightPrediction')}</h2>
                      {fallbackNotice}
                      {kpis}
                      {short ? <div className="ai-expandable-body">{short}</div> : null}
                      {hasDetail ? detail : null}
                    </>
                  )
                })()
              ) : sleepPrediction.ai_status !== 'insufficient_data' ? (
                <>
                  <h2>{t('aiTonightPrediction')}</h2>
                  <p className="ai-status">{sleepPrediction.message || t('aiDataUnavailable')}</p>
                </>
              ) : null}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default Dashboard
