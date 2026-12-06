import { describe, expect, it } from 'vitest'

import { parseFilename } from './format'
import { byteLength, validateAnswer, validateDraftForPublish } from './validation'

describe('validation utils', () => {
  it('counts utf-8 bytes', () => {
    expect(byteLength('abc')).toBe(3)
    expect(byteLength('中文')).toBe(6)
  })

  it('validates a required single choice', () => {
    const question: any = {
      id: 1,
      type: 'single_choice',
      required: true,
      settings: {},
      options: [{ id: 1, label: 'A' }],
    }
    expect(validateAnswer(question, undefined)).toBe('请选择一项')
    expect(validateAnswer(question, { option_ids: [1] })).toBeNull()
  })

  it('validates multiple choice range', () => {
    const question: any = {
      id: 2,
      type: 'multiple_choice',
      required: true,
      settings: { min_selected: 2, max_selected: 2 },
      options: [
        { id: 1, label: 'A' },
        { id: 2, label: 'B' },
      ],
    }
    expect(validateAnswer(question, { option_ids: [1] })).toBe('至少选择 2 项')
    expect(validateAnswer(question, { option_ids: [1, 2] })).toBeNull()
  })

  it('validates a draft before publish', () => {
    const errors = validateDraftForPublish({
      type: 'normal',
      title: '',
      questions: [],
    })
    expect(errors).toContain('标题不能为空')
    expect(errors).toContain('至少需要一道题')
  })

  it('parses filename headers', () => {
    expect(
      parseFilename(
        "attachment; filename*=UTF-8''%E9%97%AE%E5%8D%B7.csv",
      ),
    ).toBe('问卷.csv')
    expect(parseFilename('attachment; filename="survey.csv"')).toBe(
      'survey.csv',
    )
  })
})
