/** "12:34" ou "1:02:03" → millisecondes */
export function parseTimecode(value: string): number {
  return value.split(':').map(Number).reduce((total, part) => total * 60 + part, 0) * 1000
}

/**
 * Transforme les références [[12:34]], [[photo:3]], [[doc:5:12]] écrites par l'IA
 * en liens internes, rendus ensuite comme de petites étiquettes cliquables.
 */
export function linkSources(markdown: string, citationLabel?: (ref: string) => string | undefined): string {
  return markdown.replace(/\[\[([^\]]+)\]\]/g, (whole, inner: string) => {
    const reference = inner.trim()
    if (/^S\d+$/.test(reference)) {
      const label = citationLabel?.(reference)
      return label ? `[${label}](#src=${reference})` : ''
    }
    if (/^\d{1,2}(:\d{2}){1,2}$/.test(reference)) return `[▶ ${reference}](#t=${parseTimecode(reference)})`
    const photo = reference.match(/^photo:(\d+)$/)
    if (photo) return `[Photo ${photo[1]}](#photo=${photo[1]})`
    const doc = reference.match(/^doc:(\d+):(\d+)$/)
    if (doc) return `[Doc p.${doc[2]}](#doc=${doc[1]}:${doc[2]})`
    return whole
  })
}
