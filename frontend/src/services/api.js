import axios from 'axios'

export const createApi = (options = {}) => {
  const instance = axios.create({
    baseURL: import.meta.env.VITE_API_URL || '/api/v1',
    headers: {
      'Content-Type': 'application/json',
    },
    ...options,
  })

  const token = localStorage.getItem('token')
  if (token) {
    instance.defaults.headers.common['Authorization'] = `Bearer ${token}`
  }

  return instance
}

const api = createApi()

export default api

