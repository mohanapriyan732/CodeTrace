import { useCallback, useEffect, useState } from 'react'
import Navbar from './components/Navbar'
import ExecutionReplay from './components/ExecutionReplay'
import DashboardPage from './pages/DashboardPage'
import LandingPage from './pages/LandingPage'
import SessionSetupPage from './pages/SessionSetupPage'
import StudyPage from './pages/StudyPage'
import WorkspacePage from './pages/WorkspacePage'
import ErrorBoundary from './components/ErrorBoundary'
import { api } from './api/client'
import { STORAGE_KEY, normalizePath, pathForRoute, routeFromPath } from './routing'

function readStoredSessionId() {
  if (typeof window === 'undefined') return null
  return window.localStorage.getItem(STORAGE_KEY) || null
}

function currentLocation() {
  if (typeof window === 'undefined') return { route: 'landing', sessionId: null }
  return routeFromPath(window.location.pathname)
}

export default function App() {
  // The URL is the single source of truth for the active route. The root path
  // always renders the landing page; a stored session is advertised separately
  // so visitors explicitly choose to continue it.
  const [route, setRoute] = useState(() => currentLocation().route)
  const [setupPrefill, setSetupPrefill] = useState(null)
  const [studyIntent, setStudyIntent] = useState(null)
  const [workspaceIntent, setWorkspaceIntent] = useState(null)
  const [activeSessionId, setActiveSessionId] = useState(() => {
    const location = currentLocation()
    if (location.route === 'workspace' || location.route === 'study') return location.sessionId
    return readStoredSessionId()
  })

  useEffect(() => {
    if (typeof window === 'undefined') return
    if (activeSessionId) {
      window.localStorage.setItem(STORAGE_KEY, activeSessionId)
    } else {
      window.localStorage.removeItem(STORAGE_KEY)
    }
  }, [activeSessionId])

  const navigate = useCallback(
    (nextRoute, options = {}) => {
      let targetRoute = nextRoute
      let targetSessionId = options.sessionId || activeSessionId || null

      if ((targetRoute === 'workspace' || targetRoute === 'study') && !targetSessionId) {
        targetRoute = 'setup'
      }

      setRoute(targetRoute)
      setSetupPrefill(targetRoute === 'setup' && options.prefill ? options.prefill : null)
      setStudyIntent(targetRoute === 'study' ? options.studyIntent || null : null)
      setWorkspaceIntent(targetRoute === 'workspace' ? options.workspaceIntent || null : null)
      if (targetRoute === 'workspace' || targetRoute === 'study') {
        setActiveSessionId(targetSessionId)
      }

      const path = pathForRoute(targetRoute, targetSessionId)
      if (typeof window === 'undefined') return
      if (normalizePath(window.location.pathname) !== normalizePath(path)) {
        window.history.pushState({ route: targetRoute }, '', path)
      }
    },
    [activeSessionId],
  )

  // Keep the app in sync with browser back/forward navigation.
  useEffect(() => {
    if (typeof window === 'undefined') return
    const handlePopState = () => {
      const location = routeFromPath(window.location.pathname)
      setRoute(location.route)
      setStudyIntent(null)
      setWorkspaceIntent(null)
      if (location.route === 'workspace' || location.route === 'study') {
        setActiveSessionId(location.sessionId)
      }
    }
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

  // Validate the session that a workspace route points at. Only stale sessions
  // are cleared; a missing or blocked owner cookie falls back to session setup.
  useEffect(() => {
    if ((route !== 'workspace' && route !== 'study') || !activeSessionId) return
    let cancelled = false
    api
      .getSessionDetail(activeSessionId)
      .catch((err) => {
        if (cancelled) return
        if (err?.status === 404 || err?.status === 401 || err?.status === 403) {
          window.localStorage.removeItem(STORAGE_KEY)
          setActiveSessionId(null)
          setRoute('setup')
          window.history.replaceState({ route: 'setup' }, '', '/setup')
        }
      })
    return () => {
      cancelled = true
    }
  }, [route, activeSessionId])

  const handleOpenSession = useCallback(
    (sessionId) => {
      if (!sessionId) return
      navigate('workspace', { sessionId })
    },
    [navigate],
  )

  const handleOpenStudy = useCallback(
    (sessionId) => {
      if (!sessionId) return
      navigate('study', { sessionId })
    },
    [navigate],
  )

  const handleReviewNow = useCallback(
    (review) => {
      if (!review?.session_id) return
      const intent = { reviewId: review.id, concept: review.concept_tag, topicId: review.topic_id }
      if (review.origin === 'viva') {
        navigate('workspace', { sessionId: review.session_id, workspaceIntent: intent })
      } else {
        navigate('study', { sessionId: review.session_id, studyIntent: intent })
      }
    },
    [navigate],
  )

  return (
    <div className="min-h-screen bg-charcoal-950 text-slate-100 flex flex-col">
      <Navbar route={route} onNavigate={navigate} activeSessionId={activeSessionId} />

      <main className="flex-1">
        {route === 'landing' ? (
          <LandingPage onNavigate={navigate} activeSessionId={activeSessionId} />
        ) : null}
        {route === 'dashboard' ? (
          <ErrorBoundary>
            <DashboardPage
              onOpenSession={handleOpenSession}
              onOpenStudy={handleOpenStudy}
              onNavigate={navigate}
              onReviewNow={handleReviewNow}
            />
          </ErrorBoundary>
        ) : null}
        {route === 'setup' || (route === 'study' && !activeSessionId) ? (
          <SessionSetupPage
            onSessionReady={handleOpenSession}
            onStudyReady={handleOpenStudy}
            initialPrefill={setupPrefill}
          />
        ) : null}
        {route === 'workspace' && activeSessionId ? (
          <ErrorBoundary>
            <WorkspacePage
              sessionId={activeSessionId}
              initialIntent={workspaceIntent}
              onOpenReplay={() => navigate('replay')}
            />
          </ErrorBoundary>
        ) : null}
        {route === 'study' && activeSessionId ? (
          <ErrorBoundary>
            <StudyPage
              sessionId={activeSessionId}
              initialIntent={studyIntent}
              onOpenViva={() => navigate('workspace', { sessionId: activeSessionId })}
              onSessionDeleted={() => navigate('landing')}
            />
          </ErrorBoundary>
        ) : null}
        {route === 'replay' ? (
          <ErrorBoundary>
            <ExecutionReplay activeSessionId={activeSessionId} />
          </ErrorBoundary>
        ) : null}
      </main>
    </div>
  )
}
