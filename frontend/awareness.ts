import type { Language } from './content'

const statuses = ['verified_lookup', 'verified_excerpt', 'explained', 'clarification_required',
  'insufficient_verified_evidence', 'partial_verified_evidence', 'no_relevant_evidence',
  'unsupported_legal_domain', 'retrieval_unavailable', 'provider_fallback'] as const

export type AwarenessFailure = 'timeout' | 'network' | 'unavailable' | 'backend' | 'unexpected'
export type AwarenessClaim = { id: string; text: string; kind: string }
export type AwarenessEvidence = {
  id: string; title: string; provision: string; document: string; kind: string; excerpt: string; language: Language
  url: string; first_page: number; last_page: number; amendment?: number | null
}
export type AwarenessSection = {
  kind: string; title: string; claim_ids: string[]; evidence_ids: string[]; reference_indices: number[]
}
type Provision = { document: string; provision: string; evidence_ids: string[] }
type Amendment = { number: number; evidence_ids: string[] }
type OfficialReference = { title: string; official_url: string }

export type AwarenessAnswer = {
  schema_version: '1.0'; status: typeof statuses[number]; language: Language; summary_claim_id: string
  sections: AwarenessSection[]; claims: AwarenessClaim[]; evidence: AwarenessEvidence[]
  official_references: OfficialReference[]; constitutional_articles: Provision[]
  constitutional_amendments: Amendment[]; statutory_provisions: Provision[]
  coverage_limitations: string[]; clarification_question?: string | null; disclaimer: string
}

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null
const isText = (value: unknown): value is string => typeof value === 'string'
const isPositive = (value: unknown) => typeof value === 'number' && Number.isSafeInteger(value) && value > 0
const textList = (value: unknown) => Array.isArray(value) && value.every(isText)
const entries = (value: unknown, check: (record: Record<string, unknown>) => boolean) =>
  Array.isArray(value) && value.every(item => isRecord(item) && check(item))
const strings = (item: Record<string, unknown>, ...fields: string[]) => fields.every(field => isText(item[field]))
const provisions = (value: unknown) => entries(value, item =>
  strings(item, 'document', 'provision') && textList(item.evidence_ids))

export function inputLanguage(text: string, fallback: Language): Language {
  const normalized = text.normalize('NFKC')
  const kannada = normalized.match(/[\u0C80-\u0CFF]+/g)?.length ?? 0
  const english = normalized.match(/[A-Za-z]+/g)?.length ?? 0
  if (kannada && (!english || (kannada >= 2 && 2 * kannada >= english))) return 'kn'
  return english ? 'en' : fallback
}

export function isAwarenessAnswer(value: unknown): value is AwarenessAnswer {
  if (!isRecord(value) || value.schema_version !== '1.0' || (value.language !== 'en' && value.language !== 'kn') ||
      !statuses.some(status => status === value.status) || !strings(value, 'summary_claim_id', 'disclaimer') ||
      !entries(value.sections, item => strings(item, 'kind', 'title') && textList(item.claim_ids) &&
        textList(item.evidence_ids) && Array.isArray(item.reference_indices) &&
        item.reference_indices.every(index => Number.isSafeInteger(index) && index >= 0)) ||
      !entries(value.claims, item => strings(item, 'id', 'text', 'kind')) ||
      !entries(value.evidence, item => strings(item, 'id', 'title', 'provision', 'document', 'kind', 'excerpt', 'url') &&
        (item.language === 'en' || item.language === 'kn') && isPositive(item.first_page) && isPositive(item.last_page) &&
        (item.amendment == null || isPositive(item.amendment))) ||
      !entries(value.official_references, item => strings(item, 'title', 'official_url')) ||
      !provisions(value.constitutional_articles) || !provisions(value.statutory_provisions) ||
      !entries(value.constitutional_amendments, item => isPositive(item.number) && textList(item.evidence_ids)) ||
      !textList(value.coverage_limitations) ||
      (value.clarification_question != null && !isText(value.clarification_question))) return false

  const answer = value as AwarenessAnswer
  const claimIds = new Set(answer.claims.map(claim => claim.id))
  const evidenceIds = new Set(answer.evidence.map(source => source.id))
  return answer.sections[0]?.kind === 'answer' && claimIds.has(answer.summary_claim_id) &&
    answer.sections[0].claim_ids.includes(answer.summary_claim_id) && answer.sections.every(section =>
      section.claim_ids.every(id => claimIds.has(id)) && section.evidence_ids.every(id => evidenceIds.has(id)) &&
      section.reference_indices.every(index => index < answer.official_references.length))
}

export const askCopy = {
  en: {
    loading: 'Checking verified sources…', retry: 'Try again',
    timeout: 'The request took too long. Try again.',
    network: 'Could not connect. Check your connection and try again.',
    unavailable: 'This app cannot reach its legal awareness server right now. Try again when the server is available.',
    backend: 'The server received your question but could not process it. Please try again.',
    unexpected: 'The response could not be displayed. Try again.',
    article: 'Article', amendment: 'Amendment', page: 'PDF page', pages: 'PDF pages',
    openSource: 'Open official source', referenceOnly: 'These official links are for reference.',
    footnote: 'Reviewed amendment footnote',
    generated: 'AI explanation', englishWording: 'Official English wording',
  },
  kn: {
    loading: 'ಪರಿಶೀಲಿತ ಮೂಲಗಳನ್ನು ಹುಡುಕಲಾಗುತ್ತಿದೆ…', retry: 'ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ',
    timeout: 'ಉತ್ತರ ಬರಲು ಹೆಚ್ಚು ಸಮಯ ಬೇಕಾಯಿತು. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    network: 'ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ನಿಮ್ಮ ಸಂಪರ್ಕವನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    unavailable: 'ಸದ್ಯಕ್ಕೆ ಕಾನೂನು ಅರಿವು ಸರ್ವರ್‌ಗೆ ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗುತ್ತಿಲ್ಲ. ಸೇವೆ ಲಭ್ಯವಾದಾಗ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    backend: 'ಸರ್ವರ್‌ಗೆ ನಿಮ್ಮ ಪ್ರಶ್ನೆ ತಲುಪಿದೆ, ಆದರೆ ಉತ್ತರ ಸಿದ್ಧಪಡಿಸಲಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    unexpected: 'ಉತ್ತರವನ್ನು ತೋರಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    article: 'ಅನುಚ್ಛೇದ', amendment: 'ತಿದ್ದುಪಡಿ', page: 'PDF ಪುಟ', pages: 'PDF ಪುಟಗಳು',
    openSource: 'ಅಧಿಕೃತ ಮೂಲವನ್ನು ತೆರೆಯಿರಿ', referenceOnly: 'ಈ ಅಧಿಕೃತ ಕೊಂಡಿಗಳು ಉಲ್ಲೇಖಕ್ಕಾಗಿ ಮಾತ್ರ.',
    footnote: 'ಪರಿಶೀಲಿತ ತಿದ್ದುಪಡಿ ಅಡಿಟಿಪ್ಪಣಿ',
    generated: 'AI ವಿವರಣೆ', englishWording: 'ಅಧಿಕೃತ ಇಂಗ್ಲಿಷ್ ಮೂಲಪಾಠ',
  },
}
