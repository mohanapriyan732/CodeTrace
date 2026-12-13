import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle, BookOpen, CheckCircle2, ChevronRight, ClipboardCheck,
  GraduationCap, Loader2, Plus, RefreshCw, Send,
  Sparkles, Trash2, Upload, Wrench,
} from 'lucide-react'
import { api } from '../api/client'
import SpeechInputControl from '../components/SpeechInputControl'
import ReviewOutcomeBanner from '../components/ReviewOutcomeBanner'

const QUESTION_TYPES = [
  { value: '', label: 'Auto (recommended)' },
  { value: 'explain', label: 'Explain in your own words' },
  { value: 'why', label: 'Why does this happen?' },
  { value: 'what_if', label: 'What would happen if…?' },
  { value: 'compare', label: 'Compare and contrast' },
  { value: 'spot_mistake', label: 'Identify the mistake' },
  { value: 'apply', label: 'Apply the concept' },
  { value: 'predict', label: 'Predict the outcome' },
  { value: 'analyse', label: 'Analyse a scenario' },
]

const DIFFICULTIES = [
  { value: '', label: 'Auto (adaptive)' },
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
]

const STATUS_STYLE = {
  MASTERED: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
  PARTIAL: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
  MISCONCEPTION: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
}

const CLAIM_STYLE = {
  'SUPPORTED BY MATERIAL': 'bg-emerald-500/15 text-emerald-300',
  'EXTERNAL KNOWLEDGE': 'bg-sky-500/15 text-sky-300',
  'TECHNICALLY INCORRECT': 'bg-rose-500/15 text-rose-300',
  'NOT SUPPORTED BY MATERIAL': 'bg-rose-500/15 text-rose-300',
  'INSUFFICIENT EVIDENCE': 'bg-amber-500/15 text-amber-300',
}

function CitationCard({ citation, title = 'Source evidence' }) {
  if (!citation) return null
  return (
    <div className="min-w-0 rounded-xl border border-charcoal-700 bg-charcoal-850 p-3.5 space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="flex min-w-0 items-center gap-1.5 text-xs font-semibold text-slate-200">
          <BookOpen className="h-3.5 w-3.5 text-sky-400" /> {title}
        </span>
        {citation.verified ? (
          <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/40 bg-emerald-500/15 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
            <CheckCircle2 className="h-3 w-3" /> Verified p.{citation.page_number}
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/40 bg-amber-500/15 px-2 py-0.5 text-[11px] font-medium text-amber-300">
            <AlertTriangle className="h-3 w-3" /> Not verified
          </span>
        )}
      </div>
      {citation.document_name ? (
        <div className="break-all font-mono text-[11px] text-slate-400">
          {citation.document_name}{citation.page_number ? ` · page ${citation.page_number}` : ''}
        </div>
      ) : null}
      {citation.quote ? (
        <blockquote className="break-words border-l-2 border-teal-500/60 pl-2.5 text-xs italic text-slate-300">
          “{citation.quote}”
        </blockquote>
      ) : null}
      {citation.note ? <p className="break-words text-[11px] text-amber-300">{citation.note}</p> : null}
    </div>
  )
}

function EvaluationCard({ evaluation, onRepair, repairing }) {
  if (!evaluation) return null
  return (
    <div className="nv-enter-scale space-y-3 rounded-xl border border-charcoal-700 bg-charcoal-850 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${STATUS_STYLE[evaluation.status] || ''}`}>
          {evaluation.status === 'MASTERED' ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertTriangle className="h-3.5 w-3.5" />}
          {evaluation.status}
        </span>
        <span className="text-xs text-slate-400">
          Mastery: <strong className="text-slate-100">{evaluation.updated_mastery_score}/100</strong>
          {evaluation.reasoning_quality ? <span> · reasoning: {evaluation.reasoning_quality}</span> : null}
        </span>
      </div>

      <p className="break-words text-sm leading-relaxed text-slate-200">{evaluation.feedback}</p>

      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
        {[
          ['Correct', evaluation.correct_points, 'text-emerald-300'],
          ['Missing', evaluation.missing_points, 'text-amber-300'],
          ['Incorrect', evaluation.incorrect_claims, 'text-rose-300'],
        ].map(([label, items, color]) =>
          items?.length ? (
            <div key={label} className="min-w-0 rounded-lg bg-charcoal-900/70 p-2.5">
              <div className={`text-[11px] font-semibold ${color}`}>{label}</div>
              <ul className="mt-1 list-disc space-y-0.5 break-words pl-4 text-[11px] text-slate-300">
                {items.map((item, i) => <li key={i}>{item}</li>)}
              </ul>
            </div>
          ) : null,
        )}
      </div>

      {evaluation.reasoning_checks?.length ? (
        <div className="space-y-1.5">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Reasoning checks</div>
          {evaluation.reasoning_checks.map((check, i) => (
            <div key={i} className="flex items-start gap-2 rounded-lg bg-charcoal-900/80 px-3 py-2 text-xs">
              <span className={check.met ? 'font-bold text-emerald-400' : 'font-bold text-rose-400'}>{check.met ? '✓' : '✗'}</span>
              <div className="min-w-0 break-words">
                <div className="font-medium text-slate-200">{check.point}</div>
                <div className="text-slate-400">{check.evidence}</div>
              </div>
            </div>
          ))}
        </div>
      ) : null}

      {evaluation.socratic_hint ? (
        <div className="break-words rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-100">
          <span className="font-semibold text-amber-300">Hint: </span>{evaluation.socratic_hint}
        </div>
      ) : null}

      {evaluation.evidence ? (
        <div className="min-w-0 space-y-2 rounded-lg border border-sky-500/30 bg-sky-500/5 p-3">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-sky-300">
            Evidence · {evaluation.evidence.evidence_coverage}
          </div>
          {evaluation.evidence.claims?.map((claim, i) => (
            <div key={i} className="min-w-0 rounded-md bg-charcoal-900/70 px-2.5 py-2 text-[11px]">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`max-w-full break-words rounded px-1.5 py-0.5 font-semibold ${CLAIM_STYLE[claim.label] || 'bg-slate-500/15 text-slate-300'}`}>
                  {claim.label}
                </span>
                <span className="min-w-0 break-words text-slate-200">{claim.claim}</span>
              </div>
              {claim.explanation ? <div className="mt-1 break-words text-slate-400">{claim.explanation}</div> : null}
              {claim.citation?.verified && claim.citation.page_number ? (
                <div className="mt-1 break-words text-emerald-300">Source: {claim.citation.document_name || 'material'} (p. {claim.citation.page_number})</div>
              ) : null}
            </div>
          ))}
        </div>
      ) : null}

      <CitationCard citation={evaluation.citation} />

      {evaluation.status !== 'MASTERED' ? (
        <button
          type="button"
          onClick={onRepair}
          disabled={repairing}
          className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/10 px-3 py-2 text-xs font-semibold text-sky-300 hover:bg-sky-500/20 disabled:opacity-50"
        >
          <Wrench className="h-3.5 w-3.5" /> {repairing ? 'Preparing repair…' : 'Repair this misconception'}
        </button>
      ) : null}
    </div>
  )
}

export default function StudyPage({ sessionId, initialIntent = null, onOpenViva, onSessionDeleted, onInvalidSession }) {
  const [detail, setDetail] = useState(null)
  const [topicsData, setTopicsData] = useState(null)
  const [reviews, setReviews] = useState(null)
  const [receipt, setReceipt] = useState(null)
  const [tab, setTab] = useState('study')
  const [language, setLanguage] = useState('en')

  const [selectedTopicId, setSelectedTopicId] = useState('')
  const [questionType, setQuestionType] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [question, setQuestion] = useState(null)
  const [answer, setAnswer] = useState('')
  const [evaluation, setEvaluation] = useState(null)

  const [repairQuestion, setRepairQuestion] = useState(null)
  const [repairAnswer, setRepairAnswer] = useState('')
  const [repairEvaluation, setRepairEvaluation] = useState(null)

  const [askText, setAskText] = useState('')
  const [askResult, setAskResult] = useState(null)

  const [pasteOpen, setPasteOpen] = useState(false)
  const [pasteTitle, setPasteTitle] = useState('Pasted study notes')
  const [pasteText, setPasteText] = useState('')

  const [editTitle, setEditTitle] = useState('')
  const [editConcepts, setEditConcepts] = useState('')

  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  // 'idle' | 'extracting' | 'failed' — drives the topic-map recovery UI.
  const [topicRecovery, setTopicRecovery] = useState('idle')
  const autoRecoveryAttempted = useRef(new Set())
  // React StrictMode (development) runs effects twice. Without this guard two
  // loads race, and a late empty response can overwrite recovered topics.
  const loadInFlight = useRef(false)

  const reloadMaterial = async () => {
    const [tops, det] = await Promise.all([api.getStudyTopics(sessionId), api.getSessionDetail(sessionId)])
    setTopicsData(tops)
    setDetail(det)
    return tops
  }

  // A material that exists but has no topic map is recovered (once) from the
  // stored chunks, so revisits and refreshes never require re-uploading.
  const ensureTopicsReady = useCallback(async (tops, det = null) => {
    if (!tops) return tops
    const docs = (tops.documents?.length ? tops.documents : det?.documents) || []
    const hasTopics = (tops.topics || []).length > 0
    // `topic_status` is authoritative: a material can be missing its map even
    // if a stale document listing temporarily looks empty.
    const needsRecovery = tops.topic_status === 'missing' || (docs.length > 0 && !hasTopics)
    if (!needsRecovery || hasTopics) return tops
    if (autoRecoveryAttempted.current.has(sessionId)) return tops
    autoRecoveryAttempted.current.add(sessionId)
    setTopicRecovery('extracting')
    try {
      const recovered = await api.refreshStudyTopics(sessionId)
      setTopicsData(recovered)
      if ((recovered.topics || []).length > 0) {
        setTopicRecovery('idle')
        setNotice('Topics were extracted from your saved material.')
      } else {
        setTopicRecovery('failed')
      }
      return recovered
    } catch (err) {
      setTopicRecovery('failed')
      setError(`Topics could not be extracted automatically: ${err.message || 'try again.'}`)
      return tops
    }
  }, [sessionId])

  const loadAll = useCallback(async () => {
    if (!sessionId || loadInFlight.current) return
    loadInFlight.current = true
    try {
      const [det, tops, revs] = await Promise.all([
        api.getSessionDetail(sessionId),
        api.getStudyTopics(sessionId),
        api.getStudyReviews(sessionId),
      ])
      setDetail(det)
      setTopicsData(tops)
      setReviews(revs)
      setLanguage(det.session.feedback_language || 'en')
      setError('')
      await ensureTopicsReady(tops, det)
    } catch (err) {
      if (err?.status === 404 || err?.status === 401 || err?.status === 403) {
        onInvalidSession?.()
        return
      }
      setError(err.message)
    } finally {
      loadInFlight.current = false
    }
  }, [sessionId, onInvalidSession, ensureTopicsReady])

  useEffect(() => { loadAll() }, [loadAll])

  const selectedTopic = topicsData?.topics?.find((t) => t.topic_id === selectedTopicId) || null

  useEffect(() => {
    setEditTitle(selectedTopic?.title || '')
    setEditConcepts((selectedTopic?.concepts || []).join(', '))
  }, [selectedTopicId, selectedTopic?.title, selectedTopic?.concepts])

  const run = async (label, fn) => {
    setBusy(label)
    setError('')
    try {
      return await fn()
    } catch (err) {
      setError(err.message || 'Something went wrong.')
      return null
    } finally {
      setBusy('')
    }
  }

  const handleUpload = async (file) => {
    if (!file) return
    const result = await run('upload', () => api.uploadDocument(sessionId, file))
    if (result) {
      setNotice(`Indexed ${result.filename}: ${result.page_count} pages, ${result.chunk_count} chunks.`)
      const tops = await run('reload', reloadMaterial)
      if (tops) {
        autoRecoveryAttempted.current.delete(sessionId)
        await ensureTopicsReady(tops)
      }
    }
  }

  const handlePaste = async () => {
    if (pasteText.trim().length < 40) {
      setError('Paste at least a few sentences so the material can be indexed.')
      return
    }
    const result = await run('paste', () => api.ingestTextMaterial(sessionId, { title: pasteTitle, text: pasteText }))
    if (result) {
      setNotice(`Added "${result.filename}" with ${result.chunk_count} chunks.`)
      setPasteText('')
      setPasteOpen(false)
      const tops = await run('reload', reloadMaterial)
      if (tops) {
        autoRecoveryAttempted.current.delete(sessionId)
        await ensureTopicsReady(tops)
      }
    }
  }

  const handleDeleteDocument = async (doc) => {
    if (!window.confirm(`Delete "${doc.filename}" and its derived topics/questions? This cannot be undone.`)) return
    const result = await run('delete-doc', () => api.deleteDocument(sessionId, doc.id))
    if (result) {
      if (selectedTopic?.document_id === doc.id) setSelectedTopicId('')
      setNotice('Material deleted.')
      await run('reload', reloadMaterial)
    }
  }

  const handleDeleteSession = async () => {
    if (!window.confirm('Delete this session, its materials and all learning records? This cannot be undone.')) return
    const result = await run('delete-session', () => api.deleteSession(sessionId))
    if (result && onSessionDeleted) onSessionDeleted()
  }

  const handleRefreshTopics = async () => {
    setTopicRecovery('extracting')
    const result = await run('topics', () => api.refreshStudyTopics(sessionId, null, { force: true }))
    if (result) {
      setTopicsData(result)
      if ((result.topics || []).length > 0) {
        setTopicRecovery('idle')
        setNotice('Topics re-extracted. Review and edit them if needed.')
      } else {
        setTopicRecovery('failed')
        setError('No topics could be extracted from this material. Your PDF is still saved; retry the extraction.')
      }
    } else {
      setTopicRecovery('failed')
    }
  }

  const handleSaveTopic = async () => {
    if (!selectedTopicId) return
    const result = await run('save-topic', () =>
      api.updateStudyTopic(sessionId, selectedTopicId, {
        title: editTitle.trim() || undefined,
        concepts: editConcepts.split(',').map((c) => c.trim()).filter(Boolean),
      }),
    )
    if (result) {
      setNotice('Topic updated.')
      await run('reload', reloadMaterial)
    }
  }

  const handleLanguage = async (value) => {
    setLanguage(value)
    try {
      await api.updateSessionLanguage(sessionId, value)
      setDetail((prev) => (prev ? { ...prev, session: { ...prev.session, feedback_language: value } } : prev))
    } catch (err) {
      setError(err.message)
    }
  }

  const handleGenerate = async (overrides = {}) => {
    const result = await run('generate', () =>
      api.generateStudyQuestion(sessionId, {
        topicId: selectedTopicId || null,
        questionType: questionType || null,
        difficulty: difficulty || null,
        language,
        ...overrides,
      }),
    )
    if (result) {
      setQuestion(result)
      setAnswer('')
      setEvaluation(null)
      setRepairQuestion(null)
      setRepairAnswer('')
      setRepairEvaluation(null)
    }
  }

  const handleEvaluate = async () => {
    if (!question) return
    const result = await run('evaluate', () =>
      api.evaluateStudyAnswer(sessionId, {
        questionId: question.question_id,
        studentAnswer: answer,
        language,
      }),
    )
    if (result) {
      setEvaluation(result)
      await run('reload', async () => {
        const [det, revs] = await Promise.all([api.getSessionDetail(sessionId), api.getStudyReviews(sessionId)])
        setDetail(det)
        setReviews(revs)
      })
    }
  }

  const handleRepair = async () => {
    if (!evaluation) return
    const result = await run('repair', () =>
      api.createRepairQuestion(sessionId, { attemptId: evaluation.attempt_id, language }),
    )
    if (result) setRepairQuestion(result)
  }

  const handleRepairEvaluate = async () => {
    if (!repairQuestion || !evaluation) return
    const result = await run('repair-evaluate', () =>
      api.evaluateStudyAnswer(sessionId, {
        questionId: repairQuestion.question_id,
        studentAnswer: repairAnswer,
        language,
        repairOfAttemptId: evaluation.attempt_id,
      }),
    )
    if (result) {
      setRepairEvaluation(result)
      await run('reload', loadAll)
    }
  }

  const handleAsk = async () => {
    if (askText.trim().length < 3) return
    const result = await run('ask', () => api.askStudyMaterial(sessionId, { question: askText, language }))
    if (result) setAskResult(result)
  }

  const handleReceipt = async () => {
    const result = await run('receipt', () => api.getStudyReceipt(sessionId, language))
    if (result) setReceipt(result)
  }

  const handlePractice = (concept) => {
    setTab('study')
    handleGenerate({ concept, focusWeak: true, topicId: null })
  }

  // Dashboard review intent: generate one targeted question for the selected review.
  const intentConsumed = useRef(false)
  useEffect(() => {
    if (!initialIntent || intentConsumed.current || !detail) return
    intentConsumed.current = true
    setTab('study')
    if (initialIntent.topicId) setSelectedTopicId(initialIntent.topicId)
    handleGenerate({
      concept: initialIntent.concept,
      reviewId: initialIntent.reviewId,
      topicId: initialIntent.topicId || null,
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialIntent, detail])

  if (!detail) {
    return (
      <div className="mx-auto max-w-6xl p-6 text-sm text-slate-400">
        {error ? <span className="text-rose-300">{error} </span> : 'Loading Study Mode…'}
        {error ? <button type="button" onClick={loadAll} className="ml-2 text-teal-300 underline">Retry</button> : null}
      </div>
    )
  }

  const documents = topicsData?.documents || detail.documents || []
  const topics = topicsData?.topics || []
  const reviewItems = reviews?.items || []

  // Never render a silent empty topic list: with material present, show the
  // extraction/retry state instead.
  const renderTopicsEmpty = () => {
    if (!documents.length) {
      return <p className="break-words text-xs text-slate-400">{topicsData?.note || 'Upload a PDF or paste text to begin Study Mode.'}</p>
    }
    if (topicRecovery === 'extracting') {
      return (
        <div className="flex min-w-0 items-center gap-2 break-words rounded-lg border border-sky-500/30 bg-sky-500/5 p-3 text-xs text-sky-200">
          <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin" />
          Extracting topics from your saved material…
        </div>
      )
    }
    return (
      <div className="min-w-0 space-y-2 break-words rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-100">
        <div className="flex items-center gap-1.5 font-semibold text-amber-200">
          <AlertTriangle className="h-3.5 w-3.5" /> Topics are not ready
        </div>
        <p>Your material is saved, but no topic map could be loaded.</p>
        <button type="button" onClick={handleRefreshTopics} disabled={busy === 'topics' || topicRecovery === 'extracting'} className="inline-flex items-center gap-1 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-200 hover:bg-amber-500/20 disabled:opacity-50">
          <RefreshCw className={`h-3 w-3 ${busy === 'topics' || topicRecovery === 'extracting' ? 'animate-spin' : ''}`} /> Retry topic extraction
        </button>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-[1440px] space-y-4 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-charcoal-700 bg-charcoal-900 px-4 py-3">
        <div className="min-w-0">
          <div className="break-words text-xs font-medium text-teal-400">{detail.session.subject}</div>
          <h1 className="break-words text-lg font-bold text-slate-100">{detail.session.assignment}</h1>
          <p className="text-[11px] text-slate-400">Study Mode works with any subject. Programming Viva remains available separately.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="text-[11px] text-slate-400" htmlFor="study-language">Language</label>
          <select
            id="study-language"
            value={language}
            onChange={(e) => handleLanguage(e.target.value)}
            className="rounded-lg border border-charcoal-700 bg-charcoal-800 px-2.5 py-1.5 text-xs text-slate-200"
          >
            <option value="en">English</option>
            <option value="ta">தமிழ் (Tamil)</option>
          </select>
          <button type="button" onClick={onOpenViva} className="rounded-lg border border-charcoal-700 bg-charcoal-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-teal-500/40">
            Programming Viva
          </button>
          <button type="button" onClick={handleDeleteSession} className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/20">
            <Trash2 className="h-3.5 w-3.5" /> Delete session
          </button>
        </div>
      </div>

      {error ? <div className="min-w-0 break-words rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">{error}</div> : null}
      {notice ? <div className="min-w-0 break-words rounded-xl border border-teal-500/40 bg-teal-500/10 p-3 text-xs text-teal-100">{notice}</div> : null}

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Material + topics */}
        <aside className="min-w-0 space-y-3 xl:col-span-4">
          <section className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-4 space-y-3">
            <div className="flex items-center justify-between border-b border-charcoal-700 pb-2">
              <h2 className="text-sm font-semibold text-slate-100">Study material</h2>
              <span className="text-[11px] text-slate-400">{documents.length} source(s)</span>
            </div>

            <div className="flex flex-wrap gap-2">
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-charcoal-700 bg-charcoal-800 px-3 py-2 text-xs font-medium text-slate-200 hover:border-teal-500/40">
                <Upload className="h-3.5 w-3.5 text-teal-400" />
                {busy === 'upload' ? 'Indexing…' : 'Upload PDF'}
                <input
                  type="file"
                  accept=".pdf,application/pdf"
                  className="hidden"
                  disabled={busy === 'upload'}
                  onChange={(e) => { handleUpload(e.target.files?.[0]); e.target.value = '' }}
                />
              </label>
              <button type="button" onClick={() => setPasteOpen((v) => !v)} className="inline-flex items-center gap-1.5 rounded-lg border border-charcoal-700 bg-charcoal-800 px-3 py-2 text-xs font-medium text-slate-200 hover:border-teal-500/40">
                <Plus className="h-3.5 w-3.5 text-sky-400" /> Paste text
              </button>
            </div>

            {pasteOpen ? (
              <div className="space-y-2 rounded-lg border border-charcoal-700 bg-charcoal-950 p-3">
                <input
                  value={pasteTitle}
                  onChange={(e) => setPasteTitle(e.target.value)}
                  aria-label="Material title"
                  className="w-full rounded-lg border border-charcoal-700 bg-charcoal-900 px-2.5 py-1.5 text-xs text-slate-100"
                />
                <textarea
                  value={pasteText}
                  onChange={(e) => setPasteText(e.target.value)}
                  rows={5}
                  aria-label="Paste study text"
                  placeholder="Paste lecture notes, a textbook section, an article…"
                  className="w-full rounded-lg border border-charcoal-700 bg-charcoal-900 p-2.5 text-xs text-slate-100"
                />
                <button type="button" onClick={handlePaste} disabled={busy === 'paste'} className="rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50">
                  {busy === 'paste' ? 'Indexing…' : 'Add text material'}
                </button>
              </div>
            ) : null}

            {documents.length === 0 ? (
              <p className="rounded-lg border border-dashed border-charcoal-700 p-3 text-xs text-slate-400">
                Upload a PDF or paste text. Study Mode does not require code.
              </p>
            ) : (
              <div className="space-y-1.5">
                {documents.map((doc) => (
                  <div key={doc.id} className="flex items-center justify-between gap-2 rounded-lg border border-charcoal-700/70 bg-charcoal-850 px-3 py-2 text-xs">
                    <div className="min-w-0">
                      <div className="truncate font-medium text-slate-200">{doc.filename}</div>
                      <div className="text-[11px] text-slate-400">
                        {doc.source_type === 'text' ? 'Pasted text' : 'PDF'} · {doc.page_count}p · {doc.chunk_count} chunks
                      </div>
                    </div>
                    <button type="button" onClick={() => handleDeleteDocument(doc)} aria-label={`Delete ${doc.filename}`} className="shrink-0 rounded p-1 text-rose-300 hover:bg-rose-500/10">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="rounded-xl border border-charcoal-700 bg-charcoal-900 p-4 space-y-3">
            <div className="flex items-center justify-between border-b border-charcoal-700 pb-2">
              <h2 className="text-sm font-semibold text-slate-100">Topics</h2>
              <button type="button" onClick={handleRefreshTopics} disabled={busy === 'topics' || topicRecovery === 'extracting'} className="inline-flex items-center gap-1 text-[11px] text-sky-300 hover:text-sky-200 disabled:opacity-50">
                <RefreshCw className={`h-3 w-3 ${busy === 'topics' || topicRecovery === 'extracting' ? 'animate-spin' : ''}`} /> Refresh
              </button>
            </div>
            {topics.length === 0 ? renderTopicsEmpty() : (
              <div className="space-y-1.5">
                <button type="button" onClick={() => setSelectedTopicId('')} className={`w-full rounded-lg border px-3 py-2 text-left text-xs ${!selectedTopicId ? 'border-teal-500/50 bg-teal-500/10 text-teal-200' : 'border-charcoal-700 bg-charcoal-850 text-slate-300'}`}>
                  All topics (mixed practice)
                </button>
                {topics.map((topic) => (
                  <button
                    key={topic.topic_id}
                    type="button"
                    onClick={() => setSelectedTopicId(topic.topic_id)}
                    className={`w-full rounded-lg border px-3 py-2 text-left text-xs transition ${selectedTopicId === topic.topic_id ? 'border-teal-500/50 bg-teal-500/10 text-teal-100' : 'border-charcoal-700 bg-charcoal-850 text-slate-300 hover:border-charcoal-600'}`}
                  >
                    <div className="flex min-w-0 items-start justify-between gap-2">
                      <span className="min-w-0 break-words font-medium">{topic.title}</span>
                      {topic.page_start ? <span className="shrink-0 font-mono text-[10px] text-slate-400">p.{topic.page_start}{topic.page_end && topic.page_end !== topic.page_start ? `-${topic.page_end}` : ''}</span> : null}
                    </div>
                    <div className="mt-0.5 break-words text-[10px] text-slate-400">
                      {topic.subject || 'Subject unknown'} · {topic.confidence} confidence · {topic.source}
                    </div>
                  </button>
                ))}
              </div>
            )}

            {selectedTopic ? (
              <div className="space-y-2 rounded-lg border border-charcoal-700 bg-charcoal-950 p-3">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Edit selected topic</div>
                <input value={editTitle} onChange={(e) => setEditTitle(e.target.value)} aria-label="Topic title" className="w-full rounded-lg border border-charcoal-700 bg-charcoal-900 px-2.5 py-1.5 text-xs text-slate-100" />
                <input value={editConcepts} onChange={(e) => setEditConcepts(e.target.value)} aria-label="Topic concepts comma separated" className="w-full rounded-lg border border-charcoal-700 bg-charcoal-900 px-2.5 py-1.5 text-xs text-slate-100" />
                <button type="button" onClick={handleSaveTopic} disabled={busy === 'save-topic'} className="rounded-lg border border-charcoal-700 px-2.5 py-1 text-[11px] text-slate-200 hover:border-teal-500/40 disabled:opacity-50">
                  Save topic
                </button>
              </div>
            ) : null}
          </section>
        </aside>

        {/* Learning area */}
        <section className="min-w-0 space-y-3 xl:col-span-8">
          <div className="flex flex-wrap gap-1.5 rounded-xl border border-charcoal-700 bg-charcoal-900 p-1.5">
            {[
              ['study', 'Study', GraduationCap],
              ['ask', 'Ask material', BookOpen],
              ['practice', 'Weak topics', Wrench],
              ['receipt', 'Receipt', ClipboardCheck],
            ].map(([id, label, Icon]) => (
              <button
                key={id}
                type="button"
                onClick={() => setTab(id)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium ${tab === id ? 'bg-teal-500/15 text-teal-300 border border-teal-500/40' : 'text-slate-300 hover:bg-charcoal-800 border border-transparent'}`}
              >
                <Icon className="h-3.5 w-3.5" /> {label}
              </button>
            ))}
          </div>

          {tab === 'study' ? (
            <div className="space-y-3 rounded-xl border border-charcoal-700 bg-charcoal-900 p-4 sm:p-5">
              <div className="flex flex-wrap items-end gap-2 border-b border-charcoal-700 pb-3">
                <div className="min-w-[150px] flex-1">
                  <label htmlFor="question-type" className="mb-1 block text-[11px] text-slate-400">Question type</label>
                  <select id="question-type" value={questionType} onChange={(e) => setQuestionType(e.target.value)} className="w-full rounded-lg border border-charcoal-700 bg-charcoal-800 px-2.5 py-1.5 text-xs text-slate-200">
                    {QUESTION_TYPES.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </select>
                </div>
                <div className="min-w-[130px]">
                  <label htmlFor="difficulty" className="mb-1 block text-[11px] text-slate-400">Difficulty</label>
                  <select id="difficulty" value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="w-full rounded-lg border border-charcoal-700 bg-charcoal-800 px-2.5 py-1.5 text-xs text-slate-200">
                    {DIFFICULTIES.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </select>
                </div>
                <button type="button" onClick={() => handleGenerate()} disabled={busy === 'generate'} className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50">
                  {busy === 'generate' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
                  {busy === 'generate' ? 'Generating…' : question ? 'Next question' : 'Generate question'}
                </button>
              </div>

              {!question ? (
                <div className="rounded-lg border border-dashed border-charcoal-700 bg-charcoal-850/60 p-8 text-center">
                  <GraduationCap className="mx-auto mb-2 h-7 w-7 text-teal-400" />
                  <p className="text-sm font-medium text-slate-200">Pick a topic (or all topics) and generate a question.</p>
                  <p className="mt-1 text-xs text-slate-400">Every question is grounded in your uploaded material with a server-verified source quote.</p>
                </div>
              ) : (
                <div className="space-y-3">
                  <div key={question.question_id} className="nv-enter space-y-2 rounded-xl border border-teal-500/30 bg-charcoal-850 p-4">
                    <div className="flex flex-wrap items-center gap-2 text-[11px]">
                      <span className="max-w-full break-words rounded-md border border-teal-500/40 bg-teal-500/15 px-2 py-0.5 font-mono text-teal-300">{question.concept_tag}</span>
                      <span className="max-w-full break-words rounded-md border border-sky-500/30 bg-sky-500/15 px-2 py-0.5 text-sky-300">{question.question_type}</span>
                      <span className="max-w-full break-words rounded-md border border-amber-500/30 bg-amber-500/15 px-2 py-0.5 text-amber-300">{question.difficulty}</span>
                    </div>
                    {question.difficulty_reason ? <p className="break-words text-[11px] text-slate-400">Difficulty: {question.difficulty_reason}</p> : null}
                    <p className="break-words text-sm font-medium leading-relaxed text-slate-100 sm:text-base">{question.question}</p>
                  </div>

                  <CitationCard citation={question.citation} title="Question source" />

                  <div className="space-y-2">
                    <label htmlFor="study-answer" className="block text-xs font-medium text-slate-300">Your explanation</label>
                    <SpeechInputControl
                      id="study-answer"
                      rows={5}
                      value={answer}
                      onChange={setAnswer}
                      language={language}
                      placeholder="Explain the mechanism, not just the conclusion…"
                      resetKey={question.question_id}
                      submitting={busy === 'evaluate'}
                      action={
                        <button type="button" onClick={handleEvaluate} disabled={busy === 'evaluate' || answer.trim().length < 2} className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50">
                          <Send className="h-3.5 w-3.5" /> {busy === 'evaluate' ? 'Evaluating…' : 'Submit explanation'}
                        </button>
                      }
                    />
                  </div>

                  <EvaluationCard key={evaluation?.attempt_id || 'none'} evaluation={evaluation} onRepair={handleRepair} repairing={busy === 'repair'} />
                  <ReviewOutcomeBanner outcome={evaluation?.review_outcome} language={language} />

                  {repairQuestion ? (
                    <div key={repairQuestion.question_id} className="nv-enter space-y-2 rounded-xl border border-sky-500/30 bg-sky-500/5 p-4">
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-sky-300"><Wrench className="h-3.5 w-3.5" /> Repair follow-up</div>
                      <p className="break-words text-sm text-slate-100">{repairQuestion.question}</p>
                      <CitationCard citation={repairQuestion.citation} title="Repair source" />
                      <SpeechInputControl
                        id="repair-answer"
                        rows={4}
                        value={repairAnswer}
                        onChange={setRepairAnswer}
                        language={language}
                        placeholder="Answer the narrower follow-up…"
                        resetKey={repairQuestion.question_id}
                        submitting={busy === 'repair-evaluate'}
                        action={
                          <button type="button" onClick={handleRepairEvaluate} disabled={busy === 'repair-evaluate' || repairAnswer.trim().length < 2} className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50">
                            {busy === 'repair-evaluate' ? 'Checking…' : 'Check repair'}
                          </button>
                        }
                      />
                      {repairEvaluation ? (
                        <div className={`min-w-0 break-words rounded-lg border p-3 text-xs ${repairEvaluation.repaired ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-200' : 'border-amber-500/40 bg-amber-500/10 text-amber-100'}`}>
                          <div className="font-semibold">{repairEvaluation.repaired ? 'Misconception repaired ✓' : `Still ${repairEvaluation.status}`}</div>
                          <p className="mt-1">{repairEvaluation.feedback}</p>
                        </div>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              )}
            </div>
          ) : null}

          {tab === 'ask' ? (
            <div className="space-y-3 rounded-xl border border-charcoal-700 bg-charcoal-900 p-4 sm:p-5">
              <div>
                <h2 className="text-sm font-semibold text-slate-100">Ask your material</h2>
                <p className="text-xs text-slate-400">Answers are limited to your uploaded sources. If the answer is absent, Noevanta refuses instead of guessing.</p>
              </div>
              <div className="flex flex-col gap-2 sm:flex-row">
                <input value={askText} onChange={(e) => setAskText(e.target.value)} aria-label="Question about your material" placeholder="e.g. What does the document say about…?" className="flex-1 rounded-xl border border-charcoal-700 bg-charcoal-950 px-3 py-2.5 text-sm text-slate-100" />
                <button type="button" onClick={handleAsk} disabled={busy === 'ask' || askText.trim().length < 3} className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-teal-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50">
                  {busy === 'ask' ? 'Checking…' : 'Ask'} <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </div>
              {askResult ? (
                <div className={`min-w-0 space-y-2 break-words rounded-xl border p-4 ${askResult.refused ? 'border-amber-500/40 bg-amber-500/10' : 'border-charcoal-700 bg-charcoal-850'}`}>
                  <div className="flex flex-wrap items-center gap-1.5 text-xs font-semibold">
                    {askResult.refused ? <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-300" /> : <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-300" />}
                    <span className={`min-w-0 ${askResult.refused ? 'text-amber-200' : 'text-emerald-300'}`}>{askResult.refused ? 'Not covered in your material' : 'Answered from your material'}</span>
                    <span className="ml-auto text-[10px] text-slate-400">{askResult.evidence_coverage}</span>
                  </div>
                  <p className="text-sm leading-relaxed text-slate-200">{askResult.answer}</p>
                  {askResult.reason ? <p className="text-[11px] text-slate-400">{askResult.reason}</p> : null}
                  {askResult.citations?.map((c, i) => <CitationCard key={i} citation={c} title="Verified evidence" />)}
                </div>
              ) : null}
            </div>
          ) : null}

          {tab === 'practice' ? (
            <div className="space-y-3 rounded-xl border border-charcoal-700 bg-charcoal-900 p-4 sm:p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold text-slate-100">Weak topics & spaced review</h2>
                  <p className="text-xs text-slate-400">{reviews?.due_count || 0} concept(s) due for review now.</p>
                </div>
                <button type="button" onClick={() => handleGenerate({ focusWeak: true })} disabled={busy === 'generate'} className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50">
                  <Sparkles className="h-3.5 w-3.5" /> Practise all weak topics
                </button>
              </div>
              <p className="break-words rounded-lg border border-charcoal-700 bg-charcoal-850 p-3 text-[11px] leading-relaxed text-slate-400">
                {reviews?.mastery_explanation}
              </p>
              {reviewItems.length === 0 ? (
                <p className="text-xs text-slate-400">No concepts tracked yet. Answer a question first.</p>
              ) : (
                <div className="space-y-2">
                  {reviewItems.map((item) => (
                    <div key={item.concept_tag} className="flex flex-wrap items-center gap-3 rounded-lg border border-charcoal-700 bg-charcoal-850 p-3">
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2 text-xs">
                          <span className="min-w-0 break-words font-medium text-slate-100">{item.concept_tag}</span>
                          <span className={`rounded-full px-2 py-0.5 text-[10px] ${item.mastery_score >= 70 ? 'bg-emerald-500/15 text-emerald-300' : 'bg-amber-500/15 text-amber-300'}`}>{item.mastery_score}%</span>
                          {item.due ? <span className="rounded-full bg-rose-500/15 px-2 py-0.5 text-[10px] text-rose-300">Due</span> : null}
                          {item.last_status ? <span className="text-[10px] text-slate-400">last: {item.last_status}</span> : null}
                        </div>
                        <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-charcoal-800">
                          <div className={`h-full ${item.mastery_score >= 70 ? 'bg-emerald-500' : item.mastery_score >= 45 ? 'bg-amber-500' : 'bg-rose-500'}`} style={{ width: `${item.mastery_score}%` }} />
                        </div>
                        <div className="mt-1 text-[10px] text-slate-400">
                          {item.attempts_count} attempt(s) · next review {item.next_review_at ? new Date(item.next_review_at).toLocaleDateString() : 'not scheduled'} ({item.review_interval_days}d interval)
                        </div>
                      </div>
                      <button type="button" onClick={() => handlePractice(item.concept_tag)} disabled={busy === 'generate'} className="rounded-lg border border-charcoal-700 px-2.5 py-1.5 text-[11px] text-teal-300 hover:border-teal-500/40 disabled:opacity-50">
                        Practise
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : null}

          {tab === 'receipt' ? (
            <div className="space-y-3 rounded-xl border border-charcoal-700 bg-charcoal-900 p-4 sm:p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold text-slate-100">Understanding Receipt</h2>
                  <p className="text-xs text-slate-400">Recorded attempts only: demonstrated reasoning, missing reasoning, and verified sources.</p>
                </div>
                <div className="flex gap-2">
                  <button type="button" onClick={handleReceipt} disabled={busy === 'receipt'} className="rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50">
                    {busy === 'receipt' ? 'Building…' : receipt ? 'Refresh receipt' : 'Build receipt'}
                  </button>
                  {receipt ? <button type="button" onClick={() => window.print()} className="rounded-lg border border-charcoal-700 px-3 py-2 text-xs text-slate-200 hover:border-teal-500/40">Print / PDF</button> : null}
                </div>
              </div>

              {!receipt ? (
                <p className="rounded-lg border border-dashed border-charcoal-700 p-6 text-center text-xs text-slate-400">
                  Build a receipt from your real attempts. Nothing is fabricated.
                </p>
              ) : (
                <div id="receipt-print" className="space-y-3">
                  <div className="grid grid-cols-2 gap-2 text-center sm:grid-cols-4">
                    {[
                      ['Study attempts', receipt.total_study_attempts],
                      ['Viva attempts', receipt.total_viva_attempts],
                      ['Concepts', receipt.concepts.length],
                      ['Verified sources', receipt.verified_citation_count],
                    ].map(([label, value]) => (
                      <div key={label} className="rounded-lg border border-charcoal-700 bg-charcoal-850 p-2.5">
                        <div className="text-lg font-bold text-slate-100">{value}</div>
                        <div className="text-[10px] text-slate-400">{label}</div>
                      </div>
                    ))}
                  </div>

                  <div className="space-y-2">
                    {receipt.concepts.map((concept) => (
                      <div key={concept.concept_tag} className="rounded-lg border border-charcoal-700 bg-charcoal-850 p-3">
                        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                          <span className="min-w-0 break-words font-semibold text-slate-100">{concept.concept_tag}</span>
                          <span className={`max-w-full break-words rounded-full px-2 py-0.5 text-[10px] ${concept.mastery_score >= 70 ? 'bg-emerald-500/15 text-emerald-300' : 'bg-amber-500/15 text-amber-300'}`}>{concept.mastery_score}% · {concept.last_status || 'no status'}</span>
                        </div>
                        {concept.correct_points?.length ? <p className="mt-1 break-words text-[11px] text-emerald-300">Demonstrated: {concept.correct_points.join('; ')}</p> : null}
                        {concept.missing_points?.length ? <p className="mt-1 break-words text-[11px] text-amber-300">Still uncertain: {concept.missing_points.join('; ')}</p> : null}
                        {concept.verified_sources?.map((source, i) => (
                          <div key={i} className="mt-1.5 break-words rounded bg-charcoal-900/70 p-2 text-[11px] text-slate-300">
                            <span className="text-slate-400">{source.document_name} p.{source.page_number}:</span> “{source.quote}”
                          </div>
                        ))}
                      </div>
                    ))}
                  </div>

                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/5 p-3">
                      <div className="text-[11px] font-semibold text-emerald-300">Strengths</div>
                      <p className="mt-1 text-xs text-slate-300">{receipt.strengths.join(', ') || 'Not enough evidence yet.'}</p>
                    </div>
                    <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-3">
                      <div className="text-[11px] font-semibold text-amber-300">Needs work</div>
                      <p className="mt-1 text-xs text-slate-300">{receipt.weak_concepts.join(', ') || 'No weak concepts recorded.'}</p>
                    </div>
                  </div>

                  <div className="rounded-lg border border-sky-500/30 bg-sky-500/5 p-3">
                    <div className="text-[11px] font-semibold text-sky-300">Recommended next practice</div>
                    <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs text-slate-300">
                      {receipt.recommended_actions.map((action, i) => <li key={i}>{action}</li>)}
                    </ul>
                  </div>
                </div>
              )}
            </div>
          ) : null}
        </section>
      </div>
    </div>
  )
}
