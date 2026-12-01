import { useEffect, useRef, useState, type DragEvent, type KeyboardEvent } from 'react'
import { ImagePlus, RefreshCw, Trash2, UploadCloud } from 'lucide-react'
import { ACCEPTED_TYPES, MAX_UPLOAD_MB, validateImageFile } from '../lib/format'

interface Props { file: File | null; onChange: (f: File | null) => void; onError?: (msg: string) => void }

export default function UploadZone({ file, onChange, onError }: Props) {
  const input = useRef<HTMLInputElement>(null)
  const [drag, setDrag] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [url, setUrl] = useState<string | null>(null)

  useEffect(() => {
    if (!file) { setUrl(null); return }
    const u = URL.createObjectURL(file); setUrl(u)
    return () => URL.revokeObjectURL(u)
  }, [file])

  const accept = (f: File | undefined) => {
    if (!f) return
    const problem = validateImageFile(f)
    if (problem) { setError(problem); onError?.(problem); return }
    setError(null); onChange(f)
  }
  const onDrop = (e: DragEvent) => { e.preventDefault(); setDrag(false); accept(e.dataTransfer.files?.[0]) }
  const onKey = (e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.current?.click() } }

  return (
    <div>
      <input ref={input} type="file" accept={ACCEPTED_TYPES.join(',')} className="sr-only" tabIndex={-1} aria-label="Choose an outfit image"
        onChange={(e) => { accept(e.target.files?.[0]); e.target.value = '' }} />
      {file && url ? (
        <div className="card flex flex-col items-center gap-4 p-4 sm:flex-row">
          <img src={url} alt="Your uploaded outfit" className="h-48 w-40 rounded-xl object-cover" />
          <div className="flex-1 text-center sm:text-left">
            <p className="font-medium break-all">{file.name}</p>
            <p className="text-sm text-charcoal/60">{(file.size / 1024).toFixed(0)} KB · ready to search</p>
            <div className="mt-3 flex flex-wrap justify-center gap-2 sm:justify-start">
              <button type="button" className="btn btn-ghost" onClick={() => input.current?.click()}><RefreshCw size={15} />Change image</button>
              <button type="button" className="btn btn-ghost" onClick={() => { onChange(null); setError(null) }}><Trash2 size={15} />Remove</button>
            </div>
          </div>
        </div>
      ) : (
        <div role="button" tabIndex={0} aria-label="Upload an outfit photo: drag and drop, or press Enter to browse" onKeyDown={onKey} onClick={() => input.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={onDrop}
          className={`flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed px-6 py-10 text-center transition ${drag ? 'border-charcoal bg-beige' : 'border-charcoal/25 bg-white hover:border-charcoal'}`}>
          <span className="grid h-12 w-12 place-items-center rounded-full bg-beige"><UploadCloud size={22} /></span>
          <p className="font-medium">Drop an outfit photo here</p>
          <p className="text-sm text-charcoal/60">JPG, PNG or WEBP · up to {MAX_UPLOAD_MB} MB</p>
          <span className="btn btn-primary mt-1"><ImagePlus size={16} />Browse image</span>
        </div>
      )}
      {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
    </div>
  )
}
