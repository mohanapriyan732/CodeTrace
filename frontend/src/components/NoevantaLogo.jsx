import { useCallback, useEffect, useId, useRef, useState } from 'react'

const N_PATH = 'M18 82V18h18l28 42V18h18v64H64L36 40v42H18Z'

const clamp = (value, min, max) => Math.min(max, Math.max(min, value))

function useReducedMotion() {
  const [reduced, setReduced] = useState(false)

  useEffect(() => {
    const media = window.matchMedia('(prefers-reduced-motion: reduce)')
    const update = () => setReduced(media.matches)
    update()
    media.addEventListener?.('change', update)
    return () => media.removeEventListener?.('change', update)
  }, [])

  return reduced
}

function FullArtwork() {
  const uid = useId().replace(/:/g, '')
  const topArc = `nv-top-${uid}`
  const bottomArc = `nv-bottom-${uid}`

  return (
    <svg viewBox="0 0 400 400" className="h-full w-full" aria-hidden="true" focusable="false">
      <defs>
        <path id={topArc} d="M161.18 55.11A150 150 0 0 1 344.89 238.82" fill="none" />
        <path id={bottomArc} d="M55.11 161.18A150 150 0 0 0 344.89 238.82" fill="none" />
      </defs>

      <g
        fill="currentColor"
        fontFamily="Inter, Noto Sans Tamil, system-ui, sans-serif"
        fontWeight="500"
      >
        <text fontSize="21" letterSpacing="6.5">
          <textPath href={`#${topArc}`} startOffset="50%" textAnchor="middle">
            NOEVANTA
          </textPath>
        </text>
        <text fontSize="10.5" letterSpacing="2.2" fontWeight="400">
          <textPath href={`#${bottomArc}`} startOffset="50%" textAnchor="middle">
            BEYOND INFORMATION. UNDERSTANDING
          </textPath>
        </text>
      </g>
    </svg>
  )
}

function RingArtwork({ variant = 'full' }) {
  const isFull = variant === 'full'
  return (
    <svg
      viewBox={isFull ? '0 0 400 400' : '0 0 200 200'}
      className="h-full w-full"
      aria-hidden="true"
      focusable="false"
    >
      <g fill="none" stroke="currentColor" strokeLinecap="round">
        {isFull ? (
          <>
            <path d="M250.9 281.4A96 96 0 0 1 118.6 149.1" strokeWidth="2.5" />
            <path d="M149.1 118.6A96 96 0 0 1 281.4 250.9" strokeWidth="2.5" />
            <path d="M113.7 150.5L150.5 113.7" strokeWidth="3.5" />
            <path d="M286.3 249.5L249.5 286.3" strokeWidth="3.5" />
          </>
        ) : (
          <>
            <path d="M134.97 155.97A66 66 0 0 1 44.03 65.03" strokeWidth="2.5" />
            <path d="M65.03 44.03A66 66 0 0 1 155.97 134.97" strokeWidth="2.5" />
            <path d="M40.6 66.06L66.06 40.6" strokeWidth="3" />
            <path d="M159.4 133.94L133.94 159.4" strokeWidth="3" />
          </>
        )}
      </g>
    </svg>
  )
}

function NArtwork({ variant = 'full' }) {
  const isFull = variant === 'full'
  return (
    <svg
      viewBox={isFull ? '0 0 400 400' : '0 0 200 200'}
      className="h-full w-full"
      aria-hidden="true"
      focusable="false"
    >
      <path
        d={N_PATH}
        fill="currentColor"
        transform={isFull ? 'translate(120 120) scale(1.6)' : 'translate(42.5 42.5) scale(1.15)'}
      />
    </svg>
  )
}

export default function NoevantaLogo({
  variant = 'full',
  size = 240,
  interactive = false,
  fill = false,
  className = '',
}) {
  const isFull = variant === 'full'
  const reducedMotion = useReducedMotion()
  const [rotation, setRotation] = useState({ x: 0, y: 0 })
  const [dragging, setDragging] = useState(false)
  const rotationRef = useRef(rotation)
  const dragRef = useRef(null)
  const frameRef = useRef(null)

  const updateRotation = useCallback((x, y) => {
    rotationRef.current = { x, y }
    setRotation({ x, y })
  }, [])

  const stopAnimation = useCallback(() => {
    if (frameRef.current) {
      cancelAnimationFrame(frameRef.current)
      frameRef.current = null
    }
  }, [])

  const settle = useCallback(
    (targetX, targetY, velocityX = 0, velocityY = 0) => {
      if (reducedMotion) {
        stopAnimation()
        updateRotation(targetX, targetY)
        return
      }
      stopAnimation()
      let x = rotationRef.current.x
      let y = rotationRef.current.y
      let vx = velocityX
      let vy = velocityY
      const stiffness = 0.1
      const damping = 0.8

      const tick = () => {
        vx = (vx + (targetX - x) * stiffness) * damping
        vy = (vy + (targetY - y) * stiffness) * damping
        x += vx
        y += vy
        updateRotation(x, y)
        if (
          Math.abs(targetX - x) < 0.1 &&
          Math.abs(targetY - y) < 0.1 &&
          Math.abs(vx) < 0.1 &&
          Math.abs(vy) < 0.1
        ) {
          updateRotation(targetX, targetY)
          frameRef.current = null
          return
        }
        frameRef.current = requestAnimationFrame(tick)
      }

      frameRef.current = requestAnimationFrame(tick)
    },
    [reducedMotion, stopAnimation, updateRotation],
  )

  useEffect(() => () => stopAnimation(), [stopAnimation])

  const handlePointerDown = (event) => {
    if (!interactive) return
    if (event.pointerType === 'mouse' && event.button !== 0) return
    event.currentTarget.setPointerCapture?.(event.pointerId)
    stopAnimation()
    dragRef.current = {
      pointerId: event.pointerId,
      startX: event.clientX,
      startY: event.clientY,
      originX: rotationRef.current.x,
      originY: rotationRef.current.y,
      lastX: event.clientX,
      lastY: event.clientY,
      lastTime: performance.now(),
      velocityX: 0,
      velocityY: 0,
    }
    setDragging(true)
  }

  const handlePointerMove = (event) => {
    const drag = dragRef.current
    if (!drag || drag.pointerId !== event.pointerId) return
    const now = performance.now()
    const elapsed = Math.max(1, now - drag.lastTime)
    const deltaX = event.clientX - drag.lastX
    const deltaY = event.clientY - drag.lastY

    drag.velocityX = (-deltaY / elapsed) * 12
    drag.velocityY = (deltaX / elapsed) * 12
    drag.lastX = event.clientX
    drag.lastY = event.clientY
    drag.lastTime = now

    const nextX = clamp(drag.originX - (event.clientY - drag.startY) * 0.4, -32, 32)
    const nextY = clamp(drag.originY + (event.clientX - drag.startX) * 0.5, -90, 90)
    updateRotation(nextX, nextY)
  }

  const handlePointerEnd = (event) => {
    const drag = dragRef.current
    if (!drag || drag.pointerId !== event.pointerId) return
    dragRef.current = null
    setDragging(false)
    const speed = Math.hypot(drag.velocityX, drag.velocityY)
    const velocityX = clamp(drag.velocityX, -8, 8)
    const velocityY = clamp(drag.velocityY, -8, 8)
    settle(0, 0, speed > 0.5 ? velocityX : 0, speed > 0.5 ? velocityY : 0)
  }

  const layers = isFull
    ? [
        { key: 'outer', depth: -26, content: <FullArtwork /> },
        { key: 'ring', depth: 0, content: <RingArtwork variant="full" /> },
        { key: 'core', depth: 26, content: <NArtwork variant="full" /> },
      ]
    : [
        { key: 'ring', depth: 0, content: <RingArtwork variant="icon" /> },
        { key: 'core', depth: 14, content: <NArtwork variant="icon" /> },
      ]

  return (
    <div
      className={`relative inline-block select-none text-slate-100 ${className}`}
      style={{
        width: fill ? '100%' : `${size}px`,
        maxWidth: '100%',
        aspectRatio: '1 / 1',
        perspective: '800px',
        touchAction: interactive ? 'none' : 'auto',
        cursor: interactive ? (dragging ? 'grabbing' : 'grab') : 'default',
      }}
      role="img"
      aria-label="Noevanta logo"
      data-variant={variant}
      data-interactive={interactive ? 'true' : 'false'}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerEnd}
      onPointerCancel={handlePointerEnd}
    >
      <div
        className="absolute inset-0"
        style={{
          transformStyle: 'preserve-3d',
          transform: `rotateX(${rotation.x}deg) rotateY(${rotation.y}deg)`,
          willChange: 'transform',
        }}
      >
        {layers.map((layer) => (
          <div
            key={layer.key}
            className="absolute inset-0"
            style={{
              transform: `translateZ(${layer.depth}px)`,
              transformStyle: 'preserve-3d',
            }}
          >
            {layer.content}
          </div>
        ))}
      </div>
    </div>
  )
}
