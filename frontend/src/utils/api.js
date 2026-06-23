import axios from 'axios'
import { getToken, removeToken } from './auth'

const envBase = import.meta.env.VITE_API_BASE_URL
const API_BASE_URL =
  envBase !== undefined && envBase !== null && String(envBase).trim() !== ''
    ? String(envBase).trim()
    : '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  allowAbsoluteUrls: false,
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.request.use(
  (config) => {
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      removeToken()
      window.dispatchEvent(new CustomEvent('auth:unauthorized'))
    }
    return Promise.reject(error)
  }
)

export default api
