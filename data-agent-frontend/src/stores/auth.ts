import { defineStore } from 'pinia'
import type { User } from '@/types'

const TOKEN_KEY = 'da_token'
const REFRESH_KEY = 'da_refresh_token'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    refreshToken: localStorage.getItem(REFRESH_KEY) || '',
    user: JSON.parse(localStorage.getItem('da_user') || 'null') as User | null,
  }),
  getters: {
    isLoggedIn: (s) => !!s.token,
    isAdmin: (s) => s.user?.role === 'admin',
  },
  actions: {
    setToken(access: string, refresh: string) {
      this.token = access
      this.refreshToken = refresh
      localStorage.setItem(TOKEN_KEY, access)
      localStorage.setItem(REFRESH_KEY, refresh)
    },
    setUser(user: User) {
      this.user = user
      localStorage.setItem('da_user', JSON.stringify(user))
    },
    logout() {
      this.token = ''
      this.refreshToken = ''
      this.user = null
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(REFRESH_KEY)
      localStorage.removeItem('da_user')
    },
  },
})
