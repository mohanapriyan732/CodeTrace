import { useState } from 'react'
import { ArrowRight, CheckCircle2, FileText, Info, Upload } from 'lucide-react'
import { api } from '../api/client'

const LANGUAGE_OPTIONS = [
  { value: '', label: 'Auto-detect / choose later' },
  { value: 'python', label: 'Python' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'cpp', label: 'C++' },
  { value: 'java', label: 'Java' },
  { value: 'c', label: 'C' },
  { value: 'sql', label: 'SQL' },
  { value: 'typescript', label: 'TypeScript' },
]

export default function SessionSetupPage({ onSessionReady, onStudyReady, initialPrefill = null }) {
  const [subject, setSubject] = useState(initialPrefill?.subject || '')
  const [assignment, setAssignment] = useState(initialPrefill?.assignment || '')
  const [programmingLanguage, setProgrammingLanguage] = useState(initialPrefill?.programmingLanguage || '')
  const [feedbackLanguage, setFeedbackLanguage] = useState(initialPrefill?.feedbackLanguage || 'en')
  const [pdfFile, setPdfFile] = useState(initialPrefill?.file || null)
  const [submitting, setSubmitting] = useState(false)
  const [savingMeta, setSavingMeta] = useState(false)
  const [error, setError] = useState('')
  const [createdSession, setCreatedSession] = useState(null)
  const [uploadResult, setUploadResult] = useState(null)
  const [detected, setDetected] = useState(null)
  const [mismatch, setMismatch] = useState(null)

  const handleCreate = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const session = await api.createSession({
        subject: subject.trim() || 'Untitled Subject',
        assignment: assignment.trim() || 'Untitled Assignment',
        programming_language: programmingLanguage || 'unspecified',
        feedback_language: feedbackLanguage,
      })
      setCreatedSession(session)

      if (pdfFile) {
        const docResp = await api.uploadDocument(session.id, pdfFile)
        setUploadResult(docResp)
        setDetected(docResp.detected_metadata || null)
        setMismatch(docResp.language_mismatch || null)
        // Pre-fill editable fields from detection when user left them blank.
        const meta = docResp.detected_metadata
        if (meta) {
          if (!subject.trim() && meta.subject) setSubject(meta.subject)
          if (!assignment.trim() && meta.assignment) setAssignment(meta.assignment)
          if (!programmingLanguage && meta.programming_languages?.length) setProgrammingLanguage(meta.programming_languages[0])
        }
        // Stay on page so user can confirm/edit metadata.
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const handleConfirm = async (target = 'study') => {
    if (!createdSession) return
    setSavingMeta(true)
    setError('')
    try {
      await api.updateSessionMetadata(createdSession.id, {
        subject: subject.trim() || detected?.subject || 'Untitled Subject',
        assignment: assignment.trim() || detected?.assignment || 'Untitled Assignment',
        programming_language: programmingLanguage || detected?.programming_languages?.[0] || 'unspecified',
        detected_metadata_confirmed: true,
      })
      if (target === 'viva' || !onStudyReady) onSessionReady(createdSession.id)
      else onStudyReady(createdSession.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setSavingMeta(false)
    }
  }

  const detectedLangs = detected?.programming_languages || []
  const lowConfidence = !detected || detected.confidence === 'low'

  return (
    <div className="mx-auto max-w-3xl p-4 sm:p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">New Study Session</h1>
        <p className="text-sm text-slate-400">
          Upload a PDF now (or paste text inside Study Mode). Noevanta extracts topics from any subject, then you can practise material-based questions or the programming viva.
        </p>
      </div>

      <form onSubmit={handleCreate} className="rounded-2xl border border-charcoal-700 bg-charcoal-900 p-5 sm:p-6 space-y-5">
        {error ? (
          <div className="min-w-0 break-words rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">{error}</div>
        ) : null}

        <div className="space-y-2">
          <label className="block text-xs font-medium text-slate-300">1. Upload study material (PDF)</label>
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-charcoal-700 bg-charcoal-950 p-6 text-center hover:border-teal-500/50 transition">
            <Upload className="mb-2 h-6 w-6 text-teal-400" />
            <span className="max-w-full break-all text-sm font-medium text-slate-200">{pdfFile ? pdfFile.name : 'Click to select a PDF file'}</span>
            <span className="mt-1 text-xs text-slate-500">Text is extracted page-by-page to preserve exact citations. You can also skip this and enter details manually.</span>
            <input type="file" accept=".pdf,application/pdf" className="hidden" onChange={(e) => setPdfFile(e.target.files?.[0] || null)} disabled={!!createdSession} />
          </label>
          {pdfFile ? (
            <div className="flex min-w-0 items-start gap-2 break-all text-xs text-teal-300">
              <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0" /> Selected: {pdfFile.name} ({Math.round(pdfFile.size / 1024)} KB)
            </div>
          ) : null}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-300">Subject {detected?.subject ? <span className="text-teal-400">(detected)</span> : <span className="text-slate-500">(optional)</span>}</label>
            <input type="text" value={subject} onChange={(e) => setSubject(e.target.value)} placeholder={detected?.subject || "e.g. Database Management Systems"} className="w-full rounded-xl border border-charcoal-700 bg-charcoal-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder:text-slate-500 focus:border-teal-500 focus:outline-none" />
          </div>
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-300">Programming language</label>
            <select aria-label="Programming Language" value={programmingLanguage} onChange={(e) => setProgrammingLanguage(e.target.value)} className="w-full rounded-xl border border-charcoal-700 bg-charcoal-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-teal-500 focus:outline-none">
              {LANGUAGE_OPTIONS.map((o) => <option key={o.value || 'auto'} value={o.value}>{o.label}</option>)}
            </select>
          </div>
        </div>

        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-slate-300">Assignment / topic {detected?.assignment ? <span className="text-teal-400">(detected)</span> : <span className="text-slate-500">(optional)</span>}</label>
          <input type="text" value={assignment} onChange={(e) => setAssignment(e.target.value)} placeholder={detected?.assignment || "e.g. SQL Joins / React Hooks"} className="w-full rounded-xl border border-charcoal-700 bg-charcoal-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder:text-slate-500 focus:border-teal-500 focus:outline-none" />
        </div>

        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-slate-300">Preferred viva & feedback language</label>
          <div className="grid grid-cols-2 gap-3">
            {[{ id: 'en', label: 'English', sub: 'Standard technical viva' }, { id: 'ta', label: 'Tamil', sub: 'Questions & hints in Tamil' }].map((opt) => (
              <button key={opt.id} type="button" onClick={() => setFeedbackLanguage(opt.id)} aria-pressed={feedbackLanguage === opt.id} className={`rounded-xl border p-3 text-left transition ${feedbackLanguage === opt.id ? 'border-teal-500 bg-teal-500/10 text-teal-200' : 'border-charcoal-700 bg-charcoal-950 text-slate-300 hover:border-charcoal-600'}`}>
                <div className="text-sm font-semibold">{opt.label}</div>
                <div className="text-[11px] text-slate-400">{opt.sub}</div>
              </button>
            ))}
          </div>
        </div>

        {!createdSession ? (
          <div className="flex items-center justify-between gap-3 pt-2">
            <p className="text-[11px] text-slate-500">You can leave subject/topic blank and confirm after PDF analysis.</p>
            <button type="submit" disabled={submitting} className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-500 disabled:opacity-50 transition">
              {submitting ? (pdfFile ? 'Creating & analyzing PDF...' : 'Creating session...') : (pdfFile ? 'Create session & analyze PDF' : 'Create session')}
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        ) : null}
      </form>

      {createdSession && uploadResult ? (
        <div className="rounded-2xl border border-charcoal-700 bg-charcoal-900 p-5 space-y-4">
          <div className="flex min-w-0 items-start gap-2 break-words text-emerald-300 text-sm font-semibold">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            PDF indexed ({uploadResult.page_count} pages, {uploadResult.chunk_count} chunks, {uploadResult.topic_count ?? 0} topics)
          </div>

          <div className="rounded-xl border border-charcoal-700 bg-charcoal-950 p-4 space-y-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <Info className="h-4 w-4 text-sky-400" /> Detected from your material (please confirm)
            </div>
            {lowConfidence ? (
              <div className="min-w-0 break-words rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-xs text-amber-200">
                Could not confidently identify some fields. Please review and fill them in before continuing.
              </div>
            ) : null}
            <div className="grid grid-cols-1 gap-3 break-words text-xs sm:grid-cols-2">
              <div className="min-w-0"><span className="text-slate-400">Subject:</span> <span className="text-slate-100">{detected?.subject || 'Not confidently identified'}</span></div>
              <div className="min-w-0"><span className="text-slate-400">Topic:</span> <span className="text-slate-100">{detected?.assignment || 'Not confidently identified'}</span></div>
              <div className="min-w-0"><span className="text-slate-400">Language(s):</span> <span className="text-slate-100">{detectedLangs.length ? detectedLangs.join(', ') : 'Not confidently identified'}</span></div>
              <div className="min-w-0"><span className="text-slate-400">Confidence:</span> <span className="text-slate-100">{detected?.confidence || 'low'}</span></div>
            </div>
            {detected?.concepts?.length ? (
              <div className="min-w-0 break-words text-xs"><span className="text-slate-400">Key concepts:</span> <span className="text-slate-200">{detected.concepts.join(', ')}</span></div>
            ) : null}
            {detected?.notes?.length ? (
              <ul className="text-[11px] text-slate-400 list-disc pl-4 space-y-0.5">
                {detected.notes.map((n, i) => <li key={i}>{n}</li>)}
              </ul>
            ) : null}
          </div>

          {mismatch?.is_mismatch ? (
            <div className="min-w-0 break-words rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-100">
              <div className="font-semibold text-amber-300 mb-1">Language mismatch warning</div>
              <p>{mismatch.message}</p>
              <p className="mt-1 text-amber-200/80">You can change the selected language above before confirming. The session will use the language you confirm.</p>
            </div>
          ) : null}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-[11px] text-slate-500">Edit the fields above if needed, then choose how you want to learn.</p>
            <div className="flex flex-wrap gap-2">
              <button type="button" onClick={() => handleConfirm('study')} disabled={savingMeta} className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-500 disabled:opacity-50 transition">
                {savingMeta ? 'Saving...' : 'Start Study Mode'}
                <ArrowRight className="h-4 w-4" />
              </button>
              <button type="button" onClick={() => handleConfirm('viva')} disabled={savingMeta} className="inline-flex items-center gap-2 rounded-xl border border-charcoal-700 bg-charcoal-800 px-4 py-2.5 text-sm font-semibold text-slate-200 hover:border-teal-500/40 disabled:opacity-50 transition">
                Programming Viva
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {createdSession && !uploadResult ? (
        <div className="rounded-2xl border border-charcoal-700 bg-charcoal-900 p-5 flex flex-wrap items-center justify-between gap-3">
          <div className="text-sm text-slate-300">Session created. Add material in Study Mode, or open the programming workspace.</div>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => (onStudyReady || onSessionReady)(createdSession.id)} className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-500">
              Open Study Mode <ArrowRight className="h-4 w-4" />
            </button>
            <button type="button" onClick={() => onSessionReady(createdSession.id)} className="inline-flex items-center gap-2 rounded-xl border border-charcoal-700 bg-charcoal-800 px-4 py-2 text-sm font-semibold text-slate-200 hover:border-teal-500/40">
              Programming Viva
            </button>
          </div>
        </div>
      ) : null}
    </div>
  )
}
