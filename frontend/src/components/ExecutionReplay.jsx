import { useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, CheckCircle2, Eye, Play, RotateCcw, ShieldAlert, Sparkles } from 'lucide-react'
import { api } from '../api/client'

const variableEntries = (variables) =>
  Array.isArray(variables)
    ? variables.map((item) => [item.name, item.value])
    : Object.entries(variables || {})

export default function ExecutionReplay({ activeSessionId = null }) {
  const [scenarios, setScenarios] = useState([])
  const [selectedId, setSelectedId] = useState('binary-search-trace')
  const [trace, setTrace] = useState(null)
  const [stepIndex, setStepIndex] = useState(0)
  const [prediction, setPrediction] = useState('')
  const [predictionFeedback, setPredictionFeedback] = useState(null)
  const [revealed, setRevealed] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .listReplayScenarios()
      .then((list) => {
        // #region agent log
        fetch('http://127.0.0.1:7366/ingest/ddc79d7a-acf2-402f-849c-3728ca4303f5',{method:'POST',headers:{'Content-Type':'application/json','X-Debug-Session-Id':'00a8c2'},body:JSON.stringify({sessionId:'00a8c2',hypothesisId:'G',location:'ExecutionReplay.jsx:scenarios',message:'replay scenario list',data:{listIsArray:Array.isArray(list),listType:list===null?'null':typeof list,listKeys:list&&typeof list==='object'&&!Array.isArray(list)?Object.keys(list).slice(0,8):null},timestamp:Date.now()})}).catch(()=>{});
        // #endregion
        setScenarios(list)
        if (list.length > 0) loadScenario(list[0].scenario_id)
      })
      .catch((err) => setError(err.message))
  }, [])

  const loadScenario = async (id) => {
    setLoading(true)
    setError('')
    try {
      const data = await api.getReplayScenario(id)
      // #region agent log
      fetch('http://127.0.0.1:7366/ingest/ddc79d7a-acf2-402f-849c-3728ca4303f5',{method:'POST',headers:{'Content-Type':'application/json','X-Debug-Session-Id':'00a8c2'},body:JSON.stringify({sessionId:'00a8c2',hypothesisId:'G',location:'ExecutionReplay.jsx:loadScenario',message:'replay trace shapes',data:{codeLinesIsArray:Array.isArray(data?.code_lines),codeLinesType:data?.code_lines===null?'null':typeof data?.code_lines,stepsIsArray:Array.isArray(data?.steps),firstBeforeType:data?.steps?.[0]?.variables_before===null?'null':Array.isArray(data?.steps?.[0]?.variables_before)?'array':typeof data?.steps?.[0]?.variables_before,firstAfterType:data?.steps?.[0]?.variables_after===null?'null':Array.isArray(data?.steps?.[0]?.variables_after)?'array':typeof data?.steps?.[0]?.variables_after},timestamp:Date.now()})}).catch(()=>{});
      // #endregion
      setSelectedId(id)
      setTrace(data)
      setStepIndex(0)
      setPrediction('')
      setPredictionFeedback(null)
      setRevealed(false)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const runStaticAnalysis = async () => {
    if (!activeSessionId) return
    setLoading(true)
    setError('')
    try {
      const data = await api.analyzeSessionReplay(activeSessionId)
      setSelectedId('static-ai')
      setTrace(data)
      setStepIndex(0)
      setPrediction('')
      setPredictionFeedback(null)
      setRevealed(false)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const currentStep = trace?.steps?.[stepIndex] || null

  const checkPrediction = () => {
    if (!currentStep) return
    const expected = String(currentStep.expected_prediction_value).trim().toLowerCase()
    const actual = prediction.trim().toLowerCase()
    if (!actual) return
    if (actual === expected) {
      setPredictionFeedback({
        correct: true,
        message: `Exact match! ${currentStep.expected_prediction_key} becomes ${currentStep.expected_prediction_value}.`,
      })
    } else {
      setPredictionFeedback({
        correct: false,
        message: `You predicted "${prediction.trim()}", while the transition produces ${currentStep.expected_prediction_key} = ${currentStep.expected_prediction_value}. Read the transition below.`,
      })
    }
    setRevealed(true)
  }

  const goStep = (nextIdx) => {
    setStepIndex(nextIdx)
    setPrediction('')
    setPredictionFeedback(null)
    setRevealed(false)
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-100 flex items-center gap-2">
            <Play className="h-6 w-6 text-teal-400" /> Execution Replay
          </h1>
          <p className="text-sm text-slate-400">
            Predict variable state transitions before revealing the step explanation.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {scenarios.map((s) => (
            <button
              key={s.scenario_id}
              onClick={() => loadScenario(s.scenario_id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium border transition ${
                selectedId === s.scenario_id
                  ? 'border-teal-500/50 bg-teal-500/15 text-teal-300'
                  : 'border-charcoal-700 bg-charcoal-850 text-slate-300 hover:border-charcoal-600'
              }`}
            >
              {s.scenario_id === 'binary-search-trace' ? 'Binary Search Trace' : 'Two Pointers Trace'}
            </button>
          ))}
          {activeSessionId ? (
            <button
              onClick={runStaticAnalysis}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-sky-400 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" /> Trace My Session Code (AI)
            </button>
          ) : null}
        </div>
      </div>

      {error ? (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">
          {error}
        </div>
      ) : null}

      {trace ? (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-charcoal-700 bg-charcoal-900 px-4 py-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-100">{trace.title}</h2>
              <div className="mt-0.5 flex items-center gap-1.5 text-xs text-slate-400">
                <ShieldAlert className="h-3.5 w-3.5 text-sky-400" />
                <span>{trace.disclaimer}</span>
              </div>
            </div>
            <span className="rounded-full border border-teal-500/40 bg-teal-500/10 px-2.5 py-0.5 text-xs font-mono text-teal-300">
              Step {stepIndex + 1} / {trace.steps.length}
            </span>
          </div>

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            {/* Code Lines Panel */}
            <div className="rounded-xl border border-charcoal-700 bg-charcoal-900 overflow-hidden">
              <div className="border-b border-charcoal-700 bg-charcoal-850 px-4 py-2.5 text-xs font-semibold text-slate-300">
                Source Lines (Active Target: Line {currentStep?.target_line})
              </div>
              <div className="p-3 font-mono text-xs sm:text-sm space-y-0.5 overflow-x-auto">
                {trace.code_lines.map((line, i) => {
                  const lineNo = i + 1
                  const active = currentStep?.target_line === lineNo
                  return (
                    <div
                      key={lineNo}
                      className={`flex items-center gap-3 rounded px-2.5 py-1 transition ${
                        active
                          ? 'bg-teal-500/20 border-l-2 border-teal-400 text-teal-100 font-medium'
                          : 'text-slate-300'
                      }`}
                    >
                      <span className="w-6 shrink-0 text-right text-slate-500 select-none">{lineNo}</span>
                      <pre className="whitespace-pre">{line || ' '}</pre>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Interactive Prediction & State Panel */}
            {currentStep ? (
              <div className="flex flex-col justify-between gap-4 rounded-xl border border-charcoal-700 bg-charcoal-900 p-4 sm:p-5">
                <div className="space-y-4">
                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-sky-400">
                      Current Operation (Line {currentStep.target_line})
                    </div>
                    <p className="mt-1 text-sm font-medium text-slate-100">{currentStep.operation}</p>
                  </div>

                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="rounded-lg border border-charcoal-700 bg-charcoal-850 p-3">
                      <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                        Variables Before
                      </div>
                      <div className="space-y-1 font-mono text-xs">
                        {variableEntries(currentStep.variables_before).map(([k, v]) => (
                          <div key={k} className="flex justify-between">
                            <span className="text-slate-400">{k}</span>
                            <span className="text-slate-100">{v}</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="rounded-lg border border-charcoal-700 bg-charcoal-850 p-3">
                      <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-teal-400">
                        Variables After
                      </div>
                      {revealed ? (
                        <div className="space-y-1 font-mono text-xs">
                          {variableEntries(currentStep.variables_after).map(([k, v]) => {
                              const beforeEntries = Object.fromEntries(variableEntries(currentStep.variables_before))
                              const changed = beforeEntries[k] !== v
                            return (
                              <div key={k} className="flex justify-between">
                                <span className="text-slate-400">{k}</span>
                                <span className={changed ? 'text-teal-300 font-semibold' : 'text-slate-200'}>
                                  {v}
                                </span>
                              </div>
                            )
                          })}
                        </div>
                      ) : (
                        <div className="flex h-20 items-center justify-center text-center text-xs text-slate-500">
                          Predict the next value below to reveal post-step state
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="rounded-xl border border-sky-500/30 bg-sky-500/5 p-3.5 space-y-2.5">
                    <div className="text-xs font-semibold text-sky-300">
                      Predict Next State: {currentStep.prediction_prompt}
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <input
                        type="text"
                        value={prediction}
                        onChange={(e) => setPrediction(e.target.value)}
                        placeholder={`Enter value for ${currentStep.expected_prediction_key}`}
                        className="flex-1 min-w-[160px] rounded-lg border border-charcoal-700 bg-charcoal-950 px-3 py-1.5 font-mono text-xs text-slate-100 focus:border-teal-500 focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={checkPrediction}
                        disabled={!prediction.trim()}
                        className="inline-flex items-center gap-1 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" /> Check Prediction
                      </button>
                      {!revealed ? (
                        <button
                          type="button"
                          onClick={() => setRevealed(true)}
                          className="inline-flex items-center gap-1 rounded-lg border border-charcoal-700 bg-charcoal-800 px-3 py-1.5 text-xs text-slate-300 hover:text-slate-100"
                        >
                          <Eye className="h-3.5 w-3.5" /> Reveal
                        </button>
                      ) : null}
                    </div>

                    {predictionFeedback ? (
                      <div
                        className={`rounded-lg p-2.5 text-xs ${
                          predictionFeedback.correct
                            ? 'bg-emerald-500/15 text-emerald-200 border border-emerald-500/30'
                            : 'bg-amber-500/15 text-amber-200 border border-amber-500/30'
                        }`}
                      >
                        {predictionFeedback.message}
                      </div>
                    ) : null}
                  </div>

                  {revealed ? (
                    <div className="rounded-lg border border-charcoal-700 bg-charcoal-850 p-3 text-xs leading-relaxed text-slate-200">
                      <span className="font-semibold text-teal-400">Transition Explanation: </span>
                      {currentStep.explanation}
                    </div>
                  ) : null}
                </div>

                <div className="flex items-center justify-between border-t border-charcoal-700 pt-3">
                  <button
                    type="button"
                    disabled={stepIndex === 0}
                    onClick={() => goStep(stepIndex - 1)}
                    className="inline-flex items-center gap-1 rounded-lg border border-charcoal-700 bg-charcoal-800 px-3 py-1.5 text-xs font-medium text-slate-200 disabled:opacity-40"
                  >
                    <ArrowLeft className="h-3.5 w-3.5" /> Previous
                  </button>
                  <button
                    type="button"
                    onClick={() => goStep(0)}
                    className="inline-flex items-center gap-1 text-xs text-slate-400 hover:text-slate-200"
                  >
                    <RotateCcw className="h-3.5 w-3.5" /> Restart
                  </button>
                  <button
                    type="button"
                    disabled={stepIndex >= trace.steps.length - 1}
                    onClick={() => goStep(stepIndex + 1)}
                    className="inline-flex items-center gap-1 rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-sky-400 disabled:opacity-40"
                  >
                    Next Step <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  )
}
