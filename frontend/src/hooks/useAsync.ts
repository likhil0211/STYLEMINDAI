import { useEffect, useState } from 'react'

export interface AsyncState<T> { data: T | null; error: string | null; loading: boolean }
/** Runs `fn` whenever `deps` change; ignores stale responses. */
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[], enabled = true): AsyncState<T> {
  const [s, set] = useState<AsyncState<T>>({ data: null, error: null, loading: enabled })
  useEffect(() => {
    if (!enabled) { set({ data: null, error: null, loading: false }); return }
    let live = true
    set((p) => ({ ...p, loading: true, error: null }))
    fn().then((data) => live && set({ data, error: null, loading: false }), (e: Error) => live && set({ data: null, error: e.message, loading: false }))
    return () => { live = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, enabled])
  return s
}
