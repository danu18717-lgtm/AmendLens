import type { Language } from './content'
import type { KnowledgeCatalog } from './knowledge'

const apiBase = (import.meta.env.VITE_API_URL ?? '').trim().replace(/\/+$/, '')

export async function submitScenario(text: string, language: Language): Promise<void> {
  const response = await fetch(`${apiBase}/api/scenarios`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, language }),
    signal: AbortSignal.timeout(10_000),
  })
  if (!response.ok) throw new Error('Scenario request failed')
  const result = await response.json()
  if (result.status !== 'unavailable' || result.reason !== 'knowledge_not_configured' ||
      result.language !== language || !Array.isArray(result.evidence) || result.evidence.length !== 0) {
    throw new Error('Unexpected scenario response')
  }
}

export async function loadKnowledge(signal: AbortSignal): Promise<KnowledgeCatalog> {
  const response = await fetch(`${apiBase}/api/knowledge`, { signal: AbortSignal.any([signal, AbortSignal.timeout(10_000)]) })
  if (!response.ok) throw new Error('Knowledge registry request failed')
  return response.json()
}

export async function getConstitution<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(`${apiBase}/api/constitution/${path}`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(10_000)]),
  })
  if (!response.ok) throw new Error('Could not load the constitutional index')
  return response.json()
}

export async function getLegal<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(`${apiBase}/api/legal/${path}`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(10_000)]),
  })
  if (!response.ok) throw new Error('Could not load official legal references')
  return response.json()
}
