import { AlertTriangle, Database, Info } from 'lucide-react'
import type { ReactNode } from 'react'

export function ErrorNotice({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-900">
      <AlertTriangle size={18} className="mt-0.5 shrink-0" />
      <div className="flex-1"><p>{message}</p>{onRetry && <button className="mt-2 font-medium underline" onClick={onRetry}>Try again</button>}</div>
    </div>
  )
}

export function InfoNotice({ children }: { children: ReactNode }) {
  return <div className="flex items-start gap-3 rounded-2xl border border-taupe/40 bg-beige/60 p-4 text-sm"><Info size={18} className="mt-0.5 shrink-0" /><div>{children}</div></div>
}

/** Shown wherever product results would appear but no products are configured. */
export function CatalogueSetup() {
  return (
    <div className="card mx-auto max-w-2xl p-8 text-center">
      <span className="mx-auto grid h-12 w-12 place-items-center rounded-full bg-beige"><Database size={22} /></span>
      <h2 className="mt-4 text-2xl">No product catalogue is configured</h2>
      <p className="mt-3 text-sm leading-relaxed text-charcoal/70">
        STYLEMIND only shows real products from a data source you provide, and none has been loaded on this server yet. Nothing here is a placeholder.
      </p>
      <ol className="mx-auto mt-5 max-w-md list-decimal space-y-1.5 pl-5 text-left text-sm text-charcoal/80">
        <li>Get a product feed you are permitted to use (an affiliate feed or a partner export).</li>
        <li>Run <code className="rounded bg-beige px-1">python scripts/import_feed.py feed.csv</code> in <code className="rounded bg-beige px-1">backend/</code>.</li>
        <li>Restart or redeploy the backend. The catalogue reloads automatically when the file changes.</li>
      </ol>
      <p className="mt-4 text-xs text-charcoal/50">Full steps: README → “Add your product data”.</p>
    </div>
  )
}
