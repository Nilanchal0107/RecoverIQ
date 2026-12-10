import { call } from './client'
import type { ImportResult } from './types'

export async function uploadImport(file: File, asOfDate: string): Promise<ImportResult> {
  const form = new FormData()
  form.append('file', file)
  if (asOfDate) form.append('as_of_date', asOfDate)
  form.append('is_synthetic', 'true')
  return call<ImportResult>('/imports', { method: 'POST', body: form }, 'Import failed.')
}

export const getImport = (id: string) => call<ImportResult>(`/imports/${id}`)

export const setSimulatedTime = (simulated_now: string | null) =>
  call<{ simulated_now: string | null; offset: number | null }>('/demo/simulated-time', {
    method: 'PUT',
    body: JSON.stringify({ simulated_now }),
  })
