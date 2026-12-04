import { useEffect, useState } from 'react'
import { getLegal } from './api'
import type { Language } from './content'
import { SaveReference } from './saved'

const copy = {
  en: { search: 'Search official titles', submit: 'Search', loading: 'Loading official references…',
    failed: 'Could not load official references.', empty: 'No matching official references.',
    official: 'Open official source', source: 'Official source reference', date: 'Source checked',
    back: 'Back to results', more: 'Next page', previous: 'Previous page',
    reference: 'The official source has the full text. Local text verification is pending.' },
  kn: { search: 'ಅಧಿಕೃತ ಶೀರ್ಷಿಕೆಗಳನ್ನು ಹುಡುಕಿ', submit: 'ಹುಡುಕಿ', loading: 'ಅಧಿಕೃತ ಉಲ್ಲೇಖಗಳನ್ನು ಲೋಡ್ ಮಾಡಲಾಗುತ್ತಿದೆ…',
    failed: 'ಅಧಿಕೃತ ಉಲ್ಲೇಖಗಳನ್ನು ತೆರೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.', empty: 'ಹೊಂದುವ ಅಧಿಕೃತ ಉಲ್ಲೇಖಗಳಿಲ್ಲ.',
    official: 'ಅಧಿಕೃತ ಮೂಲವನ್ನು ತೆರೆಯಿರಿ', source: 'ಅಧಿಕೃತ ಮೂಲದ ಉಲ್ಲೇಖ', date: 'ಮೂಲ ಪರಿಶೀಲಿಸಿದ ದಿನ',
    back: 'ಫಲಿತಾಂಶಗಳಿಗೆ ಹಿಂತಿರುಗಿ', more: 'ಮುಂದಿನ ಪುಟ', previous: 'ಹಿಂದಿನ ಪುಟ',
    reference: 'ಪೂರ್ಣ ಪಠ್ಯ ಅಧಿಕೃತ ಮೂಲದಲ್ಲಿದೆ. ಸ್ಥಳೀಯ ಪಠ್ಯದ ಪರಿಶೀಲನೆ ಬಾಕಿಯಿದೆ.' },
}

type LegalEntry = {id: string; title: string; kind: string; edition: string; jurisdiction: string;
  official_url: string; source_name: string; verified_on: string; source_status: string;
  provisions?: {reference: string; exact_text: string; first_page: number}[]}

const routes: Record<string, string> = {act: 'laws', judgment: 'judgments', legal_aid: 'aid', remedy: 'remedies'}
function href(item: LegalEntry) {
  return '#' + (routes[item.kind] ?? 'laws') + '/' + encodeURIComponent(item.id) + '~' + encodeURIComponent(item.edition)
}

function useLegal<T>(path: string) {
  const [result, setResult] = useState<{path: string; data?: T; failed?: boolean}>()
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    getLegal<T>(path, controller.signal).then(data => setResult({path, data})).catch(() => {
      if (!controller.signal.aborted) setResult({path, failed: true})
    })
    return () => controller.abort()
  }, [path])
  return result?.path === path ? result : undefined
}

export function LegalResults({language, query, kind, offset = 0, onOffset, empty}: {
  language: Language; query: string; kind?: string; offset?: number; onOffset?: (next: number) => void; empty?: boolean
}) {
  const params = new URLSearchParams({q: query, kind: kind ?? '', offset: String(offset)})
  const result = useLegal<{items: LegalEntry[]}>('catalogue?' + params)
  const t = copy[language]
  if (!result?.data) return <p role="status">{result?.failed ? t.failed : t.loading}</p>
  const {items} = result.data
  return <>
    {items.length ? <div className="index-results">{items.map(item =>
      <a key={href(item)} className="list-link" lang="en" href={href(item)}>{item.title}</a>
    )}</div> : kind || empty ? <p role="status">{t.empty}</p> : null}
    {onOffset && offset > 0 && <button className="back-link" onClick={() => onOffset(offset - 50)}>{t.previous}</button>}
    {onOffset && items.length === 50 && <button className="back-link" onClick={() => onOffset(offset + 50)}>{t.more}</button>}
  </>
}

export function LegalCatalogue({language, kind, detail}: {language: Language; kind: string; detail?: string}) {
  const [query, setQuery] = useState('')
  const [offset, setOffset] = useState(0)
  const t = copy[language]
  const [id, edition, ...extra] = detail?.split('~') ?? []
  const result = useLegal<LegalEntry>(id && edition && !extra.length
    ? 'catalogue/' + encodeURIComponent(id) + '/' + encodeURIComponent(edition) : '')
  if (detail) {
    if (!id || !edition || extra.length) return <p role="status">{t.empty}</p>
    const item = result?.data
    if (!item) return <p role="status">{result?.failed ? t.failed : t.loading}</p>
    return <article>
      <a className="back-link" href={'#' + (routes[kind] ?? 'laws')}>{t.back}</a>
      <h2 lang="en">{item.title}</h2>
      <p lang="en">{item.jurisdiction} · {item.source_name}</p>
      <p>{t.source} · {t.date} <time>{item.verified_on}</time></p>
      {item.source_status === 'official_reference' && <p>{t.reference}</p>}
      <a className="back-link" href={item.official_url} target="_blank" rel="noreferrer">{t.official}</a>
      <SaveReference language={language} item={{href: href(item), title: item.title, category: item.kind, source: item.official_url}} />
      {item.provisions?.map(provision => <details key={provision.reference}>
        <summary>{provision.reference}</summary>
        <p className="legal-text" lang="en">{provision.exact_text}</p>
      </details>)}
    </article>
  }
  return <>
    <form className="index-search" role="search" onSubmit={event => {
      event.preventDefault()
      setQuery(String(new FormData(event.currentTarget).get('q')).trim())
      setOffset(0)
    }}>
      <input type="search" name="q" maxLength={160} aria-label={t.search} placeholder={t.search} />
      <button className="primary" type="submit">{t.submit}</button>
    </form>
    <LegalResults language={language} query={query} kind={kind} offset={offset} onOffset={setOffset} />
  </>
}
