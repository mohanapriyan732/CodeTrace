import { Award, BookOpen, CheckCircle2, FileWarning, History, RotateCcw, Upload } from 'lucide-react'

function CitationCard({ title, citation }) {
  if (!citation) return null
  return (
    <div className="min-w-0 rounded-xl border border-charcoal-700 bg-charcoal-850 p-3.5 space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="flex min-w-0 items-center gap-1.5 text-xs font-semibold text-slate-200">
          <BookOpen className="h-3.5 w-3.5 text-sky-400" />
          {title}
        </span>
        {citation.verified ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
            <CheckCircle2 className="h-3 w-3" /> Verified p.{citation.page_number}
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 border border-amber-500/40 px-2 py-0.5 text-[11px] font-medium text-amber-300">
            <FileWarning className="h-3 w-3" /> {citation.covered_in_notes ? 'Unverified' : 'Not in Notes'}
          </span>
        )}
      </div>

      {citation.document_name ? (
        <div className="break-all text-[11px] font-mono text-slate-400">
          Source: {citation.document_name} {citation.page_number ? `(Page ${citation.page_number})` : ''}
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

export default function EvidenceMasteryPane({
  documents,
  currentQuestion,
  evaluation,
  mastery,
  attempts,
  onUploadPdf,
  uploadingPdf,
  onPracticeConcept,
}) {
  const activeCitation = evaluation?.citation || currentQuestion?.citation
  const safeDocs = Array.isArray(documents) ? documents : []
  const safeMastery = Array.isArray(mastery) ? mastery : []
  const safeAttempts = Array.isArray(attempts) ? attempts : []

  return (
    <aside className="flex flex-col gap-4 rounded-xl border border-charcoal-700 bg-charcoal-900 p-4 sm:p-5">
      <div className="flex items-center justify-between border-b border-charcoal-700 pb-3">
        <h2 className="text-sm font-semibold text-slate-100">Evidence & Mastery</h2>
        <label className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-charcoal-700 bg-charcoal-800 px-2.5 py-1 text-xs font-medium text-slate-200 hover:border-teal-500/40">
          <Upload className="h-3.5 w-3.5 text-teal-400" />
          <span>{uploadingPdf ? 'Indexing...' : 'Add PDF'}</span>
          <input
            type="file"
            accept=".pdf,application/pdf"
            className="hidden"
            disabled={uploadingPdf}
            onChange={(e) => {
              const file = e.target.files?.[0]
              if (file) onUploadPdf(file)
              e.target.value = ''
            }}
          />
        </label>
      </div>

      <div className="space-y-2">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Uploaded Notes ({safeDocs.length})
        </div>
        {safeDocs.length === 0 ? (
          <p className="rounded-lg border border-dashed border-charcoal-700 p-2.5 text-xs text-slate-400">
            No PDF uploaded yet. Upload lecture notes or lab manuals to enable page-cited grounding.
          </p>
        ) : (
          <div className="space-y-1.5">
            {safeDocs.map((d) => (
              <div
                key={d.id}
                className="flex items-center justify-between rounded-lg bg-charcoal-850 px-3 py-2 text-xs border border-charcoal-700/70"
              >
                <span className="min-w-0 truncate font-medium text-slate-200">{d.filename}</span>
                <span className="shrink-0 font-mono text-[11px] text-slate-400">
                  {d.page_count}p · {d.chunk_count} chunks
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      <CitationCard title="Verified Source Reference" citation={activeCitation} />

      <div className="space-y-2">
        <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          <Award className="h-3.5 w-3.5 text-teal-400" /> Concept Mastery
        </div>
        {safeMastery.length === 0 ? (
          <p className="text-xs text-slate-400">Answer a viva question to track concept mastery.</p>
        ) : (
          <div className="space-y-2.5">
            {safeMastery.map((m) => {
              const barColor =
                m.mastery_score >= 70
                  ? 'bg-emerald-500'
                  : m.mastery_score >= 45
                    ? 'bg-amber-500'
                    : 'bg-rose-500'
              return (
                <div key={m.concept_tag} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="min-w-0 break-words font-medium text-slate-200">{m.concept_tag}</span>
                    <span className="font-mono text-slate-300">{m.mastery_score}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-charcoal-800">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${barColor}`}
                      style={{ width: `${m.mastery_score}%` }}
                    />
                  </div>
                  <div className="flex flex-wrap items-center justify-between gap-1.5 text-[11px] text-slate-400">
                    <span>
                      Attempts: {m.attempts_count} · Last: {m.last_status || 'N/A'}
                    </span>
                    {m.mastery_score < 70 && onPracticeConcept ? (
                      <button
                        type="button"
                        onClick={() => onPracticeConcept(m.concept_tag)}
                        className="inline-flex items-center gap-1 rounded-md border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 font-medium text-amber-300 transition hover:bg-amber-500/20"
                      >
                        <RotateCcw className="h-3 w-3" /> Practise
                      </button>
                    ) : null}
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {safeAttempts.length > 0 ? (
        <div className="space-y-2">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            <History className="h-3.5 w-3.5 text-sky-400" /> Recent Attempts ({safeAttempts.length})
          </div>
          <div className="max-h-48 space-y-2 overflow-y-auto pr-1">
            {safeAttempts.slice(0, 6).map((a) => (
              <div key={a.attempt_id} className="rounded-lg bg-charcoal-850 p-2.5 text-xs border border-charcoal-700/60">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-slate-300">Line {a.target_line}</span>
                  <span
                    className={`font-semibold ${
                      a.status === 'MASTERED'
                        ? 'text-emerald-400'
                        : a.status === 'PARTIAL'
                          ? 'text-amber-400'
                          : 'text-rose-400'
                    }`}
                  >
                    {a.status} ({a.score_delta > 0 ? `+${a.score_delta}` : a.score_delta})
                  </span>
                </div>
                <div className="mt-1 line-clamp-2 text-slate-400">{a.student_answer}</div>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </aside>
  )
}
