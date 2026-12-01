import type { AssistantReply, Facets, Filters, Health, ImageSearchResponse, LookGroup, Page, Product } from '../types'

export const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') || 'http://localhost:8000'

export class ApiError extends Error {
  constructor(message: string, public status = 0, public code = 'network_error') { super(message) }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try { res = await fetch(`${API_BASE}${path}`, init) }
  catch { throw new ApiError(`Cannot reach the STYLEMIND API at ${API_BASE}. Is the backend running and is VITE_API_BASE_URL correct?`) }
  if (!res.ok) {
    let msg = `Request failed (${res.status}).`, code = 'http_error'
    try { const j = await res.json(); if (j?.error) { msg = j.error.message; code = j.error.code } else if (j?.detail) msg = typeof j.detail === 'string' ? j.detail : msg } catch { /* not JSON */ }
    throw new ApiError(msg, res.status, code)
  }
  return res.json() as Promise<T>
}

const qs = (o: Record<string, string | number | undefined>) => {
  const p = new URLSearchParams()
  Object.entries(o).forEach(([k, v]) => { if (v !== undefined && v !== '') p.set(k, String(v)) })
  const s = p.toString(); return s ? `?${s}` : ''
}

export const api = {
  health: () => request<Health>('/api/health'),
  facets: () => request<Facets>('/api/facets'),
  products: (f: Filters, page = 1, pageSize = 24) =>
    request<Page<Product>>(`/api/products${qs({ q: f.q, category: f.category, min_price: f.min_price, max_price: f.max_price, sort: f.sort, page, page_size: pageSize })}`),
  product: (id: string) => request<Product>(`/api/products/${encodeURIComponent(id)}`),
  similar: (id: string, mode: string) => request<{ mode: string; items: Product[]; method_note: string }>(`/api/products/${encodeURIComponent(id)}/similar${qs({ mode })}`),
  completeLook: (id: string) => request<{ groups: LookGroup[] }>(`/api/products/${encodeURIComponent(id)}/complete-look`),
  searchImage: (file: File, f: Filters, pageSize = 24) => {
    const fd = new FormData(); fd.append('file', file)
    if (f.category) fd.append('category', f.category)
    if (f.min_price !== undefined) fd.append('min_price', String(f.min_price))
    if (f.max_price !== undefined) fd.append('max_price', String(f.max_price))
    fd.append('sort', f.sort); fd.append('page_size', String(pageSize))
    return request<ImageSearchResponse>('/api/search/image', { method: 'POST', body: fd })
  },
  assistant: (body: { message: string; budget_max?: number; occasion?: string; category?: string }) =>
    request<AssistantReply>('/api/assistant', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
}
