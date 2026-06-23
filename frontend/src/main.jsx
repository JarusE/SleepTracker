import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'

const initialTheme = window.localStorage.getItem('sleeptracker-theme') || 'light'
document.documentElement.setAttribute('data-theme', initialTheme)

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
