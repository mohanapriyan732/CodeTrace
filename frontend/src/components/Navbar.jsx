import { useEffect, useRef, useState } from 'react'
import {
  BookOpenCheck,
  Code2,
  LayoutDashboard,
  Menu,
  Play,
  PlusCircle,
  Terminal,
  X,
} from 'lucide-react'
import NoevantaLogo from './NoevantaLogo'
import ThemeToggle from './ThemeToggle'

export default function Navbar({ route, onNavigate, activeSessionId }) {
  const [mobileOpen, setMobileOpen] = useState(false)
  const menuRef = useRef(null)
  const buttonRef = useRef(null)

  const navItems = [
    { id: 'landing', label: 'Home', icon: Terminal },
    { id: 'study', label: 'Study Mode', icon: BookOpenCheck },
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'setup', label: 'New Material', icon: PlusCircle },
    { id: 'replay', label: 'Execution Replay', icon: Play },
  ]

  if (activeSessionId) {
    navItems.splice(2, 0, { id: 'workspace', label: 'Programming Viva', icon: Code2 })
  }

  // A route change always dismisses the mobile panel.
  useEffect(() => {
    setMobileOpen(false)
  }, [route])

  useEffect(() => {
    if (!mobileOpen) return undefined

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setMobileOpen(false)
        buttonRef.current?.focus()
      }
    }
    const handlePointerDown = (event) => {
      if (menuRef.current?.contains(event.target)) return
      if (buttonRef.current?.contains(event.target)) return
      setMobileOpen(false)
    }

    document.addEventListener('keydown', handleKeyDown)
    document.addEventListener('pointerdown', handlePointerDown)
    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      document.removeEventListener('pointerdown', handlePointerDown)
    }
  }, [mobileOpen])

  const navigate = (id) => {
    setMobileOpen(false)
    onNavigate(id)
  }

  return (
    <header className="sticky top-0 z-30 border-b border-charcoal-700 bg-charcoal-900/95 backdrop-blur">
      <div className="relative mx-auto max-w-[1440px] px-4 sm:px-6">
        <div className="flex h-14 items-center justify-between gap-3 lg:h-16">
          <button
            onClick={() => navigate('landing')}
            className="flex min-w-0 shrink-0 items-center gap-2.5 text-left focus:outline-none"
            aria-label="Noevanta home"
          >
            <NoevantaLogo variant="icon" size={34} />
            <span className="truncate text-[15px] font-semibold tracking-[0.12em] text-slate-100 sm:text-[17px]">
              NOEVANTA
            </span>
          </button>

          <div className="flex shrink-0 items-center gap-1.5">
            <nav aria-label="Primary" className="hidden items-center gap-0.5 lg:flex xl:gap-1">
              {navItems.map(({ id, label, icon: Icon }) => {
                const active = route === id
                return (
                  <button
                    key={id}
                    onClick={() => navigate(id)}
                    aria-current={active ? 'page' : undefined}
                    className={`inline-flex items-center gap-1 whitespace-nowrap rounded-md border px-1.5 py-1.5 text-[11px] font-medium transition-all duration-200 hover:-translate-y-px active:translate-y-0 xl:gap-1.5 xl:px-2.5 xl:text-[13px] ${
                      active
                        ? 'border-teal-500/40 bg-teal-500/15 text-teal-300'
                        : 'border-transparent text-slate-300 hover:bg-charcoal-850 hover:text-slate-100'
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5 xl:h-4 xl:w-4" />
                    <span>{label}</span>
                  </button>
                )
              })}
            </nav>

            <ThemeToggle />

            <button
              ref={buttonRef}
              type="button"
              onClick={() => setMobileOpen((open) => !open)}
              aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={mobileOpen}
              aria-controls="mobile-navigation"
              className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-charcoal-700 bg-charcoal-850 text-slate-300 transition-colors duration-200 hover:border-teal-500/40 hover:text-teal-300 lg:hidden"
            >
              {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        <div
          id="mobile-navigation"
          ref={menuRef}
          aria-hidden={!mobileOpen}
          className={`absolute inset-x-0 top-full z-40 overflow-hidden border-b border-charcoal-700 bg-charcoal-900 shadow-2 transition-all duration-200 ease-out lg:hidden ${
            mobileOpen ? 'max-h-[420px] opacity-100' : 'pointer-events-none max-h-0 opacity-0'
          }`}
        >
          <nav aria-label="Mobile" className="space-y-0.5 px-4 py-3 sm:px-6">
            {navItems.map(({ id, label, icon: Icon }) => {
              const active = route === id
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => navigate(id)}
                  tabIndex={mobileOpen ? 0 : -1}
                  aria-current={active ? 'page' : undefined}
                  className={`flex w-full items-center gap-2.5 rounded-md border px-3 py-2.5 text-left text-sm font-medium transition-colors ${
                    active
                      ? 'border-teal-500/40 bg-teal-500/15 text-teal-300'
                      : 'border-transparent text-slate-300 hover:bg-charcoal-850 hover:text-slate-100'
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{label}</span>
                </button>
              )
            })}
          </nav>
        </div>
      </div>
    </header>
  )
}
