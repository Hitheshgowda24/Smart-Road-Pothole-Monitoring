import { useCallback, useEffect, useRef, useState } from 'react'

export function useAsync<T>(loader: () => Promise<T>, dependencies: readonly unknown[] = []) {
  const loaderRef = useRef(loader); loaderRef.current = loader
  const [data, setData] = useState<T | undefined>(); const [loading, setLoading] = useState(true); const [error, setError] = useState<string | null>(null)
  const run = useCallback(async () => { setLoading(true); setError(null); try { const value = await loaderRef.current(); setData(value); return value } catch (reason) { setError(reason instanceof Error ? reason.message : 'Something went wrong.'); return undefined } finally { setLoading(false) } }, dependencies)
  useEffect(() => { void run() }, [run])
  return { data, setData, loading, error, refetch: run }
}
