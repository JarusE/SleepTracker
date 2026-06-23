const TOKEN_KEY = 'sleep_tracker_token'
const storage = window.sessionStorage

export const getToken = () => {
  return storage.getItem(TOKEN_KEY)
}

export const setToken = (token) => {
  storage.setItem(TOKEN_KEY, token)
}

export const removeToken = () => {
  storage.removeItem(TOKEN_KEY)
}

export const getAuthHeaders = () => {
  const token = getToken()
  return {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  }
}
