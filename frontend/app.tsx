import { useEffect, useLayoutEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, ArrowUpRight, BookOpen, ChevronDown, ChevronRight, Compass, Landmark, Languages, Moon, ShieldCheck, Smartphone, Sparkles, Sun } from 'lucide-react'
import { askAwareness, AwarenessRequestError, loadKnowledge } from './api'
import { askCopy, type AwarenessAnswer, type AwarenessFailure } from './awareness'
import { StructuredAnswer } from './awareness-answer'
import { knowledgeCopy, KnowledgePanel, type KnowledgeCatalog } from './knowledge'
import { Composer } from './composer'
import { ConstitutionExplorer } from './constitution'
import { DirectoryPage, directoryPages, KnowledgeDirectory } from './discovery'
import { copy, examples, mobile, navigation, type Language } from './content'
import { Sheet } from './sheet'

const explore = { id: 'explore', icon: Compass, en: mobile.en.explore, kn: mobile.kn.explore } as const
const provision = { id: 'provision', icon: BookOpen, en: 'Constitutional provision', kn: 'ಸಂವಿಧಾನದ ನಿಬಂಧನೆ' } as const
const routes = [...directoryPages, ...navigation, explore, provision]
const tabs = [navigation[0], explore, navigation[2], navigation[9], navigation[10]]
type Route = (typeof routes)[number]['id']
type Question = { id: number; text: string; language: Language }
type Turn = Question & ({ status: 'pending' } | { status: 'answered'; answer: AwarenessAnswer } |
  { status: 'error'; failure: AwarenessFailure })
type SheetKind = 'evidence' | 'attach' | 'voice'

function activeRoute() {
  const [path, query] = location.hash.slice(1).split('?')
  const [id, detail] = path.split('/')
  const back = new URLSearchParams(query).get('back')
  let decoded: string | undefined
  try { decoded = detail ? decodeURIComponent(detail) : undefined } catch { decoded = undefined }
  const route = routes.find(item => item.id === id) ?? navigation[0]
  const detailLimit = ['laws', 'judgments', 'aid'].includes(route.id) ? 240 : 60
  return { ...route, detail: decoded && decoded.length <= detailLimit ? decoded : undefined,
    returnTo: back === 'rights' || back === 'principles' ? back : undefined }
}

export function App() {
  const [language, setLanguage] = useState<Language>(() => localStorage.getItem('amendlens.language') === 'kn' ? 'kn' : 'en')
  const [dark, setDark] = useState(() => localStorage.getItem('amendlens.theme') === 'dark')
  const [preview, setPreview] = useState(() => new URLSearchParams(location.search).get('preview') === 'mobile')
  const [route, setRoute] = useState(activeRoute)
  const [draft, setDraft] = useState('')
  const [turns, setTurns] = useState<Turn[]>([])
  const [sheet, setSheet] = useState<SheetKind | null>(null)
  const [fileName, setFileName] = useState('')
  const [catalog, setCatalog] = useState<KnowledgeCatalog | null>(null)
  const [knowledgeError, setKnowledgeError] = useState(false)
  const [knowledgeRequest, setKnowledgeRequest] = useState(0)
  const main = useRef<HTMLElement>(null)
  const field = useRef<HTMLTextAreaElement>(null)
  const thread = useRef<HTMLDivElement>(null)
  const lastReply = useRef<HTMLElement>(null)
  const scrollMode = useRef<'bottom' | 'answer' | null>(null)
  const wasChat = useRef(false)
  const nextTurn = useRef(0)
  const inFlight = useRef(false)
  const fileInput = useRef<HTMLInputElement>(null)
  const t = copy[language]
  const m = mobile[language]
  const registryText = knowledgeCopy[language]
  const pending = turns.at(-1)?.status === 'pending'
  const isStart = route.id === 'home' || route.id === 'scenario'
  const isChat = route.id === 'ask'
  const isExplorer = route.id === 'provision' || directoryPages.some(item => item.id === route.id)

  useEffect(() => {
    const change = () => setRoute(activeRoute())
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])

  useEffect(() => {
    main.current?.scrollTo(0, 0)
    if (location.hash) main.current?.focus({ preventScroll: true })
  }, [route.id, route.detail])

  useLayoutEffect(() => {
    const log = thread.current
    const mode = scrollMode.current ?? (isChat && !wasChat.current ? 'answer' : null)
    wasChat.current = isChat
    if (!log || !mode) return
    const reply = lastReply.current
    if (mode === 'answer' && reply) {
      log.scrollTop += reply.getBoundingClientRect().top - log.getBoundingClientRect().top - 8
    } else {
      log.scrollTop = log.scrollHeight
    }
    scrollMode.current = null
  }, [turns, isChat])

  useEffect(() => {
    document.documentElement.lang = language
    localStorage.setItem('amendlens.language', language)
  }, [language])

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light'
    localStorage.setItem('amendlens.theme', dark ? 'dark' : 'light')
  }, [dark])

  useEffect(() => {
    const viewport = window.visualViewport
    if (!viewport) return
    const resize = () => {
      const height = viewport.scale === 1 ? `${viewport.height}px` : ''
      document.documentElement.style.setProperty('--visible-height', height)
    }
    resize()
    viewport.addEventListener('resize', resize)
    return () => {
      viewport.removeEventListener('resize', resize)
      document.documentElement.style.removeProperty('--visible-height')
    }
  }, [])

  useEffect(() => {
    const request = new AbortController()
    loadKnowledge(request.signal).then(setCatalog).catch(() => {
      if (!request.signal.aborted) setKnowledgeError(true)
    })
    return () => request.abort()
  }, [knowledgeRequest])

  function retryKnowledge() {
    setKnowledgeError(false)
    setKnowledgeRequest(request => request + 1)
  }

  async function ask(question: Question, retry = false) {
    if (inFlight.current) return
    inFlight.current = true
    scrollMode.current = 'bottom'
    const pendingTurn: Turn = { ...question, status: 'pending' }
    setTurns(previous => retry
      ? previous.map(turn => turn.id === question.id ? pendingTurn : turn)
      : [...previous, pendingTurn])
    setDraft(current => !retry || current.trim() === question.text ? '' : current)
    if (!isChat) {
      field.current?.blur()
      location.hash = 'ask'
    }
    let completed: Turn
    try {
      const answer = await askAwareness(question.text, question.language)
      completed = { ...question, status: 'answered', answer }
    } catch (error) {
      completed = { ...question, status: 'error',
        failure: error instanceof AwarenessRequestError ? error.failure : 'unexpected' }
      setDraft(current => current || question.text)
    } finally {
      inFlight.current = false
    }
    const log = thread.current
    if (!log || log.scrollHeight - log.scrollTop - log.clientHeight < 64) scrollMode.current = 'answer'
    setTurns(previous => previous.map(turn => turn.id === question.id ? completed : turn))
  }

  function analyze(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = draft.trim()
    if (!text || inFlight.current) return
    const last = turns.at(-1)
    if (last && (last.status === 'error' || last.status === 'answered' && last.answer.status === 'retrieval_unavailable') &&
      last.text === text && last.language === language) {
      void ask({ id: last.id, text, language }, true)
    } else {
      void ask({ id: nextTurn.current++, text, language })
    }
  }

  function activeTab(id: Route) {
    return id === route.id || (id === 'home' && isStart) || (id === 'explore' && isExplorer)
  }

  function openSheet(kind: SheetKind) {
    setFileName('')
    setSheet(kind)
  }

  const composer = <Composer language={language} conversation={isChat} value={draft} pending={pending}
    field={field} onChange={setDraft} onSubmit={analyze} onVoice={() => openSheet('voice')} onAttach={() => openSheet('attach')} />
  const ThemeIcon = dark ? Sun : Moon
  const sheetTitle = sheet === 'evidence' ? t.evidence : sheet === 'attach' ? t.upload : t.voice

  return (
    <div className={preview ? 'stage preview' : 'stage'}>
      <button className="preview-toggle" type="button" aria-pressed={preview} onClick={() => setPreview(!preview)}>
        <Smartphone size={18} />{preview ? m.exitPreview : m.preview}
      </button>
      <div className="phone">
        <a className="skip" href="#main" onClick={event => { event.preventDefault(); main.current?.focus() }}>{t.skip}</a>
        <header className="topbar">
          <div className="topbar-inner">
            <a className="brand" href="#home"><span className="brand-mark"><Landmark size={21} /></span>AmendLens</a>
            <div className="preferences">
              <label className="language">
                <Languages size={17} aria-hidden="true" />
                <select aria-label={t.language} value={language} onChange={event => setLanguage(event.target.value === 'kn' ? 'kn' : 'en')}>
                  <option value="en" lang="en">EN</option><option value="kn" lang="kn">ಕನ್ನಡ</option>
                </select>
              </label>
              <button className="icon-button" type="button" aria-label={dark ? t.light : t.dark} onClick={() => setDark(!dark)}>
                <ThemeIcon size={19} />
              </button>
            </div>
          </div>
        </header>

        <main ref={main} id="main" tabIndex={-1} className={isChat ? 'main chat-main' : 'main'}>
          {isStart && (
            <div className="page home">
              <section className="hero">
                <Landmark className="hero-art" size={148} strokeWidth={0.75} aria-hidden="true" />
                <p className="hero-label"><span />{t.workspace}</p>
                <h1>{m.heroFirst}<br /><em>{m.heroSecond}</em></h1>
                <p className="hero-intro">{m.heroIntro}</p>
              </section>
              <div className="home-content">
                <section className="intake">
                  {composer}
                  <p className="privacy"><ShieldCheck size={15} />{m.privacy}</p>
                </section>
                <section className="examples-section">
                  <h2>{t.examples}</h2>
                  <div className="examples">
                    {examples.map(({ icon: Icon, ...sample }) => (
                      <button type="button" key={sample.en[0]} disabled={pending}
                        onClick={() => { setDraft(sample[language][1]); field.current?.focus() }}>
                        <span className="tile-icon"><Icon size={17} /></span>
                        <span>{sample[language][0]}</span><ArrowUpRight size={15} className="tile-arrow" aria-hidden="true" />
                      </button>
                    ))}
                  </div>
                </section>
                <button className="list-link evidence-link" type="button" onClick={() => openSheet('evidence')}>
                  <span className="tile-icon"><ShieldCheck size={20} /></span>
                  <span><strong>{t.evidence}</strong><small>{catalog?.documents.length ? `${registryText.count(catalog.documents.length)} · ` : null}{t.neutrality}</small></span><ChevronRight size={18} className="tile-arrow" />
                </button>
                <footer>{t.education}</footer>
              </div>
            </div>
          )}
          {isChat && (
            <div className="chat">
              <div className="chat-header">
                <div><h1>{route[language]}</h1><p>{m.scope}</p></div>
                <button className="icon-button sources-button" aria-label={t.evidence} type="button" onClick={() => openSheet('evidence')}>
                  <BookOpen size={20} />
                </button>
              </div>
              <div className="thread" ref={thread} role="log" aria-label={route[language]}>
                {turns.length === 0 && <div className="chat-empty"><Sparkles size={24} /><p>{m.askIntro}</p></div>}
                {turns.map((turn, index) => {
                  const responseCopy = askCopy[turn.language]
                  const latest = index === turns.length - 1
                  const canRetry = latest && (turn.status === 'error' ||
                    turn.status === 'answered' && turn.answer.status === 'retrieval_unavailable')
                  return <div className="turn" key={turn.id}>
                    <article className="message user-message" lang={turn.language}>
                      <strong>{mobile[turn.language].you}</strong><p>{turn.text}</p>
                    </article>
                    <article className={`message service-message ${turn.status}`} ref={latest ? lastReply : undefined}
                      lang={turn.language}>
                      <strong><Landmark size={15} aria-hidden="true" />{m.service}</strong>
                      {turn.status === 'pending' && <p className="answer-loading">{responseCopy.loading}</p>}
                      {turn.status === 'error' && <p role="alert">{responseCopy[turn.failure]}</p>}
                      {turn.status === 'answered' && <StructuredAnswer answer={turn.answer} />}
                      {canRetry && <button type="button" className="answer-retry" disabled={pending}
                        onClick={() => { void ask({ id: turn.id, text: turn.text, language: turn.language }, true) }}>
                        {responseCopy.retry}
                      </button>}
                    </article>
                  </div>
                })}
              </div>
              <div className="chat-dock">{composer}</div>
            </div>
          )}
          {route.id === 'explore' && <KnowledgeDirectory language={language} openEvidence={() => openSheet('evidence')} />}
          {route.id === 'articles' && <ConstitutionExplorer language={language} articleNumber={route.detail} returnTo={route.returnTo} />}
          {isExplorer && route.id !== 'articles' && <DirectoryPage key={route.id} route={route.id} detail={route.detail} language={language} />}
          {route.id === 'documents' && <section className="page module">
            <a className="back-link" href="#ask"><ArrowLeft size={17} />{m.ask}</a>
            <h1>{route[language]}</h1><p>{t.planned}</p>
            <button className="primary module-action" type="button" onClick={() => openSheet('attach')}>{m.choose}</button>
          </section>}
          {route.id === 'history' && <section className="page module">
            <h1>{route[language]}</h1><p>{m.history}</p>
            {turns.length > 0 && <a className="back-link" href="#ask">{mobile[language].ask}<ArrowRight size={17} /></a>}
          </section>}
          {route.id === 'settings' && (
            <section className="page module">
              <h1>{route[language]}</h1><p>{t.settingsNote}</p>
              <div className="setting-list">
                <label><Languages size={19} />{t.language}
                  <select value={language} onChange={event => setLanguage(event.target.value === 'kn' ? 'kn' : 'en')}>
                    <option value="en" lang="en">English</option><option value="kn" lang="kn">ಕನ್ನಡ</option>
                  </select>
                </label>
                <label><ThemeIcon size={19} />{t.theme}
                  <select value={dark ? 'dark' : 'light'} onChange={event => setDark(event.target.value === 'dark')}>
                    <option value="light">{t.light}</option><option value="dark">{t.dark}</option>
                  </select>
                </label>
              </div>
            </section>
          )}
        </main>

        <nav className="bottom-nav" aria-label={t.menu}>
          <span className="nav-indicator" aria-hidden="true" style={{ translate: `${100 * Math.max(0, tabs.findIndex(tab => activeTab(tab.id)))}% 0` }} />
          {tabs.map(({ id, icon: Icon, ...name }) => (
            <a key={id} href={`#${id}`} title={id === 'ask' ? m.ask : name[language]} aria-current={activeTab(id) ? 'page' : undefined}>
              <span className="nav-icon">{id === 'ask' ? <Sparkles size={21} /> : <Icon size={20} />}</span>
              <span className="sr-only">{id === 'ask' ? m.ask : name[language]}</span>
            </a>
          ))}
        </nav>

        {sheet && <Sheet title={sheetTitle} closeLabel={m.close} close={() => setSheet(null)}>
          {sheet === 'voice' && <p>{t.voiceNotice}</p>}
          {sheet === 'attach' && <>
            <p>{m.localFile}</p>
            <input type="file" hidden ref={fileInput} accept="application/pdf,.pdf,.docx,image/*"
              onChange={event => {
                setFileName(event.target.files?.[0]?.name ?? '')
                event.target.value = ''
              }} />
            <button className="primary module-action" type="button" onClick={() => fileInput.current?.click()}>{m.choose}</button>
            {fileName && <div className="file-choice" role="status">
              <p><strong>{m.selected}</strong><br />{fileName}</p>
              <button className="back-link" type="button" onClick={() => setFileName('')}>{m.clear}</button>
            </div>}
          </>}
          {sheet === 'evidence' && <>
            <KnowledgePanel language={language} catalog={catalog} error={knowledgeError} retry={retryKnowledge} />
            <div className="evidence-kinds">
              {m.evidenceKinds.map(kind => <details key={kind}>
                <summary>{kind}<ChevronDown size={17} /></summary>
                <p>{t.unavailable}</p>
              </details>)}
            </div>
          </>}
        </Sheet>}
      </div>
    </div>
  )
}
