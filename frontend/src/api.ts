export type Registration = {
  name: string
  native_name?: string
  code?: string
  country?: string
  region?: string
  description?: string
  scripts: string[]
}

export type Language = Omit<Registration, 'native_name' | 'code' | 'country' | 'region' | 'description'> & {
  native_name: string | null
  code: string | null
  country: string | null
  region: string | null
  description: string | null
  id: string
  slug: string
  created_at: string
  updated_at: string
  vocabulary_count: number
  sentence_count: number
  grammar_rule_count: number
  pending_count: number
  approved_count: number
  ready_count: number
  needs_confirmation_count: number
}

export const hosted = import.meta.env.VITE_HOSTED === true
const base = hosted ? '' : (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

export class RateLimitError extends Error {
  constructor(message: string, readonly retryAfter?: number) {
    super(message)
  }
}

export async function send(path: string, options?: RequestInit): Promise<Response> {
  let response: Response
  try {
    if (hosted && options?.method === 'POST') {
      const headers = new Headers(options.headers)
      headers.set('X-LinguaSeed', '1')
      options = { ...options, headers }
    }
    response = await fetch(base + '/api' + path, options)
  } catch {
    throw new Error('Could not reach the registry. Check that the API is running and try again.')
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = body?.detail
    if (response.status === 429) {
      const value = response.headers.get('Retry-After')?.trim()
      const seconds = value && /^\d+$/.test(value) ? Number(value) : 0
      throw new RateLimitError(typeof detail === 'string' ? detail : 'Request limit reached. Try again later.',
        Number.isSafeInteger(seconds) && seconds > 0 ? seconds : undefined)
    }
    if (Array.isArray(detail)) {
      const messages = detail.map((issue) => {
        const location = issue.loc?.[1]
        const field = typeof location === 'string' ? location.replaceAll('_', ' ') : ''
        return field ? `${field}: ${issue.msg}` : issue.msg
      })
      throw new Error(messages.join(' ') || 'Check the registration fields and try again.')
    }
    throw new Error(typeof detail === 'string' ? detail : 'The registry could not complete the request.')
  }
  return response
}

export async function request<T>(path: string, options?: RequestInit): Promise<T> {
  return (await send(path, options)).json()
}

export const registry = {
  list: () => request<Language[]>('/languages'),
  get: (id: string) => request<Language>('/languages/' + encodeURIComponent(id)),
  register: (data: Registration) => request<Language>('/languages', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }),
}
