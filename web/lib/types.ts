export type InvoiceLine = { text: string; amountMinor: number; category: string; source: string }
export type Invoice = { id: string; costCentre: string; totalMinor: number; currency: string; lines: InvoiceLine[] }
export type Totals = { currency: string; grossMinor: number; taxMinor: number; netMinor: number; employerMinor: number }
export type Run = {
  id: string
  period: string
  status: string
  payslips: number
  totals: Totals | null
  createdAt: string
  completedAt: string | null
  invoicedAt: string | null
  invoices: Invoice[]
}
