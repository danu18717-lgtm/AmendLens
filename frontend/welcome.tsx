import { useEffect } from 'react'

type WelcomeScreenProps = {
  onDone: () => void
}

export function WelcomeScreen({ onDone }: WelcomeScreenProps) {
  useEffect(() => {
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    const timer = window.setTimeout(onDone, reduced ? 400 : 2500)
    return () => window.clearTimeout(timer)
  }, [onDone])

  return (
    <div className="welcome-shell" onClick={onDone} role="status" aria-live="polite">
      <div className="welcome-inner">
        <div className="welcome-glow" aria-hidden="true" />
        <svg className="welcome-emblem" viewBox="0 0 140 140" width="112" height="112" aria-hidden="true">
          <defs>
            <linearGradient id="alGold" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#FFE5A0" />
              <stop offset="55%" stopColor="#F4C35B" />
              <stop offset="100%" stopColor="#B88635" />
            </linearGradient>
          </defs>
          {/* Stage 2: Circular magnifying glass lens (clockwise) */}
          <circle className="welcome-lens" cx="62" cy="60" r="36" fill="none" stroke="url(#alGold)" strokeWidth="4.2" strokeLinecap="round" />
          {/* Stage 3: Diagonal handle assembly */}
          <line className="welcome-handle-neck" x1="87.5" y1="85.5" x2="96" y2="94" stroke="url(#alGold)" strokeWidth="4.2" strokeLinecap="round" />
          <line className="welcome-handle-grip" x1="97" y1="95" x2="115" y2="113" stroke="url(#alGold)" strokeWidth="7.5" strokeLinecap="round" />
          {/* Stage 4: Balanced scales of justice inside the lens */}
          <g className="welcome-scales">
            <line className="welcome-pillar" x1="62" y1="36" x2="62" y2="79" stroke="url(#alGold)" strokeWidth="2.8" strokeLinecap="round" />
            <line className="welcome-base" x1="50" y1="79" x2="74" y2="79" stroke="url(#alGold)" strokeWidth="3.2" strokeLinecap="round" />
            <g className="welcome-beam-group">
              <path className="welcome-beam" d="M42 46 Q52 43 62 43 Q72 43 82 46" fill="none" stroke="url(#alGold)" strokeWidth="2.6" strokeLinecap="round" />
              <path className="welcome-pan" d="M42 46 L35 61 H49 Z" fill="none" stroke="url(#alGold)" strokeWidth="2" strokeLinejoin="round" />
              <path className="welcome-pan" d="M82 46 L75 61 H89 Z" fill="none" stroke="url(#alGold)" strokeWidth="2" strokeLinejoin="round" />
            </g>
          </g>
        </svg>
        <h1 className="welcome-title">AmendLens</h1>
        <p className="welcome-tagline">Know Your Rights. Understand Your Laws.</p>
      </div>
    </div>
  )
}
