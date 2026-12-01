import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Camera, ChevronDown, Layers, MessageCircle, PiggyBank, Search, Heart, CheckCircle2, CircleDashed, XCircle } from 'lucide-react'
import UploadZone from '../components/UploadZone'
import { ErrorNotice, CatalogueSetup } from '../components/Notices'
import { GridSkeleton, ProductGrid } from '../components/ProductCard'
import { useAsync } from '../hooks/useAsync'
import { useToast } from '../hooks/useToast'
import { api } from '../services/api'

const TRY = ['black dress under ₹2,000', 'kurta for festive occasions', 'white sneakers', 'formal blazer', 'wedding guest outfit', 'casual jeans for college']
const STEPS = [
  { n: '01', title: 'Upload a photo', body: 'Any outfit picture: a screenshot, a street shot, a mirror selfie. JPG, PNG or WEBP.' },
  { n: '02', title: 'We analyse the image', body: 'Colours are measured from the pixels. With the optional CLIP model enabled, garments and style attributes are recognised too.' },
  { n: '03', title: 'Compare real products', body: 'Matches come from the configured catalogue, with real prices in ₹ and links to the store. Filter by category and budget.' },
]
const FEATURES = [
  { icon: Camera, title: 'Search by photo', body: 'Upload, preview, then search. Replace or remove the image any time.', to: '/search' },
  { icon: PiggyBank, title: 'Find it for less', body: 'On any product, switch to lower-priced alternatives in the same category.', to: '/search' },
  { icon: Layers, title: 'Complete the look', body: 'Shoes, bags and layers that suit the piece you picked, from the same catalogue.', to: '/search' },
  { icon: MessageCircle, title: 'Ask STYLEMIND', body: 'Type “black formal dress under ₹2,000”; budget, colour and occasion are parsed and searched.', to: '/assistant' },
  { icon: Heart, title: 'Saved finds', body: 'Keep a wishlist in your browser. It persists between visits and never leaves your device.', to: '/wishlist' },
]
const FAQ = [
  ['Is the AI real?', 'Yes, and it says what it is. Colours are computed from your image on the server. Garment recognition uses an open-source CLIP model only if the server operator has enabled it; otherwise the app tells you recognition is off and you choose the category yourself. Nothing is simulated.'],
  ['Where do products come from?', 'Only from the catalogue loaded on this deployment (a JSON file built from a feed the operator is allowed to use). If it is empty, the app says so instead of showing placeholders.'],
  ['What does the match percentage mean?', 'With image embeddings it is the cosine similarity between your item and the product. Without them it is an attribute match: the share of known attributes (category, colour, pattern, silhouette, style, occasion) that agree. Text search shows no percentage.'],
  ['Does it cost anything or call paid APIs?', 'No paid API is required or called. The assistant is a rule-based parser over the local catalogue. Hosting on free tiers has limits: the backend can sleep and the first request may take ~50 seconds.'],
  ['Are my photos stored?', 'Uploaded images are analysed in memory and not saved. Your wishlist is stored only in your browser’s localStorage.'],
]

export default function Home() {
  const nav = useNavigate(); const toast = useToast()
  const [file, setFile] = useState<File | null>(null)
  const [q, setQ] = useState('')
  const [open, setOpen] = useState<number | null>(0)
  const health = useAsync(() => api.health(), [])
  const empty = health.data && health.data.catalogue.products === 0
  const fresh = useAsync(() => api.products({ sort: 'relevance' }, 1, 8), [], !!health.data && !empty)

  const searchText = (e: FormEvent) => { e.preventDefault(); if (q.trim().length < 2) return toast('Type at least 2 characters to search.', 'error'); nav(`/search?q=${encodeURIComponent(q.trim())}`) }
  const searchImage = () => file && nav('/search', { state: { file } })
  const cap = health.data?.capabilities

  return (
    <>
      <section className="relative overflow-hidden border-b border-charcoal/10">
        <div className="container-x grid items-center gap-12 py-14 lg:grid-cols-2 lg:py-24">
          <div>
            <p className="eyebrow">Visual fashion search · India</p>
            <h1 className="mt-4 text-5xl leading-[1.05] sm:text-6xl">Find the look,<br /><em className="text-clay">not just the photo.</em></h1>
            <p className="mt-5 max-w-lg text-lg text-charcoal/70">Upload any outfit picture and compare similar pieces in rupees, with cheaper alternatives and matching accessories.</p>
            <form onSubmit={searchText} className="mt-8 flex max-w-lg gap-2" role="search">
              <label htmlFor="home-q" className="sr-only">Search fashion</label>
              <input id="home-q" className="field !rounded-full !py-3 !pl-5" placeholder="Or describe it: “red kurta under ₹1,500”" value={q} onChange={(e) => setQ(e.target.value)} maxLength={120} />
              <button className="btn btn-primary" type="submit"><Search size={16} /><span className="hidden sm:inline">Search</span></button>
            </form>
            <div className="mt-5"><p className="text-xs text-charcoal/50">Try:</p>
              <div className="mt-2 flex flex-wrap gap-2">{TRY.map((t) => <Link key={t} className="chip" to={`/search?q=${encodeURIComponent(t)}`}>{t}</Link>)}</div></div>
          </div>
          <div className="space-y-4">
            <UploadZone file={file} onChange={setFile} />
            <button className="btn btn-primary w-full !py-3.5 text-base" disabled={!file} onClick={searchImage}><Camera size={18} />Search by image<ArrowRight size={16} /></button>
          </div>
        </div>
      </section>

      <div className="container-x mt-8 space-y-4">
        {health.error && <ErrorNotice message={health.error} onRetry={() => location.reload()} />}
      </div>

      {empty ? <section className="container-x mt-12"><CatalogueSetup /></section> : fresh.data?.items.length ? (
        <section className="container-x mt-16"><div className="mb-6 flex items-end justify-between"><h2 className="text-3xl">From the catalogue</h2><Link to="/search" className="text-sm font-medium underline">Browse all {fresh.data.total}</Link></div><ProductGrid items={fresh.data.items} /></section>
      ) : fresh.loading ? <section className="container-x mt-16"><GridSkeleton n={4} /></section> : null}

      <section id="how-it-works" className="container-x mt-24 scroll-mt-24">
        <p className="eyebrow">How it works</p><h2 className="mt-2 text-4xl">Three steps from photo to product</h2>
        <div className="mt-8 grid gap-5 md:grid-cols-3">{STEPS.map((s) => <div key={s.n} className="card p-6"><span className="font-serif text-4xl text-taupe">{s.n}</span><h3 className="mt-3 text-xl">{s.title}</h3><p className="mt-2 text-sm leading-relaxed text-charcoal/70">{s.body}</p></div>)}</div>
      </section>

      <section className="container-x mt-24">
        <p className="eyebrow">Features</p><h2 className="mt-2 text-4xl">Built for shopping, not for demos</h2>
        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, body, to }) => (
            <Link key={title} to={to} className="card group p-6 transition hover:-translate-y-0.5"><span className="grid h-11 w-11 place-items-center rounded-full bg-beige"><Icon size={20} /></span>
              <h3 className="mt-4 text-xl">{title}</h3><p className="mt-2 text-sm leading-relaxed text-charcoal/70">{body}</p></Link>
          ))}
        </div>
      </section>

      <section id="status" className="container-x mt-24 scroll-mt-24">
        <p className="eyebrow">Transparency</p><h2 className="mt-2 text-4xl">What is running right now</h2>
        <div className="card mt-8 divide-y divide-charcoal/10">
          {health.loading && <p className="p-5 text-sm text-charcoal/60">Checking the API…</p>}
          {health.error && <p className="p-5 text-sm text-red-800">The API is unreachable, so live status is unavailable.</p>}
          {health.data && cap && [
            { ok: true, label: 'Colour analysis', detail: 'Active. Computed from your image pixels; no model download.' },
            { ok: cap.clip.loaded ? true : cap.clip.enabled ? 'warn' : false, label: 'Garment recognition (CLIP)', detail: cap.clip.loaded ? `Active: ${cap.clip.model}.` : cap.clip.enabled ? `Enabled, loads on first search.${cap.clip.error ? ' Last error: ' + cap.clip.error : ''}` : 'Not configured on this server. Needs ENABLE_CLIP=true, PyTorch and a ~600 MB model download (see README).' },
            { ok: health.data.catalogue.products > 0, label: 'Product catalogue', detail: health.data.catalogue.products > 0 ? `${health.data.catalogue.products} products loaded${health.data.catalogue.skipped_records ? `; ${health.data.catalogue.skipped_records} invalid records skipped` : ''}.` : 'Empty. No products to show until a feed is imported.' },
            { ok: 'na', label: 'External AI / paid APIs', detail: 'None. Never called. The assistant is a rule-based parser over the local catalogue.' },
          ].map((r) => (
            <div key={r.label} className="flex items-start gap-3 p-5">
              {r.ok === true ? <CheckCircle2 className="mt-0.5 shrink-0 text-green-700" size={18} /> : r.ok === 'warn' || r.ok === 'na' ? <CircleDashed className="mt-0.5 shrink-0 text-taupe" size={18} /> : <XCircle className="mt-0.5 shrink-0 text-red-700" size={18} />}
              <div><p className="font-medium">{r.label}</p><p className="text-sm text-charcoal/70">{r.detail}</p></div>
            </div>
          ))}
        </div>
      </section>

      <section id="faq" className="container-x mt-24 max-w-3xl scroll-mt-24">
        <p className="eyebrow">FAQ</p><h2 className="mt-2 text-4xl">Questions, answered plainly</h2>
        <div className="mt-8 divide-y divide-charcoal/10 rounded-2xl bg-white shadow-card">
          {FAQ.map(([qn, an], i) => (
            <div key={qn}>
              <h3 className="!font-sans"><button className="flex w-full items-center justify-between gap-4 p-5 text-left font-medium" aria-expanded={open === i} aria-controls={`faq-${i}`} onClick={() => setOpen(open === i ? null : i)}>{qn}<ChevronDown size={18} className={`shrink-0 transition ${open === i ? 'rotate-180' : ''}`} /></button></h3>
              {open === i && <p id={`faq-${i}`} className="px-5 pb-5 text-sm leading-relaxed text-charcoal/70">{an}</p>}
            </div>
          ))}
        </div>
      </section>
    </>
  )
}
