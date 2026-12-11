import { Code2, LayoutDashboard, Play, PlusCircle, Terminal } from 'lucide-react'

export default function Navbar({ route, onNavigate, activeSessionId }) {
  const navItems = [
    { id: 'landing', label: 'Home', icon: Terminal },
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'setup', label: 'New Session', icon: PlusCircle },
    { id: 'replay', label: 'Execution Replay', icon: Play },
  ]

  if (activeSessionId) {
    navItems.splice(3, 0, { id: 'workspace', label: 'Viva Workspace', icon: Code2 })
  }

  return (
    <header className="sticky top-0 z-30 border-b border-charcoal-700/80 bg-charcoal-950/90 backdrop-blur">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between px-4 py-3 sm:px-6">
        <button
          onClick={() => onNavigate('landing')}
          className="flex items-center gap-2.5 text-left focus:outline-none"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-teal-500/40 bg-teal-500/10 text-teal-400">
            <Code2 className="h-5 w-5" />
          </div>
          <div>
            <div className="text-base font-bold tracking-tight text-slate-100">CodeTrace</div>
            <div className="hidden text-[11px] text-slate-400 sm:block">
              Understand → Trace → Explain → Prove
            </div>
          </div>
        </button>

        <nav className="flex flex-wrap items-center gap-1.5 sm:gap-2">
          {navItems.map(({ id, label, icon: Icon }) => {
            const active = route === id
            return (
              <button
                key={id}
                onClick={() => onNavigate(id)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs sm:text-sm font-medium transition ${
                  active
                    ? 'bg-teal-500/15 text-teal-300 border border-teal-500/40'
                    : 'text-slate-300 hover:bg-charcoal-800 hover:text-slate-100 border border-transparent'
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{label}</span>
              </button>
            )
          })}
        </nav>
      </div>
    </header>
  )
}
