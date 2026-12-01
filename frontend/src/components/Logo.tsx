import { Link } from 'react-router-dom'

export default function Logo({ light = false }: { light?: boolean }) {
  return (
    <Link to="/" className="inline-flex items-center gap-2.5" aria-label="STYLEMIND AI home">
      <span className={`grid h-8 w-8 place-items-center rounded-lg ${light ? 'bg-ivory text-charcoal' : 'bg-charcoal text-ivory'}`}>
        <svg viewBox="0 0 32 32" width="20" height="20" aria-hidden="true"><path d="M9 22V10l7 8 7-8v12" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" /></svg>
      </span>
      <span className="font-serif text-lg font-semibold tracking-tight">STYLEMIND<span className="ml-1 text-xs font-sans font-semibold tracking-[0.2em] text-taupe">AI</span></span>
    </Link>
  )
}
