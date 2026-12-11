import { useCallback, useEffect, useState } from 'react'
import { Play } from 'lucide-react'
import { api } from '../api/client'
import CodeEditorPane from '../components/CodeEditorPane'
import VivaInteractionPane from '../components/VivaInteractionPane'
import EvidenceMasteryPane from '../components/EvidenceMasteryPane'

export default function WorkspacePage({ sessionId, onOpenReplay }) {
  const [detail, setDetail] = useState(null)
  const [code, setCode] = useState('')
  const [codeSaved, setCodeSaved] = useState(false)
  const [language, setLanguage] = useState('en')
  const [currentQuestion, setCurrentQuestion] = useState(null)
  const [studentAnswer, setStudentAnswer] = useState('')
  const [evaluation, setEvaluation] = useState(null)
  const [extraHint, setExtraHint] = useState(null)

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
      setError(err.message)
    }
  }, [sessionId, currentQuestion])

  useEffect(() => {
    refreshSession()
  }, [sessionId])

  const handleUploadPdf = async (file) => {
    setUploadingPdf(true)
    setError('')
    try {
      await api.uploadDocument(sessionId, file)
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
      await api.submitCode(sessionId, code, detail?.session?.programming_language)
      setCodeSaved(true)
      await refreshSession()
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmittingCode(false)
    }
  }

  const handleGenerateQuestion = async () => {
    setLoadingQuestion(true)
    setError('')
    setEvaluation(null)
    setExtraHint(null)
    setStudentAnswer('')
    try {
      const q = await api.generateViva(sessionId, { language })
      setCurrentQuestion(q)
      await refreshSession()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingQuestion(false)
    }
  }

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
        {error ? <span className="text-rose-300">{error}</span> : 'Loading session workspace...'}
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-[1440px] space-y-4 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-charcoal-700 bg-charcoal-900 px-4 py-3">
        <div>
          <div className="text-xs font-medium text-teal-400">{detail.session.subject}</div>
          <h1 className="text-lg font-bold text-slate-100">{detail.session.assignment}</h1>
        </div>
        <button
          onClick={onOpenReplay}
          className="inline-flex items-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/10 px-3 py-1.5 text-xs font-semibold text-sky-300 hover:bg-sky-500/20 transition"
        >
          <Play className="h-3.5 w-3.5" /> Open Execution Replay
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <div className="xl:col-span-5">
          <CodeEditorPane
            code={code}
            onChangeCode={(val) => {
              setCode(val)
              setCodeSaved(false)
              setCurrentQuestion(null)
              setEvaluation(null)
              setExtraHint(null)
              setStudentAnswer('')
            }}
            language={detail.session.programming_language}
            targetLine={currentQuestion?.target_line}
            codeSaved={codeSaved}
            submittingCode={submittingCode}
            onSubmitCode={handleSubmitCode}
          />
        </div>

        <div className="xl:col-span-4">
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

        <div className="xl:col-span-3">
          <EvidenceMasteryPane
            documents={detail.documents}
            currentQuestion={currentQuestion}
            evaluation={evaluation}
            mastery={detail.mastery}
            attempts={detail.attempts}
            onUploadPdf={handleUploadPdf}
            uploadingPdf={uploadingPdf}
          />
        </div>
      </div>
    </div>
  )
}
