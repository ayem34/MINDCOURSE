import 'katex/dist/katex.min.css'

import type { ReactNode } from 'react'
import ReactMarkdown, { type Components } from 'react-markdown'
import rehypeKatex from 'rehype-katex'
import remarkGfm from 'remark-gfm'
import remarkMath from 'remark-math'

import { linkSources } from '../lib/sources'

export type SourceHandlers = {
  onCitation?: (ref: string) => void
  citationLabel?: (ref: string) => string | undefined
  onTime?: (ms: number) => void
  onPhoto?: (index: number) => void
  onDocument?: (documentId: number, page: number) => void
}

function textOf(node: unknown): string {
  if (!node || typeof node !== 'object') return ''
  const element = node as { value?: string; children?: unknown[] }
  return (element.value ?? '') + (element.children ?? []).map(textOf).join('')
}

const BOX_STYLES: [string, string][] = [
  ["Complément de l'IA", 'border-amber-400 bg-amber-50'],
  ['Définition', 'border-indigo-500 bg-indigo-50'],
  ['Théorème', 'border-violet-500 bg-violet-50'],
  ['Exemple', 'border-emerald-500 bg-emerald-50'],
  ['Remarque', 'border-slate-400 bg-slate-50'],
]

export default function NotesView({ content, sources = {} }: { content: string; sources?: SourceHandlers }) {
  const components: Components = {
    a({ href = '', children }) {
      const chip = (onClick: () => void, label: ReactNode, tone: string) => (
        <button type="button" onClick={onClick} className={`mx-0.5 inline-flex items-center rounded-full px-1.5 py-0 align-baseline text-xs font-medium ${tone}`}>
          {label}
        </button>
      )
      if (href.startsWith('#src=')) {
        return chip(() => sources.onCitation?.(href.slice(5)), children, 'bg-indigo-100 text-indigo-800 hover:bg-indigo-200')
      }
      if (href.startsWith('#t=')) {
        const ms = Number(href.slice(3))
        return chip(() => sources.onTime?.(ms), children, 'bg-indigo-100 text-indigo-800 hover:bg-indigo-200')
      }
      if (href.startsWith('#photo=')) {
        return chip(() => sources.onPhoto?.(Number(href.slice(7))), children, 'bg-emerald-100 text-emerald-800 hover:bg-emerald-200')
      }
      if (href.startsWith('#doc=')) {
        const [documentId, page] = href.slice(5).split(':').map(Number)
        return chip(() => sources.onDocument?.(documentId, page), children, 'bg-sky-100 text-sky-800 hover:bg-sky-200')
      }
      return <a href={href} target="_blank" rel="noreferrer" className="text-indigo-700 underline">{children}</a>
    },
    blockquote({ node, children }) {
      const text = textOf(node)
      const style = BOX_STYLES.find(([keyword]) => text.includes(keyword))?.[1] ?? 'border-slate-300 bg-slate-50'
      return <blockquote className={`my-3 rounded-r-lg border-l-4 px-4 py-2 ${style}`}>{children}</blockquote>
    },
  }

  return (
    <div className="notes-content">
      <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]} components={components}>
        {linkSources(content, sources.citationLabel)}
      </ReactMarkdown>
    </div>
  )
}
