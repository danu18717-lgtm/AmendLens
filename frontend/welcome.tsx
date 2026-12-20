import { useEffect } from 'react'

type WelcomeScreenProps = {
  onDone: () => void
}

export function WelcomeScreen({ onDone }: WelcomeScreenProps) {
  useEffect(() => {
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    const timer = window.setTimeout(onDone, reduced ? 400 : 2200)
    return () => window.clearTimeout(timer)
  }, [onDone])

  return (
    <div className="welcome-shell" onClick={onDone} role="status" aria-live="polite">
      <div className="welcome-inner">
        <svg className="welcome-emblem" viewBox="0 0 120 120" width="96" height="96" aria-hidden="true">
          <circle className="welcome-ring" cx="60" cy="60" r="52" fill="none" stroke="#d4af37" strokeWidth="2" />
          <path className="welcome-stroke" d="M60 26 V84 M38 42 H82 M44 42 L34 64 H54 Z M76 42 L66 64 H86 Z M42 84 H78"
            fill="none" stroke="#d4af37" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
          <path className="welcome-stroke" d="M30 88 Q45 80 60 88 Q75 80 90 88"
            fill="none" stroke="#f3e5ab" strokeWidth="2" strokeLinecap="round" />
        </svg>
        <h1 className="welcome-title">AmendLens</h1>
        <p className="welcome-tagline">Know Your Rights. Understand Your Laws.</p>
      </div>
    </div>
  )
}
