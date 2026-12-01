import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Send, Sparkles } from 'lucide-react'
import { ProductGrid } from '../components/ProductCard'
import { ErrorNotice } from '../components/Notices'
import { useAsync } from '../hooks/useAsync'
import { api } from '../services/api'
import { formatINR, titleCase } from '../lib/format'
import type { ChatGroup } from '../types'

interface Msg { id: number; role: 'user' | 'assistant'; text: string; groups?: ChatGroup[]; state?: string }
const PROMPTS = ['Find a black formal dress under ₹2,000', 'Suggest a wedding guest outfit', 'Casual outfits for college', 'Show me white sneakers under ₹3,000', 'Red kurta for festive occasions']
const BUDGETS = [1000, 2000, 3000, 5000, 10000]

export default function Assistant() {
  const facets = useAsync(() => api.facets(), [])
  const [msgs, setMsgs] = useState<Msg[]>([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [budget, setBudget] = useState(''); const [occasion, setOccasion] = useState(''); const [category, setCategory] = useState('')
  const end = useRef<HTMLDivElement>(null); const n = useRef(0)
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [msgs, busy])

  const send = async (message: string) => {
    const m = message.trim()
    if (m.length < 2) return setError('Type at least 2 characters.')
    setError(null); setText(''); setBusy(true)
    setMsgs((x) => [...x, { id: ++n.current, role: 'user', text: m }])
    try {
      const r = await api.assistant({ message: m, budget_max: budget ? Number(budget) : undefined, occasion: occasion || undefined, category: category || undefined })
      setMsgs((x) => [...x, { id: ++n.current, role: 'assistant', text: r.reply, groups: r.groups, state: r.state }])
    } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  const submit = (e: FormEvent) => { e.preventDefault(); void send(text) }

  return (
    <div className="container-x flex min-h-[70vh] max-w-5xl flex-col py-8">
      <div className="mb-6"><p className="eyebrow">Ask STYLEMIND</p><h1 className="mt-1 text-4xl">Describe what you need</h1>
        <p className="mt-2 text-sm text-charcoal/60">Rule-based search over the real catalogue: it reads budget, colour, category and occasion from your message. It does not use a language model, so it will not chat freely.</p></div>

      <div className="card flex flex-wrap items-end gap-3 p-4">
        <div className="min-w-[8rem] flex-1"><label htmlFor="b" className="eyebrow">Budget up to</label><select id="b" className="field mt-1" value={budget} onChange={(e) => setBudget(e.target.value)}><option value="">Any</option>{BUDGETS.map((b) => <option key={b} value={b}>{formatINR(b)}</option>)}</select></div>
        <div className="min-w-[8rem] flex-1"><label htmlFor="o" className="eyebrow">Occasion</label><select id="o" className="field mt-1" value={occasion} onChange={(e) => setOccasion(e.target.value)}><option value="">Any</option>{(facets.data?.all_occasions ?? []).map((o) => <option key={o} value={o}>{titleCase(o)}</option>)}</select></div>
        <div className="min-w-[8rem] flex-1"><label htmlFor="c" className="eyebrow">Category</label><select id="c" className="field mt-1" value={category} onChange={(e) => setCategory(e.target.value)}><option value="">Any</option>{(facets.data?.all_categories ?? []).map((c) => <option key={c.slug} value={c.slug}>{c.label}</option>)}</select></div>
      </div>

      <div className="mt-6 flex-1 space-y-5" role="log" aria-live="polite" aria-label="Conversation">
        {msgs.length === 0 && <div className="py-6"><p className="flex items-center gap-2 text-sm text-charcoal/60"><Sparkles size={16} />Try one of these:</p><div className="mt-3 flex flex-wrap gap-2">{PROMPTS.map((p) => <button key={p} className="chip" onClick={() => void send(p)}>{p}</button>)}</div></div>}
        {msgs.map((m) => (
          <div key={m.id} className={m.role === 'user' ? 'flex justify-end' : ''}>
            <div className={m.role === 'user' ? 'max-w-[85%] rounded-2xl rounded-br-sm bg-charcoal px-4 py-2.5 text-sm text-ivory' : 'w-full'}>
              {m.role === 'user' ? m.text : (
                <div className="space-y-4"><p className={`rounded-2xl rounded-bl-sm px-4 py-2.5 text-sm ${m.state === 'ok' ? 'bg-beige' : 'bg-white shadow-card'}`}>{m.text}</p>
                  {m.groups?.map((g) => <div key={g.label}>{m.groups!.length > 1 && <h2 className="mb-3 text-lg">{g.label}</h2>}<ProductGrid items={g.items} /></div>)}</div>
              )}
            </div>
          </div>
        ))}
        {busy && <p className="text-sm text-charcoal/60" role="status">Searching the catalogue…</p>}
        {error && <ErrorNotice message={error} />}
        <div ref={end} />
      </div>

      <form onSubmit={submit} className="sticky bottom-3 mt-6 flex gap-2 rounded-full bg-white p-2 shadow-card">
        <label htmlFor="msg" className="sr-only">Message</label>
        <input id="msg" className="flex-1 rounded-full bg-transparent px-4 text-sm focus:outline-none" placeholder="e.g. black formal dress under ₹2,000" value={text} onChange={(e) => setText(e.target.value)} maxLength={500} />
        <button className="btn btn-primary" type="submit" disabled={busy}><Send size={16} />Send</button>
      </form>
    </div>
  )
}
