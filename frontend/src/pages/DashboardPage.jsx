import { useEffect, useState } from 'react'
import { ArrowRight, BarChart3, BookOpen, CheckCircle2, FileCode2, PlusCircle } from 'lucide-react'
import { api } from '../api/client'

export default function DashboardPage({ onOpenSession, onOpenStudy, onNavigate }) {
  const [overview, setOverview] = useState(null)
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([api.getDashboardOverview(), api.listSessions()])
      .then(([ov, sess]) => {
        setOverview(ov)
        setSessions(Array.isArray(sess) ? sess : [])
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <div className="mx-auto max-w-6xl p-6 text-sm text-slate-400">Loading dashboard metrics...</div>
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Student & Mastery Dashboard</h1>
          <p className="text-sm text-slate-400">
            Live persistence from SQLite—all mastery scores and attempt breakdowns reflect real evaluations.
          </p>
        </div>
        <button
          onClick={() => onNavigate('setup')}
          className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-500 transition"
        >
          <PlusCircle className="h-4 w-4" /> New Study Session
        </button>
      </div>

      {error ? (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">{error}</div>
      ) : null}

      {overview ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
          <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-4">
            <div className="text-xs text-slate-400">Study Sessions</div>
            <div className="mt-1 text-2xl font-bold text-slate-100">{overview.total_sessions}</div>
          </div>
          <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-4">
            <div className="text-xs text-slate-400">Indexed Materials</div>
            <div className="mt-1 text-2xl font-bold text-sky-400">{overview.total_documents}</div>
          </div>
          <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-4">
            <div className="text-xs text-slate-400">Viva Attempts</div>
            <div className="mt-1 text-2xl font-bold text-teal-400">{overview.total_attempts}</div>
          </div>
          <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-4">
            <div className="text-xs text-slate-400">Study Answers</div>
            <div className="mt-1 text-2xl font-bold text-indigo-300">{overview.total_study_attempts ?? 0}</div>
          </div>
          <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-4">
            <div className="text-xs text-slate-400">Repairs Recorded</div>
            <div className="mt-1 text-2xl font-bold text-amber-300">{overview.repaired_misconceptions ?? 0}</div>
          </div>
          <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-4">
            <div className="text-xs text-slate-400">Average Mastery</div>
            <div className="mt-1 text-2xl font-bold text-emerald-400">
              {overview.average_mastery !== null ? `${overview.average_mastery}%` : '—'}
            </div>
          </div>
        </div>
      ) : null}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 rounded-xl border border-charcoal-700 bg-charcoal-900 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
              <FileCode2 className="h-4 w-4 text-teal-400" /> Study Sessions
            </h2>
          </div>

          {sessions.length === 0 ? (
            <div className="rounded-lg border border-dashed border-charcoal-700 p-6 text-center text-xs text-slate-400">
              No sessions yet. Create your first session to upload lecture notes and begin a viva.
            </div>
          ) : (
            <div className="space-y-2.5">
              {sessions.map((s) => (
                <div
                  key={s.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-charcoal-700/80 bg-charcoal-850 p-3.5 hover:border-teal-500/40 transition"
                >
                  <div>
                    <div className="text-sm font-semibold text-slate-100">{s.assignment}</div>
                    <div className="mt-0.5 text-xs text-slate-400">
                      {s.subject} · <span className="font-mono text-sky-400">{s.programming_language}</span> ·{' '}
                      {s.feedback_language === 'ta' ? 'தமிழ்' : 'English'} · {s.document_count} PDF(s)
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => onOpenStudy(s.id)}
                      className="inline-flex items-center gap-1 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-500"
                    >
                      Study Mode <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                    <button
                      onClick={() => onOpenSession(s.id)}
                      className="inline-flex items-center gap-1 rounded-lg bg-charcoal-800 border border-charcoal-700 px-3 py-1.5 text-xs font-medium text-teal-300 hover:border-teal-500/50"
                    >
                      Programming Viva <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-5 rounded-xl border border-charcoal-700 bg-charcoal-900 p-5 space-y-5">
          <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-sky-400" /> Concept Mastery & Attempt Breakdown
          </h2>

          {overview ? (
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-2.5">
                <div className="text-lg font-bold text-emerald-300">{overview.status_breakdown.MASTERED}</div>
                <div className="text-[11px] text-emerald-200">MASTERED</div>
              </div>
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5">
                <div className="text-lg font-bold text-amber-300">{overview.status_breakdown.PARTIAL}</div>
                <div className="text-[11px] text-amber-200">PARTIAL</div>
              </div>
              <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-2.5">
                <div className="text-lg font-bold text-rose-300">{overview.status_breakdown.MISCONCEPTION}</div>
                <div className="text-[11px] text-rose-200">MISCONCEPTION</div>
              </div>
            </div>
          ) : null}

          <div className="space-y-3">
            <div className="text-xs font-medium text-slate-400 flex items-center gap-1.5">
              <BookOpen className="h-3.5 w-3.5" /> Weakest / Tracked Concepts
            </div>
            {!overview?.top_concepts || !Array.isArray(overview.top_concepts) || overview.top_concepts.length === 0 ? (
              <p className="text-xs text-slate-500">No concept evaluations recorded yet.</p>
            ) : (
              overview.top_concepts.map((c) => (
                <div key={c.concept_tag} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-200 font-medium">{c.concept_tag}</span>
                    <span className="font-mono text-slate-300">{c.avg_score}% ({c.attempts}x)</span>
                  </div>
                  <div className="h-2 w-full rounded-full bg-charcoal-800 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${
                        c.avg_score >= 70 ? 'bg-emerald-500' : c.avg_score >= 45 ? 'bg-amber-500' : 'bg-rose-500'
                      }`}
                      style={{ width: `${c.avg_score}%` }}
                    />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
