import React, { createContext, useContext, useState, useEffect } from 'react'
import api from '../utils/api'
import { getToken } from '../utils/auth'
import { getTranslation, getCurrentLanguage, setLanguage as setLangStorage } from '../utils/i18n'

const LanguageContext = createContext()

export const useLanguage = () => {
  const context = useContext(LanguageContext)
  if (!context) {
    throw new Error('useLanguage must be used within LanguageProvider')
  }
  return context
}

export const LanguageProvider = ({ children }) => {
  const [language, setLanguageState] = useState(getCurrentLanguage())
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchUserLanguage()
  }, [])

  const fetchUserLanguage = async () => {
    try {
      const token = getToken()
      if (!token) throw new Error('No token')

      const response = await api.get('/language/current')
      const lang = response.data.language || 'uk'
      setLanguageState(lang)
      setLangStorage(lang)
    } catch (err) {
      const storedLang = getCurrentLanguage()
      setLanguageState(storedLang)
    } finally {
      setLoading(false)
    }
  }

  const changeLanguage = async (lang) => {
    try {
      await api.put('/language/current', { language: lang })
      setLanguageState(lang)
      setLangStorage(lang)
      return true
    } catch (err) {
      setLanguageState(lang)
      setLangStorage(lang)
      return false
    }
  }

  const t = (key) => getTranslation(key, language)

  return (
    <LanguageContext.Provider value={{ language, changeLanguage, t, loading }}>
      {children}
    </LanguageContext.Provider>
  )
}
