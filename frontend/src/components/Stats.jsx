import React, { useState, useEffect } from 'react'
import { useLanguage } from '../contexts/LanguageContext'
import { useTheme } from '../contexts/ThemeContext'
import api from '../utils/api'
import { format, parseISO } from 'date-fns'
import { AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, ReferenceLine } from 'recharts'
import './Stats.css'

function Stats() {
  const { t } = useLanguage()
  const { theme } = useTheme()
  const [viewportWidth, setViewportWidth] = useState(window.innerWidth)
  const [days, setDays] = useState(7)
  const [chartData, setChartData] = useState([])
  const [loading, setLoading] = useState(true)
  const [targetHours, setTargetHours] = useState(8)

  useEffect(() => {
    fetchChartData()
  }, [days])

  useEffect(() => {
    const onResize = () => setViewportWidth(window.innerWidth)
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  const fetchChartData = async () => {
    try {
      const response = await api.get(`/stats/chart?days=${days}`)
      setChartData(response.data.data || [])
      setTargetHours(response.data.target_hours ?? 8)
    } catch (error) {
      console.error('Error fetching chart data:', error)
    } finally {
      setLoading(false)
    }
  }

  const chartDataFormatted = chartData.map(item => ({
    date: format(parseISO(item.date), 'dd.MM'),
    hours: item.hours,
    quality: item.quality
  }))
  const hasChartData = chartData.some(
    (item) => item.hours != null && Number(item.hours) > 0
  )
  const chartLineColor = theme === 'dark' ? '#a38bda' : '#4a3c78'
  const lineChartHeight = viewportWidth <= 360 ? 230 : viewportWidth <= 768 ? 300 : viewportWidth <= 1024 ? 340 : viewportWidth >= 2560 ? 400 : 400
  const barChartHeight = viewportWidth <= 360 ? 220 : viewportWidth <= 768 ? 290 : viewportWidth <= 1024 ? 330 : viewportWidth >= 2560 ? 390 : 400
  const showLegend = viewportWidth > 360

  if (loading) {
    return <div className="container"><div className="loading">{t('loading')}</div></div>
  }

  return (
    <div className="container stats">
      <div className="page-header">
        <div>
          <h1>{t('statistics')}</h1>
          <p>{t('sleepDurationChart')}</p>
        </div>
      </div>

      <div className="card">
        <div className="chart-controls">
          <h2>{t('sleepDurationChart')}</h2>
          <select value={days} onChange={(e) => setDays(parseInt(e.target.value))} className="select-control">
            <option value={7}>{t('days7')}</option>
            <option value={14}>{t('days14')}</option>
            <option value={30}>{t('days30')}</option>
          </select>
        </div>

        {hasChartData ? (
          <ResponsiveContainer width="100%" height={lineChartHeight}>
            <AreaChart data={chartDataFormatted}>
              <defs>
                <linearGradient id="statsChartGradient" x1="0" y1="0" x2="0" y2="1">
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
                fill="url(#statsChartGradient)"
                fillOpacity={1}
                dot={false}
                activeDot={{ r: 4 }}
                connectNulls
                name={t('hoursLabel')}
              />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <p className="empty-state">{t('noData')}</p>
        )}
      </div>

      <div className="card">
        <h2>{t('histogram')}</h2>
        {hasChartData ? (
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
          <p className="empty-state">{t('noData')}</p>
        )}
      </div>
    </div>
  )
}

export default Stats
