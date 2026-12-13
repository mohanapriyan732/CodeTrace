import { useCallback, useEffect, useState } from 'react'
import Navbar from './components/Navbar'
import ExecutionReplay from './components/ExecutionReplay'
import DashboardPage from './pages/DashboardPage'
import LandingPage from './pages/LandingPage'
import SessionSetupPage from './pages/SessionSetupPage'
import StudyPage from './pages/StudyPage'
import WorkspacePage from './pages/WorkspacePage'
import ErrorBoundary from './components/ErrorBoundary'
import { STORAGE_KEY, normalizePath, pathForRoute, routeFromPath } from './routing'

const SESSION_NOTICE_KEY = 'noevanta_session_notice_dismissed'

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
  const [showSessionNotice, setShowSessionNotice] = useState(() => {
    if (typeof window === 'undefined') return false
    return window.localStorage.getItem(SESSION_NOTICE_KEY) !== '1'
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

  // Session pages validate the session they load and report 404/401/403 here.
  // Keeping validation in the destination page guarantees exactly one
  // session-detail request per navigation.
  const handleInvalidSession = useCallback(() => {
    if (typeof window !== 'undefined') {
      window.localStorage.removeItem(STORAGE_KEY)
      window.history.replaceState({ route: 'setup' }, '', '/setup')
    }
    setActiveSessionId(null)
    setRoute('setup')
  }, [])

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
              onInvalidSession={handleInvalidSession}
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
              onInvalidSession={handleInvalidSession}
            />
          </ErrorBoundary>
        ) : null}
        {route === 'replay' ? (
          <ErrorBoundary>
            <ExecutionReplay activeSessionId={activeSessionId} />
          </ErrorBoundary>
        ) : null}
      </main>

      {showSessionNotice ? (
        <div role="note" className="border-t border-charcoal-700 bg-charcoal-900/95 px-4 py-3 text-[11px] leading-relaxed text-slate-400 sm:px-6">
          <div className="mx-auto flex max-w-[1440px] items-start justify-between gap-3">
            <div className="space-y-1">
              <p>
                Your study sessions are linked to this browser. Clearing cookies or site data can
                permanently hide earlier sessions. Keep using the same browser and avoid clearing
                site data. Secure account recovery is not available yet.
              </p>
              <p lang="ta">
                உங்கள் படிப்பு அமர்வுகள் இந்த உலாவியுடன் இணைக்கப்பட்டுள்ளன. குக்கீகள் அல்லது தளத்
                தரவை அழித்தால் முந்தைய அமர்வுகள் நிரந்தரமாக மறைந்துவிடும். அதே உலாவியைப்
                பயன்படுத்தி, தளத் தரவை அழிக்க வேண்டாம். பாதுகாப்பான கணக்கு மீட்பு இன்னும்
                கிடைக்கவில்லை.
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                if (typeof window !== 'undefined') window.localStorage.setItem(SESSION_NOTICE_KEY, '1')
                setShowSessionNotice(false)
              }}
              className="shrink-0 rounded-md border border-charcoal-700 px-2 py-1 font-medium text-slate-300 hover:border-teal-500/40 hover:text-teal-300"
            >
              Dismiss / மூடு
            </button>
          </div>
        </div>
      ) : null}
    </div>
  )
}
