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
})
