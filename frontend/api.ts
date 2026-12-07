import type { Language } from './content'
import type { KnowledgeCatalog } from './knowledge'
import { isAwarenessAnswer, type AwarenessAnswer, type AwarenessFailure } from './awareness'

const apiBase = (import.meta.env.VITE_API_URL ?? '').trim().replace(/\/+$/, '')

export class AwarenessRequestError extends Error {
  readonly failure: AwarenessFailure

  constructor(failure: AwarenessFailure) {
    super(failure)
    this.failure = failure
  }
}

export async function askAwareness(text: string, language: Language): Promise<AwarenessAnswer> {
  const controller = new AbortController()
  // Retrieval can take up to 15 seconds on the local backend.
  const timeout = window.setTimeout(() => controller.abort(), 20_000)
  try {
    const response = await fetch(`${apiBase}/api/awareness/structured`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, language }),
      signal: controller.signal,
    })
    if (!response.ok) {
      throw new AwarenessRequestError(response.status >= 500 || response.status === 404 ? 'unavailable' : 'unexpected')
    }
    const result: unknown = await response.json()
    if (!isAwarenessAnswer(result, language)) throw new AwarenessRequestError('unexpected')
    return result
  } catch (error) {
    if (controller.signal.aborted) throw new AwarenessRequestError('timeout')
    if (error instanceof AwarenessRequestError) throw error
    throw new AwarenessRequestError(error instanceof SyntaxError ? 'unexpected' : 'network')
  } finally {
    window.clearTimeout(timeout)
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
