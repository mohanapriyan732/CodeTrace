import { AlertTriangle, CheckCircle2, HelpCircle, Lightbulb, RefreshCw, Send, Sparkles } from 'lucide-react'
import ReviewOutcomeBanner from './ReviewOutcomeBanner'
import SpeechInputControl from './SpeechInputControl'

const STATUS_STYLES = {
  MASTERED: {
    badge: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
    delta: '+25',
  },
  PARTIAL: {
    badge: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
    delta: '+5',
  },
  MISCONCEPTION: {
    badge: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
    delta: '-15',
  },
}

export default function VivaInteractionPane({
  language,
  onChangeLanguage,
  codeSubmitted,
  currentQuestion,
  studentAnswer,
  onChangeAnswer,
  evaluation,
  extraHint,
  loadingQuestion,
  evaluating,
  loadingHint,
  error,
  onGenerateQuestion,
  onEvaluate,
  onRequestHint,
}) {
  const statusStyle = evaluation ? STATUS_STYLES[evaluation.status] : null

  return (
    <section className="flex min-w-0 flex-col gap-4 rounded-xl border border-charcoal-700 bg-charcoal-900 p-4 sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-charcoal-700 pb-3">
        <div className="min-w-0">
          <h2 className="break-words text-sm font-semibold text-slate-100">Socratic Viva Examiner</h2>
          <p className="break-words text-xs text-slate-400">
            Line-grounded questioning — hints guide, never spoil.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            aria-label="Feedback language"
            value={language}
            onChange={(e) => onChangeLanguage(e.target.value)}
            className="rounded-lg border border-charcoal-700 bg-charcoal-800 px-2.5 py-1.5 text-xs text-slate-200 focus:border-teal-500 focus:outline-none"
          >
            <option value="en">English</option>
            <option value="ta">தமிழ் (Tamil)</option>
          </select>

          <button
            type="button"
            onClick={onGenerateQuestion}
            disabled={!codeSubmitted || loadingQuestion}
            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50 transition"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {loadingQuestion ? 'Generating...' : currentQuestion ? 'Next Question' : 'Generate Viva Question'}
          </button>
        </div>
      </div>

      {error ? (
        <div className="min-w-0 break-words rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      ) : null}

      {!currentQuestion ? (
        <div className="flex flex-1 flex-col items-center justify-center rounded-lg border border-dashed border-charcoal-700 bg-charcoal-850/60 p-8 text-center">
          <HelpCircle className="mb-3 h-8 w-8 text-sky-400" />
          <p className="text-sm font-medium text-slate-200">Ready for your viva</p>
          <p className="mt-1 max-w-sm break-words text-xs text-slate-400">
            Upload lecture notes (optional or recommended for page-cited grounding), submit your code on the left, and click{' '}
            <span className="font-medium text-sky-300">Generate Viva Question</span>.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          <div key={currentQuestion.question_id} className="nv-enter rounded-xl border border-teal-500/30 bg-charcoal-850 p-4 space-y-2.5">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="rounded-md bg-teal-500/15 border border-teal-500/40 px-2 py-0.5 font-mono text-teal-300">
                Line {currentQuestion.target_line}
              </span>
              <span className="rounded-md bg-sky-500/15 border border-sky-500/30 px-2 py-0.5 text-sky-300">
                {currentQuestion.concept_tag}
              </span>
              {currentQuestion.prioritized_weak_concept ? (
                <span className="rounded-md bg-amber-500/15 border border-amber-500/30 px-2 py-0.5 text-amber-300">
                  Adaptive Focus: {currentQuestion.prioritized_weak_concept}
                </span>
              ) : null}
            </div>

            <pre className="overflow-x-auto rounded-lg bg-charcoal-950 px-3 py-2 font-mono text-xs text-slate-200 border border-charcoal-700">
              {currentQuestion.target_line}: {currentQuestion.target_line_code}
            </pre>

            <p className="break-words text-sm sm:text-base font-medium leading-relaxed text-slate-100">
              {currentQuestion.question}
            </p>
          </div>

          <div className="space-y-2">
            <label htmlFor="student-answer" className="block text-xs font-medium text-slate-300">
              Explain your reasoning (state transitions, invariants, or edge cases):
            </label>
            <SpeechInputControl
              id="student-answer"
              rows={4}
              value={studentAnswer}
              onChange={onChangeAnswer}
              language={language}
              placeholder={
                language === 'ta'
                  ? 'இந்த வரி ஏன் இவ்வாறு செயல்படுகிறது என்பதை விளக்கவும்...'
                  : 'Explain why this line behaves this way and what happens to variables...'
              }
              resetKey={currentQuestion.question_id}
              submitting={evaluating}
              secondaryAction={
                <button
                  type="button"
                  onClick={onRequestHint}
                  disabled={loadingHint}
                  aria-label="Need Socratic Hint"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-charcoal-700 bg-charcoal-800 px-2.5 py-2 text-xs font-medium text-amber-300 hover:border-amber-500/40 disabled:opacity-50 transition"
                >
                  <Lightbulb className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">{loadingHint ? 'Thinking...' : 'Hint'}</span>
                </button>
              }
              action={
                <button
                  type="button"
                  onClick={onEvaluate}
                  disabled={evaluating || studentAnswer.trim().length < 2}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50 transition"
                >
                  <Send className="h-3.5 w-3.5" />
                  {evaluating ? 'Evaluating...' : 'Submit Explanation'}
                </button>
              }
            />
          </div>

          {extraHint ? (
            <div className="nv-enter rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-100 space-y-1">
              <div className="font-semibold text-amber-300 flex items-center gap-1.5">
                <Lightbulb className="h-3.5 w-3.5" /> Socratic Hint
              </div>
              <p className="break-words leading-relaxed">{extraHint.socratic_hint}</p>
            </div>
          ) : null}

          {evaluation ? (
            <div key={evaluation.attempt_id} className="nv-enter-scale rounded-xl border border-charcoal-700 bg-charcoal-850 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${statusStyle.badge}`}>
                    {evaluation.status === 'MASTERED' ? (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    ) : (
                      <AlertTriangle className="h-3.5 w-3.5" />
                    )}
                    {evaluation.status} ({statusStyle.delta})
                  </span>
                  <span className="text-xs text-slate-400">
                    Concept Mastery: <strong className="text-slate-100">{evaluation.updated_mastery_score}/100</strong>
                  </span>
                </div>

                {evaluation.status !== 'MASTERED' ? (
                  <button
                    type="button"
                    onClick={() => document.getElementById('student-answer')?.focus()}
                    className="inline-flex items-center gap-1 text-xs text-sky-400 hover:text-sky-300"
                  >
                    <RefreshCw className="h-3 w-3" /> Retry Explanation
                  </button>
                ) : null}
              </div>

              <p className="break-words text-sm leading-relaxed text-slate-200">{evaluation.feedback}</p>

              {evaluation.reasoning_checks?.length ? (
                <div className="space-y-1.5 pt-1">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Reasoning Checks
                  </div>
                  {evaluation.reasoning_checks.map((chk, idx) => (
                    <div
                      key={idx}
                      className="flex items-start gap-2 rounded-lg bg-charcoal-900/80 px-3 py-2 text-xs"
                    >
                      <span className={chk.met ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                        {chk.met ? '✓' : '✗'}
                      </span>
                      <div className="min-w-0 break-words">
                        <div className="font-medium text-slate-200">{chk.point}</div>
                        <div className="text-slate-400">{chk.evidence}</div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : null}

              {evaluation.socratic_hint ? (
                <div className="min-w-0 break-words rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-100">
                  <span className="font-semibold text-amber-300">Socratic Hint: </span>
                  {evaluation.socratic_hint}
                </div>
              ) : null}

              {evaluation.evidence ? (
                <div className="rounded-lg border border-sky-500/30 bg-sky-500/5 p-3 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-sky-300">Source evidence</div>
                    <div className="text-[11px] text-slate-300">Understanding: <span className="font-semibold text-slate-100">{evaluation.evidence.understanding_score}/100</span> ? Coverage: <span className="font-semibold text-slate-100">{evaluation.evidence.evidence_coverage}</span></div>
                  </div>
                  {evaluation.evidence.summary ? <p className="break-words text-xs text-slate-300">{evaluation.evidence.summary}</p> : null}
                  {evaluation.evidence.claims?.length ? (
                    <div className="space-y-1.5">
                      {evaluation.evidence.claims.map((c, i) => (
                        <div key={i} className="min-w-0 rounded-md bg-charcoal-900/70 px-2.5 py-2 text-[11px]">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className={`max-w-full break-words rounded px-1.5 py-0.5 font-semibold ${c.label === 'SUPPORTED BY MATERIAL' ? 'bg-emerald-500/15 text-emerald-300' : c.label === 'EXTERNAL KNOWLEDGE' ? 'bg-sky-500/15 text-sky-300' : c.label === 'TECHNICALLY INCORRECT' ? 'bg-rose-500/15 text-rose-300' : 'bg-amber-500/15 text-amber-300'}`}>{c.label}</span>
                            <span className="min-w-0 break-words text-slate-200">{c.claim}</span>
                          </div>
                          {c.explanation ? <div className="mt-1 break-words text-slate-400">{c.explanation}</div> : null}
                          {c.citation?.verified && c.citation?.page_number ? <div className="mt-1 break-words text-emerald-300">Source: {c.citation.document_name || 'Uploaded material'} (p. {c.citation.page_number})</div> : null}
                        </div>
                      ))}
                    </div>
                  ) : null}
                </div>
              ) : null}

              <ReviewOutcomeBanner outcome={evaluation.review_outcome} language={language} />
            </div>
          ) : null}
        </div>
      )}
    </section>
  )
}
