import { Link } from 'react-router-dom'
import { Heart, Trash2 } from 'lucide-react'
import { ProductGrid } from '../components/ProductCard'
import { useWishlist } from '../hooks/useWishlist'
import { useToast } from '../hooks/useToast'

export default function Wishlist() {
  const { items, clear } = useWishlist(); const toast = useToast()
  return (
    <div className="container-x py-10">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-3">
        <div><p className="eyebrow">Saved finds</p><h1 className="mt-1 text-4xl">Your wishlist</h1><p className="mt-1 text-sm text-charcoal/60">Stored in this browser only. Prices are as saved; open the store link to check the current price.</p></div>
        {items.length > 0 && <button className="btn btn-ghost" onClick={() => { if (confirm('Remove all saved items?')) { clear(); toast('Wishlist cleared') } }}><Trash2 size={15} />Clear all</button>}
      </div>
      {items.length === 0 ? (
        <div className="card mx-auto max-w-lg p-10 text-center"><span className="mx-auto grid h-12 w-12 place-items-center rounded-full bg-beige"><Heart size={22} /></span>
          <h2 className="mt-4 text-2xl">Nothing saved yet</h2><p className="mt-2 text-sm text-charcoal/60">Tap the heart on any product to keep it here.</p><Link to="/search" className="btn btn-primary mt-5">Browse products</Link></div>
      ) : <ProductGrid items={items} />}
    </div>
  )
}
