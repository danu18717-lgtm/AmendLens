import { Bookmark, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { Language } from './content'

type Reference = { href: string; title: string; category: string; source: string }
const key = 'amendlens.references'
const eventName = 'amendlens-references'
function read(): Reference[] {
  try {
    const data = JSON.parse(localStorage.getItem(key) ?? '[]')
    return Array.isArray(data) ? data.filter(item => item && typeof item.href === 'string' &&
      /^#[a-z]+(?:\/[\w%~()./' -]+)?$/.test(item.href) && typeof item.title === 'string' &&
      typeof item.source === 'string' && typeof item.category === 'string') : []
  } catch { return [] }
}
function write(items: Reference[]) {
  localStorage.setItem(key, JSON.stringify(items))
  window.dispatchEvent(new Event(eventName))
}
function useSaved() {
  const [items, setItems] = useState(read)
  useEffect(() => {
    const update = () => setItems(read())
    window.addEventListener(eventName, update)
    window.addEventListener('storage', update)
    return () => { window.removeEventListener(eventName, update); window.removeEventListener('storage', update) }
  }, [])
  return items
}
const strings = {
  en: { save: 'Save reference', remove: 'Remove reference', title: 'Saved references', search: 'Search saved references', all: 'All categories', empty: 'No matching saved references.' },
  kn: { save: 'ಉಲ್ಲೇಖ ಉಳಿಸಿ', remove: 'ಉಲ್ಲೇಖ ತೆಗೆದುಹಾಕಿ', title: 'ಉಳಿಸಿದ ಉಲ್ಲೇಖಗಳು', search: 'ಉಳಿಸಿದ ಉಲ್ಲೇಖಗಳನ್ನು ಹುಡುಕಿ', all: 'ಎಲ್ಲ ವರ್ಗಗಳು', empty: 'ಹೊಂದುವ ಉಳಿಸಿದ ಉಲ್ಲೇಖಗಳಿಲ್ಲ.' },
}
export function SaveReference({ item, language }: { item: Reference; language: Language }) {
  const items = useSaved()
  const saved = items.some(entry => entry.href === item.href && entry.source === item.source)
  const label = strings[language][saved ? 'remove' : 'save']
  return <button className="icon-button bookmark" type="button" aria-label={label} title={label} aria-pressed={saved}
    onClick={() => {
      const all = read()
      write(saved ? all.filter(entry => entry.href !== item.href || entry.source !== item.source) : [...all, item])
    }}><Bookmark size={18} fill={saved ? 'currentColor' : 'none'} /></button>
}
export function SavedReferences({ language }: { language: Language }) {
  const items = useSaved()
  const [query, setQuery] = useState('')
  const [kind, setKind] = useState('')
  const t = strings[language]
  const filtered = items.filter(item => (!kind || item.category === kind) &&
    item.title.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase()))
  return <>
    <h1>{t.title}</h1>
    <div className="index-search">
      <label>{t.search}<input type="search" value={query} onChange={e => setQuery(e.target.value)} /></label>
      <select aria-label={t.all} value={kind} onChange={e => setKind(e.target.value)}>
        <option value="">{t.all}</option>{[...new Set(items.map(x => x.category))].map(x => <option key={x}>{x}</option>)}
      </select>
    </div>
    <div className="index-results">{filtered.length === 0 ? <p>{t.empty}</p> : filtered.map(item =>
      <div className="directory-row" key={item.href + item.source}>
        <a className="list-link" href={item.href}><span>{item.title}<small>{item.source}</small></span></a>
        <button className="icon-button" aria-label={t.remove} onClick={() => write(read().filter(x => x.href !== item.href || x.source !== item.source))}><Trash2 size={17} /></button>
      </div>)}</div>
  </>
}
