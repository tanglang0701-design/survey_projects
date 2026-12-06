export type SurveyType = 'normal' | 'webpage'
export type SurveyStatus = 'draft' | 'published' | 'closed'
export type QuestionType =
  | 'single_choice'
  | 'multiple_choice'
  | 'text'
  | 'rating'

export interface User {
  id: number
  username: string
  display_name: string | null
  ai_points_balance: number
}

export interface AIPointTransaction {
  id: number
  points: number
  type: 'grant' | 'consume'
  reason: string
  balance_after: number | null
  created_at: string
}

export interface AIPointsResponse {
  balance: number
  items: AIPointTransaction[]
  total: number
  page: number
  page_size: number
}

export interface ApiToken {
  id: number
  name: string
  token_prefix: string
  expires_at: string | null
  last_used_at: string | null
  revoked_at: string | null
  created_at: string
}

export interface ApiTokenCreated extends ApiToken {
  token: string
}

export interface ApiTokenCreatePayload {
  name: string
  expires_in_days: number | null
}

export interface AuthResponse {
  access_token: string
  token_type: 'bearer'
  expires_in: number
  user: User
}

export interface RegisterPayload {
  username: string
  password: string
  display_name?: string
}

export interface LoginPayload {
  username: string
  password: string
}

export interface ChangePasswordPayload {
  old_password: string
  new_password: string
}

export interface SurveySettings {
  thank_you_text: string
  footer_text: string
}

export interface Option {
  id: number
  label: string
  sort_order: number
}

export interface Question {
  id: number
  type: QuestionType
  title: string
  description: string
  required: boolean
  sort_order: number
  settings: Record<string, any>
  options: Option[]
}

export interface SurveyListItem {
  id: number
  type: SurveyType
  slug: string
  title: string
  status: SurveyStatus
  response_count: number
  view_count: number
  public_url: string
  created_at: string
  closes_at: string | null
}

export interface SurveyDetail {
  id: number
  type: SurveyType
  slug: string
  title: string
  description: string
  status: SurveyStatus
  settings: SurveySettings
  closes_at: string | null
  published_at: string | null
  public_url: string
  view_count: number
  response_count: number
  html_content: string | null
  questions: Question[]
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface PageParams {
  page?: number
  page_size?: number
}

export interface SurveyListParams extends PageParams {
  keyword?: string
  type?: SurveyType
  status?: SurveyStatus
}

export interface QuestionPayload {
  type: QuestionType
  title: string
  description: string
  required: boolean
  settings: Record<string, any>
  options: Array<{ label: string }>
}

export interface SurveyCreatePayload {
  type: SurveyType
  title: string
  description?: string
  closes_at?: string | null
  html_content?: string
}

export interface SurveyUpdatePayload {
  title?: string
  description?: string
  closes_at?: string | null
  settings?: SurveySettings
  questions?: QuestionPayload[]
  html_content?: string
}

export interface PublicNormalQuestion {
  id: number
  type: QuestionType
  title: string
  description: string
  required: boolean
  settings: Record<string, any>
  options: Option[]
}

export interface PublicNormalOpen {
  type: 'normal'
  title: string
  description: string
  status: 'published'
  closes_at: string | null
  settings: SurveySettings
  questions: PublicNormalQuestion[]
}

export interface PublicWebpageOpen {
  type: 'webpage'
  title: string
  description: string
  status: 'published'
  raw_url: string
}

export interface PublicClosed {
  type: SurveyType
  title: string
  description: string
  status: 'closed'
}

export type PublicContent =
  | PublicNormalOpen
  | PublicWebpageOpen
  | PublicClosed

export interface PublicConfig {
  allow_registration: boolean
  max_html_size: number
}

export interface AnswerValue {
  option_ids?: number[]
  text_value?: string
  number_value?: number
}

export interface SubmissionPayload {
  submission_token: string
  duration_seconds: number
  answers: Array<{ question_id: number } & AnswerValue>
}

export interface TextAnswer {
  answer_id: number
  response_id: number
  text_value: string
  submitted_at: string
}

export interface ChoiceStatOption {
  id: number
  label: string
  count: number
  percent: number
}

export interface StatsQuestionBase {
  id: number
  type: QuestionType
  title: string
  answered_count: number
}

export type StatsQuestion =
  | (StatsQuestionBase & {
      type: 'single_choice' | 'multiple_choice'
      options: ChoiceStatOption[]
      note?: string
    })
  | (StatsQuestionBase & { type: 'text'; text_total: number })
  | (StatsQuestionBase & {
      type: 'rating'
      average: number
      distribution: Array<{ value: number; count: number }>
    })

export interface StatsResponse {
  survey: {
    id: number
    type: SurveyType
    title: string
    status: SurveyStatus
    response_count: number
    last_submitted_at: string | null
  }
  questions: StatsQuestion[]
}
