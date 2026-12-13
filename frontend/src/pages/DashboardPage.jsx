import { useCallback, useEffect, useState } from 'react'
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  CalendarClock,
  CheckCircle2,
  FastForward,
  FileCode2,
  PlusCircle,
  RefreshCw,
  RotateCcw,
} from 'lucide-react'
import { api } from '../api/client'
import { dashboardReviewCopy, formatReviewCountdown } from '../learningCopy'

function StageMeter({ stage }) {
  return (
    <div className="flex items-center gap-1" aria-hidden="true">
      {[1, 2, 3].map((step) => (
        <span
          key={step}
          className={`h-1.5 w-7 rounded-full ${step <= stage ? 'bg-teal-400' : 'bg-charcoal-700'}`}
        />
      ))}
    </div>
  )
}

function ReviewRow({ item, copy, nowMs, demoEnabled, busy, onReviewNow, onFastForward }) {
  const isDue = item.due
  const countdown = !isDue ? formatReviewCountdown(item.next_review_at, nowMs, copy) : copy.due
  return (
    <div className="rounded-lg border border-charcoal-700 bg-charcoal-850 p-3.5 space-y-2.5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="truncate text-sm font-semibold text-slate-100">{item.topic_title}</div>
          <div className="mt-0.5 break-words text-[11px] text-slate-400">
            {copy.material}: {item.material_title || item.session_assignment || '—'}
            <span className="mx-1.5 text-charcoal-600">·</span>
            {copy.lastScore}: {item.last_score ?? '—'}
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {isDue ? (
            <button
              type="button"
              onClick={() => onReviewNow(item)}
              disabled={!item.material_available || busy}
              className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-teal-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <RotateCcw className="h-3.5 w-3.5" /> {copy.reviewNow}
            </button>
          ) : demoEnabled ? (
            <button
              type="button"
              onClick={() => onFastForward(item)}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-lg border border-charcoal-700 bg-charcoal-800 px-2.5 py-1.5 text-[11px] font-medium text-slate-300 transition hover:border-teal-500/40 hover:text-teal-300 disabled:opacity-50"
            >
              <FastForward className="h-3.5 w-3.5" /> {copy.fastForward}
            </button>
          ) : null}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <StageMeter stage={item.stage} />
        <div className="flex flex-wrap items-center gap-2 text-[11px]">
          <span className="font-mono text-slate-400">{copy.step(item.stage)}</span>
          <span
            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-medium ${
              isDue
                ? 'border-rose-500/40 bg-rose-500/10 text-rose-300'
                : 'border-charcoal-700 bg-charcoal-900 text-slate-400'
            }`}
          >
            <CalendarClock className="h-3 w-3" /> {countdown}
          </span>
        </div>
      </div>

      {!item.material_available ? (
        <p className="text-[11px] text-amber-300">{copy.noMaterial}</p>
      ) : null}
    </div>
  )
}

export default function DashboardPage({ onOpenSession, onOpenStudy, onNavigate, onReviewNow }) {
  const [overview, setOverview] = useState(null)
  const [sessions, setSessions] = useState([])
  const [overviewLoading, setOverviewLoading] = useState(true)
  const [overviewError, setOverviewError] = useState('')
  const [sessionsLoading, setSessionsLoading] = useState(true)
  const [sessionsError, setSessionsError] = useState('')

  const [reviewLanguage, setReviewLanguage] = useState('en')
  const [reviewData, setReviewData] = useState(null)
  const [reviewsLoading, setReviewsLoading] = useState(true)
  const [reviewsError, setReviewsError] = useState('')
  const [reviewBusyId, setReviewBusyId] = useState('')
  const [reviewNotice, setReviewNotice] = useState('')
  const copy = dashboardReviewCopy[reviewLanguage]

  const loadOverview = useCallback(async () => {
    setOverviewLoading(true)
    setOverviewError('')
    try {
      setOverview(await api.getDashboardOverview())
    } catch (err) {
      setOverviewError(err.message || 'Could not load dashboard metrics.')
    } finally {
      setOverviewLoading(false)
    }
  }, [])

  const loadSessions = useCallback(async () => {
    setSessionsLoading(true)
    setSessionsError('')
    try {
      const result = await api.listSessions()
      setSessions(Array.isArray(result) ? result : [])
    } catch (err) {
      setSessionsError(err.message || 'Could not load study sessions.')
    } finally {
      setSessionsLoading(false)
    }
  }, [])

  const loadReviews = useCallback(async () => {
    setReviewsLoading(true)
    setReviewsError('')
    try {
      setReviewData(await api.getReviews())
    } catch (err) {
      setReviewsError(err.message || dashboardReviewCopy.en.loadError)
    } finally {
      setReviewsLoading(false)
    }
  }, [])

  // Each section owns its request and loading state, so a slow or failing
  // endpoint no longer blanks the whole dashboard shell.
  useEffect(() => {
    loadOverview()
    loadSessions()
    loadReviews()
  }, [loadOverview, loadSessions, loadReviews])

  const handleFastForward = async (item) => {
    if (!window.confirm(copy.fastForwardConfirm)) return
    setReviewBusyId(item.id)
    setReviewNotice('')
    try {
      await api.fastForwardReview(item.id)
      setReviewNotice(copy.fastForwardDone)
      await loadReviews()
    } catch (err) {
      setReviewsError(err.message || copy.fastForwardError)
    } finally {
      setReviewBusyId('')
    }
  }

  const nowMs = reviewData ? new Date(reviewData.server_now).getTime() : Date.now()
  const due = reviewData?.due || []
  const upcoming = reviewData?.upcoming || []

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Student & Mastery Dashboard</h1>
          <p className="text-sm text-slate-400">
            Live persistence from your saved sessions—all mastery scores and attempt breakdowns reflect real evaluations.
          </p>
        </div>
        <button
          onClick={() => onNavigate('setup')}
          className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-500 transition"
        >
          <PlusCircle className="h-4 w-4" /> New Study Session
        </button>
      </div>

      {overviewError ? (
        <div className="min-w-0 break-words rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="min-w-0">{overviewError}</span>
            <button
              type="button"
              onClick={loadOverview}
              className="inline-flex items-center gap-1 rounded-md border border-rose-400/40 px-2 py-1 text-xs font-medium hover:bg-rose-500/15"
            >
              <RefreshCw className="h-3 w-3" /> Retry metrics
            </button>
          </div>
        </div>
      ) : null}

      {overviewLoading ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6" aria-busy="true">
          {[0, 1, 2, 3, 4, 5].map((card) => (
            <div key={card} className="nv-skeleton rounded-xl border border-charcoal-700 bg-charcoal-900 p-4">
              <div className="h-3 w-20 rounded bg-charcoal-700" />
              <div className="mt-2 h-7 w-12 rounded bg-charcoal-700" />
            </div>
          ))}
        </div>
      ) : overview ? (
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

      <section className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-5 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-charcoal-700 pb-3">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <CalendarClock className="h-4 w-4 text-teal-400" /> {copy.title}
            </h2>
            <p className="mt-1 text-xs text-slate-400">{copy.subtitle}</p>
          </div>
          <div className="flex items-center gap-2">
            {reviewData ? (
              <div className="hidden items-center gap-2 text-[11px] text-slate-400 sm:flex">
                <span className="rounded-full border border-charcoal-700 bg-charcoal-850 px-2 py-0.5">
                  {copy.activeCount}: {reviewData.active_count}
                </span>
                <span className="rounded-full border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 text-rose-300">
                  {copy.dueCount}: {reviewData.due_count}
                </span>
                <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-emerald-300">
                  {copy.masteredCount}: {reviewData.mastered_count}
                </span>
              </div>
            ) : null}
            <div className="flex rounded-lg border border-charcoal-700 bg-charcoal-850 p-0.5" role="group" aria-label="Review language">
              {['en', 'ta'].map((code) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => setReviewLanguage(code)}
                  aria-pressed={reviewLanguage === code}
                  className={`rounded-md px-2 py-1 text-[11px] font-medium transition ${
                    reviewLanguage === code
                      ? 'bg-teal-500/15 text-teal-300'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {dashboardReviewCopy[code].languageName}
                </button>
              ))}
            </div>
          </div>
        </div>

        {reviewNotice ? (
          <div role="status" className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-2.5 text-xs text-emerald-200">
            {reviewNotice}
          </div>
        ) : null}

        {reviewsLoading ? (
          <div className="space-y-2.5" aria-busy="true">
            {[0, 1].map((row) => (
              <div key={row} className="nv-skeleton rounded-lg border border-charcoal-700 bg-charcoal-850 p-4">
                <div className="h-3 w-40 rounded bg-charcoal-700" />
                <div className="mt-2 h-2.5 w-64 rounded bg-charcoal-700" />
                <div className="mt-3 h-1.5 w-24 rounded bg-charcoal-700" />
              </div>
            ))}
          </div>
        ) : reviewsError && !reviewData ? (
          <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span>{reviewsError}</span>
              <button
                type="button"
                onClick={loadReviews}
                className="inline-flex items-center gap-1 rounded-md border border-rose-400/40 px-2 py-1 font-medium hover:bg-rose-500/15"
              >
                <RefreshCw className="h-3 w-3" /> {copy.retry}
              </button>
            </div>
          </div>
        ) : due.length === 0 && upcoming.length === 0 ? (
          <div className="rounded-lg border border-dashed border-charcoal-700 p-6 text-center">
            <CheckCircle2 className="mx-auto mb-2 h-6 w-6 text-emerald-400" />
            <p className="text-sm font-semibold text-slate-200">{copy.emptyTitle}</p>
            <p className="mt-1 text-xs text-slate-400">{copy.emptyDesc}</p>
            <button
              type="button"
              onClick={() => onNavigate('setup')}
              className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-teal-300 hover:text-teal-200"
            >
              {copy.browse} <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="space-y-2.5">
              <h3 className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-rose-300">
                <RotateCcw className="h-3.5 w-3.5" /> {copy.dueNow} ({due.length})
              </h3>
              {due.length === 0 ? (
                <p className="rounded-lg border border-dashed border-charcoal-700 p-3 text-xs text-slate-500">
                  {copy.emptyTitle}
                </p>
              ) : (
                due.map((item) => (
                  <ReviewRow
                    key={item.id}
                    item={item}
                    copy={copy}
                    nowMs={nowMs}
                    demoEnabled={false}
                    busy={reviewBusyId === item.id}
                    onReviewNow={onReviewNow}
                    onFastForward={handleFastForward}
                  />
                ))
              )}
            </div>

            <div className="space-y-2.5">
              <h3 className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-sky-300">
                <CalendarClock className="h-3.5 w-3.5" /> {copy.upcoming} ({upcoming.length})
              </h3>
              {upcoming.length === 0 ? (
                <p className="rounded-lg border border-dashed border-charcoal-700 p-3 text-xs text-slate-500">
                  {copy.emptyTitle}
                </p>
              ) : (
                upcoming.map((item) => (
                  <ReviewRow
                    key={item.id}
                    item={item}
                    copy={copy}
                    nowMs={nowMs}
                    demoEnabled={Boolean(reviewData?.demo_tools_enabled)}
                    busy={reviewBusyId === item.id}
                    onReviewNow={onReviewNow}
                    onFastForward={handleFastForward}
                  />
                ))
              )}
            </div>
          </div>
        )}

        {reviewsError && reviewData ? (
          <p className="text-[11px] text-rose-300">{reviewsError}</p>
        ) : null}
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 rounded-xl border border-charcoal-700 bg-charcoal-900 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
              <FileCode2 className="h-4 w-4 text-teal-400" /> Study Sessions
            </h2>
          </div>

          {sessionsLoading ? (
            <div className="space-y-2.5" aria-busy="true">
              {[0, 1].map((row) => (
                <div key={row} className="nv-skeleton rounded-xl border border-charcoal-700 bg-charcoal-850 p-3.5">
                  <div className="h-3 w-40 rounded bg-charcoal-700" />
                  <div className="mt-2 h-2.5 w-56 rounded bg-charcoal-700" />
                </div>
              ))}
            </div>
          ) : sessionsError ? (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="min-w-0 break-words">{sessionsError}</span>
                <button
                  type="button"
                  onClick={loadSessions}
                  className="inline-flex items-center gap-1 rounded-md border border-rose-400/40 px-2 py-1 font-medium hover:bg-rose-500/15"
                >
                  <RefreshCw className="h-3 w-3" /> Retry sessions
                </button>
              </div>
            </div>
          ) : sessions.length === 0 ? (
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
                  <div className="min-w-0">
                    <div className="break-words text-sm font-semibold text-slate-100">{s.assignment}</div>
                    <div className="mt-0.5 break-words text-xs text-slate-400">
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
            {overviewLoading ? (
              <p className="text-xs text-slate-500">Loading tracked concepts…</p>
            ) : !overview ? (
              <p className="text-xs text-slate-500">Concept metrics unavailable.</p>
            ) : !Array.isArray(overview.top_concepts) || overview.top_concepts.length === 0 ? (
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
