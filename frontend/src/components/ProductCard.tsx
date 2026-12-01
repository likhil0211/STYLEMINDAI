import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ExternalLink, Heart, ImageOff } from 'lucide-react'
import type { Product } from '../types'
import { formatINR, titleCase } from '../lib/format'
import { useWishlist } from '../hooks/useWishlist'
import { useToast } from '../hooks/useToast'

export default function ProductCard({ product: p }: { product: Product }) {
  const { has, toggle } = useWishlist()
  const toast = useToast()
  const [broken, setBroken] = useState(false)
  const saved = has(p.id)
  const scoreLabel = p.score != null ? `${Math.round(p.score * 100)}% ${p.score_method === 'embedding_cosine' ? 'visual match' : 'attribute match'}` : null
  return (
    <article className="card group flex flex-col overflow-hidden">
      <div className="relative aspect-[3/4] bg-beige">
        <Link to={`/product/${encodeURIComponent(p.id)}`} aria-label={`View details: ${p.title}`}>
          {broken ? (
            <div className="grid h-full w-full place-items-center text-taupe"><span className="flex flex-col items-center gap-1 text-xs"><ImageOff size={22} />Image unavailable</span></div>
          ) : (
            <img src={p.image_url} alt={p.title} loading="lazy" referrerPolicy="no-referrer" onError={() => setBroken(true)} className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.03]" />
          )}
        </Link>
        <button type="button" aria-pressed={saved} aria-label={saved ? `Remove ${p.title} from saved` : `Save ${p.title}`}
          onClick={() => toast(toggle(p) ? 'Saved to your finds' : 'Removed from saved')}
          className="absolute right-3 top-3 grid h-9 w-9 place-items-center rounded-full bg-white/95 shadow transition hover:scale-105">
          <Heart size={17} className={saved ? 'fill-clay text-clay' : ''} />
        </button>
        {p.discount_percent ? <span className="absolute left-3 top-3 rounded-full bg-charcoal px-2.5 py-1 text-xs font-medium text-ivory">{p.discount_percent}% off</span> : null}
      </div>
      <div className="flex flex-1 flex-col gap-1.5 p-4">
        <p className="text-xs uppercase tracking-wider text-taupe">{[p.brand, p.store].filter(Boolean).join(' · ') || titleCase(p.category)}</p>
        <Link to={`/product/${encodeURIComponent(p.id)}`} className="line-clamp-2 font-medium leading-snug hover:underline">{p.title}</Link>
        <div className="mt-auto flex flex-wrap items-baseline gap-2 pt-2">
          <span className="text-lg font-semibold">{formatINR(p.price)}</span>
          {p.original_price ? <span className="text-sm text-charcoal/50 line-through">{formatINR(p.original_price)}</span> : null}
        </div>
        <div className="flex items-center justify-between gap-2 pt-1 text-xs text-charcoal/60">
          <span className="rounded-full bg-beige px-2.5 py-1">{titleCase(p.category)}</span>
          {scoreLabel && <span title={p.score_method === 'embedding_cosine' ? 'Cosine similarity of image embeddings' : 'Share of the known query attributes that agree (see README)'}>{scoreLabel}</span>}
        </div>
        <a href={p.product_url} target="_blank" rel="noopener noreferrer sponsored" className="btn btn-primary mt-3">Shop now<ExternalLink size={15} /></a>
      </div>
    </article>
  )
}

export function ProductGrid({ items }: { items: Product[] }) {
  return <div className="grid grid-cols-2 gap-3 sm:gap-5 md:grid-cols-3 xl:grid-cols-4">{items.map((p) => <ProductCard key={p.id} product={p} />)}</div>
}

export function GridSkeleton({ n = 8 }: { n?: number }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:gap-5 md:grid-cols-3 xl:grid-cols-4" aria-busy="true" aria-label="Loading products">
      {Array.from({ length: n }).map((_, i) => <div key={i} className="card animate-pulse overflow-hidden"><div className="aspect-[3/4] bg-beige" /><div className="space-y-2 p-4"><div className="h-3 w-1/3 rounded bg-beige" /><div className="h-4 w-4/5 rounded bg-beige" /><div className="h-5 w-1/3 rounded bg-beige" /></div></div>)}
    </div>
  )
}
