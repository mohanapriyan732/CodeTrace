import { Award, BookOpen, CheckCircle2, FileWarning, History, Upload } from 'lucide-react'

function CitationCard({ title, citation }) {
  if (!citation) return null
  return (
    <div className="rounded-xl border border-charcoal-700 bg-charcoal-850 p-3.5 space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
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
        <div className="text-[11px] font-mono text-slate-400">
          Source: {citation.document_name} {citation.page_number ? `(Page ${citation.page_number})` : ''}
        </div>
      ) : null}

      {citation.quote ? (
        <blockquote className="border-l-2 border-teal-500/60 pl-2.5 text-xs italic text-slate-300">
          “{citation.quote}”
        </blockquote>
      ) : null}

      {citation.note ? <p className="text-[11px] text-amber-300">{citation.note}</p> : null}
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
}) {
  const activeCitation = evaluation?.citation || currentQuestion?.citation
  // #region agent log
  fetch('http://127.0.0.1:7366/ingest/ddc79d7a-acf2-402f-849c-3728ca4303f5',{method:'POST',headers:{'Content-Type':'application/json','X-Debug-Session-Id':'00a8c2'},body:JSON.stringify({sessionId:'00a8c2',hypothesisId:'A-B-C',location:'EvidenceMasteryPane.jsx:render',message:'map inputs before render',data:{documentsIsArray:Array.isArray(documents),documentsType:documents===null?'null':typeof documents,documentsLen:documents?.length??null,masteryIsArray:Array.isArray(mastery),masteryType:mastery===null?'null':typeof mastery,masteryLen:mastery?.length??null,attemptsIsArray:Array.isArray(attempts),attemptsType:attempts===null?'null':typeof attempts,attemptsHasSlice:typeof attempts?.slice==='function',attemptsLen:attempts?.length??null},timestamp:Date.now()})}).catch(()=>{});
  // #endregion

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
          Uploaded Notes ({documents.length})
        </div>
        {documents.length === 0 ? (
          <p className="rounded-lg border border-dashed border-charcoal-700 p-2.5 text-xs text-slate-400">
            No PDF uploaded yet. Upload lecture notes or lab manuals to enable page-cited grounding.
          </p>
        ) : (
          <div className="space-y-1.5">
            {documents.map((d) => (
              <div
                key={d.id}
                className="flex items-center justify-between rounded-lg bg-charcoal-850 px-3 py-2 text-xs border border-charcoal-700/70"
              >
                <span className="truncate font-medium text-slate-200">{d.filename}</span>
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
        {mastery.length === 0 ? (
          <p className="text-xs text-slate-400">Answer a viva question to track concept mastery.</p>
        ) : (
          <div className="space-y-2.5">
            {mastery.map((m) => {
              const barColor =
                m.mastery_score >= 70
                  ? 'bg-emerald-500'
                  : m.mastery_score >= 45
                    ? 'bg-amber-500'
                    : 'bg-rose-500'
              return (
                <div key={m.concept_tag} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-200">{m.concept_tag}</span>
                    <span className="font-mono text-slate-300">{m.mastery_score}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-charcoal-800">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${barColor}`}
                      style={{ width: `${m.mastery_score}%` }}
                    />
                  </div>
                  <div className="text-[11px] text-slate-400">
                    Attempts: {m.attempts_count} · Last: {m.last_status || 'N/A'}
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {attempts.length > 0 ? (
        <div className="space-y-2">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            <History className="h-3.5 w-3.5 text-sky-400" /> Recent Attempts ({attempts.length})
          </div>
          <div className="max-h-48 space-y-2 overflow-y-auto pr-1">
            {attempts.slice(0, 6).map((a) => (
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
