import { useState } from 'react'
import { ArrowRight, CheckCircle2, FileText, Upload } from 'lucide-react'
import { api } from '../api/client'

export default function SessionSetupPage({ onSessionReady }) {
  const [subject, setSubject] = useState('Data Structures & Algorithms')
  const [assignment, setAssignment] = useState('Binary Search Implementation & Loop Invariants')
  const [programmingLanguage, setProgrammingLanguage] = useState('python')
  const [feedbackLanguage, setFeedbackLanguage] = useState('en')
  const [pdfFile, setPdfFile] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [uploadResult, setUploadResult] = useState(null)
  const [error, setError] = useState('')

  const handleCreate = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const session = await api.createSession({
        subject,
        assignment,
        programming_language: programmingLanguage,
        feedback_language: feedbackLanguage,
      })

      if (pdfFile) {
        const docResp = await api.uploadDocument(session.id, pdfFile)
        setUploadResult(docResp)
      }

      onSessionReady(session.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl p-4 sm:p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Session Setup & Study Material</h1>
        <p className="text-sm text-slate-400">
          Configure your assignment context and upload a PDF lecture note or lab manual for page-cited RAG grounding.
        </p>
      </div>

      <form
        onSubmit={handleCreate}
        className="rounded-2xl border border-charcoal-700 bg-charcoal-900 p-5 sm:p-6 space-y-5"
      >
        {error ? (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
            {error}
          </div>
        ) : null}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-300">Subject</label>
            <input
              type="text"
              required
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              className="w-full rounded-xl border border-charcoal-700 bg-charcoal-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-teal-500 focus:outline-none"
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-300">Programming Language</label>
            <select
              aria-label="Programming Language"
              value={programmingLanguage}
              onChange={(e) => setProgrammingLanguage(e.target.value)}
              className="w-full rounded-xl border border-charcoal-700 bg-charcoal-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-teal-500 focus:outline-none"
            >
              <option value="python">Python</option>
              <option value="javascript">JavaScript</option>
              <option value="cpp">C++</option>
              <option value="java">Java</option>
            </select>
          </div>
        </div>

        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-slate-300">Assignment / Topic</label>
          <input
            type="text"
            required
            value={assignment}
            onChange={(e) => setAssignment(e.target.value)}
            className="w-full rounded-xl border border-charcoal-700 bg-charcoal-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-teal-500 focus:outline-none"
          />
        </div>

        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-slate-300">Preferred Viva & Feedback Language</label>
          <div className="grid grid-cols-2 gap-3">
            {[
              { id: 'en', label: 'English', sub: 'Standard technical viva' },
              { id: 'ta', label: 'தமிழ் (Tamil)', sub: 'Questions & hints in Tamil' },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setFeedbackLanguage(opt.id)}
                className={`rounded-xl border p-3 text-left transition ${
                  feedbackLanguage === opt.id
                    ? 'border-teal-500 bg-teal-500/10 text-teal-200'
                    : 'border-charcoal-700 bg-charcoal-950 text-slate-300 hover:border-charcoal-600'
                }`}
              >
                <div className="text-sm font-semibold">{opt.label}</div>
                <div className="text-[11px] text-slate-400">{opt.sub}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-2">
          <label className="block text-xs font-medium text-slate-300">
            Upload Lecture Notes / Lab Manual (PDF, max 10 MB)
          </label>
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-charcoal-700 bg-charcoal-950 p-6 text-center hover:border-teal-500/50 transition">
            <Upload className="mb-2 h-6 w-6 text-teal-400" />
            <span className="text-sm font-medium text-slate-200">
              {pdfFile ? pdfFile.name : 'Click to select a PDF file'}
            </span>
            <span className="mt-1 text-xs text-slate-500">
              Text is extracted page-by-page with PyMuPDF to preserve exact page citations
            </span>
            <input
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => setPdfFile(e.target.files?.[0] || null)}
            />
          </label>
          {pdfFile ? (
            <div className="flex items-center gap-2 text-xs text-teal-300">
              <FileText className="h-3.5 w-3.5" /> Selected: {pdfFile.name} ({Math.round(pdfFile.size / 1024)} KB)
            </div>
          ) : null}
        </div>

        {uploadResult ? (
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200 flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4" />
            Indexed {uploadResult.page_count} pages into {uploadResult.chunk_count} chunks.
          </div>
        ) : null}

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-500 disabled:opacity-50 transition"
          >
            {submitting ? 'Creating & Indexing...' : 'Launch Viva Workspace'}
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </form>
    </div>
  )
}
