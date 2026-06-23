import React, { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { LanguageProvider } from './app/providers/LanguageProvider'
import { ThemeProvider } from './app/providers/ThemeProvider'
import { getTranslation, getCurrentLanguage } from './shared/i18n'
import { AppLayoutProvider, useAppLayout } from './contexts/AppLayoutContext'
import Login from './pages/LoginPage'
import Dashboard from './pages/DashboardPage'
import Sessions from './pages/SessionsPage'
import Reminders from './pages/RemindersPage'
import Goals from './pages/GoalsPage'
import AdminPanel from './pages/AdminPage'
import Navbar from './shared/ui/Navbar'
import TelegramFloatingButton from './shared/ui/TelegramFloatingButton'
import TelegramLinkModal from './components/TelegramLinkModal'
import AddSessionModal from './components/AddSessionModal'
import { getToken, setToken, removeToken } from './shared/auth/token'
import './App.css'

function AuthenticatedAppContent({ onLogout }) {
  const { isAdmin, telegramLinked, openTelegramModal } = useAppLayout()

  return (
    <>
      <Navbar
        onLogout={onLogout}
        isAdmin={isAdmin}
        onOpenTelegramModal={openTelegramModal}
        showTelegramNav={!telegramLinked}
      />
      <main className="app-main">
        <Routes>
          <Route path="/login" element={<Navigate to="/dashboard" replace />} />
          <Route
            path="/dashboard"
            element={<Dashboard />}
          />
          <Route
            path="/sessions"
            element={<Sessions />}
          />
          <Route
            path="/stats"
            element={<Navigate to="/dashboard" replace />}
          />
          <Route
            path="/goals"
            element={<Goals />}
          />
          <Route
            path="/reminders"
            element={<Reminders />}
          />
          <Route
            path="/admin"
            element={
              isAdmin ? (
                <AdminPanel />
              ) : (
                <Navigate to="/dashboard" replace />
              )
            }
          />
          <Route
            path="/"
            element={<Navigate to="/dashboard" replace />}
          />
        </Routes>
      </main>
      <TelegramLinkModal />
      <AddSessionModal />
      <TelegramFloatingButton />
    </>
  )
}

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(!!getToken())
  const [authMe, setAuthMe] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = getToken()
    setIsAuthenticated(!!token)
    setLoading(false)

    const onUnauthorized = () => {
      removeToken()
      setIsAuthenticated(false)
    }
    window.addEventListener('auth:unauthorized', onUnauthorized)
    return () => window.removeEventListener('auth:unauthorized', onUnauthorized)
  }, [])

  const handleLogin = (token, me) => {
    setToken(token)
    setAuthMe(me || null)
    setIsAuthenticated(true)
  }

  const handleLogout = () => {
    removeToken()
    setAuthMe(null)
    setIsAuthenticated(false)
  }

  if (loading) {
    return <div className="loading">{getTranslation('loading', getCurrentLanguage())}</div>
  }

  return (
    <ThemeProvider>
      <LanguageProvider>
        <Router>
          <div className="app">
            {isAuthenticated ? (
              <AppLayoutProvider isAuthenticated seedMe={authMe}>
                <AuthenticatedAppContent onLogout={handleLogout} />
              </AppLayoutProvider>
            ) : (
              <>
                <main className="app-main">
                  <Routes>
                    <Route
                      path="/login"
                      element={<Login onLogin={handleLogin} />}
                    />
                    <Route
                      path="/"
                      element={<Navigate to="/login" replace />}
                    />
                    <Route
                      path="*"
                      element={<Navigate to="/login" replace />}
                    />
                  </Routes>
                </main>
                <TelegramFloatingButton />
              </>
            )}
          </div>
        </Router>
      </LanguageProvider>
    </ThemeProvider>
  )
}

export default App
