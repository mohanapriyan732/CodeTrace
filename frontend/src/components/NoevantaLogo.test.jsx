import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import NoevantaLogo from './NoevantaLogo'

describe('NoevantaLogo', () => {
  it('renders the full seal with the curved wordmark and tagline', () => {
    const html = renderToStaticMarkup(<NoevantaLogo variant="full" size={240} />)

    expect(html).toContain('viewBox="0 0 400 400"')
    expect(html).toContain('NOEVANTA')
    expect(html).toContain('BEYOND INFORMATION. UNDERSTANDING')
    expect(html).toContain('data-variant="full"')
  })

  it('renders the compact icon without the outer text', () => {
    const html = renderToStaticMarkup(<NoevantaLogo variant="icon" size={32} />)

    expect(html).toContain('viewBox="0 0 200 200"')
    expect(html).not.toContain('NOEVANTA')
    expect(html).not.toContain('BEYOND INFORMATION')
  })

  it('is transparent and uses currentColor instead of an image background', () => {
    const html = renderToStaticMarkup(<NoevantaLogo variant="icon" />)

    expect(html).not.toContain('<rect')
    expect(html).toContain('currentColor')
  })
})
