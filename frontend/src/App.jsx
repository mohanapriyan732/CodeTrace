import { useEffect, useState } from 'react'
import Navbar from './components/Navbar'
import ExecutionReplay from './components/ExecutionReplay'
import DashboardPage from './pages/DashboardPage'
import LandingPage from './pages/LandingPage'
import SessionSetupPage from './pages/SessionSetupPage'
import WorkspacePage from './pages/WorkspacePage'
import ErrorBoundary from './components/ErrorBoundary'

export default function App() {
  const [activeSessionId, setActiveSessionId] = useState(() => {
    if (typeof window === 'undefined') return null
    return window.localStorage.getItem('codetrace_active_session') || null
  })
  const [route, setRoute] = useState(() =>
    typeof window !== 'undefined' && window.localStorage.getItem('codetrace_active_session')
      ? 'workspace'
      : 'landing',
  )
  useEffect(() => {
    if (typeof window === 'undefined') return
    if (activeSessionId) {
      window.localStorage.setItem('codetrace_active_session', activeSessionId)
    } else {
      window.localStorage.removeItem('codetrace_active_session')
    }
  }, [activeSessionId])

  // Validate persisted session; clear stale IDs that no longer exist on the backend.
  useEffect(() => {
    if (!activeSessionId) return
    let cancelled = false
    ;(async () => {
      try {
        const base = (import.meta.env.VITE_API_BASE_URL || (window.location.protocol + '//' + window.location.hostname + ':8000')).replace(/\/$/, '')
        const res = await fetch(base + '/api/sessions/' + activeSessionId, { credentials: 'include' })
        if (!res.ok && (res.status === 404 || res.status === 401 || res.status === 403)) {
          if (cancelled) return
          window.localStorage.removeItem('codetrace_active_session')
          setActiveSessionId(null)
          setRoute('setup')
        }
      } catch {
        // ignore network errors; workspace will show its own error
      }
    })()
    return () => { cancelled = true }
  }, [])

  const handleOpenSession = (sessionId) => {
    setActiveSessionId(sessionId)
    setRoute('workspace')
  }

  return (
    <div className="min-h-screen bg-charcoal-950 text-slate-100 flex flex-col">
      <Navbar route={route} onNavigate={setRoute} activeSessionId={activeSessionId} />

      <main className="flex-1">
        {route === 'landing' ? <LandingPage onNavigate={setRoute} /> : null}
        {route === 'dashboard' ? (
          <ErrorBoundary>
            <DashboardPage onOpenSession={handleOpenSession} onNavigate={setRoute} />
          </ErrorBoundary>
        ) : null}
        {route === 'setup' ? <SessionSetupPage onSessionReady={handleOpenSession} /> : null}
        {route === 'workspace' && activeSessionId ? (
          <ErrorBoundary>
            <WorkspacePage sessionId={activeSessionId} onOpenReplay={() => setRoute('replay')} />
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
