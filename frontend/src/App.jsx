import { useEffect, useState } from 'react'
import Navbar from './components/Navbar'
import ExecutionReplay from './components/ExecutionReplay'
import DashboardPage from './pages/DashboardPage'
import LandingPage from './pages/LandingPage'
import SessionSetupPage from './pages/SessionSetupPage'
import WorkspacePage from './pages/WorkspacePage'
import { api } from './api/client'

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
  const [accessState, setAccessState] = useState({ checked: false, access_required: false, authenticated: true })
  const [accessCode, setAccessCode] = useState('')
  const [accessError, setAccessError] = useState('')

  useEffect(() => {
    api
      .getDemoAccessStatus()
      .then((status) => setAccessState({ checked: true, ...status }))
      .catch((err) => setAccessState({ checked: true, access_required: true, authenticated: false, error: err.message }))
  }, [])

  useEffect(() => {
    if (typeof window === 'undefined') return
    if (activeSessionId) {
      window.localStorage.setItem('codetrace_active_session', activeSessionId)
    } else {
      window.localStorage.removeItem('codetrace_active_session')
    }
  }, [activeSessionId])

  const submitAccessCode = async (event) => {
    event.preventDefault()
    setAccessError('')
    try {
      const status = await api.submitDemoAccess(accessCode)
      setAccessState({ checked: true, ...status })
    } catch (err) {
      setAccessError(err.message)
    }
  }

  const handleOpenSession = (sessionId) => {
    setActiveSessionId(sessionId)
    setRoute('workspace')
  }

  if (!accessState.checked) {
    return <div className="min-h-screen bg-charcoal-950 text-slate-300 grid place-items-center">Checking demo access...</div>
  }

  if (accessState.access_required && !accessState.authenticated) {
    return (
      <div className="min-h-screen bg-charcoal-950 grid place-items-center px-4 text-slate-100">
        <form onSubmit={submitAccessCode} className="w-full max-w-sm rounded-2xl border border-charcoal-700 bg-charcoal-900 p-6 space-y-4">
          <h1 className="text-xl font-bold">CodeTrace Demo Access</h1>
          <p className="text-sm text-slate-400">Enter the access code provided by the demo operator.</p>
          {accessError ? <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">{accessError}</div> : null}
          <input
            type="password"
            value={accessCode}
            onChange={(event) => setAccessCode(event.target.value)}
            className="w-full rounded-lg border border-charcoal-700 bg-charcoal-950 px-3 py-2 text-sm"
            autoComplete="current-password"
            required
          />
          <button type="submit" className="w-full rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold">
            Enter Demo
          </button>
        </form>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-charcoal-950 text-slate-100 flex flex-col">
      <Navbar route={route} onNavigate={setRoute} activeSessionId={activeSessionId} />

      <main className="flex-1">
        {route === 'landing' ? <LandingPage onNavigate={setRoute} /> : null}
        {route === 'dashboard' ? (
          <DashboardPage onOpenSession={handleOpenSession} onNavigate={setRoute} />
        ) : null}
        {route === 'setup' ? <SessionSetupPage onSessionReady={handleOpenSession} /> : null}
        {route === 'workspace' && activeSessionId ? (
          <WorkspacePage sessionId={activeSessionId} onOpenReplay={() => setRoute('replay')} />
        ) : null}
        {route === 'replay' ? <ExecutionReplay activeSessionId={activeSessionId} /> : null}
      </main>
    </div>
  )
}
