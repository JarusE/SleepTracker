import React, { useState, useRef, useEffect } from 'react'
import { useLanguage } from '../contexts/LanguageContext'
import api from '../utils/api'
import './LanguageSelector.css'

const UkraineFlag = () => (
  <svg className="flag-icon" viewBox="0 0 32 24" width="24" height="18">
    <rect width="32" height="12" fill="#0057B7" />
    <rect y="12" width="32" height="12" fill="#FFD700" />
  </svg>
)

const UKFlag = () => (
  <svg className="flag-icon" viewBox="0 0 60 30" width="24" height="18">
    <rect width="60" height="30" fill="#012169" />
    <path fill="none" stroke="#fff" strokeWidth="6" d="M0,0 L60,30 M60,0 L0,30" />
    <path fill="none" stroke="#C8102E" strokeWidth="4" d="M0,0 L60,30 M60,0 L0,30" />
    <path fill="none" stroke="#fff" strokeWidth="10" d="M30,0 v30 M0,15 h60" />
    <path fill="none" stroke="#C8102E" strokeWidth="6" d="M30,0 v30 M0,15 h60" />
  </svg>
)

const LANGUAGES = [
  { code: 'uk', label: 'Українська', Flag: UkraineFlag },
  { code: 'en', label: 'English', Flag: UKFlag }
]

function LanguageSelector() {
  const { language, changeLanguage } = useLanguage()
  const [changing, setChanging] = useState(false)
  const [isOpen, setIsOpen] = useState(false)
  const dropdownRef = useRef(null)

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setIsOpen(false)
      }
    }
    document.addEventListener('click', handleClickOutside)
    return () => document.removeEventListener('click', handleClickOutside)
  }, [])

  const handleLanguageChange = async (lang) => {
    if (lang === language) {
      setIsOpen(false)
      return
    }
    setChanging(true)
    await changeLanguage(lang)
    setChanging(false)
    setIsOpen(false)
    window.location.reload()
  }

  const current = LANGUAGES.find(l => l.code === language) || LANGUAGES[0]
  const CurrentFlag = current.Flag

  return (
    <div className={`language-selector ${isOpen ? 'language-open' : ''}`} ref={dropdownRef}>
      <button
        type="button"
        className="language-trigger"
        onClick={() => setIsOpen(!isOpen)}
        disabled={changing}
        aria-label="Мова інтерфейсу"
        aria-expanded={isOpen}
        aria-haspopup="listbox"
        title={current.label}
      >
        <span className="language-flag"><CurrentFlag /></span>
        <span className="language-chevron">▼</span>
      </button>

      {isOpen && (
        <ul
          className="language-dropdown"
          role="listbox"
          aria-label="Вибір мови"
        >
          {LANGUAGES.map(({ code, label, Flag }) => (
            <li key={code} role="option">
              <button
                type="button"
                className={`language-option ${code === language ? 'active' : ''}`}
                onClick={() => handleLanguageChange(code)}
                disabled={changing}
              >
                <span className="language-flag"><Flag /></span>
                <span>{label}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default LanguageSelector
