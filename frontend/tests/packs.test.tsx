import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { ExportPack, ImportPack } from '../src/packs/PackDialogs'
import type { Language } from '../src/api'

const counts = { vocabulary: 2, sentences: 1, grammar: 1, alternative_forms: 1 }
const preview = {
  manifest: { language: { name: 'Fictional Meadow', scripts: ['Latin'] }, licence: 'private', version: '1.0.0', counts },
  entries: [], counts: { new: 4, duplicate: 0, conflict: 0 }, errors: [], warnings: [],
  compatible: [], can_create: true, target_id: null, review: 'token',
}
const zip = new File(['fixture'], 'sample.zip', { type: 'application/zip' })
const button = (name: string) => screen.getByRole('button', { name })

beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function () { this.open = true }
  HTMLDialogElement.prototype.close = function () { this.open = false }
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

test('export defaults to private and shows confirmed counts', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({ counts, latest_version: null })))
  const user = userEvent.setup()
  render(<ExportPack language={{ id: 'fixture', name: 'Fictional Meadow' } as Language} />)
  await user.click(button('Export Language Pack'))
  expect((await screen.findByLabelText('Sharing permissions') as HTMLSelectElement).value).toBe('private')
  expect((screen.getByLabelText('Pack version') as HTMLInputElement).value).toBe('1.0.0')
  expect(screen.getByText('Alternative forms')).toBeTruthy()
  expect((screen.getByRole('checkbox') as HTMLInputElement).checked).toBe(false)
})

test('import validates before confirmation and refreshes only on success', async () => {
  const fetch = vi.fn().mockResolvedValueOnce(Response.json({ detail: 'Invalid pack' }, { status: 422 }))
    .mockResolvedValueOnce(Response.json(preview))
    .mockResolvedValueOnce(Response.json({ name: 'Fictional Meadow', imported: 4, duplicates: 0, conflicts: 0 }))
  vi.stubGlobal('fetch', fetch)
  const refresh = vi.fn()
  const user = userEvent.setup()
  render(<ImportPack refresh={refresh} />)
  await user.click(button('Import Language Pack'))
  const input = screen.getByLabelText(/Drop a ZIP/)
  await user.upload(input, zip)
  expect((await screen.findByRole('alert')).textContent).toBe('Invalid pack')
  expect(screen.queryByText('Confirm Import')).toBeNull()
  await user.upload(input, zip)
  expect((await screen.findByRole('checkbox') as HTMLInputElement).checked).toBe(false)
  expect(refresh).not.toHaveBeenCalled()
  await user.click(button('Confirm Import'))
  expect(fetch.mock.calls[2][0]).toContain('review=token&trust=false')
  expect((await screen.findByRole('status')).textContent).toContain('await your review')
  expect(refresh).toHaveBeenCalledTimes(1)
})
