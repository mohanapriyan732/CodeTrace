import { useEffect, useRef } from 'react'
import Editor from '@monaco-editor/react'
import { CheckCircle2, FileCode2, Sparkles } from 'lucide-react'
import { useTheme } from '../theme'

const SAMPLE_CODES = {
  python: `def binary_search(arr, target):
    low = 0
    high = len(arr) - 1
    while low <= high:
        mid = low + (high - low) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1`,
  javascript: `function binarySearch(arr, target) {
  let low = 0;
  let high = arr.length - 1;
  while (low <= high) {
    const mid = low + Math.floor((high - low) / 2);
    if (arr[mid] === target) return mid;
    if (arr[mid] < target) low = mid + 1;
    else high = mid - 1;
  }
  return -1;
}`,
  cpp: `int binarySearch(const vector<int>& arr, int target) {
    int low = 0, high = (int)arr.size() - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (arr[mid] == target) return mid;
        else if (arr[mid] < target) low = mid + 1;
        else high = mid - 1;
    }
    return -1;
}`,
}

export default function CodeEditorPane({
  code,
  onChangeCode,
  language,
  targetLine,
  codeSaved,
  submittingCode,
  onSubmitCode,
}) {
  const editorRef = useRef(null)
  const monacoRef = useRef(null)
  const decorationsRef = useRef([])
  const [theme] = useTheme()

  useEffect(() => {
    const editor = editorRef.current
    const monaco = monacoRef.current
    if (!editor || !monaco) return

    if (targetLine && targetLine >= 1) {
      decorationsRef.current = editor.deltaDecorations(decorationsRef.current, [
        {
          range: new monaco.Range(targetLine, 1, targetLine, 1),
          options: {
            isWholeLine: true,
            className: 'monaco-line-highlight',
          },
        },
      ])
      editor.revealLineInCenter(targetLine)
    } else {
      decorationsRef.current = editor.deltaDecorations(decorationsRef.current, [])
    }
  }, [targetLine, code])

  const monacoLang =
    language?.toLowerCase() === 'c++' || language?.toLowerCase() === 'cpp'
      ? 'cpp'
      : language?.toLowerCase() || 'python'

  const loadSample = () => {
    const sample = SAMPLE_CODES[monacoLang] || SAMPLE_CODES.python
    onChangeCode(sample)
  }

  return (
    <section className="flex flex-col rounded-xl border border-charcoal-700 bg-charcoal-900 overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-charcoal-700 bg-charcoal-850 px-4 py-3">
        <div className="flex items-center gap-2">
          <FileCode2 className="h-4 w-4 text-teal-400" />
          <h2 className="text-sm font-semibold text-slate-100">Code Editor</h2>
          <span className="rounded bg-charcoal-800 px-2 py-0.5 text-xs font-mono text-sky-400">
            {language}
          </span>
          {targetLine ? (
            <span className="rounded bg-teal-500/15 border border-teal-500/40 px-2 py-0.5 text-xs font-mono text-teal-300">
              Target Line {targetLine}
            </span>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={loadSample}
            className="rounded-lg border border-charcoal-700 bg-charcoal-800 px-2.5 py-1 text-xs font-medium text-slate-300 hover:border-sky-500/40 hover:text-sky-300 transition"
          >
            Load Binary Search Sample
          </button>
          <button
            type="button"
            onClick={onSubmitCode}
            disabled={submittingCode || !code.trim()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50 transition"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {submittingCode ? 'Saving...' : 'Submit Code'}
          </button>
        </div>
      </div>

      <div className="h-[420px] lg:h-[520px] w-full">
        <Editor
          height="100%"
          language={monacoLang}
          value={code}
          onChange={(val) => onChangeCode(val ?? '')}
          theme={theme === 'dark' ? 'vs-dark' : 'light'}
          onMount={(editor, monaco) => {
            editorRef.current = editor
            monacoRef.current = monaco
          }}
          options={{
            minimap: { enabled: false },
            fontSize: 13,
            fontFamily: "'IBM Plex Mono', 'JetBrains Mono', monospace",
            lineNumbers: 'on',
            scrollBeyondLastLine: false,
            automaticLayout: true,
            padding: { top: 12 },
          }}
        />
      </div>

      <div className="flex items-center justify-between border-t border-charcoal-700 bg-charcoal-850 px-4 py-2 text-xs text-slate-400">
        <span>{code.split('\n').length} lines</span>
        {codeSaved ? (
          <span className="inline-flex items-center gap-1 text-teal-400">
            <CheckCircle2 className="h-3.5 w-3.5" /> Code saved to session
          </span>
        ) : (
          <span>Submit your code before generating a viva question</span>
        )}
      </div>
    </section>
  )
}
