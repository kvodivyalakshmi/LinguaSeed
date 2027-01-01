import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import { App } from '../src/App'

const language = {
  id: 'fixture', name: 'Fictional Meadow', scripts: ['Latin'],
  vocabulary_count: 1, sentence_count: 2, grammar_rule_count: 0, ready_count: 3,
}

function open(tool: string, response: unknown) {
  const api = vi.fn().mockResolvedValueOnce(Response.json(language)).mockResolvedValueOnce(Response.json(response))
  vi.stubGlobal('fetch', api)
  vi.stubGlobal('scrollTo', vi.fn())
  render(<MemoryRouter initialEntries={['/languages/fixture/' + tool]}><App /></MemoryRouter>)
  return { api, user: userEvent.setup() }
}

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

test('playground defaults to local retrieval and clears previous questions', async () => {
  const { user, api } = open('playground', [{ origin: 'insufficient', text: 'More examples needed.', references: [] }])
  const input = await screen.findByLabelText('Translation question')
  await user.type(input, 'unknown')
  await user.click(screen.getByRole('button', { name: 'Send question' }))
  expect(await screen.findByText('Insufficient knowledge')).toBeTruthy()
  expect(JSON.parse(api.mock.calls[1][1].body)).toEqual({ text: 'unknown', history: [], previous: [], groq_consent: false })
  await user.click(screen.getByRole('button', { name: 'Clear conversation' }))
  expect(screen.queryByText('Insufficient knowledge')).toBeNull()
})

test('dataset mapping changes invalidate the reviewed rows and confirmation', async () => {
  const { user, api } = open('datasets', {
    headers: ['Form', 'Meaning', 'Script', 'Type', 'Notes'], columns: [0, 1, 2, 3, 4], review: 'fixture',
    rows: [{ number: 2, status: 'new', values: ['nóru', 'tree', 'Latin', 'word', 'Fictional'] }],
  })
  await user.upload(await screen.findByLabelText(/Drop a dataset/), new File(['fixture'], 'fictional.csv'))
  const button = await screen.findByRole('button', { name: 'Confirm import' })
  expect(button.hasAttribute('disabled')).toBe(true)
  await user.click(screen.getByRole('checkbox'))
  expect(button.hasAttribute('disabled')).toBe(false)
  await user.selectOptions(screen.getByLabelText('Notes (optional)'), '-1')
  expect(screen.queryByRole('button', { name: 'Confirm import' })).toBeNull()
  expect(api).toHaveBeenCalledTimes(2)
})

test('rejecting a grammar suggestion does not save a lesson', async () => {
  const { user, api } = open('discovery', [{
    id: 'fixture', script: 'Latin', pattern: 'ra [term] di', meaning: 'I see the [term]',
    slot: 'term', explanation: 'The middle word varies.', examples: [],
  }])
  await user.click(await screen.findByRole('button', { name: 'Reject' }))
  expect(screen.getByText('No remaining suggestions')).toBeTruthy()
  expect(api).toHaveBeenCalledTimes(2)
})
