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

  it('includes cookies and JSON payloads for demo access', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers({ 'content-type': 'application/json' }),
      json: async () => ({ authenticated: true }),
    })
    vi.stubGlobal('fetch', fetchMock)

    await expect(api.submitDemoAccess('judge-code')).resolves.toEqual({ authenticated: true })
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/demo/access'),
      expect.objectContaining({
        credentials: 'include',
        method: 'POST',
      }),
    )
  })
})
