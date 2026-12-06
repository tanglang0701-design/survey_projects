import { ref } from 'vue'
import { defineStore } from 'pinia'

import { authApi } from '@/api/auth'
import type {
  AuthResponse,
  ChangePasswordPayload,
  LoginPayload,
  RegisterPayload,
  User,
} from '@/types'

const TOKEN_KEY = 'survey_token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const user = ref<User | null>(null)

  function setAuth(response: AuthResponse) {
    token.value = response.access_token
    user.value = response.user
    localStorage.setItem(TOKEN_KEY, response.access_token)
  }

  async function login(payload: LoginPayload) {
    const response = await authApi.login(payload)
    setAuth(response.data)
  }

  async function register(payload: RegisterPayload) {
    const response = await authApi.register(payload)
    setAuth(response.data)
  }

  async function init() {
    if (!token.value) return
    try {
      const response = await authApi.me()
      user.value = response.data
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem(TOKEN_KEY)
  }

  async function changePassword(payload: ChangePasswordPayload) {
    await authApi.changePassword(payload)
    logout()
  }

  return {
    token,
    user,
    login,
    register,
    init,
    logout,
    changePassword,
  }
})
