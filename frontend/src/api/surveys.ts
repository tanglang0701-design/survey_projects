import http, { ApiError } from './http'
import { parseFilename } from '@/utils/format'
import type {
  Page,
  PageParams,
  StatsResponse,
  SurveyCreatePayload,
  SurveyDetail,
  SurveyListItem,
  SurveyListParams,
  SurveyUpdatePayload,
  TextAnswer,
} from '@/types'

export const surveyApi = {
  list: (params: SurveyListParams) =>
    http.get<Page<SurveyListItem>>('/surveys', { params }),
  create: (data: SurveyCreatePayload) =>
    http.post<SurveyDetail>('/surveys', data),
  detail: (id: number) => http.get<SurveyDetail>(`/surveys/${id}`),
  update: (id: number, data: SurveyUpdatePayload) =>
    http.put<SurveyDetail>(`/surveys/${id}`, data),
  remove: (id: number) => http.delete(`/surveys/${id}`),
  removeAll: () => http.delete<{ deleted: number }>('/surveys'),
  publish: (id: number) => http.post(`/surveys/${id}/publish`),
  close: (id: number) => http.post(`/surveys/${id}/close`),
  stats: (id: number) => http.get<StatsResponse>(`/surveys/${id}/stats`),
  textAnswers: (id: number, qid: number, params: PageParams) =>
    http.get<Page<TextAnswer>>(`/surveys/${id}/questions/${qid}/answers`, {
      params,
    }),
}

export async function downloadSurveyExport(
  surveyId: number,
  format: 'csv' | 'xlsx',
) {
  try {
    const response = await http.get(`/surveys/${surveyId}/export`, {
      params: { format },
      responseType: 'blob',
    })
    const filename =
      parseFilename(response.headers['content-disposition']) ??
      `survey_${surveyId}.${format}`
    const url = URL.createObjectURL(response.data)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = filename
    anchor.click()
    URL.revokeObjectURL(url)
  } catch (error: any) {
    const data = error?.response?.data
    if (data instanceof Blob) {
      const text = await data.text()
      try {
        const json = JSON.parse(text)
        throw new ApiError(
          error.response?.status ?? 0,
          json.detail ?? '导出失败',
        )
      } catch (parseError) {
        if (parseError instanceof ApiError) throw parseError
        throw new ApiError(error.response?.status ?? 0, '导出失败')
      }
    }
    throw error
  }
}
