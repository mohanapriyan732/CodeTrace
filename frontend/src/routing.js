export const STORAGE_KEY = 'codetrace_active_session'

const STATIC_ROUTES = {
  '/': 'landing',
  '/dashboard': 'dashboard',
  '/setup': 'setup',
  '/replay': 'replay',
}

export function normalizePath(pathname) {
  const trimmed = (pathname || '/').replace(/\/+$/, '')
  return trimmed === '' ? '/' : trimmed
}

/**
 * Map a browser pathname to an application route.
 * The root path always resolves to the landing page, even when a session
 * exists in localStorage. A session is only restored when the URL explicitly
 * points at it (`/workspace/<id>`) or the visitor chooses to continue it.
 */
export function routeFromPath(pathname) {
  const path = normalizePath(pathname)
  if (STATIC_ROUTES[path]) return { route: STATIC_ROUTES[path], sessionId: null }

  const workspaceMatch = path.match(/^\/workspace\/([^/]+)$/)
  if (workspaceMatch) {
    let sessionId = workspaceMatch[1]
    try {
      sessionId = decodeURIComponent(sessionId)
    } catch {
      // keep the raw segment if it is not valid percent-encoding
    }
    return { route: 'workspace', sessionId }
  }

  return { route: 'landing', sessionId: null }
}

export function pathForRoute(route, sessionId) {
  if (route === 'workspace' && sessionId) return `/workspace/${encodeURIComponent(sessionId)}`
  if (route === 'dashboard') return '/dashboard'
  if (route === 'setup') return '/setup'
  if (route === 'replay') return '/replay'
  return '/'
}
