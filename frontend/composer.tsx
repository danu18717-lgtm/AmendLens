import { ArrowRight, ArrowUp, Mic, Paperclip } from 'lucide-react'
import type { FormEvent, RefObject } from 'react'
import { copy, mobile, type Language } from './content'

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
    <form className={conversation ? 'composer composer-chat' : 'composer'} onSubmit={onSubmit} aria-busy={pending}>
      <label className={conversation ? 'sr-only' : 'field-label'} htmlFor="scenario">
        {conversation ? m.question : t.describe}
      </label>
      <div className="input-panel">
        <textarea id="scenario" rows={conversation ? 1 : 2} ref={field} value={value} maxLength={4000}
          enterKeyHint={conversation ? 'send' : undefined}
          onKeyDown={event => {
            if (conversation && event.key === 'Enter' && !event.shiftKey &&
              !event.nativeEvent.isComposing && event.nativeEvent.keyCode !== 229) {
              event.preventDefault()
              if (!pending && value.trim()) event.currentTarget.form?.requestSubmit()
            }
          }}
          placeholder={conversation ? m.messagePlaceholder : t.placeholder} onChange={event => onChange(event.target.value)}
          aria-describedby={conversation ? undefined : 'character-count'} />
        <div className="composer-tools">
          <button className="icon-button" type="button" aria-label={t.voice} onClick={onVoice}><Mic size={18} /></button>
          <button className="icon-button" type="button" aria-label={t.upload} onClick={onAttach}><Paperclip size={18} /></button>
          {conversation ? (
            <button className="primary send" type="submit" aria-label={m.nextMessage} disabled={!value.trim() || pending}><ArrowUp size={22} /></button>
          ) : <span id="character-count">{value.length} / 4000</span>}
        </div>
      </div>
      {!conversation && <button className="primary analyze" type="submit" disabled={!value.trim() || pending}>
        {pending ? t.submitting : t.submit}<ArrowRight size={18} />
      </button>}
    </form>
  )
}
