import http from './http'
import type {
  PublicConfig,
  PublicContent,
  SubmissionPayload,
} from '@/types'

export const publicApi = {
  config: () => http.get<PublicConfig>('/public/config'),
  content: (slug: string) =>
    http.get<PublicContent>(`/public/surveys/${slug}`),
  submit: (slug: string, data: SubmissionPayload) =>
    http.post(`/public/surveys/${slug}/responses`, data),
}
