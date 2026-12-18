'use client'

import { useState } from 'react'

import { CategoryBadge } from '@/components/CategoryBadge'
import { gql } from '@/lib/graphql'
import { formatMoney } from '@/lib/money'

type Hit = {
  invoiceId: string
  costCentre: string
  totalMinor: number
  currency: string
  score: number | null
  highlight: string[]
  lines: { text: string; category: string; source: string }[]
}
type Result = { total: number; hits: Hit[]; categoryFacets: { key: string; count: number }[] }

const SEARCH = `query($q:String,$c:String){ searchInvoices(q:$q, category:$c){
  total hits { invoiceId costCentre totalMinor currency score highlight lines { text category source } }
  categoryFacets { key count } } }`

export default function SearchPage() {
  const [q, setQ] = useState('')
  const [category, setCategory] = useState<string | null>(null)
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState('')

  async function run(query: string, cat: string | null) {
    setError('')
    try {
      const d = await gql<{ searchInvoices: Result }>(SEARCH, { q: query || null, c: cat })
      setResult(d.searchInvoices)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <div className="space-y-4">
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          run(q, category)
        }}
      >
        <label className="sr-only" htmlFor="q">Search invoices</label>
        <input id="q" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search invoices, e.g. health insurance"
          className="flex-1 rounded border border-slate-300 p-2" />
        <button className="rounded bg-brand-700 px-4 font-semibold text-white">Search</button>
      </form>
      {error && <p className="text-red-700">{error}</p>}
      {result && (
        <div className="grid gap-4 md:grid-cols-[12rem_1fr]">
          <aside aria-label="Category facet" className="space-y-1">
            <h2 className="text-sm font-semibold">Category</h2>
            {result.categoryFacets.map((f) => (
              <button key={f.key} data-testid={`facet-${f.key}`}
                onClick={() => { const c = category === f.key ? null : f.key; setCategory(c); run(q, c) }}
                className={`flex w-full justify-between rounded px-2 py-1 text-sm ${category === f.key ? 'bg-brand-700 text-white' : 'hover:bg-slate-200'}`}>
                <span>{f.key}</span><span>{f.count}</span>
              </button>
            ))}
          </aside>
          <section>
            <p className="mb-2 text-sm text-slate-700" data-testid="search-total">{result.total} invoices</p>
            <ol className="space-y-2">
              {result.hits.map((h) => (
                <li key={h.invoiceId} className="rounded-lg border border-slate-200 bg-white p-3" data-testid="search-hit">
                  <div className="flex justify-between">
                    <span className="font-semibold">{h.costCentre}</span>
                    <span className="font-mono">{formatMoney(h.totalMinor, h.currency)}</span>
                  </div>
                  {h.highlight[0] && (
                    <p className="mt-1 text-sm text-slate-700 [&_em]:bg-yellow-200 [&_em]:not-italic"
                      dangerouslySetInnerHTML={{ __html: h.highlight[0] }} />
                  )}
                  <div className="mt-2 flex flex-wrap gap-2">
                    {h.lines.map((l) => <CategoryBadge key={l.text} category={l.category} source={l.source} />)}
                  </div>
                </li>
              ))}
            </ol>
          </section>
        </div>
      )}
    </div>
  )
}
