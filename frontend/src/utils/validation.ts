import type { AnswerValue, PublicNormalQuestion } from '@/types'

export function byteLength(text: string): number {
  return new TextEncoder().encode(text).length
}

export function validateDraftForPublish(
  draft: any,
  maxHtmlSize = 1024 * 1024,
): string[] {
  const errors: string[] = []
  if (!String(draft.title || '').trim()) errors.push('标题不能为空')

  if (draft.type === 'webpage') {
    const html = draft.htmlContent ?? draft.html_content ?? ''
    if (!String(html).trim()) errors.push('网页内容不能为空')
    if (byteLength(String(html)) > maxHtmlSize) {
      errors.push('网页内容超过大小限制')
    }
    return errors
  }

  const questions = draft.questions || []
  if (questions.length === 0) errors.push('至少需要一道题')

  questions.forEach((q: any, i: number) => {
    const no = i + 1
    if (!String(q.title || '').trim()) errors.push(`题目 ${no} 的题干不能为空`)
    if (q.type === 'single_choice' || q.type === 'multiple_choice') {
      const options = q.options || []
      if (options.length < 2) errors.push(`题目 ${no} 至少需要 2 个选项`)
      const labels = options.map((o: any) => String(o.label || '').trim())
      if (labels.some((x: string) => !x)) {
        errors.push(`题目 ${no} 存在空选项`)
      }
      if (new Set(labels).size !== labels.length) {
        errors.push(`题目 ${no} 存在重复选项`)
      }
    }
    if (q.type === 'rating') {
      const max = Number(q.settings?.max ?? 5)
      if (max < 2 || max > 10) {
        errors.push(`题目 ${no} 的评分上限需在 2–10`)
      }
    }
  })

  return errors
}

export function validateAnswer(
  question: PublicNormalQuestion,
  value: AnswerValue | undefined,
): string | null {
  if (question.type === 'single_choice') {
    if (!value?.option_ids?.length) {
      return question.required ? '请选择一项' : null
    }
    if (value.option_ids.length !== 1) return '单选题只能选择一项'
    return null
  }

  if (question.type === 'multiple_choice') {
    const ids = value?.option_ids ?? []
    if (!ids.length) return question.required ? '请至少选择一项' : null
    const min = Number(question.settings?.min_selected ?? 1)
    const max = question.settings?.max_selected as number | null | undefined
    if (ids.length < min) return `至少选择 ${min} 项`
    if (max != null && ids.length > max) return `最多选择 ${max} 项`
    return null
  }

  if (question.type === 'text') {
    const text = String(value?.text_value ?? '').trim()
    if (!text) return question.required ? '请填写内容' : null
    const max = Number(question.settings?.max_length ?? 200)
    if (text.length > max) return `最多 ${max} 个字`
    return null
  }

  if (question.type === 'rating') {
    if (value?.number_value == null) {
      return question.required ? '请选择评分' : null
    }
    const max = Number(question.settings?.max ?? 5)
    if (value.number_value < 1 || value.number_value > max) {
      return '评分超出范围'
    }
    return null
  }

  return null
}

export function hasAnswer(value?: AnswerValue): boolean {
  return Boolean(
    value?.option_ids?.length ||
      value?.text_value?.trim() ||
      value?.number_value != null,
  )
}
