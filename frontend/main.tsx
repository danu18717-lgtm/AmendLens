import { useEffect, useRef, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowRight, ArrowUpRight, CircleHelp, Landmark, Languages, Menu, Mic, Moon, Paperclip, ShieldCheck, Sun } from 'lucide-react'
import { submitScenario } from './api'
import { copy, examples, navigation, type Language } from './content'
import './style.css'

function activeRoute() {
  return navigation.find(item => item.id === location.hash.slice(1)) ?? navigation[0]
}

function App() {
  const [language, setLanguage] = useState<Language>(() => localStorage.getItem('amendlens.language') === 'kn' ? 'kn' : 'en')
  const [dark, setDark] = useState(() => localStorage.getItem('amendlens.theme') === 'dark')
  const [route, setRoute] = useState(activeRoute)
  const [menu, setMenu] = useState(false)
  const [scenario, setScenario] = useState('')
  const [notice, setNotice] = useState<'unavailable' | 'error' | 'voiceNotice' | 'uploadNotice' | null>(null)
  const [pending, setPending] = useState(false)
  const field = useRef<HTMLTextAreaElement>(null)
  const main = useRef<HTMLElement>(null)
  const t = copy[language]

  useEffect(() => {
    const change = () => {
      setRoute(activeRoute())
      setMenu(false)
      main.current?.focus()
    }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])

  useEffect(() => {
    document.documentElement.lang = language
    localStorage.setItem('amendlens.language', language)
  }, [language])

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light'
    localStorage.setItem('amendlens.theme', dark ? 'dark' : 'light')
  }, [dark])

  async function analyze(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!scenario.trim() || pending) return
    setPending(true)
    setNotice(null)
    try {
      await submitScenario(scenario.trim(), language)
      setNotice('unavailable')
    } catch {
      setNotice('error')
    } finally {
      setPending(false)
    }
  }

  const isScenario = route.id === 'home' || route.id === 'scenario'
  const ThemeIcon = dark ? Sun : Moon
  return (
    <div className="shell">
      <a className="skip" href="#main" onClick={(event) => { event.preventDefault(); main.current?.focus() }}>{t.skip}</a>
      <aside className={menu ? 'sidebar open' : 'sidebar'} id="navigation">
        <a href="#home" className="brand" onClick={() => setMenu(false)}><span><Landmark size={20} /></span>AmendLens</a>
        <nav aria-label={t.menu}>
          {navigation.map(({ id, icon: Icon, ...name }) => (
            <a key={id} href={`#${id}`} onClick={() => setMenu(false)} aria-current={route.id === id ? 'page' : undefined}>
              <Icon size={17} />{name[language]}
            </a>
          ))}
        </nav>
        <div className="side-foot"><ShieldCheck size={18} /> {t.neutrality}</div>
      </aside>
      <div className="body">
        <header className="topbar">
          <div className="top-title">
            <button className="icon-button toggle" type="button" onClick={() => setMenu(!menu)} aria-label={t.menu} aria-expanded={menu} aria-controls="navigation"><Menu size={20} /></button>
            <span>{t.workspace}</span>
          </div>
          <div className="preferences">
            <label className="language"><Languages size={17} /><select aria-label={t.language} value={language} onChange={(event) => setLanguage(event.target.value === 'kn' ? 'kn' : 'en')}><option value="en" lang="en">English</option><option value="kn" lang="kn">ಕನ್ನಡ</option></select></label>
            <button className="icon-button" type="button" aria-label={dark ? t.light : t.dark} title={dark ? t.light : t.dark} onClick={() => setDark(!dark)}><ThemeIcon size={18} /></button>
          </div>
        </header>
        <main ref={main} id="main" tabIndex={-1}>
          {isScenario ? (
            <>
              <section className="hero">
                <div className="hero-text">
                  <h1>{t.tagline}</h1>
                  <p>{t.intro}</p>
                </div>
                <div className="hero-emblem" aria-hidden="true"><Landmark size={124} strokeWidth={0.7} /></div>
              </section>
              <div className="workspace">
                <section className="intake">
                  <form onSubmit={analyze}>
                    <label className="field-label" htmlFor="scenario">{t.describe}</label>
                    <div className="composer">
                      <textarea id="scenario" ref={field} value={scenario} maxLength={4000} disabled={pending} placeholder={t.placeholder}
                        onChange={(event) => { setScenario(event.target.value); setNotice(null) }} aria-describedby="character-count" />
                      <div className="toolbar">
                        <div className="tools">
                          <button className="icon-button" type="button" aria-label={t.voice} title={t.voice} disabled={pending} onClick={() => setNotice('voiceNotice')}><Mic size={18} /></button>
                          <button className="icon-button" type="button" aria-label={t.upload} title={t.upload} disabled={pending} onClick={() => setNotice('uploadNotice')}><Paperclip size={18} /></button>
                          <span id="character-count">{scenario.length} / 4000</span>
                        </div>
                        <button className="primary" type="submit" disabled={!scenario.trim() || pending}>{pending ? t.submitting : t.submit}<ArrowRight size={17} /></button>
                      </div>
                    </div>
                    <p className="privacy"><ShieldCheck size={15} />{t.privacy}</p>
                    <div role="status">{notice && <p className="notice"><CircleHelp size={18} />{t[notice]}</p>}</div>
                  </form>
                  <h2>{t.examples}</h2>
                  <div className="examples">
                    {examples.map(({ icon: Icon, ...sample }) => (
                      <button type="button" key={sample.en[0]} disabled={pending} onClick={() => {
                        setScenario(sample[language][1]); setNotice(null); field.current?.focus()
                      }}><Icon size={18} />{sample[language][0]}<ArrowUpRight size={15} className="example-arrow" /></button>
                    ))}
                  </div>
                </section>
                <aside className="evidence">
                  <div className="evidence-icon"><BookOpenIcon /></div>
                  <h2>{t.evidence}</h2>
                  <p>{t.evidenceText}</p>
                </aside>
              </div>
            </>
          ) : (
            <section className="module">
              <route.icon size={28} />
              <h1>{route[language]}</h1>
              {route.id === 'settings' ? (
                <>
                  <p>{t.settingsNote}</p>
                  <label>{t.language}<select value={language} onChange={(event) => setLanguage(event.target.value === 'kn' ? 'kn' : 'en')}><option value="en" lang="en">English</option><option value="kn" lang="kn">ಕನ್ನಡ</option></select></label>
                  <label>{t.theme}<select value={dark ? 'dark' : 'light'} onChange={(event) => setDark(event.target.value === 'dark')}><option value="light">{t.light}</option><option value="dark">{t.dark}</option></select></label>
                </>
              ) : <p>{t.planned}</p>}
            </section>
          )}
          <footer>{t.education}</footer>
        </main>
      </div>
    </div>
  )
}

const BookOpenIcon = navigation[3].icon
createRoot(document.getElementById('root')!).render(<App />)
