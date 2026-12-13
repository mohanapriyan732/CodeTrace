const DAY_MS = 24 * 60 * 60 * 1000

export const speechCopy = (language) =>
  language === 'ta'
    ? {
        speak: 'உங்கள் பதிலைப் பேசுங்கள்',
        stop: 'பதிவை நிறுத்து',
        listening: 'கேட்கிறது…',
        requesting: 'மைக்ரோஃபோன் அனுமதி கோரப்படுகிறது…',
        unsupported: 'இந்த உலாவியில் பேச்சு அறிதல் ஆதரிக்கப்படவில்லை. தட்டச்சு செய்யலாம்.',
        permission: 'மைக்ரோஃபோன் அணுகல் தடுக்கப்பட்டுள்ளது. இந்த தளத்திற்கு உலாவி அமைப்புகளில் அனுமதித்து மீண்டும் முயற்சிக்கவும்.',
        speechBlocked: 'மைக்ரோஃபோன் அனுமதிக்கப்பட்டுள்ளது, ஆனால் உலாவியின் பேச்சுச் சேவை தடுக்கப்பட்டுள்ளது. Chrome அல்லது Edge பயன்படுத்தவும் அல்லது தட்டச்சு செய்யவும்.',
        audioCapture: 'மைக்ரோஃபோன் கிடைக்கவில்லை அல்லது வேறு பயன்பாட்டில் உள்ளது.',
        serviceBlocked: 'உலாவியின் பேச்சுச் சேவை கிடைக்கவில்லை.',
        insecureContext: 'குரல் உள்ளீட்டிற்கு HTTPS அல்லது localhost தேவை.',
        noSpeech: 'பேச்சு கேட்கப்படவில்லை. மீண்டும் முயற்சிக்கவும்.',
        network: 'பேச்சுச் சேவையை அணுக முடியவில்லை. இணைப்பைச் சரிபார்க்கவும்.',
        error: 'பேச்சை அறிய முடியவில்லை. தட்டச்சு செய்த பதில் பாதுகாக்கப்பட்டுள்ளது.',
      }
    : {
        speak: 'Speak your answer',
        stop: 'Stop recording',
        listening: 'Listening…',
        requesting: 'Requesting microphone access…',
        unsupported: 'Speech recognition is not supported in this browser. You can still type.',
        permission: 'Microphone access is blocked. Allow it for this site in browser settings, then retry.',
        speechBlocked: "Microphone access is allowed, but the browser's speech service is blocked. Try Chrome or Edge, or type your answer.",
        audioCapture: 'No microphone was found, or it is being used by another app.',
        serviceBlocked: "The browser's speech service is unavailable.",
        insecureContext: 'Voice input requires HTTPS or localhost.',
        noSpeech: 'No speech was detected. Try again.',
        network: 'The speech service could not be reached. Check your connection.',
        error: 'Speech recognition failed. Your typed answer is preserved.',
      }

export function speechErrorMessage(code, copy) {
  if (code === 'not-allowed') return copy.permission
  if (code === 'speech-blocked') return copy.speechBlocked
  if (code === 'service-not-allowed') return copy.serviceBlocked
  if (code === 'audio-capture') return copy.audioCapture
  if (code === 'insecure-context') return copy.insecureContext
  if (code === 'no-speech') return copy.noSpeech
  if (code === 'network') return copy.network
  return copy.error
}

export const reviewCopy = (language) =>
  language === 'ta'
    ? {
        advanced3: 'நன்று. அடுத்த மீள்பார்வை 3 நாட்களில் திட்டமிடப்பட்டுள்ளது.',
        advanced7: 'சிறப்பு. அடுத்த மீள்பார்வை 7 நாட்களில் திட்டமிடப்பட்டுள்ளது.',
        mastered: 'கருத்து தேர்ச்சி பெற்றது. இது செயலில் உள்ள மீள்பார்வைப் பட்டியலிலிருந்து நீக்கப்பட்டது.',
        reset: 'இந்தக் கருத்துக்கு மேலும் பயிற்சி தேவை. நாளைக்கு மீண்டும் மீள்பார்வை திட்டமிடப்பட்டுள்ளது.',
      }
    : {
        advanced3: 'Good work. Your next review is scheduled in 3 days.',
        advanced7: 'Excellent. Your next review is scheduled in 7 days.',
        mastered: 'Concept mastered. It has been removed from your active review queue.',
        reset: 'This concept needs more practice. It has been scheduled for another review tomorrow.',
      }

export function reviewOutcomeMessage(outcome, language) {
  if (!outcome) return ''
  const copy = reviewCopy(language)
  if (outcome.action === 'mastered') return copy.mastered
  if (outcome.action === 'reset') return copy.reset
  if (outcome.action === 'advanced') {
    return outcome.interval_days === 7 ? copy.advanced7 : copy.advanced3
  }
  return ''
}

export const dashboardReviewCopy = {
  en: {
    code: 'en',
    languageName: 'English',
    title: 'Spaced Repetition',
    subtitle: 'Strengthen what you have learned through timely revision.',
    dueNow: 'Due now',
    upcoming: 'Upcoming reviews',
    reviewNow: 'Review Now',
    material: 'Material',
    lastScore: 'Last score',
    step: (stage) => `Step ${stage}/3 · ${[1, 3, 7][stage - 1]}d`,
    due: 'Due now',
    dueToday: 'Due today',
    lessThanDay: 'Returns in less than a day',
    returnsIn: (days) => (days === 1 ? 'Returns in 1 day' : `Returns in ${days} days`),
    overdue: (days) => (days === 1 ? 'Overdue by 1 day' : `Overdue by ${days} days`),
    emptyTitle: "You're all caught up.",
    emptyDesc: 'Topics that need more practice will appear here automatically.',
    browse: 'Browse study materials',
    loadError: 'Could not load your review queue.',
    retry: 'Retry',
    fastForward: 'Demo: Fast-forward review',
    fastForwardConfirm: 'Make this upcoming review due now? Its stage and score will not change.',
    cancel: 'Cancel',
    fastForwardDone: 'Review moved to due now.',
    fastForwardError: 'Could not fast-forward this review.',
    noMaterial: 'Source material is no longer available.',
    mastered: 'Mastered',
    activeCount: 'Active',
    dueCount: 'Due',
    masteredCount: 'Mastered',
  },
  ta: {
    code: 'ta',
    languageName: 'தமிழ்',
    title: 'இடைவெளி மீள்பயிற்சி',
    subtitle: 'கற்றதைத் தக்கவைக்க சரியான நேரத்தில் மீள்பார்வை செய்யுங்கள்.',
    dueNow: 'இப்போது செய்ய வேண்டியவை',
    upcoming: 'வரவிருக்கும் மீள்பார்வைகள்',
    reviewNow: 'இப்போது மீள்பார்வை',
    material: 'பாடப்பொருள்',
    lastScore: 'கடைசி மதிப்பெண்',
    step: (stage) => `படி ${stage}/3 · ${[1, 3, 7][stage - 1]} நாள்`,
    due: 'இப்போது செய்ய வேண்டியது',
    dueToday: 'இன்று செய்ய வேண்டியது',
    lessThanDay: 'ஒரு நாளுக்குள் திரும்பும்',
    returnsIn: (days) => (days === 1 ? '1 நாளில் திரும்பும்' : `${days} நாட்களில் திரும்பும்`),
    overdue: (days) => (days === 1 ? '1 நாள் தாமதம்' : `${days} நாட்கள் தாமதம்`),
    emptyTitle: 'நீங்கள் முழுமையாக உள்ளீர்கள்.',
    emptyDesc: 'மேலும் பயிற்சி தேவைப்படும் தலைப்புகள் இங்கே தானாகத் தோன்றும்.',
    browse: 'பாடப்பொருட்களைப் பார்க்க',
    loadError: 'மீள்பார்வைப் பட்டியலை ஏற்ற முடியவில்லை.',
    retry: 'மீண்டும் முயற்சி',
    fastForward: 'டெமோ: மீள்பார்வையை முன்னோக்கி நகர்த்து',
    fastForwardConfirm: 'இந்த மீள்பார்வையை இப்போது செய்ய வேண்டியதாக மாற்றவா? படிநிலையும் மதிப்பெண்ணும் மாறாது.',
    cancel: 'ரத்து',
    fastForwardDone: 'மீள்பார்வை இப்போது செய்ய வேண்டியதாக மாற்றப்பட்டது.',
    fastForwardError: 'இந்த மீள்பார்வையை முன்னோக்கி நகர்த்த முடியவில்லை.',
    noMaterial: 'மூலப் பாடப்பொருள் இனி கிடைக்கவில்லை.',
    mastered: 'தேர்ச்சி',
    activeCount: 'செயலில்',
    dueCount: 'செய்ய வேண்டியவை',
    masteredCount: 'தேர்ச்சி',
  },
}

export function formatReviewCountdown(nextReviewAt, nowMs, copy) {
  if (!nextReviewAt) return ''
  const target = new Date(nextReviewAt).getTime()
  if (Number.isNaN(target)) return ''
  const diff = target - nowMs
  if (diff <= 0) {
    const overdueDays = Math.floor(Math.abs(diff) / DAY_MS)
    if (overdueDays >= 1) return copy.overdue(overdueDays)
    return copy.dueToday
  }
  if (diff < DAY_MS) return copy.lessThanDay
  return copy.returnsIn(Math.max(1, Math.round(diff / DAY_MS)))
}
