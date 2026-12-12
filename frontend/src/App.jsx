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
