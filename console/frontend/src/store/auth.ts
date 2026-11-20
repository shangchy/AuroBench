import { create } from 'zustand'

interface UserInfo {
  id: number
  username: string
  roles: string[]
  permissions: string[]
}

interface AuthState {
  token: string | null
  user: UserInfo | null
  permissions: string[]
  login: (token: string, user: UserInfo) => void
  logout: () => void
  hasPermission: (code: string) => boolean
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: localStorage.getItem('access_token'),
  user: null,
  permissions: [],
  login: (token, user) => {
    localStorage.setItem('access_token', token)
    set({ token, user, permissions: user.permissions })
  },
  logout: () => {
    localStorage.removeItem('access_token')
    set({ token: null, user: null, permissions: [] })
  },
  hasPermission: (code) => get().permissions.includes(code),
}))
