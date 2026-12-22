import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { App } from '../src/App'

const language = { id: 'fictional-fixture', name: 'Fictional Willow', scripts: ['Latin', 'Cyrillic'] }
const base = '/languages/' + language.id

beforeEach(() => { vi.stubGlobal('scrollTo', vi.fn()); window.localStorage.clear() })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

async function fill() {
  const user = userEvent.setup()
  render(<MemoryRouter initialEntries={[base + '/teach/vocabulary']} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}><App /></MemoryRouter>)
  await user.type(await screen.findByLabelText(/How do you say this in Fictional Willow/), 'méra')
  await user.type(screen.getByLabelText(/What does this word mean/), 'mist')
  await user.selectOptions(screen.getByLabelText(/Writing script/), 'Latin')
  await user.click(screen.getByRole('button', { name: 'Review and Save' }))
  return user
}

test('review shows the original text and waits for explicit confirmation', async () => {
  const fetch = vi.fn()
    .mockImplementationOnce(() => Promise.resolve(Response.json(language)))
    .mockImplementationOnce(() => Promise.resolve(Response.json({ id: 'entry-id' }, { status: 201 })))
  vi.stubGlobal('fetch', fetch)
  const user = await fill()
  expect(await screen.findByRole('heading', { name: 'Review and Save' })).toBeTruthy()
  expect(screen.getByText('méra')).toBeTruthy()
  expect(fetch.mock.calls).toHaveLength(1)
  await user.click(screen.getByRole('button', { name: 'Edit' }))
  expect(screen.getByLabelText<HTMLInputElement>(/How do you say this/).value).toBe('méra')
  await user.click(screen.getByRole('button', { name: 'Review and Save' }))
  await user.click(screen.getByRole('button', { name: 'Confirm and Save' }))
  expect(await screen.findByRole('heading', { name: 'Contribution saved' })).toBeTruthy()
  expect(screen.getByRole('status').textContent).toBe('Word saved successfully. It is now available in your knowledge base.')
  expect(JSON.parse(fetch.mock.calls[1][1].body)).toMatchObject({ text: 'méra', meaning: 'mist', script: 'Latin' })
  expect(localStorage.getItem('linguaseed.script.' + language.id)).toBe('Latin')
})

test('canceling the review returns to teaching without a write', async () => {
  const fetch = vi.fn().mockImplementation(() => Promise.resolve(Response.json(language)))
  vi.stubGlobal('fetch', fetch)
  const user = await fill()
  await user.click(screen.getByRole('link', { name: 'Cancel' }))
  expect(await screen.findByRole('heading', { name: 'Teach in Fictional Willow' })).toBeTruthy()
  expect(fetch.mock.calls.every(([, options]) => !options?.method)).toBe(true)
})

test('confirms an existing pending entry without creating another revision', async () => {
  const entryPath = base + '/knowledge/vocabulary/old-entry'
  const revision = {
    id: 'old-revision', number: 2, status: 'pending_review', text: 'méra', meaning: 'mist',
    meaning_language: 'English', script: 'Latin', attributes: {}, additional_meanings: [],
    variants: [], examples: [], source: { source_type: 'manual_form' },
    created_at: '2026-01-01T00:00:00Z', confirmed_at: null, superseded_from_status: null,
  }
  let active = revision
  const fetch = vi.fn().mockImplementation((url: string, options?: RequestInit) => {
    if (url.endsWith('/confirm')) {
      expect(options?.method).toBe('POST')
      expect(JSON.parse(String(options?.body))).toEqual({ expected_revision: 2 })
      active = { ...revision, status: 'self_confirmed' }
      return Promise.resolve(Response.json({ id: 'old-entry', revision: active }))
    }
    if (url.endsWith('/revisions')) return Promise.resolve(Response.json([active]))
    if (url.endsWith('/old-entry')) return Promise.resolve(Response.json({ id: 'old-entry', revision: active }))
    return Promise.resolve(Response.json(language))
  })
  vi.stubGlobal('fetch', fetch)
  render(<MemoryRouter initialEntries={[entryPath]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}><App /></MemoryRouter>)
  const user = userEvent.setup()
  const action = await screen.findByRole('button', { name: 'Confirm Entry' })
  expect(screen.getAllByText('Needs confirmation').length).toBeGreaterThan(0)
  await user.click(action)
  expect(await screen.findByText('Entry confirmed. It is now ready to use.')).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Confirm Entry' })).toBeNull()
  expect(screen.getAllByText('Self-confirmed').length).toBeGreaterThan(0)
  expect(fetch.mock.calls.filter(([, options]) => options?.method === 'POST')).toHaveLength(1)
})

