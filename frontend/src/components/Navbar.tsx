import { useEffect, useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { Heart, Menu, MessageCircle, Search, X } from 'lucide-react'
import Logo from './Logo'
import { useWishlist } from '../hooks/useWishlist'

const links = [
  { to: '/search', label: 'Search', icon: Search },
  { to: '/assistant', label: 'Ask STYLEMIND', icon: MessageCircle },
  { to: '/wishlist', label: 'Saved', icon: Heart },
]

export default function Navbar() {
  const [open, setOpen] = useState(false)
  const { pathname } = useLocation()
  const { items } = useWishlist()
  useEffect(() => setOpen(false), [pathname])
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false)
    window.addEventListener('keydown', onKey); return () => window.removeEventListener('keydown', onKey)
  }, [open])
  const cls = ({ isActive }: { isActive: boolean }) => `flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition ${isActive ? 'bg-charcoal text-ivory' : 'hover:bg-beige'}`
  const badge = items.length > 0 && <span className="rounded-full bg-clay px-1.5 text-[11px] font-semibold text-white">{items.length}</span>
  return (
    <header className="sticky top-0 z-40 border-b border-charcoal/10 bg-ivory/90 backdrop-blur">
      <div className="container-x flex h-16 items-center justify-between">
        <Logo />
        <nav className="hidden items-center gap-1 md:flex" aria-label="Main">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={cls}><Icon size={16} />{label}{to === '/wishlist' && badge}</NavLink>
          ))}
        </nav>
        <button className="grid h-10 w-10 place-items-center rounded-full hover:bg-beige md:hidden" aria-label={open ? 'Close menu' : 'Open menu'} aria-expanded={open} aria-controls="mobile-nav" onClick={() => setOpen((o) => !o)}>
          {open ? <X size={22} /> : <Menu size={22} />}
        </button>
      </div>
      {open && (
        <nav id="mobile-nav" className="container-x flex flex-col gap-1 pb-4 md:hidden" aria-label="Mobile">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={cls}><Icon size={16} />{label}{to === '/wishlist' && badge}</NavLink>
          ))}
        </nav>
      )}
    </header>
  )
}
