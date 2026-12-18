import { formatMoney } from '@/lib/money'
import type { Totals } from '@/lib/types'

const ITEMS: [keyof Omit<Totals, 'currency'>, string][] = [
  ['grossMinor', 'Gross'],
  ['taxMinor', 'Income tax'],
  ['netMinor', 'Net pay'],
  ['employerMinor', 'Employer contributions'],
]

/** Payroll run totals as four stat tiles. */
export function RunTotals({ totals, payslips }: { totals: Totals; payslips: number }) {
  return (
    <dl className="grid grid-cols-2 gap-3 md:grid-cols-5">
      <div className="rounded-lg border border-slate-200 bg-white p-3">
        <dt className="text-xs text-slate-600">Payslips</dt>
        <dd className="text-xl font-semibold" data-testid="payslip-count">
          {payslips}
        </dd>
      </div>
      {ITEMS.map(([key, label]) => (
        <div key={key} className="rounded-lg border border-slate-200 bg-white p-3">
          <dt className="text-xs text-slate-600">{label}</dt>
          <dd className="font-mono text-lg font-semibold" data-testid={`total-${key}`}>
            {formatMoney(totals[key], totals.currency)}
          </dd>
        </div>
      ))}
    </dl>
  )
}
