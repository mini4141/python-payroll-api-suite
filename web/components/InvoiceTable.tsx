import { formatMoney } from '@/lib/money'
import type { Invoice } from '@/lib/types'
import { CategoryBadge } from './CategoryBadge'

/** One invoice per cost centre with its categorised lines. */
export function InvoiceTable({ invoice }: { invoice: Invoice }) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white" aria-label={`Invoice ${invoice.costCentre}`}>
      <header className="flex items-baseline justify-between border-b border-slate-200 px-4 py-2">
        <h3 className="font-semibold text-ink">{invoice.costCentre}</h3>
        <span className="font-mono text-sm" data-testid="invoice-total">
          {formatMoney(invoice.totalMinor, invoice.currency)}
        </span>
      </header>
      <table className="w-full text-sm">
        <thead className="sr-only">
          <tr>
            <th>Line</th>
            <th>Category</th>
            <th>Amount</th>
          </tr>
        </thead>
        <tbody>
          {invoice.lines.map((line) => (
            <tr key={line.text} className="border-b border-slate-100 last:border-0">
              <td className="px-4 py-1.5 text-slate-800">{line.text}</td>
              <td className="px-2 py-1.5">
                <CategoryBadge category={line.category} source={line.source} />
              </td>
              <td className="px-4 py-1.5 text-right font-mono">{formatMoney(line.amountMinor, invoice.currency)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
