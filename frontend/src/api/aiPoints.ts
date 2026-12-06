import http from './http'
import type { AIPointsResponse, PageParams } from '@/types'

export const aiPointsApi = {
  list: (params: PageParams) =>
    http.get<AIPointsResponse>('/ai-points', { params }),
}
