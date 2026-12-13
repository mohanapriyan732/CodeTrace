import { describe, expect, it } from 'vitest'
import { STORAGE_KEY, normalizePath, pathForRoute, routeFromPath } from './routing'

describe('session compatibility', () => {
  it('keeps the legacy storage key so existing sessions survive the rebrand', () => {
    expect(STORAGE_KEY).toBe('codetrace_active_session')
  })
})

describe('routeFromPath', () => {
  it('always resolves the root path to the landing page', () => {
    expect(routeFromPath('/')).toEqual({ route: 'landing', sessionId: null })
    expect(routeFromPath('')).toEqual({ route: 'landing', sessionId: null })
  })

  it('resolves static routes', () => {
    expect(routeFromPath('/dashboard')).toEqual({ route: 'dashboard', sessionId: null })
    expect(routeFromPath('/setup')).toEqual({ route: 'setup', sessionId: null })
    expect(routeFromPath('/replay')).toEqual({ route: 'replay', sessionId: null })
    expect(routeFromPath('/study')).toEqual({ route: 'study', sessionId: null })
  })

  it('resolves an explicit study route with its session id', () => {
    expect(routeFromPath('/study/abc123')).toEqual({ route: 'study', sessionId: 'abc123' })
    expect(routeFromPath('/study/abc123/')).toEqual({ route: 'study', sessionId: 'abc123' })
  })

  it('resolves an explicit workspace route with its session id', () => {
    expect(routeFromPath('/workspace/ee6cd1c2-aa4')).toEqual({
      route: 'workspace',
      sessionId: 'ee6cd1c2-aa4',
    })
    expect(routeFromPath('/workspace/ee6cd1c2-aa4/')).toEqual({
      route: 'workspace',
      sessionId: 'ee6cd1c2-aa4',
    })
  })

  it('does not treat a bare /workspace path as a session route', () => {
    expect(routeFromPath('/workspace')).toEqual({ route: 'landing', sessionId: null })
  })

  it('falls back to landing for unknown paths', () => {
    expect(routeFromPath('/unknown/deep/path')).toEqual({ route: 'landing', sessionId: null })
  })
})

describe('pathForRoute', () => {
  it('builds stable paths for every route', () => {
    expect(pathForRoute('landing')).toBe('/')
    expect(pathForRoute('dashboard')).toBe('/dashboard')
    expect(pathForRoute('setup')).toBe('/setup')
    expect(pathForRoute('replay')).toBe('/replay')
    expect(pathForRoute('workspace', 'sess-1')).toBe('/workspace/sess-1')
    expect(pathForRoute('study')).toBe('/study')
    expect(pathForRoute('study', 'sess-1')).toBe('/study/sess-1')
  })

  it('round-trips through routeFromPath', () => {
    expect(routeFromPath(pathForRoute('workspace', 'sess-1'))).toEqual({
      route: 'workspace',
      sessionId: 'sess-1',
    })
    expect(routeFromPath(pathForRoute('study', 'sess-1'))).toEqual({
      route: 'study',
      sessionId: 'sess-1',
    })
  })
})

describe('normalizePath', () => {
  it('removes trailing slashes but keeps the root slash', () => {
    expect(normalizePath('/dashboard/')).toBe('/dashboard')
    expect(normalizePath('/')).toBe('/')
    expect(normalizePath('///')).toBe('/')
  })
})
