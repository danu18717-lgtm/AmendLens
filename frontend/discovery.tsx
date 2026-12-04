import { ArrowLeft, ArrowUpRight, BookOpen, BookText, Clock3, ChevronDown, ChevronRight, Gavel, HandHeart, Landmark, ListTree, Search, Shield, Sparkles, SquareLibrary, Bookmark, ScrollText, Scale } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { getConstitution } from './api'
import { mobile, type Language } from './content'
import { SaveReference, SavedReferences } from './saved'
import { Sheet } from './sheet'
import { LegalCatalogue, LegalResults } from './legal'

const groups = [
  { en: 'Explore the Constitution', kn: 'ಸಂವಿಧಾನವನ್ನು ಅನ್ವೇಷಿಸಿ', items: [
    { id: 'amendments', en: 'Constitutional Amendments', kn: 'ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿಗಳು', icon: Landmark },
    { id: 'rights', en: 'Fundamental Rights', kn: 'ಮೂಲಭೂತ ಹಕ್ಕುಗಳು', icon: Shield },
    { id: 'duties', en: 'Fundamental Duties', kn: 'ಮೂಲಭೂತ ಕರ್ತವ್ಯಗಳು', icon: HandHeart },
    { id: 'principles', en: 'Directive Principles', kn: 'ನಿರ್ದೇಶಕ ತತ್ವಗಳು', icon: ListTree },
    { id: 'articles', en: 'Constitutional Articles', kn: 'ಸಂವಿಧಾನದ ಅನುಚ್ಛೇದಗಳು', icon: BookOpen },
    { id: 'schedules', en: 'Constitutional Schedules', kn: 'ಸಂವಿಧಾನದ ಅನುಸೂಚಿಗಳು', icon: SquareLibrary },
    { id: 'preamble', en: 'Preamble', kn: 'ಪ್ರಸ್ತಾವನೆ', icon: ScrollText },
  ]},
  { en: 'Explore Indian Law', kn: 'ಭಾರತೀಯ ಕಾನೂನನ್ನು ಅನ್ವೇಷಿಸಿ', items: [
    { id: 'laws', en: 'Indian Laws', kn: 'ಭಾರತೀಯ ಕಾನೂನುಗಳು', icon: BookText },
    { id: 'judgments', en: 'Court Judgments', kn: 'ನ್ಯಾಯಾಲಯದ ತೀರ್ಪುಗಳು', icon: Gavel },
    { id: 'remedies', en: 'Legal Remedies', kn: 'ಕಾನೂನು ಪರಿಹಾರಗಳು', icon: Scale },
    { id: 'aid', en: 'Legal Aid', kn: 'ಕಾನೂನು ನೆರವು', icon: HandHeart },
  ]},
  { en: 'Learn and Discover', kn: 'ಕಲಿಯಿರಿ ಮತ್ತು ಅನ್ವೇಷಿಸಿ', items: [
    { id: 'timeline', en: 'Amendment Timeline', kn: 'ತಿದ್ದುಪಡಿ ಕಾಲರೇಖೆ', icon: Clock3 },
    { id: 'constitutionalhistory', en: 'Constitutional History', kn: 'ಸಂವಿಧಾನದ ಇತಿಹಾಸ', icon: Landmark },
    { id: 'dictionary', en: 'Legal Dictionary', kn: 'ಕಾನೂನು ಶಬ್ದಕೋಶ', icon: BookText },
    { id: 'saved', en: 'Saved References', kn: 'ಉಳಿಸಿದ ಉಲ್ಲೇಖಗಳು', icon: Bookmark },
  ]},
]
export const directoryPages = groups.flatMap(group => group.items)
export const directoryRoutes = ['rights','duties','principles','schedules','preamble','remedies','aid','constitutionalhistory','dictionary','saved'] as const
const copy = {
  en: {
    search: 'Search knowledge', terms: 'Article, amendment, or keyword', empty: 'No verified matches.', loading: 'Loading…', error: 'The constitutional index is unavailable. Try again later.',
    officialEvidence: 'Official evidence', officialText: 'Official English text', sources: 'Open official source', amendments: 'Amendments',
    unit: 'Constitutional provisions', articles: 'Articles', amendment: 'Amendment', filters: 'Filters', byYear: 'Ordered by Act year. Dates are shown where sourced.', history: 'Reviewed footnotes', evidence: 'Footnote and source',
    noLinks: 'No provision mappings have been reviewed for this entry.', unavailable: 'A verified dataset for this section is not yet available.',
    act: 'Original Amendment Act', missingAct: 'An authenticated original Act document has not been linked here.',
    actText: 'View original PDF', affected: 'Affected provisions', recorded: 'Footnote effective date', assent: 'Date recorded on the Act',
    current: 'Wording in the indexed Constitution edition', asOf: 'Edition', verified: 'Verified on', page: 'PDF page', printed: 'printed page',
    explanation: 'Simplified explanation', future: 'Evidence-grounded explanations will be available in a later phase.',
    partial: 'Act identity and reviewed provision mappings are tracked separately.', map: 'Reviewed links', pending: 'Mappings awaiting review',
    query: 'Number, title, or subject', year: 'Act year', number: 'Amendment number', target: 'Affected Article', operation: 'Change type', status: 'Availability',
    all: 'All', noDocument: 'Original Act link unavailable', browsable: 'Official Act link available', rows: 'verified Act identities', schedule: 'Schedule',
    scheduleNote: 'The original PDF preserves the full Schedule, including tables and internal layout. The searchable transcription may flatten columns.',
    english: 'Official legal wording is indexed in English. The official Kannada PDF is available under Official evidence.',
    named: 'Official constitutional definitions', dictionaryNote: 'Search the definitions indexed from Article 366. Educational explanations are planned.',
    groupNames: ['Right to Equality','Right to Freedom','Right against Exploitation','Right to Freedom of Religion','Cultural and Educational Rights','Right to Constitutional Remedies','Other Part III provisions'],
    types: ['Insertion','Substitution','Omission','Repeal','Renumbering','Modification'],
  },
  kn: {
    search: 'ಜ್ಞಾನವನ್ನು ಹುಡುಕಿ', terms: 'ಅನುಚ್ಛೇದ, ತಿದ್ದುಪಡಿ ಅಥವಾ ಪದ', empty: 'ಪರಿಶೀಲಿತ ಫಲಿತಾಂಶಗಳಿಲ್ಲ.', loading: 'ಲೋಡ್ ಆಗುತ್ತಿದೆ…', error: 'ಸಂವಿಧಾನದ ಸೂಚಿ ಲಭ್ಯವಿಲ್ಲ. ನಂತರ ಪ್ರಯತ್ನಿಸಿ.',
    officialEvidence: 'ಅಧಿಕೃತ ಆಧಾರಗಳು', officialText: 'ಅಧಿಕೃತ ಇಂಗ್ಲಿಷ್ ಪಠ್ಯ', sources: 'ಅಧಿಕೃತ ಮೂಲ ತೆರೆಯಿರಿ', amendments: 'ತಿದ್ದುಪಡಿಗಳು',
    unit: 'ಸಂವಿಧಾನದ ನಿಬಂಧನೆಗಳು', articles: 'ಅನುಚ್ಛೇದಗಳು', amendment: 'ತಿದ್ದುಪಡಿ', filters: 'ಶೋಧಕಗಳು', byYear: 'ಕಾಯ್ದೆಯ ವರ್ಷದ ಕ್ರಮ. ಮೂಲವಿರುವ ದಿನಾಂಕಗಳನ್ನು ತೋರಿಸಲಾಗಿದೆ.', history: 'ಪರಿಶೀಲಿಸಿದ ಅಡಿಟಿಪ್ಪಣಿಗಳು', evidence: 'ಅಡಿಟಿಪ್ಪಣಿ ಮತ್ತು ಮೂಲ',
    noLinks: 'ಈ ದಾಖಲೆಗೆ ಪರಿಶೀಲಿತ ಸಂಬಂಧಗಳು ಲಭ್ಯವಿಲ್ಲ.', unavailable: 'ಈ ವಿಭಾಗದ ಪರಿಶೀಲಿತ ದತ್ತಾಂಶ ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ.',
    act: 'ಮೂಲ ತಿದ್ದುಪಡಿ ಕಾಯ್ದೆ', missingAct: 'ದೃಢೀಕರಿಸಿದ ಮೂಲ ಕಾಯ್ದೆಯ ದಾಖಲೆ ಇಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ.',
    actText: 'ಮೂಲ PDF ವೀಕ್ಷಿಸಿ', affected: 'ಬಾಧಿತ ನಿಬಂಧನೆಗಳು', recorded: 'ಅಡಿಟಿಪ್ಪಣಿಯಲ್ಲಿ ದಾಖಲಾದ ಜಾರಿ ದಿನಾಂಕ', assent: 'ಕಾಯ್ದೆಯಲ್ಲಿನ ದಿನಾಂಕ',
    current: 'ಸೂಚಿಯಲ್ಲಿರುವ ಸಂವಿಧಾನ ಆವೃತ್ತಿಯ ಪಠ್ಯ', asOf: 'ಆವೃತ್ತಿ', verified: 'ಪರಿಶೀಲನೆ ದಿನಾಂಕ', page: 'PDF ಪುಟ', printed: 'ಮುದ್ರಿತ ಪುಟ',
    explanation: 'ಸರಳ ವಿವರಣೆ', future: 'ಆಧಾರಿತ ವಿವರಣೆಗಳು ಮುಂದಿನ ಹಂತದಲ್ಲಿ ಲಭ್ಯವಾಗಲಿವೆ.',
    partial: 'ಕಾಯ್ದೆಯ ಗುರುತು ಮತ್ತು ಪರಿಶೀಲಿತ ಸಂಬಂಧಗಳನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ದಾಖಲಿಸಲಾಗಿದೆ.', map: 'ಪರಿಶೀಲಿತ ಸಂಬಂಧಗಳು', pending: 'ಸಂಬಂಧಗಳ ಪರಿಶೀಲನೆ ಬಾಕಿ',
    query: 'ಸಂಖ್ಯೆ, ಶೀರ್ಷಿಕೆ ಅಥವಾ ವಿಷಯ', year: 'ಕಾಯ್ದೆಯ ವರ್ಷ', number: 'ತಿದ್ದುಪಡಿ ಸಂಖ್ಯೆ', target: 'ಬಾಧಿತ ಅನುಚ್ಛೇದ', operation: 'ಬದಲಾವಣೆಯ ವಿಧ', status: 'ಲಭ್ಯತೆ',
    all: 'ಎಲ್ಲ', noDocument: 'ಮೂಲ ಕಾಯ್ದೆಯ ಕೊಂಡಿ ಲಭ್ಯವಿಲ್ಲ', browsable: 'ಅಧಿಕೃತ ಕಾಯ್ದೆಯ ಕೊಂಡಿ ಇದೆ', rows: 'ಪರಿಶೀಲಿಸಿದ ತಿದ್ದುಪಡಿ ಕಾಯ್ದೆಗಳು', schedule: 'ಅನುಸೂಚಿ',
    scheduleNote: 'ಕೋಷ್ಟಕಗಳು ಮತ್ತು ವಿನ್ಯಾಸ ಸೇರಿದಂತೆ ಸಂಪೂರ್ಣ ಅನುಸೂಚಿ ಮೂಲ PDF ನಲ್ಲಿದೆ.',
    english: 'ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ಇಂಗ್ಲಿಷಿನಲ್ಲಿ ಸೂಚಿಸಲಾಗಿದೆ. ಅಧಿಕೃತ ಕನ್ನಡ PDF ಆಧಾರಗಳ ವಿಭಾಗದಲ್ಲಿದೆ.',
    named: 'ಅಧಿಕೃತ ವ್ಯಾಖ್ಯಾನಗಳು', dictionaryNote: '366ನೇ ಅನುಚ್ಛೇದದ ವ್ಯಾಖ್ಯಾನಗಳನ್ನು ಹುಡುಕಿ. ಸರಳ ವಿವರಣೆಗಳು ಮುಂದಿನ ಹಂತದಲ್ಲಿವೆ.',
    groupNames: ['ಸಮಾನತೆಯ ಹಕ್ಕು','ಸ್ವಾತಂತ್ರ್ಯದ ಹಕ್ಕು','ಶೋಷಣೆಯ ವಿರುದ್ಧ ಹಕ್ಕು','ಧಾರ್ಮಿಕ ಸ್ವಾತಂತ್ರ್ಯದ ಹಕ್ಕು','ಸಾಂಸ್ಕೃತಿಕ ಮತ್ತು ಶೈಕ್ಷಣಿಕ ಹಕ್ಕುಗಳು','ಸಂವಿಧಾನಿಕ ಪರಿಹಾರಗಳ ಹಕ್ಕು','ಭಾಗ III ರ ಇತರ ನಿಬಂಧನೆಗಳು'],
    types: ['ಸೇರಿಸುವಿಕೆ','ಬದಲಾವಣೆ','ಕೈಬಿಡುವಿಕೆ','ರದ್ದತಿ','ಮರುಸಂಖ್ಯೆ','ಮಾರ್ಪಾಡು'],
  },
}
type Text = typeof copy.en
type Entry = { reference: string; title: string; kind: string; group?: string; subject_title?: string; related_articles?: string[]; original_text?: string; first_page: number; last_page: number; pdf_url?: string }
type Source = { version: string; edition_as_of: string; official_url: string; verified_on?: string; sha256?: string }
type Change = { id: number; target: string; target_kind: string; original_text: string; amendment_number: number; effective_date?: string; operation?: string; page: number; printed_page?: string; official_url: string }
type Act = { number: number; year: number; name: string; subject?: string; act_url?: string; identity_url: string; mapping_count: number; assent_date?: string; original_pages?: {page_number: number; text: string}[]; changes?: Change[]; targets?: Entry[]; source?: Source }
const operations = ['insertion','substitution','omission','repeal','renumbering','modification']
const groupIds = ['equality','freedom','exploitation','religion','culture','remedies','other']

function useLookup<T>(path: string) {
  const [state, setState] = useState<{ path: string; data?: T; failed?: boolean }>()
  useEffect(() => {
    if (!path) return
    const abort = new AbortController()
    getConstitution<T>(path, abort.signal).then(data => setState({path, data})).catch(() => {
      if (!abort.signal.aborted) setState({path, failed:true})
    })
    return () => abort.abort()
  }, [path])
  return state?.path === path ? state : undefined
}
function legalHref(unit: Entry) {
  if (unit.kind === 'article') return '#articles/' + unit.reference
  if (unit.kind === 'schedule') return '#schedules/' + encodeURIComponent(unit.reference)
  if (unit.kind === 'preamble') return '#preamble'
  if (unit.reference === 'Part III') return '#rights'
  if (unit.reference === 'Part IV') return '#principles'
  if (unit.reference === 'Part IVA') return '#duties'
  return '#provision/' + encodeURIComponent(unit.reference)
}
function UnitLinks({ entries, back }: { entries: Entry[]; back?: string }) {
  return <div className="index-results">{entries.map(item => <a className="list-link" key={item.reference} href={legalHref(item) + (back && item.kind === 'article' ? '?back=' + back : '')}>
    <span lang="en">{item.kind === 'article' && <strong>{item.reference} </strong>}{item.title}</span><ChevronRight size={16} className="tile-arrow" />
  </a>)}</div>
}
function Link({ href, children }: { href: string; children: React.ReactNode }) {
  return <a className="back-link" href={href} target="_blank" rel="noreferrer">{children}<ArrowUpRight size={15} /></a>
}
function SearchForm({ t, submit, children, label }: { t: Text; submit: (data: FormData) => void; children?: React.ReactNode; label: string }) {
  return <form className="index-search" onSubmit={(event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    submit(new FormData(event.currentTarget))
  }}>
    <label>{label}<input type="search" name="q" maxLength={200} /></label>
    {children}
    <button className="primary" type="submit"><Search size={16} />{t.search}</button>
  </form>
}
function Notice({ failed, t, empty }: { failed?: boolean; t: Text; empty?: boolean }) {
  return <p role="status" className="index-note">{failed ? t.error : empty ? t.empty : t.loading}</p>
}

export function KnowledgeDirectory({ language, openEvidence }: { language: Language; openEvidence: () => void }) {
  const t = copy[language]
  const [query, setQuery] = useState('')
  const result = useLookup<{articles: Entry[]; amendments: Act[]; units: Entry[]}>(query ? 'discover?q=' + encodeURIComponent(query) : '')
  return <section className="page module knowledge-directory">
    <h1>{mobile[language].explore}</h1>
    <SearchForm label={t.terms} t={t} submit={form => setQuery(String(form.get('q')).trim())} />
    {query ? !result?.data ? <Notice failed={result?.failed} t={t} /> : <>
      {result.data.articles.length > 0 && <section><h2>{t.articles}</h2><UnitLinks entries={result.data.articles} /></section>}
      {result.data.amendments.length > 0 && <section><h2>{t.amendments}</h2><div className="index-results">
        {result.data.amendments.map(item => <a className="list-link" key={item.number} href={`#amendments/${item.number}`}><span lang="en">{item.name}</span><ChevronRight className="tile-arrow" size={16} /></a>)}
      </div></section>}
      {result.data.units.length > 0 && <section><h2>{t.unit}</h2><UnitLinks entries={result.data.units} /></section>}
      <LegalResults language={language} query={query.slice(0, 160)}
        empty={!(result.data.articles.length + result.data.amendments.length + result.data.units.length)} />
    </> : groups.map(group => <section key={group.en} className="knowledge-group">
      <h2>{group[language]}</h2>
      <div className="compact-directory">
        {group.items.map(({id, icon: Icon, ...name}) => <a className="list-link" href={'#' + id} key={id}>
          <span className="tile-icon"><Icon size={18} /></span><span>{name[language]}</span><ChevronRight size={15} className="tile-arrow" />
        </a>)}
      </div>
    </section>)}
    <button className="back-link" onClick={openEvidence}>{t.officialEvidence}<ArrowUpRight size={15} /></button>
  </section>
}

function Evidence({ item, t, language, close }: { item: Change; t: Text; language: Language; close: () => void }) {
  return <Sheet title={t.evidence} closeLabel={mobile[language].close} close={close}>
    <p>{t.page} {item.page}{item.printed_page && ` · ${t.printed} ${item.printed_page}`}</p>
    <p className="legal-text" lang="en">{item.original_text}</p>
    <Link href={`${item.official_url}#page=${item.page}`}>{t.sources}</Link>
  </Sheet>
}
function History({ rows, language }: { rows: Change[]; language: Language }) {
  const t = copy[language]
  const [active, setActive] = useState<Change | null>(null)
  return <>
    {rows.length ? rows.map(row => <div className="change-card" key={row.id}>
      <a className="back-link" href={`#amendments/${row.amendment_number}`}>{t.amendment} {row.amendment_number}</a>
      <p lang="en">{row.target}{row.operation && ` · ${t.types[operations.indexOf(row.operation)] ?? row.operation}`}</p>
      {row.effective_date && <p>{t.recorded} <time>{row.effective_date}</time></p>}
      <button type="button" className="back-link" onClick={() => setActive(row)}>{t.evidence}<ChevronDown size={14} /></button>
    </div>) : <p>{t.noLinks}</p>}
    {active && <Evidence item={active} t={t} language={language} close={() => setActive(null)} />}
  </>
}
function Accordion({ title, children, open }: { title: string; children: React.ReactNode; open?: boolean }) {
  return <details className="discovery-details" open={open}><summary>{title}<ChevronDown size={16} /></summary><div>{children}</div></details>
}

function AmendmentDetail({ number, language }: { number: string; language: Language }) {
  const t = copy[language]
  const result = useLookup<Act>('directory/' + encodeURIComponent(number))
  const item = result?.data
  if (!item) return <Notice t={t} failed={result?.failed} />
  return <div className="discovery-detail">
    <div className="detail-heading"><h1>{t.amendment} {item.number}</h1><SaveReference item={{
      title: item.name, href: '#amendments/' + item.number, category: 'Amendments', source: item.act_url ?? `${item.source?.edition_as_of} · ${item.identity_url}`,
    }} language={language} /></div>
    <h2 lang="en">{item.name}</h2>
    {item.subject && <p lang="en">{item.subject}</p>}
    {item.assent_date && <p>{t.assent} <time>{item.assent_date}</time></p>}
    <Link href={item.identity_url}>{t.sources}</Link>
    <Accordion title={t.act}>
      {item.act_url ? <><Link href={item.act_url}>{t.actText}</Link>
        {item.original_pages?.length ? item.original_pages.map(page => <Accordion key={page.page_number} title={t.page + ' ' + page.page_number}>
          <p lang="en" className="legal-text source-transcription">{page.text}</p>
        </Accordion>) : <iframe title={t.act} src={item.act_url} loading="lazy" />}</> : <p>{t.missingAct}</p>}
    </Accordion>
    <Accordion title={t.affected} open>
      {item.targets?.length ? <UnitLinks entries={item.targets.filter(unit => ['article','schedule','preamble','part'].includes(unit.kind))} /> : <p>{t.noLinks}</p>}
      {item.targets?.filter(unit => !['article','schedule','preamble','part'].includes(unit.kind)).map(unit => {
        const article = unit.reference.match(/^\d+[A-Z]*/)?.[0]
        return article ? <a key={unit.reference} className="back-link" href={`#articles/${article}`}>{unit.reference}<ChevronRight size={15} /></a>
          : <Link key={unit.reference} href={unit.pdf_url ?? item.identity_url}>{unit.reference}</Link>
      })}
    </Accordion>
    <Accordion title={t.history} open><History rows={item.changes ?? []} language={language} /></Accordion>
    <Accordion title={t.current}>
      <p>{t.asOf} {item.source?.edition_as_of}{item.source?.verified_on && ` · ${t.verified} ${item.source.verified_on}`}</p>
      {item.targets?.length ? item.targets.map(unit => <Accordion key={unit.reference} title={unit.reference}>
        <p lang="en" className="legal-text">{unit.original_text}</p>
        {(unit.kind === 'part' || unit.kind === 'chapter') && <a className="back-link" href={legalHref(unit)}>{t.affected}<ChevronRight size={14} /></a>}
        {unit.pdf_url && <Link href={unit.pdf_url}>{t.sources}</Link>}
      </Accordion>) : <p>{t.noLinks}</p>}
    </Accordion>
    <Accordion title={t.explanation}><p>{t.future}</p></Accordion>
  </div>
}

function AmendmentList({ language, timeline }: { language: Language; timeline: boolean }) {
  const t = copy[language]
  const [filters, setFilters] = useState('')
  const result = useLookup<{items: Act[]; source: Source; total_verified_identities: number}>('directory?' + filters)
  const data = result?.data
  const rows = data ? timeline ? [...data.items].sort((a,b) => a.year - b.year || a.number - b.number) : data.items : []
  return <>
    <h1>{directoryPages.find(page => page.id === (timeline ? 'timeline' : 'amendments'))?.[language]}</h1>
    <p>{t.partial}</p>
    {timeline && <p>{t.byYear}</p>}
    {!timeline && <a className="back-link" href="#timeline"><Clock3 size={17} />{directoryPages.find(page => page.id === 'timeline')?.[language]}</a>}
    <SearchForm label={t.query} t={t} submit={data => {
      const query = new URLSearchParams()
      data.forEach((value, key) => { if (typeof value === 'string' && value.trim()) query.set(key,value.trim()) })
      setFilters(query.toString())
    }}>
      <details className="search-filters"><summary>{t.filters}<ChevronDown size={15} /></summary><div className="compact-filters">
        <label>{t.number}<input type="number" name="number" min={1} inputMode="numeric" /></label>
        <label>{t.year}<input type="number" name="year" min={1900} max={2100} inputMode="numeric" /></label>
        <label>{t.target}<input name="article" maxLength={12} /></label>
        <label>{t.operation}<select name="operation"><option value="">{t.all}</option>{operations.map((op,i) => <option key={op} value={op}>{t.types[i]}</option>)}</select></label>
      </div>
      <label>{t.status}<select name="status"><option value="">{t.all}</option><option value="mapped">{t.map}</option><option value="pending">{t.pending}</option><option value="unavailable">{t.noDocument}</option></select></label></details>
    </SearchForm>
    {data ? <p className="index-note">{data.total_verified_identities} {t.rows}</p> : <Notice t={t} failed={result?.failed} />}
    {data && !rows.length && <Notice t={t} empty />}
    <div className={timeline ? 'index-results timeline-list' : 'index-results'}>
      {rows.map(item => <div key={item.number} className="directory-row">
        <a className="list-link" href={`#amendments/${item.number}`}><strong>{item.number}</strong><span lang="en">
          {item.name}<small>{item.year}{item.assent_date && ` · ${item.assent_date}`}</small>
          {item.subject && <small>{item.subject}</small>}
          <small lang={language}>{item.mapping_count ? `${item.mapping_count} ${t.map}` : t.pending} · {item.act_url ? t.browsable : t.noDocument}</small>
        </span><ChevronRight size={15} className="tile-arrow" /></a>
        <SaveReference language={language} item={{ href: `#amendments/${item.number}`, title: item.name, category: 'Amendments', source: item.act_url ?? `${data?.source.edition_as_of} · ${item.identity_url}` }} />
      </div>)}
    </div>
  </>
}

function Part({ roman, language }: { roman: string; language: Language }) {
  const t = copy[language]
  const result = useLookup<{items: Entry[]}>('parts/' + roman)
  const [query,setQuery] = useState('')
  const items = result?.data?.items.filter(unit => `${unit.reference} ${unit.title}`.toLowerCase().includes(query.trim().toLowerCase()))
  return <>
    <SearchForm label={t.terms} t={t} submit={data => setQuery(String(data.get('q')))} />
    {!items ? <Notice t={t} failed={result?.failed} /> : items.length === 0 ? <Notice t={t} empty /> :
      roman === 'III' ? groupIds.map((group,index) => {
        const entries = items.filter(unit => unit.group === group)
        return entries.length > 0 && <Accordion key={group} title={t.groupNames[index]} open={index === 0}><UnitLinks entries={entries} back="rights" /></Accordion>
      }) : <UnitLinks entries={items} back="principles" />}
  </>
}
function UnitDetail({ reference, language }: { reference: string; language: Language }) {
  const t = copy[language]
  const result = useLookup<Entry & {source: Source; history: Change[]; children?: Entry[]}>('units/' + encodeURIComponent(reference))
  const unit = result?.data
  if (!unit) return <Notice t={t} failed={result?.failed} />
  const type = unit.kind === 'schedule' ? 'Schedules' : unit.kind === 'article' ? 'Articles' : unit.kind === 'preamble' ? 'Preamble' : 'Constitution'
  const href = legalHref(unit)
  const nearby = unit.related_articles ?? []
  return <>
    <div className="detail-heading"><h2 lang="en">{unit.title}</h2><SaveReference item={{href,title:unit.title,category:type,source:`${unit.source.edition_as_of} · ${unit.pdf_url}`}} language={language} /></div>
    {unit.subject_title && <p lang="en">{unit.subject_title}</p>}
    {unit.kind === 'schedule' && <p>{t.scheduleNote}</p>}
    {unit.pdf_url && <Link href={unit.pdf_url}>{t.sources} · {t.page} {unit.first_page}{unit.first_page !== unit.last_page && `–${unit.last_page}`}</Link>}
    {nearby.length > 0 && <div className="index-pagination">{nearby.map(number => <a key={number} className="back-link" href={'#articles/' + number}>{t.articles} {number}</a>)}</div>}
    <Accordion title={t.officialText} open><p lang="en" className="legal-text source-transcription">{unit.original_text}</p></Accordion>
    {unit.children?.length ? <Accordion title={t.unit}>{unit.kind === 'part' || unit.kind === 'chapter' ?
      <UnitLinks entries={unit.children} /> : unit.children.map(child =>
      <Accordion key={child.reference} title={child.reference}><p className="legal-text" lang="en">{child.original_text}</p></Accordion>
    )}</Accordion> : null}
    <Accordion title={t.history}><History rows={unit.history} language={language} /></Accordion>
  </>
}
function Schedules({ language, detail }: { language: Language; detail?: string }) {
  const result = useLookup<{items: Entry[]}>(detail ? '' : 'structure')
  const t = copy[language]
  if (detail) return <><a className="back-link" href="#schedules"><ArrowLeft size={16} />{t.schedule}</a><UnitDetail reference={detail} language={language} /></>
  return result?.data ? <UnitLinks entries={result.data.items.filter(item => item.kind === 'schedule')} /> : <Notice t={t} failed={result?.failed} />
}
function Dictionary({ language }: { language: Language }) {
  const t = copy[language]
  const [query,setQuery] = useState('')
  const result = useLookup<Entry & {clauses: Entry[]}>('articles/366')
  const clauses = result?.data?.clauses.filter(item => item.kind === 'clause' && item.original_text?.toLowerCase().includes(query.toLowerCase()))
  return <><p>{t.dictionaryNote}</p><a href="#articles/366" className="back-link">Article 366<ArrowUpRight size={15} /></a>
    <SearchForm t={t} label={t.named} submit={data => setQuery(String(data.get('q')).trim())} />
    {!clauses ? <Notice t={t} failed={result?.failed} /> : !clauses.length ? <Notice t={t} empty /> : clauses.map(item =>
      <Accordion key={item.reference} title={item.reference}><p lang="en" className="legal-text">{item.original_text}</p></Accordion>)}
  </>
}

export function DirectoryPage({ route, detail, language }: { route: string; detail?: string; language: Language }) {
  const t = copy[language]
  const title = directoryPages.find(page => page.id === route)?.[language]
  const act = route === 'amendments' && detail
  return <section className="page module constitution-explorer knowledge-directory">
    <a className="back-link" href={act ? '#amendments' : '#explore'}><ArrowLeft size={17} />{act ? t.amendments : mobile[language].explore}</a>
    {act ? <AmendmentDetail number={detail} language={language} />
    : route === 'amendments' || route === 'timeline' ? <AmendmentList language={language} timeline={route === 'timeline'} />
    : route === 'saved' ? <SavedReferences language={language} />
    : <>
      <h1>{title}</h1>
      {(route === 'rights' || route === 'principles') && <><p>{t.english}</p><Part roman={route === 'rights' ? 'III' : 'IV'} language={language} /></>}
      {route === 'duties' && <><p>{t.english}</p><UnitDetail reference="51A" language={language} /><a className="back-link" href="#articles/51A">{t.articles} 51A<ChevronRight size={15} /></a></>}
      {route === 'provision' && detail && <UnitDetail reference={detail} language={language} />}
      {route === 'preamble' && <UnitDetail reference="Preamble" language={language} />}
      {route === 'schedules' && <Schedules detail={detail} language={language} />}
      {route === 'dictionary' && <Dictionary language={language} />}
      {route === 'aid' && <><LegalCatalogue kind="legal_aid" language={language} detail={detail} /><Link href="https://nalsa.gov.in/">National Legal Services Authority</Link><a className="back-link" href="#articles/39A">Article 39A<ChevronRight size={16} /></a></>}
      {route === 'remedies' && <div className="index-results"><a className="list-link" href="#articles/32">Article 32<ChevronRight size={16} /></a><a className="list-link" href="#articles/226">Article 226<ChevronRight size={16} /></a></div>}
      {route === 'constitutionalhistory' && <><a href="#timeline" className="back-link"><Clock3 size={16} />{directoryPages.find(page => page.id === 'timeline')?.[language]}</a></>}
      {(route === 'laws' || route === 'judgments') && <><LegalCatalogue kind={route === 'laws' ? 'act' : 'judgment'} language={language} detail={detail} />{!detail && <Link href={route === 'laws' ? 'https://www.indiacode.nic.in/' : 'https://www.sci.gov.in/'}>{t.sources}</Link>}</>}
      {route === 'rights' && <p><Sparkles size={15} aria-hidden="true" /> {t.future}</p>}
    </>}
  </section>
}
