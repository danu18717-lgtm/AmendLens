import { ArrowUpRight, ShieldCheck } from 'lucide-react'
import { copy, type Language } from './content'

export type KnowledgeCatalog = {
  status: 'not_configured' | 'official_documents_available'
  analysis_available: false
  last_verified_update: string | null
  sources: { id: string; name: string; url: string; checked_on: string | null }[]
  documents: {
    id: number
    title: string
    publisher: string
    official_url: string
    version: string
    edition_as_of: string | null
    publication_date: string | null
    publication_year: number | null
    page_count: number
    review_page_count: number
    languages: string[]
  }[]
}

export const knowledgeCopy = {
  en: {
    loading: 'Checking official documents…', error: 'Could not load the source registry.', retry: 'Retry',
    empty: 'No verified documents have been ingested yet.', sources: 'Verified source organizations',
    documents: 'Available official documents', updated: 'Last verified update', edition: 'Edition as of',
    published: 'Publication', pages: 'PDF pages', review: 'Pages flagged for extraction review',
    count: (number: number) => `${number} official PDF${number === 1 ? '' : 's'}`,
  },
  kn: {
    loading: 'ಅಧಿಕೃತ ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ…', error: 'ಮೂಲಗಳ ನೋಂದಣಿಯನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.', retry: 'ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ',
    empty: 'ಇನ್ನೂ ಪರಿಶೀಲಿತ ದಾಖಲೆಗಳನ್ನು ಸೇರಿಸಲಾಗಿಲ್ಲ.', sources: 'ಪರಿಶೀಲಿತ ಮೂಲ ಸಂಸ್ಥೆಗಳು',
    documents: 'ಲಭ್ಯವಿರುವ ಅಧಿಕೃತ ದಾಖಲೆಗಳು', updated: 'ಕೊನೆಯ ಪರಿಶೀಲನೆಯ ದಿನಾಂಕ', edition: 'ಆವೃತ್ತಿಯ ದಿನಾಂಕ',
    published: 'ಪ್ರಕಟಣೆ', pages: 'PDF ಪುಟಗಳು', review: 'ಪಠ್ಯ ಪರಿಶೀಲನೆಗೆ ಗುರುತಿಸಿದ ಪುಟಗಳು',
    count: (number: number) => `${number} ಅಧಿಕೃತ PDF`,
  },
}

export function KnowledgePanel({ language, catalog, error, retry }: {
  language: Language
  catalog: KnowledgeCatalog | null
  error: boolean
  retry: () => void
}) {
  const t = knowledgeCopy[language]
  return (
    <section className="knowledge-catalog" aria-label={t.documents}>
      {error ? <div role="status"><p>{t.error}</p><button className="back-link" onClick={retry}>{t.retry}</button></div>
        : !catalog ? <p role="status">{t.loading}</p>
        : <>
          {catalog.last_verified_update && <p className="knowledge-date">
            <ShieldCheck size={17} />{t.updated} <time dateTime={catalog.last_verified_update}>{catalog.last_verified_update}</time>
          </p>}
          {catalog.documents.length === 0 && <p>{t.empty}</p>}
          {catalog.documents.map(document => (
            <article className="knowledge-card" key={document.id}>
              <a href={document.official_url} target="_blank" rel="noreferrer"><strong lang="en">{document.title}</strong><ArrowUpRight size={17} /></a>
              <p lang="en">{document.version} · {document.languages.map(code => code.toUpperCase()).join(' / ')}</p>
              <p lang="en">{document.publisher}</p>
              <dl>
                {document.edition_as_of && <div><dt>{t.edition}</dt><dd>{document.edition_as_of}</dd></div>}
                {(document.publication_date || document.publication_year) && <div><dt>{t.published}</dt><dd>{document.publication_date ?? document.publication_year}</dd></div>}
                <div><dt>{t.pages}</dt><dd>{document.page_count}</dd></div>
                {document.review_page_count > 0 && <div><dt>{t.review}</dt><dd>{document.review_page_count}</dd></div>}
              </dl>
            </article>
          ))}
          {catalog.sources.length > 0 && <details className="knowledge-sources">
            <summary>{t.sources} ({catalog.sources.length})</summary>
            <ul>{catalog.sources.map(source => <li key={source.id}>
              <a href={source.url} target="_blank" rel="noreferrer" lang="en">{source.name}<ArrowUpRight size={15} /></a>
            </li>)}</ul>
          </details>}
        </>}
      <p>{copy[language].unavailable}</p>
    </section>
  )
}
