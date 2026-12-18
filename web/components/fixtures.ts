import type { Invoice, Totals } from '@/lib/types'

export const engineeringInvoice: Invoice = {
  id: 'inv-eng',
  costCentre: 'Engineering',
  totalMinor: 8_214_350,
  currency: 'EUR',
  lines: [
    { text: 'Gross salaries, Engineering team (10 employees)', amountMinor: 6_420_000, category: 'salaries', source: 'llm' },
    { text: 'Employer social security contributions, Engineering', amountMinor: 1_500_350, category: 'taxes', source: 'llm' },
    { text: 'Private health insurance top-up, 10 members', amountMinor: 95_000, category: 'benefits', source: 'fallback' },
    { text: 'Employer of record service fee, 10 x EUR 199.00', amountMinor: 199_000, category: 'fees', source: 'llm' },
  ],
}

export const runTotals: Totals = {
  currency: 'EUR',
  grossMinor: 30_941_000,
  taxMinor: 8_562_400,
  netMinor: 22_378_600,
  employerMinor: 7_904_108,
}
