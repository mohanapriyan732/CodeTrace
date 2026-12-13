import { CalendarClock, CheckCircle2, RotateCcw, Trophy } from 'lucide-react'
import { reviewOutcomeMessage } from '../learningCopy'

const STYLES = {
  advanced: {
    box: 'border-sky-500/40 bg-sky-500/10 text-sky-100',
    icon: CalendarClock,
    iconClass: 'text-sky-300',
  },
  mastered: {
    box: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-100',
    icon: Trophy,
    iconClass: 'text-emerald-300',
  },
  reset: {
    box: 'border-amber-500/40 bg-amber-500/10 text-amber-100',
    icon: RotateCcw,
    iconClass: 'text-amber-300',
  },
}

export default function ReviewOutcomeBanner({ outcome, language = 'en' }) {
  const message = reviewOutcomeMessage(outcome, language)
  if (!message) return null
  const style = STYLES[outcome.action] || STYLES.advanced
  const Icon = style.icon || CheckCircle2
  return (
    <div role="status" className={`nv-enter flex items-start gap-2 rounded-lg border p-3 text-xs ${style.box}`}>
      <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${style.iconClass}`} />
      <div>
        <div className="font-semibold">
          {language === 'ta' ? 'மீள்பார்வை புதுப்பிப்பு' : 'Review update'}
        </div>
        <p className="mt-0.5 leading-relaxed">{message}</p>
      </div>
    </div>
  )
}
