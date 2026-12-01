import { useEffect, useState, type FormEvent } from 'react'
import { SlidersHorizontal, X } from 'lucide-react'
import type { Facets, Filters } from '../types'
import { formatINR } from '../lib/format'

const BUDGETS: { label: string; min?: number; max?: number }[] = [
  { label: 'Any budget' }, { label: 'Under ₹1,000', max: 1000 }, { label: '₹1,000 – ₹2,000', min: 1000, max: 2000 },
  { label: '₹2,000 – ₹5,000', min: 2000, max: 5000 }, { label: 'Above ₹5,000', min: 5000 },
]
interface Props { filters: Filters; facets: Facets | null; onChange: (patch: Partial<Filters>) => void; onClear: () => void; hasActive: boolean }

export default function FilterBar({ filters, facets, onChange, onClear, hasActive }: Props) {
  const [open, setOpen] = useState(false)
  const [min, setMin] = useState(filters.min_price?.toString() ?? '')
  const [max, setMax] = useState(filters.max_price?.toString() ?? '')
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => { setMin(filters.min_price?.toString() ?? ''); setMax(filters.max_price?.toString() ?? '') }, [filters.min_price, filters.max_price])

  const counts = new Map((facets?.categories ?? []).map((c) => [c.slug, c.count]))
  const groups = new Map<string, { slug: string; label: string }[]>()
  facets?.all_categories.forEach((c) => groups.set(c.group, [...(groups.get(c.group) ?? []), c]))
  const GL: Record<string, string> = { full: 'Dresses & ethnic wear', top: 'Tops', bottom: 'Bottoms', outer: 'Layers', footwear: 'Footwear', accessory: 'Accessories' }

  const applyCustom = (e: FormEvent) => {
    e.preventDefault()
    const lo = min === '' ? undefined : Number(min), hi = max === '' ? undefined : Number(max)
    if ((lo !== undefined && (isNaN(lo) || lo < 0)) || (hi !== undefined && (isNaN(hi) || hi < 0))) return setErr('Enter valid amounts in rupees.')
    if (lo !== undefined && hi !== undefined && lo > hi) return setErr('Minimum is higher than maximum.')
    setErr(null); onChange({ min_price: lo, max_price: hi })
  }
  const activeBudget = BUDGETS.findIndex((b) => b.min === filters.min_price && b.max === filters.max_price)

  const body = (
    <div className="space-y-6">
      <div>
        <label htmlFor="sort" className="eyebrow">Sort by</label>
        <select id="sort" className="field mt-2" value={filters.sort} onChange={(e) => onChange({ sort: e.target.value })}>
          <option value="relevance">Relevance</option><option value="price_asc">Price: low to high</option><option value="price_desc">Price: high to low</option><option value="discount">Biggest discount</option>
        </select>
      </div>
      <div>
        <label htmlFor="cat" className="eyebrow">Category</label>
        <select id="cat" className="field mt-2" value={filters.category ?? ''} onChange={(e) => onChange({ category: e.target.value || undefined })}>
          <option value="">All categories</option>
          {[...groups.entries()].map(([g, cs]) => (
            <optgroup key={g} label={GL[g] ?? g}>{cs.map((c) => <option key={c.slug} value={c.slug}>{c.label}{counts.has(c.slug) ? ` (${counts.get(c.slug)})` : ''}</option>)}</optgroup>
          ))}
        </select>
      </div>
      <fieldset>
        <legend className="eyebrow">Budget (₹)</legend>
        <div className="mt-2 flex flex-wrap gap-2">
          {BUDGETS.map((b, i) => <button key={b.label} type="button" aria-pressed={activeBudget === i} className={`chip ${activeBudget === i ? 'chip-on' : ''}`} onClick={() => onChange({ min_price: b.min, max_price: b.max })}>{b.label}</button>)}
        </div>
        <form onSubmit={applyCustom} className="mt-3 flex items-center gap-2">
          <input inputMode="numeric" aria-label="Minimum price in rupees" placeholder="Min" className="field" value={min} onChange={(e) => setMin(e.target.value)} />
          <span aria-hidden>–</span>
          <input inputMode="numeric" aria-label="Maximum price in rupees" placeholder="Max" className="field" value={max} onChange={(e) => setMax(e.target.value)} />
          <button className="btn btn-ghost !px-4" type="submit">Go</button>
        </form>
        {err && <p role="alert" className="mt-1 text-xs text-red-700">{err}</p>}
        {facets?.price_range && <p className="mt-2 text-xs text-charcoal/50">Catalogue range: {formatINR(facets.price_range.min)} – {formatINR(facets.price_range.max)}</p>}
      </fieldset>
      <button type="button" className="btn btn-ghost w-full" disabled={!hasActive} onClick={onClear}><X size={15} />Clear filters</button>
    </div>
  )
  return (
    <aside aria-label="Filters">
      <button type="button" className="btn btn-ghost mb-3 w-full lg:hidden" aria-expanded={open} aria-controls="filters-panel" onClick={() => setOpen((o) => !o)}><SlidersHorizontal size={16} />Filters & sort{hasActive ? ' (active)' : ''}</button>
      <div id="filters-panel" className={`${open ? 'block' : 'hidden'} card p-5 lg:block`}>{body}</div>
    </aside>
  )
}
