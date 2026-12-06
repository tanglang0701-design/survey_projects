import http from './http'
import type {
  AuthResponse,
  ChangePasswordPayload,
  LoginPayload,
  RegisterPayload,
  User,
} from '@/types'

export const authApi = {
  register: (data: RegisterPayload) =>
    http.post<AuthResponse>('/auth/register', data),
  login: (data: LoginPayload) => http.post<AuthResponse>('/auth/login', data),
  me: () => http.get<User>('/auth/me'),
  changePassword: (data: ChangePasswordPayload) =>
    http.post('/auth/change-password', data),
}
