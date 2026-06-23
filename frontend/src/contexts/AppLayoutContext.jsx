import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react'
import api from '../utils/api'
import { getToken } from '../utils/auth'

const AppLayoutContext = createContext(null)

export function AppLayoutProvider({ children, isAuthenticated, seedMe }) {
  const [isAdmin, setIsAdmin] = useState(false)
  const [telegramLinked, setTelegramLinked] = useState(false)
  const [telegramModalOpen, setTelegramModalOpen] = useState(false)
  const [sessionModalOpen, setSessionModalOpen] = useState(false)

  const loadMe = useCallback(async () => {
    const token = getToken()
    if (!token) return
    const { data } = await api.get('/users/me')
    setIsAdmin(Boolean(data.is_admin))
    setTelegramLinked(Boolean(data.telegram_linked))
  }, [])

  const refreshMe = useCallback(async () => {
    const token = getToken()
    if (!token) return
    try {
      await loadMe()
    } catch {
      setIsAdmin(false)
      setTelegramLinked(false)
    }
  }, [loadMe])

  useEffect(() => {
    if (!isAuthenticated) {
      setIsAdmin(false)
      setTelegramLinked(false)
      setTelegramModalOpen(false)
      setSessionModalOpen(false)
      return
    }

    if (seedMe) {
      setIsAdmin(Boolean(seedMe.is_admin))
      setTelegramLinked(Boolean(seedMe.telegram_linked))
    }

    let cancelled = false
    loadMe().catch(() => {
      if (!cancelled && !seedMe) {
        setIsAdmin(false)
        setTelegramLinked(false)
      }
    })

    return () => {
      cancelled = true
    }
  }, [isAuthenticated, loadMe, seedMe])

  const value = useMemo(
    () => ({
      isAdmin,
      telegramLinked,
      refreshMe,
      telegramModalOpen,
      openTelegramModal: () => setTelegramModalOpen(true),
      closeTelegramModal: () => setTelegramModalOpen(false),
      sessionModalOpen,
      openAddSessionModal: () => setSessionModalOpen(true),
      closeAddSessionModal: () => setSessionModalOpen(false),
    }),
    [isAdmin, telegramLinked, refreshMe, telegramModalOpen, sessionModalOpen]
  )

  return (
    <AppLayoutContext.Provider value={value}>{children}</AppLayoutContext.Provider>
  )
}

export function useAppLayout() {
  const ctx = useContext(AppLayoutContext)
  if (!ctx) {
    throw new Error('useAppLayout must be used within AppLayoutProvider')
  }
  return ctx
}

export function useAppLayoutOptional() {
  return useContext(AppLayoutContext)
}
