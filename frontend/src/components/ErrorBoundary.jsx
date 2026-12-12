import { useState } from 'react'
import { AlertTriangle } from 'lucide-react'

export default function ErrorBoundary({ children, fallback }) {
  const [hasError, setHasError] = useState(null)
  const [error, setError] = useState(null)

  if (hasError) {
    if (typeof fallback === 'function') {
      return fallback(error)
    }
    return (
      <div className="min-h-screen bg-charcoal-950 text-slate-100 flex flex-col items-center justify-center p-6">
        <AlertTriangle className="mb-4 h-8 w-8 text-rose-400" />
        <h1 className="text-xl font-bold text-slate-100 mb-2">Something went wrong</h1>
        <p className="text-sm text-slate-400 max-w-md text-center mb-4">
          {error?.message || 'An unexpected error occurred while rendering.'}
        </p>
        <button
          onClick={() => {
            setHasError(null)
            setError(null)
            window.location.reload()
          }}
          className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-500 transition"
        >
          Refresh Page
        </button>
      </div>
    )
  }

  return children
}

export class ErrorBoundaryClass extends React.Component {
  state = { hasError: null, error: null, errorInfo: null }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, errorInfo) {
    this.setState({ errorInfo })
  }

  render() {
    const { fallback } = this.props
    if (this.state.hasError) {
      if (typeof fallback === 'function') {
        return fallback(this.state.error)
      }
      return (
        <div className="min-h-screen bg-charcoal-950 text-slate-100 flex flex-col items-center justify-center p-6">
          <AlertTriangle className="mb-4 h-8 w-8 text-rose-400" />
          <h1 className="text-xl font-bold text-slate-100 mb-2">Something went wrong</h1>
          <p className="text-sm text-slate-400 max-w-md text-center mb-4">
            {this.state.error?.message || 'An unexpected error occurred while rendering.'}
          </p>
          <button
            onClick={() => {
              this.setState({ hasError: null, error: null, errorInfo: null })
              window.location.reload()
            }}
            className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-500 transition"
          >
            Refresh Page
          </button>
        </div>
      )
    }

    return this.props.children
  }
}