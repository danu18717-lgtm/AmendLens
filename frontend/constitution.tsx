import { ArrowLeft, ArrowUpRight, ChevronDown, Search } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { getConstitution } from './api'
import { mobile, type Language } from './content'
import { Sheet } from './sheet'
import { SaveReference } from './saved'

type Source = { version: string; edition_as_of: string; official_url: string; sha256?: string }
type Unit = {
  reference: string; title: string; kind: string; first_page: number; last_page: number
  printed_page: string | null; omitted: number; original_text: string; display_text: string
}
type Change = {
  id: number; amendment_number: number; amendment_year: number; effective_date: string | null
  operation: string | null; section: string | null; target: string; target_kind: string
  original_text: string; page: number; evidence_last_page: number; printed_page: string | null
  official_url: string; scope?: 'containing_structure' | 'article'
}
type Article = Unit & { source: Source; clauses: Unit[]; history: Change[]; verification: string }



const words = {
  en: {
    search: 'Search', articleQuery: 'Article number, title, or keyword', number: 'Amendment number',
    year: 'Year', type: 'Change type', all: 'All change types', loading: 'Loading…',
    error: 'Could not load the constitutional index.', empty: 'No matches in the index.',
    articles: 'Article Explorer', amendments: 'Amendment Explorer', timeline: 'Amendment Timeline',
    article: 'Article', amendment: 'Amendment', text: 'Official English text', clauses: 'Clauses and subclauses',
    history: 'Reviewed amendment history', none: 'No reviewed footnote matches for this Article.',
    source: 'Open official PDF', review: 'Sample checked against the PDF', extracted: 'Extracted from a verified edition',
    omitted: 'Omitted or repealed in this edition', evidence: 'Official footnote', pdfPage: 'PDF page', printed: 'printed page',
    scope: 'Applies to the containing Part or Chapter', recorded: 'Effective date recorded in the footnote',
    subset: 'Shows amendments with reviewed footnotes in this index. Coverage is partial.',
    english: 'The index uses the official English edition. The official Kannada PDF is available under Official evidence.',
    next: 'Next page', previous: 'Previous page', back: 'Back to results', section: 'Amendment Act section',
    affected: 'Affected provision', affectedArticles: 'Affected Articles', footnotes: 'Footnote and source', types: ['Insertion', 'Substitution', 'Omission', 'Repeal', 'Renumbering', 'Modification'],
  },
  kn: {
    search: 'ಹುಡುಕಿ', articleQuery: 'ಅನುಚ್ಛೇದ ಸಂಖ್ಯೆ, ಶೀರ್ಷಿಕೆ ಅಥವಾ ಪದ', number: 'ತಿದ್ದುಪಡಿ ಸಂಖ್ಯೆ',
    year: 'ವರ್ಷ', type: 'ಬದಲಾವಣೆಯ ವಿಧ', all: 'ಎಲ್ಲಾ ವಿಧಗಳು', loading: 'ಲೋಡ್ ಆಗುತ್ತಿದೆ…',
    error: 'ಸಂವಿಧಾನದ ಸೂಚಿಯನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.', empty: 'ಸೂಚಿಯಲ್ಲಿ ಫಲಿತಾಂಶಗಳಿಲ್ಲ.',
    articles: 'ಅನುಚ್ಛೇದ ಅನ್ವೇಷಣೆ', amendments: 'ತಿದ್ದುಪಡಿ ಅನ್ವೇಷಣೆ', timeline: 'ತಿದ್ದುಪಡಿ ಕಾಲರೇಖೆ',
    article: 'ಅನುಚ್ಛೇದ', amendment: 'ತಿದ್ದುಪಡಿ', text: 'ಅಧಿಕೃತ ಇಂಗ್ಲಿಷ್ ಪಠ್ಯ', clauses: 'ಖಂಡಗಳು ಮತ್ತು ಉಪಖಂಡಗಳು',
    history: 'ಪರಿಶೀಲಿಸಿದ ತಿದ್ದುಪಡಿ ಇತಿಹಾಸ', none: 'ಈ ಅನುಚ್ಛೇದಕ್ಕೆ ಪರಿಶೀಲಿಸಿದ ಅಡಿಟಿಪ್ಪಣಿಗಳಿಲ್ಲ.',
    source: 'ಅಧಿಕೃತ PDF ತೆರೆಯಿರಿ', review: 'PDF ಜೊತೆಗೆ ಮಾದರಿ ಪರಿಶೀಲಿಸಲಾಗಿದೆ', extracted: 'ಪರಿಶೀಲಿತ ಆವೃತ್ತಿಯಿಂದ ಹೊರತೆಗೆಯಲಾಗಿದೆ',
    omitted: 'ಈ ಆವೃತ್ತಿಯಲ್ಲಿ ಕೈಬಿಡಲಾಗಿದೆ ಅಥವಾ ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ', evidence: 'ಅಧಿಕೃತ ಅಡಿಟಿಪ್ಪಣಿ', pdfPage: 'PDF ಪುಟ', printed: 'ಮುದ್ರಿತ ಪುಟ',
    scope: 'ಒಳಗೊಂಡ ಭಾಗ ಅಥವಾ ಅಧ್ಯಾಯಕ್ಕೆ ಅನ್ವಯಿಸುತ್ತದೆ', recorded: 'ಅಡಿಟಿಪ್ಪಣಿಯಲ್ಲಿ ದಾಖಲಾದ ಜಾರಿ ದಿನಾಂಕ',
    subset: 'ಈ ಸೂಚಿಯಲ್ಲಿ ಪರಿಶೀಲಿಸಿದ ಅಡಿಟಿಪ್ಪಣಿಗಳಿರುವ ತಿದ್ದುಪಡಿಗಳನ್ನು ತೋರಿಸುತ್ತದೆ. ವ್ಯಾಪ್ತಿ ಭಾಗಶಃ ಇದೆ.',
    english: 'ಸೂಚಿಯು ಅಧಿಕೃತ ಇಂಗ್ಲಿಷ್ ಆವೃತ್ತಿಯನ್ನು ಬಳಸುತ್ತದೆ. ಅಧಿಕೃತ ಕನ್ನಡ PDF ಆಧಾರಗಳ ವಿಭಾಗದಲ್ಲಿದೆ.',
    next: 'ಮುಂದಿನ ಪುಟ', previous: 'ಹಿಂದಿನ ಪುಟ', back: 'ಫಲಿತಾಂಶಗಳಿಗೆ ಹಿಂತಿರುಗಿ', section: 'ತಿದ್ದುಪಡಿ ಕಾಯ್ದೆಯ ವಿಭಾಗ',
    affected: 'ಬಾಧಿತ ನಿಬಂಧನೆ', affectedArticles: 'ಬಾಧಿತ ಅನುಚ್ಛೇದಗಳು', footnotes: 'ಅಡಿಟಿಪ್ಪಣಿ ಮತ್ತು ಮೂಲ', types: ['ಸೇರಿಸುವಿಕೆ', 'ಬದಲಾವಣೆ', 'ಕೈಬಿಡುವಿಕೆ', 'ರದ್ದತಿ', 'ಮರುಸಂಖ್ಯೆ', 'ಮಾರ್ಪಾಡು'],
  },
}
const operations = ['insertion', 'substitution', 'omission', 'repeal', 'renumbering', 'modification']
const pageSize = 24

function useResource<T>(path: string) {
  const [result, setResult] = useState<{ path: string; data?: T; error?: boolean }>()
  useEffect(() => {
    if (!path) return
    const request = new AbortController()
    getConstitution<T>(path, request.signal).then(data => setResult({ path, data })).catch(() => {
      if (!request.signal.aborted) setResult({ path, error: true })
    })
    return () => request.abort()
  }, [path])
  return result?.path === path ? result : undefined
}

function SourceLink({ url, page, label }: { url: string; page: number; label: string }) {
  return <a className="back-link source-link" href={`${url}#page=${page}`} target="_blank" rel="noreferrer">
    {label}<ArrowUpRight size={16} />
  </a>
}

function ChangeCard({ change, language, onEvidence, linkArticle }: {
  change: Change; language: Language; onEvidence: (change: Change) => void; linkArticle?: boolean
}) {
  const t = words[language]
  const reference = change.target.match(/^\d+[A-Z]*/)?.[0]
  const operation = change.operation ? t.types[operations.indexOf(change.operation)] : undefined
  return <div className="change-card">
    <strong>{t.amendment} {change.amendment_number} · {change.amendment_year}</strong>
    <p>{t.affected} <span lang="en">{change.target}</span>{operation ? ` · ${operation}` : ''}</p>
    {change.scope === 'containing_structure' && <p>{t.scope}</p>}
    {change.effective_date && <p>{t.recorded} <time>{change.effective_date}</time></p>}
    {change.section && <p>{t.section} {change.section}</p>}
    {linkArticle && reference && <a className="back-link" href={`#articles/${reference}`}>{t.article} {reference}<ArrowUpRight size={15} /></a>}
    <button className="back-link" type="button" onClick={() => onEvidence(change)}>{t.footnotes}<ChevronDown size={16} /></button>
  </div>
}

function ArticleDetail({ number, language, onEvidence, returnTo }: {
  number: string; language: Language; onEvidence: (change: Change) => void; returnTo?: string
}) {
  const t = words[language]
  const resource = useResource<Article>(`articles/${encodeURIComponent(number)}`)
  if (!resource?.data) return <p role="status">{resource?.error ? t.error : t.loading}</p>
  const article = resource.data
  return <div className="constitution-detail">
    <a className="back-link" href={returnTo ? "#" + returnTo : "#articles"}><ArrowLeft size={17} />{t.back}</a>
    <div className="detail-heading"><h1>{t.article} {article.reference}</h1><SaveReference language={language} item={{
      href: '#articles/' + article.reference, title: article.reference + ' ' + article.title,
      category: 'Articles', source: article.source.sha256 ?? article.source.edition_as_of,
    }} /></div><h2 lang="en">{article.title}</h2>
    <p className="index-note">{article.verification === 'sample_reviewed' ? t.review : t.extracted}</p>
    {article.omitted === 1 && <p className="index-note">{t.omitted}</p>}
    <p className="index-note" lang="en">{article.source.version} · {article.source.edition_as_of}</p>
    <SourceLink url={article.source.official_url} page={article.first_page} label={`${t.source} · ${t.pdfPage} ${article.first_page}${article.last_page > article.first_page ? `–${article.last_page}` : ''}`} />
    <details open><summary>{t.text}<ChevronDown size={16} /></summary>
      <p className="legal-text" lang="en">{article.display_text}</p>
    </details>
    {article.clauses.length > 0 && <details><summary>{t.clauses}<ChevronDown size={16} /></summary>
      <div className="clause-list">{article.clauses.map(clause => <details key={clause.reference}>
        <summary lang="en">{clause.reference}<ChevronDown size={16} /></summary>
        <p className="legal-text" lang="en">{clause.display_text}</p>
      </details>)}</div>
    </details>}
    <details open><summary>{t.history}<ChevronDown size={16} /></summary>
      {article.history.length ? article.history.map(change => <ChangeCard key={change.id} change={change} language={language} onEvidence={onEvidence} />)
        : <p className="index-note">{t.none}</p>}
    </details>
  </div>
}

export function ConstitutionExplorer({ language, articleNumber, returnTo }: { language: Language; articleNumber?: string; returnTo?: string }) {
  const t = words[language]
  const [selected, setSelected] = useState<Change | null>(null)
  const [filters, setFilters] = useState('')
  const [offset, setOffset] = useState(0)
  const result = useResource<{items: Unit[]}>(`articles?${filters}&limit=${pageSize}&offset=${offset}`)
  const outline = useResource<{items: Unit[]}>('structure')

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const query = new URLSearchParams()
    for (const [key, value] of form) if (typeof value === 'string' && value.trim()) query.set(key,value.trim())
    setFilters(query.toString())
    setOffset(0)
  }

  return <section className="page module constitution-explorer">
    <a className="back-link" href="#explore"><ArrowLeft size={17} />{mobile[language].explore}</a>
    {articleNumber && /^[0-9]{1,3}[A-Z]{0,3}$/i.test(articleNumber) ?
      <ArticleDetail number={articleNumber} language={language} onEvidence={setSelected} returnTo={returnTo} /> : <>
      <h1>{t.articles}</h1><p>{t.english}</p>
      <form className="index-search" onSubmit={search}>
        <label>{t.articleQuery}<input type="search" name="q" maxLength={200} /></label>
        <label>{language === 'en' ? 'Constitutional Part' : 'ಸಂವಿಧಾನದ ಭಾಗ'}
          <select name="part"><option value="">{language === 'en' ? 'All Parts' : 'ಎಲ್ಲ ಭಾಗಗಳು'}</option>
            {outline?.data?.items.filter(unit => unit.kind === 'part').map(unit => <option key={unit.reference} value={unit.reference}>{unit.title}</option>)}
          </select>
        </label>
        <button className="primary" type="submit"><Search size={17} />{t.search}</button>
      </form>
      {!result?.data ? <p role="status">{result?.error ? t.error : t.loading}</p>
        : result.data.items.length === 0 ? <p role="status">{t.empty}</p>
        : <div className="index-results">{result.data.items.map(article => <a className="list-link" key={article.reference} href={`#articles/${article.reference}`}>
          <strong>{article.reference}</strong><span lang="en">{article.title}</span><ArrowUpRight size={16} className="tile-arrow" />
        </a>)}</div>}
      <div className="index-pagination">
        {offset > 0 && <button className="back-link" type="button" onClick={() => setOffset(offset - pageSize)}>{t.previous}</button>}
        {result?.data?.items.length === pageSize && <button className="back-link" type="button" onClick={() => setOffset(offset + pageSize)}>{t.next}</button>}
      </div>
    </>}
    {selected && <Sheet title={t.evidence} closeLabel={mobile[language].close} close={() => setSelected(null)}>
      <p>{t.pdfPage} {selected.page}{selected.evidence_last_page > selected.page && `–${selected.evidence_last_page}`}{selected.printed_page && ` · ${t.printed} ${selected.printed_page}`}</p>
      <p className="legal-text" lang="en">{selected.original_text}</p>
      <SourceLink url={selected.official_url} page={selected.page} label={t.source} />
    </Sheet>}
  </section>
}
