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
      // #region agent log
      fetch('http://127.0.0.1:7366/ingest/ddc79d7a-acf2-402f-849c-3728ca4303f5',{method:'POST',headers:{'Content-Type':'application/json','X-Debug-Session-Id':'00a8c2'},body:JSON.stringify({sessionId:'00a8c2',hypothesisId:'A-B-C-E',location:'WorkspacePage.jsx:refreshSession',message:'session detail shapes',data:{detailType:det===null?'null':Array.isArray(det)?'array':typeof det,detailKeys:det&&typeof det==='object'?Object.keys(det):null,documentsType:det?.documents===null?'null':Array.isArray(det?.documents)?'array':typeof det?.documents,documentsCtor:det?.documents?.constructor?.name??null,masteryType:det?.mastery===null?'null':Array.isArray(det?.mastery)?'array':typeof det?.mastery,masteryCtor:det?.mastery?.constructor?.name??null,masteryKeys:det?.mastery&&typeof det.mastery==='object'&&!Array.isArray(det.mastery)?Object.keys(det.mastery).slice(0,8):null,attemptsType:det?.attempts===null?'null':Array.isArray(det?.attempts)?'array':typeof det?.attempts,questionsType:det?.questions===null?'null':Array.isArray(det?.questions)?'array':typeof det?.questions,codeSubmitted:codeResp?.submitted??null,codeType:codeResp?.code===null?'null':Array.isArray(codeResp?.code)?'array':typeof codeResp?.code,codeKeys:codeResp&&typeof codeResp==='object'?Object.keys(codeResp):null},timestamp:Date.now()})}).catch(()=>{});
      // #endregion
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
        <div className="xl:col-span-5 space-y-3">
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
            <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-100">
              <div className="font-semibold text-amber-300 mb-1">Language mismatch warning</div>
              <p>{languageMismatch.message}</p>
              <label className="mt-2 flex items-start gap-2 text-amber-200/90">
                <input type="checkbox" checked={mismatchAcknowledged} onChange={(e) => setMismatchAcknowledged(e.target.checked)} className="mt-0.5" />
                <span>I understand this mismatch and want to continue with the selected language ({detail.session.programming_language}).</span>
              </label>
            </div>
          ) : null}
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
