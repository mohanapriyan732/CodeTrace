import { useRef, useState } from 'react'
import { ArrowRight, BarChart3, BookCheck, Code2, Play, ShieldCheck, Sparkles, Upload } from 'lucide-react'
import NoevantaLogo from '../components/NoevantaLogo'

const SAMPLE_TOPICS = [
  {
    label: 'Binary Search (C++ Viva)',
    prefill: {
      subject: 'Data Structures & Algorithms',
      assignment: 'Binary Search',
      programmingLanguage: 'cpp',
    },
  },
  {
    label: 'OS Deadlocks (PDF Notes)',
    prefill: {
      subject: 'Operating Systems',
      assignment: 'OS Deadlocks',
    },
  },
  {
    label: 'தமிழ் இலக்கியம் (Study Mode)',
    prefill: {
      subject: 'தமிழ் இலக்கியம்',
      assignment: 'தமிழ் இலக்கியம்',
      feedbackLanguage: 'ta',
    },
  },
]

const JOURNEY_STEPS = [
  {
    icon: Upload,
    title: 'Upload Any Study Material',
    desc: 'Add a PDF or paste text. Noevanta chunks it page by page and builds a topic map for any subject.',
  },
  {
    icon: BookCheck,
    title: 'Review Your Topic Map',
    desc: 'See the subject, topics, key concepts and page ranges. Correct anything the extractor got wrong.',
  },
  {
    icon: Sparkles,
    title: 'Practise Socratic Questions',
    desc: 'Answer understanding-based questions, get evidence-backed feedback, and repair misconceptions with follow-ups.',
  },
  {
    icon: BarChart3,
    title: 'Measure & Repair Understanding',
    desc: 'Track MASTERED, PARTIAL and MISCONCEPTION results, weak concepts and spaced reviews over time.',
  },
]

const PILLARS = [
  {
    icon: BookCheck,
    title: 'Server-Verified Citations',
    desc: 'Quotes and page numbers are re-checked against your stored material before anything is shown as verified evidence.',
  },
  {
    icon: Code2,
    title: 'Programming Viva',
    desc: 'Line-specific questions about your own code: runtime invariants, boundaries, complexity and edge cases.',
  },
  {
    icon: Sparkles,
    title: 'Repair, Not Just a Score',
    desc: 'MASTERED / PARTIAL / MISCONCEPTION results lead to a targeted repair question, not a dead end.',
  },
  {
    icon: Play,
    title: 'Execution Replay',
    desc: 'Predict variable values before revealing transitions to lock in mental models of loops, pointers and state.',
  },
]

export default function LandingPage({ onNavigate, activeSessionId = null }) {
  const fileInputRef = useRef(null)
  const [dragActive, setDragActive] = useState(false)
  const [uploadError, setUploadError] = useState('')

  const forwardFile = (file) => {
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setUploadError('Only PDF files can be uploaded here. Text and code can be added inside Study Mode.')
      return
    }
    setUploadError('')
    onNavigate('setup', { prefill: { file } })
  }

  const handleDrop = (event) => {
    event.preventDefault()
    setDragActive(false)
    forwardFile(event.dataTransfer.files?.[0])
  }

  return (
    <div className="mx-auto max-w-6xl space-y-10 px-4 pb-12 pt-4 sm:px-6 lg:pb-14 lg:pt-6">
      <section className="relative isolate">
        <div aria-hidden="true" className="nv-hero-grid absolute inset-0 -z-10" />
        <div className="grid grid-cols-1 items-stretch gap-6 lg:grid-cols-12 lg:gap-8">
        <div className="flex flex-col justify-between space-y-4 lg:col-span-7">
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0 space-y-3">
              <div className="nv-enter nv-delay-1 inline-flex items-center gap-2 rounded-full border border-teal-500/30 bg-teal-500/10 px-3 py-1 text-xs font-medium text-teal-300">
                <ShieldCheck className="h-3.5 w-3.5" /> AI for Learning · Grounded Study + Code Viva
              </div>
              <h1 className="nv-enter nv-delay-2 text-4xl font-bold leading-tight tracking-tight text-slate-100 sm:text-5xl">
                Read less.{' '}
                <span className="text-sky-400">Prove what you understand.</span>
              </h1>
            </div>
            <div className="mt-0.5 h-12 w-12 shrink-0 sm:h-14 sm:w-14 lg:h-16 lg:w-16">
              <NoevantaLogo variant="icon" fill interactive className="nv-enter nv-delay-1" />
            </div>
          </div>
          <p className="nv-enter nv-delay-3 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
            Upload study material in any subject. Noevanta maps the topics, asks Socratic questions, verifies every
            citation against your source, and tracks weak concepts in English or தமிழ். Programming Viva adds
            line-specific code questions and Execution Replay.
          </p>
          <div className="nv-enter nv-delay-4 flex flex-wrap items-center gap-3 pt-2">
            <button
              onClick={() => onNavigate('setup')}
              className="group inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-3 text-sm font-semibold text-white shadow-1 transition hover:bg-teal-500"
            >
              Start Learning
              <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" />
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

          {/* Quick start: forwards into the existing setup/upload flow */}
          <div className="nv-enter nv-delay-5 mt-6 rounded-xl border border-charcoal-700 bg-charcoal-900/90 p-5 shadow-1 backdrop-blur-sm lg:mt-8">
            <div className="mb-3 flex items-center justify-between gap-3">
              <h2 className="text-sm font-semibold text-slate-100">Quick start</h2>
              <span className="text-[10px] font-medium uppercase tracking-[0.14em] text-slate-500">
                Study or viva
              </span>
            </div>

            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(event) => {
                forwardFile(event.target.files?.[0])
                event.target.value = ''
              }}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              onDragOver={(event) => {
                event.preventDefault()
                setDragActive(true)
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={handleDrop}
              className={`flex w-full items-center gap-3 rounded-lg border border-dashed p-4 text-left transition ${
                dragActive
                  ? 'border-teal-500 bg-teal-500/10'
                  : 'border-charcoal-600 hover:border-teal-500/60 hover:bg-charcoal-850/60'
              }`}
            >
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-teal-500/30 bg-teal-500/10 text-teal-300">
                <Upload className="h-4 w-4" />
              </span>
              <span className="min-w-0">
                <span className="block text-sm font-medium text-slate-100">
                  Drop a PDF to start
                </span>
                <span className="mt-0.5 block text-xs text-slate-400">
                  PDF study notes • Verified citations
                </span>
              </span>
            </button>
            {uploadError ? (
              <p role="alert" className="mt-2 text-xs text-rose-300">
                {uploadError}
              </p>
            ) : null}

            <div className="mt-4">
              <p className="text-xs text-slate-400">Or test instantly with a sample topic:</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {SAMPLE_TOPICS.map(({ label, prefill }) => (
                  <button
                    key={label}
                    type="button"
                    onClick={() => onNavigate('setup', { prefill })}
                    className="rounded-full border border-charcoal-700 bg-charcoal-850 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:-translate-y-px hover:border-teal-500/40 hover:bg-teal-500/10 hover:text-teal-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 active:translate-y-0"
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Learning overview */}
        <div className="nv-enter-scale nv-delay-2 flex flex-col justify-center lg:col-span-5">
          <div className="nv-hover-lift rounded-xl border border-charcoal-700 bg-charcoal-900 p-5 shadow-1">
            <div className="border-b border-charcoal-700 pb-3">
              <h2 className="text-sm font-semibold text-slate-100">Noevanta Learning Overview</h2>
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
        </div>
      </section>

      <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {PILLARS.map(({ icon: Icon, title, desc }, index) => (
          <div
            key={title}
            className="nv-enter nv-hover-lift space-y-2.5 rounded-xl border border-charcoal-700 bg-charcoal-900 p-5 hover:border-teal-500/40"
            style={{ animationDelay: `${120 + index * 70}ms` }}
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
