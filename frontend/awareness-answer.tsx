import { ArrowUpRight, ChevronDown } from 'lucide-react'
import { memo } from 'react'
import { askCopy, type AwarenessAnswer, type AwarenessEvidence } from './awareness'
import type { Language } from './content'

function officialUrl(value: string, page?: number) {
  try {
    const url = new URL(value)
    if (url.protocol !== 'https:' || url.username || url.password) return null
    if (page && !url.hash) url.hash = `page=${page}`
    return url.href
  } catch {
    return null
  }
}

function OfficialLink({ url, text, lang }: { url: string; text: string; lang?: Language }) {
  return <a className="answer-link" href={url} target="_blank" rel="noopener noreferrer" lang={lang}>
    {text}<ArrowUpRight size={15} aria-hidden="true" />
  </a>
}

function SourceCard({ source, language }: { source: AwarenessEvidence; language: Language }) {
  const t = askCopy[language]
  const page = source.first_page === source.last_page
    ? `${t.page} ${source.first_page}`
    : `${t.pages} ${source.first_page}–${source.last_page}`
  const label = source.document === 'constitution-en' && /^\d/.test(source.provision)
    ? `${t.article} ${source.provision}` : source.provision
  const link = officialUrl(source.url, source.first_page)
  return <details className="answer-source">
    <summary>
      <span>{label}{' '}<small>{source.kind === 'reviewed_amendment_note' ? `${t.footnote} · ${page}` : page}</small></span>
      <ChevronDown size={17} aria-hidden="true" />
    </summary>
    <div className="answer-source-content">
      <p className="answer-source-title" lang={source.language}>{source.title}</p>
      {language === 'kn' && source.language === 'en' && <small>{t.englishWording}</small>}
      <blockquote lang={source.language}>{source.excerpt}</blockquote>
      {link && <OfficialLink url={link} text={t.openSource} />}
    </div>
  </details>
}

export const StructuredAnswer = memo(function StructuredAnswer({ answer }: { answer: AwarenessAnswer }) {
  const t = askCopy[answer.language]
  const claims = new Map(answer.claims.map(claim => [claim.id, claim]))
  const evidence = new Map(answer.evidence.map(source => [source.id, source]))
  const qualificationSources = new Set(answer.sections
    .filter(section => section.kind === 'qualifications' && section.claim_ids.length === 0)
    .flatMap(section => section.evidence_ids))

  return <div className="structured-answer" lang={answer.language}>
    {answer.sections.map(section => {
      const sectionIds = new Set(section.evidence_ids)
      const paragraphs = section.claim_ids.flatMap(id => {
        const claim = claims.get(id)
        return claim ? [claim] : []
      })
      const showSources = section.kind === 'official_quotations' || section.kind === 'qualifications' && !paragraphs.length
      const sources = showSources ? section.evidence_ids.flatMap(id => {
        const source = evidence.get(id)
        return source && (section.kind !== 'official_quotations' || !qualificationSources.has(id)) ? [source] : []
      }) : []
      const references = section.reference_indices.flatMap(index => {
        const reference = answer.official_references[index]
        const url = reference && officialUrl(reference.official_url)
        return url ? [{ url, title: reference.title }] : []
      })
      const articles = section.kind === 'constitutional_provisions'
        ? answer.constitutional_articles.filter(item => item.evidence_ids.some(id => sectionIds.has(id))) : []
      const statutes = section.kind === 'statutory_provisions'
        ? answer.statutory_provisions.filter(item => item.evidence_ids.some(id => sectionIds.has(id))) : []
      const amendments = section.kind === 'amendments'
        ? answer.constitutional_amendments.filter(item => item.evidence_ids.some(id => sectionIds.has(id))) : []
      const details = section.kind === 'coverage' ? answer.coverage_limitations
        : section.kind === 'clarification' && answer.clarification_question ? [answer.clarification_question]
        : section.kind === 'disclaimer' ? [answer.disclaimer] : []
      const uniqueDetails = [...new Set(details)].filter(detail => !paragraphs.some(claim => claim.text === detail))
      if (!(paragraphs.length || sources.length || references.length || articles.length || statutes.length ||
        amendments.length || uniqueDetails.length)) return null

      return <section key={section.kind} className={`answer-section answer-${section.kind}`}>
        <h2>{section.title}</h2>
        {paragraphs.some(claim => claim.kind === 'generated') && <small>{t.generated}</small>}
        {paragraphs.map(claim => <p key={claim.id}>{claim.text}</p>)}
        {articles.length + statutes.length + amendments.length > 0 && <ul className="answer-provisions">
          {articles.map(article => <li key={`${article.document}:${article.provision}`}>
            <a href={`#provision/${encodeURIComponent(article.provision)}`}>{t.article} {article.provision}</a>
          </li>)}
          {amendments.map(amendment => <li key={amendment.number}>
            <a href={`#amendments/${amendment.number}`}>{t.amendment} {amendment.number}</a>
          </li>)}
          {statutes.map(statute => <li key={`${statute.document}:${statute.provision}`}>{statute.provision}</li>)}
        </ul>}
        {uniqueDetails.map(detail => <p key={detail}>{detail}</p>)}
        {sources.map(source => <SourceCard key={source.id} source={source} language={answer.language} />)}
        {references.length > 0 && <>
          <p>{t.referenceOnly}</p>
          <ul className="answer-references">{references.map(({ url, title }) => <li key={`${url}:${title}`}>
            <OfficialLink url={url} text={title} />
          </li>)}</ul>
        </>}
      </section>
    })}
  </div>
})
