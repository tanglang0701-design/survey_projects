import http from './http'
import type {
  ApiToken,
  ApiTokenCreatePayload,
  ApiTokenCreated,
} from '@/types'

export const tokensApi = {
  list: () => http.get<{ items: ApiToken[] }>('/tokens'),
  create: (payload: ApiTokenCreatePayload) =>
    http.post<ApiTokenCreated>('/tokens', payload),
  revoke: (id: number) => http.delete(`/tokens/${id}`),
}
