import { useQuery } from '@tanstack/react-query'
import { useEffect, useMemo } from 'react'

/** Affiche une image protégée (l'API exige le jeton : une simple balise <img src> ne suffit pas). */
export default function AuthImage({ queryKey, load, alt, className }: {
  queryKey: unknown[]
  load: () => Promise<Blob>
  alt: string
  className?: string
}) {
  const blob = useQuery({ queryKey, queryFn: load, staleTime: Infinity })
  const url = useMemo(() => (blob.data ? URL.createObjectURL(blob.data) : null), [blob.data])
  useEffect(() => () => {
    if (url) URL.revokeObjectURL(url)
  }, [url])

  if (!url) return <div className={`animate-pulse bg-slate-100 ${className ?? ''}`} />
  return <img src={url} alt={alt} className={className} />
}
