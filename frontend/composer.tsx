import { MessageCircle, Mic, Paperclip, Send } from 'lucide-react'
import type { FormEvent, RefObject } from 'react'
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
          <button className="icon-button" type="button" aria-label={t.voice} onClick={onVoice}><Mic size={18} /></button>
          {conversation && <button className="icon-button" type="button" aria-label={t.upload} onClick={onAttach}><Paperclip size={18} /></button>}
          <button className="primary send" type="submit" aria-label={m.nextMessage} disabled={!value.trim() || pending}>
            <Send size={19} aria-hidden="true" />
          </button>
        </div>
      </div>
    </form>
  )
}
