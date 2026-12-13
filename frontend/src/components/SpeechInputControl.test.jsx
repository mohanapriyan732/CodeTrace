import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import SpeechInputControl from './SpeechInputControl'

describe('SpeechInputControl', () => {
  it('renders a compact microphone inside the answer textarea container', () => {
    const html = renderToStaticMarkup(
      <SpeechInputControl id="answer" value="Typed answer" onChange={() => {}} language="en" />,
    )
    expect(html).toContain('<textarea')
    expect(html).toContain('Typed answer')
    expect(html).toContain('items-center justify-between')
    expect(html).toContain('h-9 w-9')
    expect(html).toContain('rounded-full')
    expect(html).toContain('aria-label="Speak your answer')
    expect(html).toContain('disabled')
  })

  it('keeps Tamil Unicode and shows a Tamil microphone label', () => {
    const html = renderToStaticMarkup(
      <SpeechInputControl id="answer" value="தமிழ் பதில்" onChange={() => {}} language="ta" />,
    )
    expect(html).toContain('தமிழ் பதில்')
    expect(html).toContain('உங்கள் பதிலைப் பேசுங்கள்')
  })
})
