import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { Camera, Search as SearchIcon } from 'lucide-react'
import AnalysisPanel from '../components/AnalysisPanel'
import FilterBar from '../components/FilterBar'
import { CatalogueSetup, ErrorNotice } from '../components/Notices'
import { GridSkeleton, ProductGrid } from '../components/ProductCard'
import { useAsync } from '../hooks/useAsync'
import { useToast } from '../hooks/useToast'
import { validateImageFile, titleCase } from '../lib/format'
import { api } from '../services/api'
import type { Filters, Product } from '../types'

const num = (v: string | null) => (v === null || v === '' || isNaN(Number(v)) ? undefined : Number(v))

export default function Search() {
  const [sp, setSp] = useSearchParams()
  const loc = useLocation(); const nav = useNavigate(); const toast = useToast()
  const file = (loc.state as { file?: File } | null)?.file
  const filters: Filters = { q: sp.get('q') ?? undefined, category: sp.get('category') ?? undefined, min_price: num(sp.get('min')), max_price: num(sp.get('max')), sort: sp.get('sort') ?? 'relevance' }
  const key = sp.toString()
  const hasActive = !!(filters.category || filters.min_price !== undefined || filters.max_price !== undefined || filters.sort !== 'relevance')
  const [qInput, setQInput] = useState(filters.q ?? '')
  useEffect(() => setQInput(sp.get('q') ?? ''), [sp])

  const facets = useAsync(() => api.facets(), [])
  const patch = (p: Partial<Filters>) => {
    const next = new URLSearchParams(sp); const set = (k: string, v: string | number | undefined) => (v === undefined || v === '' ? next.delete(k) : next.set(k, String(v)))
    if ('category' in p) set('category', p.category); if ('min_price' in p) set('min', p.min_price); if ('max_price' in p) set('max', p.max_price); if ('sort' in p) set('sort', p.sort === 'relevance' ? undefined : p.sort)
    setSp(next, { replace: true, state: loc.state })
  }
  const clear = () => { const n = new URLSearchParams(); if (filters.q) n.set('q', filters.q); setSp(n, { replace: true, state: loc.state }) }

  // ---- text / browse mode: accumulate pages
  const [pg, setPg] = useState({ key, page: 1 })
  const page = pg.key === key ? pg.page : 1
  const [acc, setAcc] = useState<{ key: string; items: Product[] }>({ key: '', items: [] })
  const textRes = useAsync(() => api.products(filters, page, 24), [key, page], !file)
  useEffect(() => {
    if (!textRes.data) return
    setAcc((a) => ({ key, items: page === 1 || a.key !== key ? textRes.data!.items : [...a.items, ...textRes.data!.items.filter((n) => !a.items.some((o) => o.id === n.id))] }))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [textRes.data])

  // ---- image mode: page_size grows (max 60) because analysis is recomputed per request
  const [grow, setGrow] = useState(1)
  useEffect(() => setGrow(1), [key, file])
  const size = Math.min(24 * grow, 60)
  const imgRes = useAsync(() => api.searchImage(file!, filters, size), [file, key, size], !!file)
  const [activeId, setActiveId] = useState<string>('')
  const analysis = imgRes.data?.analysis
  useEffect(() => { if (analysis && !analysis.items.some((i) => i.id === activeId)) setActiveId(analysis.items[0]?.id ?? '') }, [analysis, activeId])

  const view = useMemo(() => {
    if (file) { const r = imgRes.data?.results[activeId]; return { items: r?.items ?? [], total: r?.total ?? 0, hasMore: !!r && r.total > size && size < 60, loading: imgRes.loading, error: imgRes.error, capped: !!r && r.total > 60 && size >= 60 } }
    const t = textRes.data
    return { items: acc.key === key ? acc.items : [], total: t?.total ?? 0, hasMore: !!t?.has_more, loading: textRes.loading, error: textRes.error, capped: false }
  }, [file, imgRes, activeId, textRes, acc, key, size])
  const catalogueEmpty = file ? imgRes.data?.catalogue_size === 0 : textRes.data !== null && textRes.data.total === 0 && !hasActive && !filters.q && facets.data?.total === 0

  const submit = (e: FormEvent) => { e.preventDefault(); const v = qInput.trim(); if (v.length < 2) return toast('Type at least 2 characters to search.', 'error'); nav(`/search?q=${encodeURIComponent(v)}`) }
  const pickFile = (f: File | undefined) => { if (!f) return; const bad = validateImageFile(f); if (bad) return toast(bad, 'error'); nav('/search', { state: { file: f } }) }
  const loadMore = () => (file ? setGrow((g) => g + 1) : setPg({ key, page: page + 1 }))
  const noMatchNote = file && analysis?.mode === 'colour_only' && !filters.category

  return (
    <div className="container-x py-8">
      <div className="flex flex-col gap-3 sm:flex-row">
        <form onSubmit={submit} role="search" className="flex flex-1 gap-2"><label htmlFor="q" className="sr-only">Search fashion</label>
          <input id="q" className="field !rounded-full !py-3 !pl-5" placeholder="Search: “black formal dress under ₹2,000”" value={qInput} onChange={(e) => setQInput(e.target.value)} maxLength={120} />
          <button className="btn btn-primary" type="submit"><SearchIcon size={16} />Search</button></form>
        <label className="btn btn-ghost cursor-pointer"><Camera size={16} />Search with a photo<input type="file" className="sr-only" accept="image/jpeg,image/png,image/webp" onChange={(e) => { pickFile(e.target.files?.[0]); e.target.value = '' }} /></label>
      </div>

      {file && <div className="mt-6">
        {imgRes.loading && !analysis && <div className="card flex items-center gap-3 p-6 text-sm" role="status"><span className="h-4 w-4 animate-spin rounded-full border-2 border-charcoal border-t-transparent" />Analysing your image on the server…</div>}
        {imgRes.error && !analysis && <ErrorNotice message={imgRes.error} />}
        {analysis && <AnalysisPanel file={file} analysis={analysis} activeId={activeId} onSelect={setActiveId} />}
      </div>}

      <div className="mt-8 grid gap-6 lg:grid-cols-[260px_1fr]">
        <FilterBar filters={filters} facets={facets.data} onChange={patch} onClear={clear} hasActive={hasActive} />
        <section aria-live="polite">
          {catalogueEmpty ? <CatalogueSetup /> : (
            <>
              <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
                <h1 className="text-2xl">{file ? 'Similar products' : filters.q ? `Results for “${filters.q}”` : 'Browse the catalogue'}{filters.category ? ` · ${titleCase(filters.category)}` : ''}</h1>
                {!view.loading && !view.error && <p className="text-sm text-charcoal/60">{view.total} {view.total === 1 ? 'product' : 'products'}</p>}
              </div>
              {noMatchNote && <p className="mb-4 text-sm text-charcoal/70">Matches below are ranked by colour only across all categories. Pick a category on the left to narrow them.</p>}
              {view.error && <ErrorNotice message={view.error} />}
              {view.loading && view.items.length === 0 && <GridSkeleton />}
              {!view.loading && !view.error && view.items.length === 0 && (
                <div className="card p-10 text-center"><p className="text-lg font-medium">No products match.</p><p className="mt-1 text-sm text-charcoal/60">Try different words{hasActive ? ' or clear the filters' : ''}.</p>{hasActive && <button className="btn btn-ghost mt-4" onClick={clear}>Clear filters</button>}</div>
              )}
              {view.items.length > 0 && <ProductGrid items={view.items} />}
              {view.capped && <p className="mt-4 text-center text-sm text-charcoal/60">Showing the top 60 matches. Narrow with filters to see others.</p>}
              {view.hasMore && <div className="mt-8 text-center"><button className="btn btn-ghost" onClick={loadMore} disabled={view.loading}>{view.loading ? 'Loading…' : 'Load more'}</button></div>}
            </>
          )}
        </section>
      </div>
    </div>
  )
}
