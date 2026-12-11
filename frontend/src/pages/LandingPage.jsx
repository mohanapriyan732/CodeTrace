import { ArrowRight, BookCheck, Code2, Cpu, Play, ShieldCheck, Sparkles } from 'lucide-react'

export default function LandingPage({ onNavigate }) {
  const pillars = [
    {
      icon: BookCheck,
      title: 'Source-Grounded Citations',
      desc: 'Every question and feedback card cites real page numbers from your uploaded PDF lecture notes—never fabricated.',
    },
    {
      icon: Code2,
      title: 'Line-Specific Vivas',
      desc: 'Targets actual numbered lines in Monaco Editor and tests runtime invariants, boundary checks, and edge cases.',
    },
    {
      icon: Sparkles,
      title: 'Socratic Hints, Zero Spoilers',
      desc: 'Grades reasoning as MASTERED (+25), PARTIAL (+5), or MISCONCEPTION (-15) and guides without leaking solution code.',
    },
    {
      icon: Play,
      title: 'Execution Replay',
      desc: 'Predict variable values before revealing transitions to lock in mental models of loops, pointers, and state.',
    },
  ]

  return (
    <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-16 space-y-16">
      <section className="grid grid-cols-1 items-center gap-10 lg:grid-cols-12">
        <div className="lg:col-span-7 space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-teal-500/30 bg-teal-500/10 px-3 py-1 text-xs font-medium text-teal-300">
            <ShieldCheck className="h-3.5 w-3.5" /> Source-Grounded Socratic Viva Engine
          </div>
          <h1 className="text-4xl font-bold tracking-tight text-slate-100 sm:text-5xl leading-tight">
            Your code can pass.{' '}
            <span className="bg-gradient-to-r from-teal-400 to-sky-400 bg-clip-text text-transparent">
              Can you explain it?
            </span>
          </h1>
          <p className="max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
            CodeTrace pairs your lecture notes with your submitted code to run an adaptive, line-grounded viva in English or தமிழ்—catching misconceptions early and tracking real concept mastery.
          </p>
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              onClick={() => onNavigate('setup')}
              className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-3 text-sm font-semibold text-white hover:bg-teal-500 transition shadow-lg shadow-teal-950/50"
            >
              Start Viva Session <ArrowRight className="h-4 w-4" />
            </button>
            <button
              onClick={() => onNavigate('replay')}
              className="inline-flex items-center gap-2 rounded-xl border border-charcoal-700 bg-charcoal-900 px-5 py-3 text-sm font-semibold text-slate-200 hover:border-sky-500/40 hover:text-sky-300 transition"
            >
              <Play className="h-4 w-4 text-sky-400" /> Try Execution Replay
            </button>
            <button
              onClick={() => onNavigate('dashboard')}
              className="inline-flex items-center gap-2 rounded-xl border border-transparent px-4 py-3 text-sm font-medium text-slate-400 hover:text-slate-100 transition"
            >
              View Mastery Dashboard
            </button>
          </div>
        </div>

        <div className="lg:col-span-5">
          <div className="rounded-2xl border border-charcoal-700 bg-charcoal-900 p-5 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-charcoal-700 pb-3">
              <div className="flex items-center gap-2 text-xs font-mono text-slate-400">
                <Cpu className="h-4 w-4 text-teal-400" /> binary_search.py · Line 9
              </div>
              <span className="rounded-full bg-amber-500/15 border border-amber-500/40 px-2 py-0.5 text-[11px] text-amber-300">
                Viva Target
              </span>
            </div>
            <pre className="rounded-xl bg-charcoal-950 p-3.5 font-mono text-xs text-slate-300 border border-charcoal-800 overflow-x-auto">
{` 7:     if arr[mid] == target: return mid
 8:     elif arr[mid] < target:
>9:         low = mid + 1
10:     else: high = mid - 1`}
            </pre>
            <div className="rounded-xl border border-teal-500/30 bg-teal-500/5 p-3.5 text-xs text-slate-200 space-y-1.5">
              <div className="font-semibold text-teal-300">Socratic Viva Prompt</div>
              <p>“Why does line 9 assign low = mid + 1 instead of low = mid? What happens when low == high?”</p>
              <div className="text-[11px] font-mono text-sky-400 pt-1">
                Verified Grounding: dsa_notes.pdf · p.2
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {pillars.map(({ icon: Icon, title, desc }) => (
          <div
            key={title}
            className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-5 space-y-2.5 hover:border-teal-500/40 transition"
          >
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-teal-500/10 text-teal-400 border border-teal-500/30">
              <Icon className="h-4 w-4" />
            </div>
            <h3 className="text-sm font-semibold text-slate-100">{title}</h3>
            <p className="text-xs leading-relaxed text-slate-400">{desc}</p>
          </div>
        ))}
      </section>
    </div>
  )
}
