'use client'

import { useParams } from 'next/navigation'
import { useEffect, useState } from 'react'

import { InvoiceTable } from '@/components/InvoiceTable'
import { RunTotals } from '@/components/RunTotals'
import { gql } from '@/lib/graphql'
import type { Run } from '@/lib/types'

const RUN = `query($id: ID!) { run(id: $id) {
  id period status payslips createdAt completedAt invoicedAt
  totals { currency grossMinor taxMinor netMinor employerMinor }
  invoices { id costCentre totalMinor currency lines { text amountMinor category source } }
} }`

/** Polls the run until every cost centre is invoiced. */
export default function RunPage() {
  const { id } = useParams<{ id: string }>()
  const [run, setRun] = useState<Run | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let stop = false
    async function poll() {
      try {
        const d = await gql<{ run: Run }>(RUN, { id })
        setRun(d.run)
        if (d.run.status !== 'invoiced' && !stop) setTimeout(poll, 1000)
      } catch (e) {
        setError((e as Error).message)
      }
    }
    poll()
    return () => {
      stop = true
    }
  }, [id])

  if (error) return <p className="text-red-700">{error}</p>
  if (!run) return <p>Loading…</p>
  const seconds =
    run.invoicedAt && (new Date(run.invoicedAt).getTime() - new Date(run.createdAt).getTime()) / 1000
  const lines = run.invoices.flatMap((i) => i.lines)
  const llm = lines.filter((l) => l.source === 'llm').length

  return (
    <div className="space-y-6">
      <div className="flex items-baseline justify-between">
        <h1 className="text-2xl font-semibold">Payroll run {run.period}</h1>
        <p className="text-sm">
          Status <span className="rounded bg-slate-200 px-2 py-0.5 font-mono" data-testid="run-status">{run.status}</span>
          {seconds ? <span className="ml-2 text-slate-700">invoiced in {seconds.toFixed(1)} s</span> : null}
        </p>
      </div>
      {run.totals && <RunTotals totals={run.totals} payslips={run.payslips} />}
      <h2 className="text-lg font-semibold">
        Invoices <span className="text-sm font-normal text-slate-700">({run.invoices.length} cost centres, {lines.length} lines, {llm} categorised by the LLM)</span>
      </h2>
      <div className="grid gap-4 lg:grid-cols-2">
        {run.invoices.map((inv) => (
          <InvoiceTable key={inv.id} invoice={inv} />
        ))}
      </div>
    </div>
  )
}
