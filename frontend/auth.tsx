import { Eye, EyeOff, Lock, LogIn, Mail, User, UserPlus } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { supabase, supabaseConfigured } from './supabase'
import type { Language } from './content'

type AuthScreenProps = {
  language: Language
  onGuest: () => void
  onAuthenticated: () => void
}

const authCopy = {
  en: {
    subtitle: 'Indian Legal Awareness & Constitutional Assistant',
    loginTab: 'Sign In',
    registerTab: 'Create Account',
    fullName: 'Full Name',
    email: 'Email Address',
    password: 'Password',
    confirmPassword: 'Confirm Password',
    signIn: 'Sign In',
    createAccount: 'Create Account',
    continueGuest: 'Continue as Guest',
    guestNote: 'Guest mode keeps all legal awareness features available without an account.',
    unconfigured: 'Supabase Auth is not configured yet. You can continue as Guest.',
    verifyEmail: 'Account created! Please check your email to confirm your address before signing in.',
    invalidEmail: 'Please enter a valid email address.',
    shortPassword: 'Password must be at least 6 characters.',
    mismatchPassword: 'Passwords do not match.',
    missingName: 'Please enter your full name.',
  },
  kn: {
    subtitle: 'ಭಾರತೀಯ ಕಾನೂನು ಅರಿವು ಮತ್ತು ಸಂವಿಧಾನ ಸಹಾಯಕ',
    loginTab: 'ಸೈನ್ ಇನ್',
    registerTab: 'ಖಾತೆ ತೆರೆಯಿರಿ',
    fullName: 'ಪೂರ್ಣ ಹೆಸರು',
    email: 'ಇಮೇಲ್ ವಿಳಾಸ',
    password: 'ಪಾಸ್‌ವರ್ಡ್',
    confirmPassword: 'ಪಾಸ್‌ವರ್ಡ್ ದೃಢೀಕರಿಸಿ',
    signIn: 'ಸೈನ್ ಇನ್ ಮಾಡಿ',
    createAccount: 'ಖಾತೆ ತೆರೆಯಿರಿ',
    continueGuest: 'ಅತಿಥಿಯಾಗಿ ಮುಂದುವರಿಯಿರಿ',
    guestNote: 'ಖಾತೆ ಇಲ್ಲದೆಯೂ ಎಲ್ಲಾ ಕಾನೂನು ಅರಿವು ಸೌಲಭ್ಯಗಳನ್ನು ಬಳಸಬಹುದು.',
    unconfigured: 'Supabase Auth ಇನ್ನೂ ಕಾನ್ಫಿಗರ್ ಆಗಿಲ್ಲ. ನೀವು ಅತಿಥಿಯಾಗಿ ಮುಂದುವರಿಯಬಹುದು.',
    verifyEmail: 'ಖಾತೆ ರಚಿಸಲಾಗಿದೆ! ಸೈನ್ ಇನ್ ಮಾಡುವ ಮೊದಲು ನಿಮ್ಮ ಇಮೇಲ್ ಪರಿಶೀಲಿಸಿ.',
    invalidEmail: 'ದಯವಿಟ್ಟು ಮಾನ್ಯವಾದ ಇಮೇಲ್ ವಿಳಾಸವನ್ನು ನಮೂದಿಸಿ.',
    shortPassword: 'ಪಾಸ್‌ವರ್ಡ್ ಕನಿಷ್ಠ 6 ಅಕ್ಷರಗಳಾಗಿರಬೇಕು.',
    mismatchPassword: 'ಪಾಸ್‌ವರ್ಡ್‌ಗಳು ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ.',
    missingName: 'ದಯವಿಟ್ಟು ನಿಮ್ಮ ಪೂರ್ಣ ಹೆಸರನ್ನು ನಮೂದಿಸಿ.',
  },
} as const

export function AuthScreen({ language, onGuest, onAuthenticated }: AuthScreenProps) {
  const t = authCopy[language]
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setInfo(null)
    if (!supabase) {
      setError(t.unconfigured)
      return
    }
    const cleanEmail = email.trim()
    if (!cleanEmail.includes('@')) {
      setError(t.invalidEmail)
      return
    }
    if (password.length < 6) {
      setError(t.shortPassword)
      return
    }
    if (mode === 'register') {
      if (!fullName.trim()) {
        setError(t.missingName)
        return
      }
      if (password !== confirmPassword) {
        setError(t.mismatchPassword)
        return
      }
    }

    setLoading(true)
    try {
      if (mode === 'login') {
        const { error: signInErr } = await supabase.auth.signInWithPassword({ email: cleanEmail, password })
        if (signInErr) throw signInErr
        onAuthenticated()
      } else {
        const { data, error: signUpErr } = await supabase.auth.signUp({
          email: cleanEmail,
          password,
          options: {
            data: {
              full_name: fullName.trim(),
              preferred_language: language,
            },
          },
        })
        if (signUpErr) throw signUpErr
        if (data.session) {
          onAuthenticated()
        } else {
          setInfo(t.verifyEmail)
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-brand">
          <img src="/amendlens-mark.svg" alt="AmendLens" className="auth-logo" width={40} height={40} />
          <h1>AmendLens</h1>
          <p>{t.subtitle}</p>
        </div>

        <div className="auth-tabs" role="tablist">
          <button type="button" role="tab" aria-selected={mode === 'login'}
            className={mode === 'login' ? 'auth-tab active' : 'auth-tab'}
            onClick={() => { setMode('login'); setError(null); setInfo(null) }}>
            {t.loginTab}
          </button>
          <button type="button" role="tab" aria-selected={mode === 'register'}
            className={mode === 'register' ? 'auth-tab active' : 'auth-tab'}
            onClick={() => { setMode('register'); setError(null); setInfo(null) }}>
            {t.registerTab}
          </button>
        </div>

        <form className="auth-form" onSubmit={handleSubmit}>
          {mode === 'register' && (
            <label className="auth-field">
              <span>{t.fullName}</span>
              <div className="auth-input-wrap">
                <User size={16} />
                <input type="text" value={fullName} onChange={e => setFullName(e.target.value)} autoComplete="name" />
              </div>
            </label>
          )}

          <label className="auth-field">
            <span>{t.email}</span>
            <div className="auth-input-wrap">
              <Mail size={16} />
              <input type="email" value={email} onChange={e => setEmail(e.target.value)} autoComplete="email" />
            </div>
          </label>

          <label className="auth-field">
            <span>{t.password}</span>
            <div className="auth-input-wrap">
              <Lock size={16} />
              <input type={showPassword ? 'text' : 'password'} value={password}
                onChange={e => setPassword(e.target.value)} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
              <button type="button" className="auth-eye" aria-label="Toggle password" onClick={() => setShowPassword(s => !s)}>
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </label>

          {mode === 'register' && (
            <label className="auth-field">
              <span>{t.confirmPassword}</span>
              <div className="auth-input-wrap">
                <Lock size={16} />
                <input type={showPassword ? 'text' : 'password'} value={confirmPassword}
                  onChange={e => setConfirmPassword(e.target.value)} autoComplete="new-password" />
              </div>
            </label>
          )}

          {!supabaseConfigured && <p className="auth-info">{t.unconfigured}</p>}
          {error && <p className="auth-error" role="alert">{error}</p>}
          {info && <p className="auth-info" role="status">{info}</p>}

          <button type="submit" className="primary auth-submit" disabled={loading || !supabaseConfigured}>
            {mode === 'login' ? <LogIn size={17} /> : <UserPlus size={17} />}
            <span>{loading ? '...' : (mode === 'login' ? t.signIn : t.createAccount)}</span>
          </button>
        </form>

        <div className="auth-divider" />

        <button type="button" className="secondary auth-guest" onClick={onGuest}>
          {t.continueGuest}
        </button>
        <p className="auth-guest-note">{t.guestNote}</p>
      </div>
    </div>
  )
}
