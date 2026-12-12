import { ArrowRight, BarChart3, BookCheck, Code2, Play, ShieldCheck, Sparkles, Upload } from 'lucide-react'

const JOURNEY_STEPS = [
  {
    icon: Upload,
    title: 'Upload Learning Material',
    desc: 'Add lecture notes, PDFs, or lab manuals. CodeTrace extracts the concepts and context behind your course.',
  },
  {
    icon: Code2,
    title: 'Understand Your Code',
    desc: 'Submit your own code and inspect line-level behaviour, including execution state step by step.',
  },
  {
    icon: Sparkles,
    title: 'Practice Socratic Viva',
    desc: 'Answer questions about your own code and get hints, feedback, and citations grounded in your material.',
  },
  {
    icon: BarChart3,
    title: 'Measure Your Understanding',
    desc: 'Track MASTERED, PARTIAL, and MISCONCEPTION results, spot weak concepts, and improve through practice.',
  },
]

const PILLARS = [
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

export default function LandingPage({ onNavigate, activeSessionId = null }) {
  return (
    <div className="mx-auto max-w-6xl space-y-14 px-4 py-12 sm:px-6 lg:py-16">
      <section className="grid grid-cols-1 items-center gap-10 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-7">
          <div className="inline-flex items-center gap-2 rounded-full border border-teal-500/30 bg-teal-500/10 px-3 py-1 text-xs font-medium text-teal-300">
            <ShieldCheck className="h-3.5 w-3.5" /> Source-Grounded Socratic Viva Engine
          </div>
          <h1 className="text-4xl font-bold leading-tight tracking-tight text-slate-100 sm:text-5xl">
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
              className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-teal-950/50 transition hover:bg-teal-500"
            >
              Start Viva Session <ArrowRight className="h-4 w-4" />
            </button>
            {activeSessionId ? (
              <button
                onClick={() => onNavigate('workspace')}
                className="inline-flex items-center gap-2 rounded-xl border border-charcoal-700 bg-charcoal-900 px-5 py-3 text-sm font-semibold text-slate-200 transition hover:border-teal-500/40 hover:text-teal-300"
              >
                <Code2 className="h-4 w-4 text-teal-400" /> Continue Last Session
              </button>
            ) : null}
            <button
              onClick={() => onNavigate('replay')}
              className="inline-flex items-center gap-2 rounded-xl border border-charcoal-700 bg-charcoal-900 px-5 py-3 text-sm font-semibold text-slate-200 transition hover:border-sky-500/40 hover:text-sky-300"
            >
              <Play className="h-4 w-4 text-sky-400" /> Try Execution Replay
            </button>
            <button
              onClick={() => onNavigate('dashboard')}
              className="inline-flex items-center gap-2 rounded-xl border border-transparent px-4 py-3 text-sm font-medium text-slate-400 transition hover:text-slate-100"
            >
              View Mastery Dashboard
            </button>
          </div>
        </div>

        {/* CodeTrace Learning Overview — replaces the previous static demo card */}
        <div className="lg:col-span-5">
          <div className="rounded-2xl border border-charcoal-700 bg-charcoal-900 p-5 shadow-2xl">
            <div className="border-b border-charcoal-700 pb-3">
              <h2 className="text-sm font-semibold text-slate-100">CodeTrace Learning Overview</h2>
              <p className="mt-1 text-xs text-slate-400">
                From your own notes and code to proven understanding.
              </p>
            </div>

            <ol className="mt-3">
              {JOURNEY_STEPS.map(({ icon: Icon, title, desc }, index) => (
                <li
                  key={title}
                  className="group flex gap-3 rounded-xl px-2 py-2 transition hover:bg-charcoal-850/70"
                >
                  <div className="flex flex-col items-center">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-teal-500/30 bg-teal-500/10 text-teal-300 transition group-hover:border-teal-400/60 group-hover:bg-teal-500/15">
                      <Icon className="h-4 w-4" />
                    </div>
                    {index < JOURNEY_STEPS.length - 1 ? (
                      <div className="mt-1 w-px flex-1 bg-gradient-to-b from-teal-500/40 to-charcoal-700" />
                    ) : null}
                  </div>
                  <div className="min-w-0 pb-2">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.14em] text-teal-400/80">
                      Step {index + 1}
                    </div>
                    <div className="text-sm font-semibold text-slate-100">{title}</div>
                    <p className="mt-0.5 text-xs leading-relaxed text-slate-400">{desc}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {PILLARS.map(({ icon: Icon, title, desc }) => (
          <div
            key={title}
            className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-5 space-y-2.5 transition hover:-translate-y-0.5 hover:border-teal-500/40"
          >
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-teal-500/30 bg-teal-500/10 text-teal-400">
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
