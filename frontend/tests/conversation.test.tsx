import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import { App } from '../src/App'

const language = { id: 'fixture', name: 'Fictional Cloud', scripts: ['Latin'] }
const path = '/languages/fixture/conversation'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

async function open() {
  const fetch = vi.fn()
    .mockResolvedValueOnce(Response.json(language))
    .mockResolvedValueOnce(Response.json([]))
    .mockResolvedValueOnce(Response.json({ id: 'session', version: 0, messages: [] }))
  vi.stubGlobal('fetch', fetch)
  vi.stubGlobal('scrollTo', vi.fn())
  render(<MemoryRouter initialEntries={[path]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
    <App />
  </MemoryRouter>)
  const input = await screen.findByRole('textbox', { name: 'Message' })
  return { input, fetch, user: userEvent.setup() }
}

test('a failed request keeps the multiline message available for retry', async () => {
  const { fetch, user, input } = await open()
  fetch.mockResolvedValueOnce(Response.json({ detail: 'Groq timed out.' }, { status: 504 }))
  await user.type(input, 'zélu{Shift>}{Enter}{/Shift}means cloud')
  expect(fetch).toHaveBeenCalledTimes(2)
  await user.click(screen.getByRole('button', { name: 'Send' }))
  expect((await screen.findByRole('alert')).textContent).toBe('Groq timed out.')
  expect((input as HTMLTextAreaElement).value).toBe('zélu\nmeans cloud')
  expect(JSON.parse(fetch.mock.calls[3][1].body)).toEqual({ version: 0, text: 'zélu\nmeans cloud' })
})

test('review only sends a confirmation on the explicit save action', async () => {
  const { fetch, user, input } = await open()
  const content = { text: 'zélu', meaning: 'cloud', script: 'Latin', meaning_language: 'English',
    source: {}, attributes: {}, examples: [], variants: [], additional_meanings: [] }
  const messages = [{ role: 'user', text: 'zélu means cloud' }, { role: 'assistant', text: 'Is this right?' }]
  fetch.mockResolvedValueOnce(Response.json({ id: 'session', version: 1, messages,
    draft: { kind: 'vocabulary', content } }))
  await user.type(input, 'zélu means cloud{Enter}')
  const save = await screen.findByRole('button', { name: 'Confirm and Save' })
  expect(fetch).toHaveBeenCalledTimes(4)
  fetch.mockResolvedValueOnce(Response.json({ id: 'session', version: 2, messages, draft: null }))
  await user.click(save)
  expect(fetch.mock.calls[4][0]).toMatch(/\/session\/confirm$/)
  expect(JSON.parse(fetch.mock.calls[4][1].body)).toEqual({ version: 1, content })
})


test('a 429 countdown preserves the message, permits local queries and never resends automatically', async () => {
  const { fetch, input } = await open()
  const original = 'Can we talk about clouds?'
  fetch.mockResolvedValueOnce(Response.json({ detail: 'Limit reached' }, { status: 429, headers: { 'Retry-After': '2' } }))
  fireEvent.change(input, { target: { value: original } })
  fireEvent.click(screen.getByRole('button', { name: 'Send' }))
  await screen.findByText(/Retry in 2 seconds/)
  const send = screen.getByRole<HTMLButtonElement>('button', { name: 'Send' })
  expect(send.disabled).toBe(true)
  expect((input as HTMLTextAreaElement).value).toBe(original)
  fireEvent.keyDown(input, { key: 'Enter' })
  expect(fetch).toHaveBeenCalledTimes(4)
  fireEvent.change(input, { target: { value: 'How many words are available?' } })
  expect(send.disabled).toBe(false)
  fetch.mockResolvedValueOnce(Response.json({ id: 'session', version: 1, messages: [
    { role: 'user', text: 'How many words are available?' }, { role: 'assistant', text: '0 words' },
  ] }))
  fireEvent.click(send)
  await screen.findByText('0 words')
  fireEvent.click(screen.getByRole('button', { name: 'Restore message' }))
  expect((input as HTMLTextAreaElement).value).toBe(original)
  await screen.findByText('You can retry your message now.', {}, { timeout: 3500 })
  expect(send.disabled).toBe(false)
  expect(fetch).toHaveBeenCalledTimes(5)
})

test('a 429 without a reliable delay leaves the message available for manual retry', async () => {
  const { fetch, input } = await open()
  fetch.mockResolvedValueOnce(Response.json({ detail: 'Try again later.' }, { status: 429 }))
  fireEvent.change(input, { target: { value: 'Hello' } })
  fireEvent.keyDown(input, { key: 'Enter' })
  expect((await screen.findByRole('alert')).textContent).toBe('Try again later.')
  expect((input as HTMLTextAreaElement).value).toBe('Hello')
  expect(screen.getByRole<HTMLButtonElement>('button', { name: 'Send' }).disabled).toBe(false)
  expect(fetch).toHaveBeenCalledTimes(4)
})

test('overlapping submissions only send once', async () => {
  const { fetch, input } = await open()
  fetch.mockResolvedValueOnce(Response.json({ detail: 'Try again later.' }, { status: 429 }))
  fireEvent.change(input, { target: { value: 'Hello' } })
  act(() => {
    fireEvent.keyDown(input, { key: 'Enter' })
    fireEvent.keyDown(input, { key: 'Enter' })
  })
  await screen.findByRole('alert')
  expect(fetch).toHaveBeenCalledTimes(4)
})
