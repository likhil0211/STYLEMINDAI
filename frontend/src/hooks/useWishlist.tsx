import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import type { Product } from '../types'

const KEY = 'stylemind.wishlist.v1'
interface Ctx { items: Product[]; has: (id: string) => boolean; toggle: (p: Product) => boolean; remove: (id: string) => void; clear: () => void }
const WishlistCtx = createContext<Ctx | null>(null)

function read(): Product[] {
  try { const v = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(v) ? v : [] } catch { return [] }
}
const slim = (p: Product): Product => ({ ...p, score: null, score_method: null, matched: undefined })

export function WishlistProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Product[]>(read)
  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(items)) } catch { /* storage full or blocked */ } }, [items])
  useEffect(() => {
    const onStorage = (e: StorageEvent) => { if (e.key === KEY) setItems(read()) }
    window.addEventListener('storage', onStorage); return () => window.removeEventListener('storage', onStorage)
  }, [])
  const has = useCallback((id: string) => items.some((p) => p.id === id), [items])
  const toggle = useCallback((p: Product) => {
    let added = false
    setItems((cur) => { if (cur.some((x) => x.id === p.id)) return cur.filter((x) => x.id !== p.id); added = true; return [slim(p), ...cur] })
    return added
  }, [])
  const remove = useCallback((id: string) => setItems((c) => c.filter((p) => p.id !== id)), [])
  const clear = useCallback(() => setItems([]), [])
  const value = useMemo(() => ({ items, has, toggle, remove, clear }), [items, has, toggle, remove, clear])
  return <WishlistCtx.Provider value={value}>{children}</WishlistCtx.Provider>
}
export function useWishlist() { const c = useContext(WishlistCtx); if (!c) throw new Error('WishlistProvider missing'); return c }
