import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { App } from '../src/App'
import { send } from '../src/api'

test('validation errors with numeric or missing locations show the server message', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({
    detail: [{ loc: ['body', 0], msg: 'Invalid item' }, { msg: 'Missing field' }],
  }, { status: 422 })))
  await expect(send('/languages')).rejects.toThrow('Invalid item Missing field')
})

const fixture = {
  id: 'a0d6534f-a204-4ee3-b43b-c63a3899e931', name: 'Fixture Alpha', native_name: 'துளிர்',
  slug: 'fixture-alpha', scripts: ['Latin', 'Fixture Script'], country: 'Fixture Country',
  created_at: '2026-12-17T00:00:00Z', updated_at: '2026-12-17T00:00:00Z',
  vocabulary_count: 0, sentence_count: 0, grammar_rule_count: 0, ready_count: 0, needs_confirmation_count: 0,
}

beforeEach(() => { vi.stubGlobal('scrollTo', vi.fn()) })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

function open(path: string) {
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
  return userEvent.setup()
}

test('registers multiple scripts and shows the persisted result', async () => {
  const fetch = vi.fn()
    .mockResolvedValueOnce(Response.json(fixture, { status: 201 }))
    .mockResolvedValueOnce(Response.json(fixture))
  vi.stubGlobal('fetch', fetch)
  const user = open('/languages/new')
  await user.type(screen.getByLabelText(/language name/i), fixture.name)
  await user.click(screen.getByRole('checkbox', { name: 'Latin' }))
  await user.type(screen.getByLabelText('Custom script'), 'Fixture Script')
  await user.click(screen.getByRole('button', { name: 'Add script' }))
  await user.click(screen.getByRole('button', { name: 'Register language' }))
  expect(await screen.findByRole('heading', { name: fixture.name })).toBeTruthy()
  expect(screen.getByRole('status').textContent).toMatch(/registered successfully/i)
  expect(screen.queryByText('Coming Soon')).toBeNull()
  for (const name of ['Translation Playground', 'Import Dataset', 'AI Grammar Discovery']) {
    expect(screen.getByRole('link', { name })).toBeTruthy()
  }
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ name: fixture.name, scripts: fixture.scripts })
})

test('lists languages, shows counts and searches script names', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json([fixture])))
  const user = open('/languages')
  const card = await screen.findByRole('article')
  expect(within(card).getByRole('heading', { name: fixture.name })).toBeTruthy()
  expect(within(card).getAllByText('0')).toHaveLength(4)
  await user.type(screen.getByRole('searchbox'), 'Fixture Script')
  expect(screen.getByRole('article')).toBeTruthy()
  await user.clear(screen.getByRole('searchbox'))
  await user.type(screen.getByRole('searchbox'), 'No such script')
  expect(screen.queryByRole('article')).toBeNull()
})

test('shows the duplicate registration message and keeps the form values', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({ detail: 'A language with this name is already registered.' }, { status: 409 })))
  const user = open('/languages/new')
  const input = screen.getByLabelText<HTMLInputElement>(/language name/i)
  await user.type(input, fixture.name)
  await user.click(screen.getByRole('checkbox', { name: 'Latin' }))
  await user.click(screen.getByRole('button', { name: 'Register language' }))
  expect((await screen.findByRole('alert')).textContent).toMatch(/already registered/)
  expect(input.value).toBe(fixture.name)
})

test('shows personal progress and outstanding confirmation from database counts', async () => {
  const counts = { ...fixture, vocabulary_count: 10, sentence_count: 5, grammar_rule_count: 2, ready_count: 15, needs_confirmation_count: 2 }
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json([counts])))
  open('/languages')
  const card = await screen.findByRole('article')
  expect(within(card).getByText('You have taught 10 words, 5 sentences and 2 grammar rules.')).toBeTruthy()
  expect(within(card).getByText('Ready to use').parentElement?.textContent).toBe('Ready to use15')
  expect(within(card).getByText('Needs confirmation').parentElement?.textContent).toBe('Needs confirmation2')
})
