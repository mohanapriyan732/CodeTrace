import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from './client'

describe('frontend API client', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('reports structured API errors', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
      headers: new Headers({ 'content-type': 'application/json' }),
      json: async () => ({ detail: 'Code submission changed.' }),
    }))

    await expect(api.generateViva('session-1', {})).rejects.toThrow('Code submission changed.')
  })

  it('sends a material-first study generation payload', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers({ 'content-type': 'application/json' }),
      json: async () => ({ question_id: 'q1' }),
    })
    vi.stubGlobal('fetch', fetchMock)

    await api.generateStudyQuestion('s1', {
      topicId: 't1',
      questionType: 'why',
      difficulty: 'advanced',
      language: 'ta',
    })

    const [url, options] = fetchMock.mock.calls[0]
    expect(url).toContain('/api/sessions/s1/study/generate')
    expect(options.method).toBe('POST')
    expect(JSON.parse(options.body)).toEqual({
      topic_id: 't1',
      concept: null,
      question_type: 'why',
      difficulty: 'advanced',
      language: 'ta',
      focus_weak: false,
      review_id: null,
    })
  })
})
