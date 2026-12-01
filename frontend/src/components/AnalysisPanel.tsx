import { useEffect, useState } from 'react'
import { ScanSearch } from 'lucide-react'
import type { Analysis } from '../types'
import { titleCase } from '../lib/format'
import { InfoNotice } from './Notices'

interface Props { file: File; analysis: Analysis; activeId: string; onSelect: (id: string) => void }

export default function AnalysisPanel({ file, analysis, activeId, onSelect }: Props) {
  const [url, setUrl] = useState<string>()
  useEffect(() => { const u = URL.createObjectURL(file); setUrl(u); return () => URL.revokeObjectURL(u) }, [file])
  const recognised = analysis.mode === 'clip'
  return (
    <section className="card grid gap-6 p-5 md:grid-cols-[200px_1fr]" aria-label="Image analysis">
      <img src={url} alt="Your uploaded outfit" className="mx-auto h-64 w-48 rounded-xl object-cover md:h-72 md:w-full" />
      <div className="space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="flex items-center gap-2 text-xl"><ScanSearch size={20} />What we found in your photo</h2>
          <span className={`rounded-full px-2.5 py-1 text-xs font-medium ${recognised ? 'bg-green-100 text-green-900' : 'bg-beige text-charcoal/70'}`}>{recognised ? 'Garment recognition: on' : 'Colour analysis only'}</span>
        </div>
        {!recognised && <InfoNotice><p>{analysis.notes[0]}</p></InfoNotice>}
        <div>
          <p className="eyebrow">Measured colours{analysis.background_removed ? ' (plain background ignored)' : ''}</p>
          <ul className="mt-2 flex flex-wrap gap-2">
            {analysis.colours.map((c) => <li key={c.name} className="chip !cursor-default"><span className="h-4 w-4 rounded-full border border-charcoal/20" style={{ background: c.hex }} aria-hidden />{titleCase(c.name)} <span className="text-charcoal/50">{Math.round(c.share * 100)}%</span></li>)}
          </ul>
        </div>
        {!recognised && <p className="text-sm text-charcoal/70">Pattern (rough estimate): <strong>{analysis.pattern_heuristic.label}</strong> <span className="text-charcoal/50">· {analysis.pattern_heuristic.method}</span></p>}
        {recognised && (
          analysis.items.length === 0 ? <p className="text-sm text-charcoal/70">No garment passed the model’s confidence threshold. Try a clearer, full-length photo.</p> : (
            <div>
              <p className="eyebrow">Detected items — choose one to see its matches</p>
              <div className="mt-2 flex flex-wrap gap-2" role="tablist">
                {analysis.items.map((it) => <button key={it.id} role="tab" aria-selected={it.id === activeId} className={`chip ${it.id === activeId ? 'chip-on' : ''}`} onClick={() => onSelect(it.id)}>{it.category_label}<span className="opacity-60">· {it.region}</span></button>)}
              </div>
              {analysis.items.filter((i) => i.id === activeId).map((it) => (
                <dl key={it.id} className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1.5 text-sm sm:grid-cols-3">
                  <div><dt className="text-charcoal/50">Category</dt><dd>{it.category_label} <span className="text-charcoal/40">({Math.round((it.confidence ?? 0) * 100)}%)</span></dd></div>
                  {Object.entries(it.attributes).map(([k, v]) => <div key={k}><dt className="text-charcoal/50">{titleCase(k)}</dt><dd>{titleCase(v.label)} <span className="text-charcoal/40">({Math.round(v.confidence * 100)}%)</span></dd></div>)}
                </dl>
              ))}
              <p className="mt-2 text-xs text-charcoal/50">Percentages are the model’s relative confidence among the options it compared, not accuracy. Attributes it was unsure about are left out.</p>
            </div>
          )
        )}
        {analysis.notes.slice(recognised ? 0 : 1).map((n) => <p key={n} className="text-xs text-charcoal/50">{n}</p>)}
      </div>
    </section>
  )
}
