import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, ExternalLink, Heart, ImageOff } from 'lucide-react'
import { ErrorNotice } from '../components/Notices'
import { GridSkeleton, ProductGrid } from '../components/ProductCard'
import { useAsync } from '../hooks/useAsync'
import { useToast } from '../hooks/useToast'
import { useWishlist } from '../hooks/useWishlist'
import { api } from '../services/api'
import { formatINR, titleCase } from '../lib/format'

const MODES = [['visual', 'Closest alternatives'], ['cheaper', 'Find it for less'], ['premium', 'Step up'], ['colour', 'Same colour'], ['pattern', 'Same pattern'], ['silhouette', 'Same silhouette']] as const

export default function ProductPage() {
  const { id = '' } = useParams()
  const [mode, setMode] = useState<string>('visual'); const [broken, setBroken] = useState(false)
  const { has, toggle } = useWishlist(); const toast = useToast()
  const prod = useAsync(() => api.product(id), [id])
  const sim = useAsync(() => api.similar(id, mode), [id, mode], !!prod.data)
  const look = useAsync(() => api.completeLook(id), [id], !!prod.data)
  const p = prod.data
  if (prod.loading) return <div className="container-x py-10"><GridSkeleton n={4} /></div>
  if (prod.error || !p) return <div className="container-x py-10"><ErrorNotice message={prod.error ?? 'Product not found.'} /><Link to="/search" className="btn btn-ghost mt-4"><ArrowLeft size={15} />Back to search</Link></div>
  const attrs: [string, string][] = ([['Category', titleCase(p.category)], ['Colours', p.colours.map(titleCase).join(', ')], ['Pattern', p.pattern ? titleCase(p.pattern) : ''], ['Fabric', p.fabric ? titleCase(p.fabric) : ''], ['Style', p.style ? titleCase(p.style) : ''], ['Silhouette', p.silhouette ? titleCase(p.silhouette) : ''], ['Occasion', p.occasion.map(titleCase).join(', ')]] as [string, string][]).filter(([, v]) => v)
  const saved = has(p.id)
  return (
    <div className="container-x py-8">
      <Link to="/search" className="inline-flex items-center gap-1.5 text-sm text-charcoal/60 hover:text-charcoal"><ArrowLeft size={15} />Back to search</Link>
      <div className="mt-5 grid gap-8 md:grid-cols-2">
        <div className="card aspect-[3/4] overflow-hidden bg-beige">
          {broken ? <div className="grid h-full place-items-center text-taupe"><span className="flex flex-col items-center gap-1 text-sm"><ImageOff size={26} />Image unavailable</span></div> : <img src={p.image_url} alt={p.title} referrerPolicy="no-referrer" onError={() => setBroken(true)} className="h-full w-full object-cover" />}
        </div>
        <div>
          <p className="eyebrow">{[p.brand, p.store].filter(Boolean).join(' · ') || 'Product'}</p>
          <h1 className="mt-2 text-4xl leading-tight">{p.title}</h1>
          <div className="mt-4 flex items-baseline gap-3"><span className="text-3xl font-semibold">{formatINR(p.price)}</span>{p.original_price && <span className="text-lg text-charcoal/50 line-through">{formatINR(p.original_price)}</span>}{p.discount_percent ? <span className="rounded-full bg-charcoal px-2.5 py-1 text-xs text-ivory">{p.discount_percent}% off</span> : null}</div>
          <dl className="mt-6 grid grid-cols-[110px_1fr] gap-y-2 text-sm">{attrs.map(([k, v]) => <div key={k} className="contents"><dt className="text-charcoal/50">{k}</dt><dd>{v}</dd></div>)}</dl>
          <div className="mt-8 flex flex-wrap gap-3">
            <a href={p.product_url} target="_blank" rel="noopener noreferrer sponsored" className="btn btn-primary !px-7">Shop now<ExternalLink size={15} /></a>
            <button className="btn btn-ghost" aria-pressed={saved} onClick={() => toast(toggle(p) ? 'Saved to your finds' : 'Removed from saved')}><Heart size={16} className={saved ? 'fill-clay text-clay' : ''} />{saved ? 'Saved' : 'Save'}</button>
          </div>
          <p className="mt-4 text-xs text-charcoal/50">Price and availability are as listed in the catalogue; confirm on the store page.</p>
        </div>
      </div>

      <section className="mt-16" aria-labelledby="sim-h">
        <h2 id="sim-h" className="text-3xl">Find similar</h2>
        <div className="mt-4 flex flex-wrap gap-2" role="tablist">{MODES.map(([k, l]) => <button key={k} role="tab" aria-selected={mode === k} className={`chip ${mode === k ? 'chip-on' : ''}`} onClick={() => setMode(k)}>{l}</button>)}</div>
        <div className="mt-6" aria-live="polite">
          {sim.loading && <GridSkeleton n={4} />}{sim.error && <ErrorNotice message={sim.error} />}
          {sim.data && (sim.data.items.length ? <><ProductGrid items={sim.data.items} /><p className="mt-3 text-xs text-charcoal/50">{sim.data.method_note}</p></> : <p className="card p-6 text-sm text-charcoal/70">No {MODES.find((m) => m[0] === mode)?.[1].toLowerCase()} in the catalogue for this product.</p>)}
        </div>
      </section>

      <section className="mt-16" aria-labelledby="look-h">
        <h2 id="look-h" className="text-3xl">Complete the look</h2>
        <p className="mt-1 text-sm text-charcoal/60">Ranked by shared occasion, matching style and colour compatibility, using only catalogue data.</p>
        <div className="mt-6 space-y-10">
          {look.loading && <GridSkeleton n={4} />}{look.error && <ErrorNotice message={look.error} />}
          {look.data?.groups.length === 0 && <p className="card p-6 text-sm text-charcoal/70">The catalogue has no complementary pieces for this item yet.</p>}
          {look.data?.groups.map((g) => <div key={g.group}><h3 className="mb-3 text-xl">{g.label}</h3><ProductGrid items={g.items} /></div>)}
        </div>
      </section>
    </div>
  )
}
