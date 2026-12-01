import { useQuery } from '@tanstack/react-query'

import { api } from '../lib/api'
import { formatDuration } from '../lib/format'
import AuthImage from './AuthImage'
import Modal from './Modal'
import { Spinner } from './ui'

export type OpenSource = { kind: 'photo'; index: number } | { kind: 'doc'; documentId: number; page: number }

/** Fenêtre qui montre la source citée : photo du tableau ou page d'un document. */
export default function SourceViewer({ lectureId, source, onClose }: { lectureId: number; source: OpenSource; onClose: () => void }) {
  const photos = useQuery({ queryKey: ['photos', lectureId], queryFn: () => api.photos(lectureId), enabled: source.kind === 'photo' })
  const pages = useQuery({
    queryKey: ['documentPages', source.kind === 'doc' ? source.documentId : 0],
    queryFn: () => api.documentPages(source.kind === 'doc' ? source.documentId : 0),
    enabled: source.kind === 'doc',
  })

  if (source.kind === 'photo') {
    const photo = photos.data?.[source.index - 1]
    return (
      <Modal title={`Photo ${source.index}${photo?.offset_ms != null ? ` · ${formatDuration(photo.offset_ms)}` : ''}`} onClose={onClose}>
        {photos.isLoading && <Spinner />}
        {photos.data && !photo && <p className="text-slate-600">Cette photo n'existe plus.</p>}
        {photo && (
          <div className="space-y-3">
            <AuthImage queryKey={['photoFile', photo.id]} load={() => api.photoFile(photo.id)} alt={`Photo ${source.index}`} className="w-full rounded-lg" />
            {photo.extracted_text && <p className="whitespace-pre-wrap rounded-lg bg-slate-50 p-3 text-sm text-slate-700">{photo.extracted_text}</p>}
          </div>
        )}
      </Modal>
    )
  }

  const page = pages.data?.find((p) => p.number === source.page)
  return (
    <Modal title={`Document · page ${source.page}`} onClose={onClose}>
      {pages.isLoading && <Spinner />}
      {pages.error && <p className="text-slate-600">Ce document n'est plus disponible.</p>}
      {page && <p className="whitespace-pre-wrap text-sm text-slate-800">{page.text || '(page sans texte)'}</p>}
    </Modal>
  )
}
