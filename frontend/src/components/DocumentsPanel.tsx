import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef, useState } from 'react'

import { api } from '../lib/api'
import type { CourseDocument } from '../lib/types'
import { Badge, Button, EmptyState, ErrorBox, Spinner } from './ui'

const KIND_LABEL: Record<CourseDocument['kind'], string> = {
  pdf: 'PDF',
  docx: 'Word',
  pptx: 'PowerPoint',
  txt: 'Texte',
  image: 'Image',
}

function DocumentRow({ document, onDelete }: { document: CourseDocument; onDelete: () => void }) {
  const [open, setOpen] = useState(false)
  const pages = useQuery({
    queryKey: ['documentPages', document.id],
    queryFn: () => api.documentPages(document.id),
    enabled: open,
  })

  async function download() {
    const blob = await api.documentFile(document.id)
    const url = URL.createObjectURL(blob)
    const link = window.document.createElement('a')
    link.href = url
    link.download = document.filename
    link.click()
    URL.revokeObjectURL(url)
  }

  return (
    <li className="px-4 py-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate font-medium text-slate-900">{document.filename}</p>
          <p className="text-sm text-slate-500">
            {KIND_LABEL[document.kind]} · {document.page_count} page{document.page_count > 1 ? 's' : ''}
            {document.lecture_id === null ? ' · toute la matière' : ''}
          </p>
          {document.error && <p className="text-sm text-amber-700">{document.error}</p>}
        </div>
        <div className="flex items-center gap-1">
          {document.status === 'pending' && <Badge tone="amber">Lecture IA à venir</Badge>}
          {document.status === 'failed' && <Badge tone="red">Illisible</Badge>}
          <Button variant="ghost" onClick={() => setOpen(!open)} disabled={document.page_count === 0}>
            {open ? 'Masquer' : 'Voir le texte'}
          </Button>
          <Button variant="ghost" onClick={download}>Télécharger</Button>
          <Button variant="ghost" onClick={() => confirm(`Supprimer « ${document.filename} » ?`) && onDelete()}>✕</Button>
        </div>
      </div>
      {open && (
        <div className="mt-3 max-h-80 space-y-3 overflow-y-auto rounded-lg bg-slate-50 p-3 text-sm">
          {pages.isLoading && <Spinner />}
          {pages.data?.map((page) => (
            <div key={page.number}>
              <p className="font-medium text-slate-500">Page {page.number}</p>
              <p className="whitespace-pre-wrap text-slate-800">{page.text || '(page sans texte)'}</p>
            </div>
          ))}
        </div>
      )}
    </li>
  )
}

/** Liste et chargement des documents d'une matière ou d'une séance. */
export default function DocumentsPanel({ subjectId, lectureId }: { subjectId: number; lectureId?: number }) {
  const queryClient = useQueryClient()
  const input = useRef<HTMLInputElement>(null)
  const queryKey = lectureId ? ['documents', 'lecture', lectureId] : ['documents', 'subject', subjectId]
  const documents = useQuery({
    queryKey,
    queryFn: () => (lectureId ? api.lectureDocuments(lectureId) : api.subjectDocuments(subjectId)),
  })
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['documents'] })

  const upload = useMutation({
    mutationFn: async (files: File[]) => {
      for (const file of files) await api.uploadDocument(subjectId, file, lectureId)
    },
    onSettled: refresh,
  })
  const remove = useMutation({ mutationFn: api.deleteDocument, onSuccess: refresh })

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <input
          ref={input}
          type="file"
          multiple
          hidden
          accept=".pdf,.docx,.pptx,.txt,.md,image/*"
          onChange={(e) => {
            const files = Array.from(e.target.files ?? [])
            if (files.length) upload.mutate(files)
            e.target.value = ''
          }}
        />
        <Button variant="secondary" onClick={() => input.current?.click()} disabled={upload.isPending}>
          {upload.isPending ? 'Chargement…' : 'Charger un document'}
        </Button>
        <span className="text-sm text-slate-500">PDF, Word, PowerPoint, texte ou photo du polycopié</span>
      </div>
      {upload.error && <ErrorBox error={upload.error} />}
      {documents.isLoading && <Spinner />}
      {documents.data?.length === 0 && (
        <EmptyState title="Aucun document">
          {lectureId ? 'Ajoute les diapos ou le support de cette séance.' : 'Ajoute le polycopié, les diapos ou le plan du cours.'}
        </EmptyState>
      )}
      {!!documents.data?.length && (
        <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
          {documents.data.map((document) => (
            <DocumentRow key={document.id} document={document} onDelete={() => remove.mutate(document.id)} />
          ))}
        </ul>
      )}
    </div>
  )
}
