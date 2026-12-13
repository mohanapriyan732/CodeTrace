import { useCallback, useEffect, useRef, useState } from 'react'
import { Play } from 'lucide-react'
import { api } from '../api/client'
import CodeEditorPane from '../components/CodeEditorPane'
import VivaInteractionPane from '../components/VivaInteractionPane'
import EvidenceMasteryPane from '../components/EvidenceMasteryPane'

export default function WorkspacePage({ sessionId, initialIntent = null, onOpenReplay, onInvalidSession }) {
  const [detail, setDetail] = useState(null)
  const [code, setCode] = useState('')
  const [codeSaved, setCodeSaved] = useState(false)
  const [language, setLanguage] = useState('en')
  const [currentQuestion, setCurrentQuestion] = useState(null)
  const [studentAnswer, setStudentAnswer] = useState('')
  const [evaluation, setEvaluation] = useState(null)
  const [extraHint, setExtraHint] = useState(null)
  const [languageMismatch, setLanguageMismatch] = useState(null)
  const [mismatchAcknowledged, setMismatchAcknowledged] = useState(false)

  const [submittingCode, setSubmittingCode] = useState(false)
  const [uploadingPdf, setUploadingPdf] = useState(false)
  const [loadingQuestion, setLoadingQuestion] = useState(false)
  const [evaluating, setEvaluating] = useState(false)
  const [loadingHint, setLoadingHint] = useState(false)
  const [error, setError] = useState('')

  const refreshSession = useCallback(async () => {
    if (!sessionId) return
    try {
      const [det, codeResp] = await Promise.all([
        api.getSessionDetail(sessionId),
        api.getSessionCode(sessionId),
      ])
      setDetail(det)
      setLanguage(det.session.feedback_language || 'en')
      if (codeResp.submitted) {
        setCode(codeResp.code)
        setCodeSaved(true)
      }
      if (det.questions?.length && !currentQuestion) {
        setCurrentQuestion(det.questions[0])
      }
    } catch (err) {
      if (err?.status === 404 || err?.status === 401 || err?.status === 403) {
        onInvalidSession?.()
        return
      }
      setError(err.message)
    }
  }, [sessionId, currentQuestion, onInvalidSession])

  useEffect(() => {
    refreshSession()
  }, [sessionId])

  const handleUploadPdf = async (file) => {
    setUploadingPdf(true)
    setError('')
    try {
      const res = await api.uploadDocument(sessionId, file)
      if (res?.language_mismatch) setLanguageMismatch(res.language_mismatch)
      await refreshSession()
    } catch (err) {
      setError(err.message)
    } finally {
      setUploadingPdf(false)
    }
  }

  const handleSubmitCode = async () => {
    setSubmittingCode(true)
    setError('')
    try {
      const res = await api.submitCode(sessionId, code, detail?.session?.programming_language, mismatchAcknowledged)
      setCodeSaved(true)
      if (res?.language_mismatch) setLanguageMismatch(res.language_mismatch)
      await refreshSession()
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmittingCode(false)
    }
  }

  const handleGenerateQuestion = async (overrides = {}) => {
    setLoadingQuestion(true)
    setError('')
    setEvaluation(null)
    setExtraHint(null)
    setStudentAnswer('')
    try {
      const q = await api.generateViva(sessionId, {
        language,
        focusConcept: overrides.focusConcept || null,
        reviewId: overrides.reviewId || null,
      })
      setCurrentQuestion(q)
      await refreshSession()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingQuestion(false)
    }
  }

  // Dashboard review intent for programming concepts: generate one targeted viva.
  const intentConsumed = useRef(false)
  useEffect(() => {
    if (!initialIntent || intentConsumed.current || !codeSaved || loadingQuestion) return
    intentConsumed.current = true
    handleGenerateQuestion({ focusConcept: initialIntent.concept, reviewId: initialIntent.reviewId })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialIntent, codeSaved])

  const handleEvaluate = async () => {
    if (!currentQuestion) return
    setEvaluating(true)
    setError('')
    try {
      const res = await api.evaluateAnswer(sessionId, {
        questionId: currentQuestion.question_id,
        studentAnswer,
        language,
      })
      setEvaluation(res)
      await refreshSession()
    } catch (err) {
      setError(err.message)
    } finally {
      setEvaluating(false)
    }
  }

  const handleRequestHint = async () => {
    if (!currentQuestion) return
    setLoadingHint(true)
    setError('')
    try {
      const res = await api.requestHint(sessionId, {
        questionId: currentQuestion.question_id,
        studentAnswer,
        language,
      })
      setExtraHint(res)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingHint(false)
    }
  }

  if (!detail) {
    return (
      <div className="mx-auto max-w-[1440px] p-6 text-sm text-slate-400">
        {error ? <span className="break-words text-rose-300">{error}</span> : 'Loading session workspace...'}
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-[1440px] space-y-4 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-charcoal-700 bg-charcoal-900 px-4 py-3">
        <div className="min-w-0">
          <div className="break-words text-xs font-medium text-teal-400">{detail.session.subject}</div>
          <h1 className="break-words text-lg font-bold text-slate-100">{detail.session.assignment}</h1>
        </div>
        <button
          onClick={onOpenReplay}
          className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/10 px-3 py-1.5 text-xs font-semibold text-sky-300 hover:bg-sky-500/20 transition"
        >
          <Play className="h-3.5 w-3.5" /> Open Execution Replay
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <div className="min-w-0 xl:col-span-5 space-y-3">
          <CodeEditorPane
            code={code}
            onChangeCode={(val) => {
              setCode(val)
              setCodeSaved(false)
              setCurrentQuestion(null)
              setEvaluation(null)
              setExtraHint(null)
              setStudentAnswer('')
              setMismatchAcknowledged(false)
            }}
            language={detail.session.programming_language}
            targetLine={currentQuestion?.target_line}
            codeSaved={codeSaved}
            submittingCode={submittingCode}
            onSubmitCode={handleSubmitCode}
          />
          {languageMismatch?.is_mismatch ? (
            <div className="min-w-0 break-words rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-100">
              <div className="mb-1 font-semibold text-amber-300">Language mismatch warning</div>
              <p>{languageMismatch.message}</p>
              <label className="mt-2 flex items-start gap-2 text-amber-200/90">
                <input type="checkbox" checked={mismatchAcknowledged} onChange={(e) => setMismatchAcknowledged(e.target.checked)} className="mt-0.5 shrink-0" />
                <span className="min-w-0">I understand this mismatch and want to continue with the selected language ({detail.session.programming_language}).</span>
              </label>
            </div>
          ) : null}
        </div>

        <div className="min-w-0 xl:col-span-4">
          <VivaInteractionPane
            language={language}
            onChangeLanguage={setLanguage}
            codeSubmitted={codeSaved}
            currentQuestion={currentQuestion}
            studentAnswer={studentAnswer}
            onChangeAnswer={setStudentAnswer}
            evaluation={evaluation}
            extraHint={extraHint}
            loadingQuestion={loadingQuestion}
            evaluating={evaluating}
            loadingHint={loadingHint}
            error={error}
            onGenerateQuestion={handleGenerateQuestion}
            onEvaluate={handleEvaluate}
            onRequestHint={handleRequestHint}
          />
        </div>

        <div className="min-w-0 xl:col-span-3">
          <EvidenceMasteryPane
            documents={detail.documents}
            currentQuestion={currentQuestion}
            evaluation={evaluation}
            mastery={detail.mastery}
            attempts={detail.attempts}
            onUploadPdf={handleUploadPdf}
            uploadingPdf={uploadingPdf}
            onPracticeConcept={(concept) => handleGenerateQuestion({ focusConcept: concept })}
          />
        </div>
      </div>
    </div>
  )
}
