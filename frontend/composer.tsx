import { MessageCircle, Mic, MicOff, Paperclip, Send } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent, type RefObject } from 'react'
import { copy, mobile, type Language } from './content'
import { homeCopy } from './home'

type ComposerProps = {
  language: Language
  conversation: boolean
  value: string
  pending: boolean
  field: RefObject<HTMLTextAreaElement | null>
  onChange: (value: string) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
  onVoice: () => void
  onAttach: () => void
}

export function Composer({ language, conversation, value, pending, field, onChange, onSubmit, onVoice, onAttach }: ComposerProps) {
  const t = copy[language]
  const m = mobile[language]
  const [listening, setListening] = useState(false)
  const [voiceError, setVoiceError] = useState<string | null>(null)
  const recognitionRef = useRef<{ stop: () => void } | null>(null)
  const baseValueRef = useRef('')

  useEffect(() => () => { recognitionRef.current?.stop() }, [])

  function toggleVoice() {
    if (listening) {
      recognitionRef.current?.stop()
      setListening(false)
      return
    }
    const w = window as unknown as {
      SpeechRecognition?: new () => {
        lang: string; interimResults: boolean; continuous: boolean
        onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
        onerror: (() => void) | null; onend: (() => void) | null
        start: () => void; stop: () => void
      }
      webkitSpeechRecognition?: new () => {
        lang: string; interimResults: boolean; continuous: boolean
        onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
        onerror: (() => void) | null; onend: (() => void) | null
        start: () => void; stop: () => void
      }
    }
    const SpeechRec = w.SpeechRecognition ?? w.webkitSpeechRecognition
    if (!SpeechRec) {
      setVoiceError(language === 'kn' ? 'ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಬೆಂಬಲಿತವಾಗಿಲ್ಲ.' : 'Voice input is not supported in this browser.')
      onVoice()
      return
    }
    setVoiceError(null)
    const rec = new SpeechRec()
    rec.lang = language === 'kn' ? 'kn-IN' : 'en-IN'
    rec.interimResults = true
    rec.continuous = false
    baseValueRef.current = value.trim()
    rec.onresult = event => {
      const parts: string[] = []
      for (let i = 0; i < event.results.length; i += 1) {
        parts.push(event.results[i][0]?.transcript ?? '')
      }
      const spoken = parts.join(' ').trim()
      const prefix = baseValueRef.current ? `${baseValueRef.current} ` : ''
      onChange(`${prefix}${spoken}`.slice(0, 4000))
    }
    rec.onerror = () => {
      setListening(false)
      setVoiceError(language === 'kn' ? 'ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ ವಿಫಲವಾಗಿದೆ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.' : 'Voice recognition failed or permission denied. Please retry.')
    }
    rec.onend = () => setListening(false)
    recognitionRef.current = rec
    setListening(true)
    rec.start()
  }

  return (
    <form className={conversation ? 'composer composer-chat' : 'composer composer-home'} onSubmit={onSubmit} aria-busy={pending}>
      <label className="sr-only" htmlFor="scenario">
        {conversation ? m.question : homeCopy[language].question}
      </label>
      <div className="input-panel">
        {!conversation && <MessageCircle className="composer-symbol" size={22} aria-hidden="true" />}
        <textarea id="scenario" rows={1} ref={field} value={value} maxLength={4000}
          enterKeyHint="send"
          onKeyDown={event => {
            if (event.key === 'Enter' && !event.shiftKey &&
              !event.nativeEvent.isComposing && event.nativeEvent.keyCode !== 229) {
              event.preventDefault()
              if (!pending && value.trim()) event.currentTarget.form?.requestSubmit()
            }
          }}
          placeholder={conversation ? m.messagePlaceholder : homeCopy[language].placeholder}
          aria-describedby={conversation ? undefined : 'home-privacy'}
          onChange={event => onChange(event.target.value)} />
        <div className="composer-tools">
          <button className={listening ? 'icon-button active' : 'icon-button'} type="button"
            aria-label={t.voice} aria-pressed={listening} onClick={toggleVoice}>
            {listening ? <MicOff size={18} /> : <Mic size={18} />}
          </button>
          {conversation && <button className="icon-button" type="button" aria-label={t.upload} onClick={onAttach}><Paperclip size={18} /></button>}
          <button className="primary send" type="submit" aria-label={m.nextMessage} disabled={!value.trim() || pending}>
            <Send size={19} aria-hidden="true" />
          </button>
        </div>
      </div>
      {(listening || voiceError) && (
        <p className="voice-status" role="status" aria-live="polite">
          {listening
            ? (language === 'kn' ? 'ಕೇಳುತ್ತಿದೆ (kn-IN)... ಆಡಿಯೋ ಉಳಿಸಲಾಗುವುದಿಲ್ಲ.' : 'Listening (en-IN)... Browser speech service; audio is not stored.')
            : voiceError}
        </p>
      )}
    </form>
  )
}
