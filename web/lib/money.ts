/** Integer minor units to a display string, e.g. 1234567 EUR -> "€12,345.67". */
export function formatMoney(minor: number, currency: string): string {
  return new Intl.NumberFormat('en-IE', { style: 'currency', currency }).format(minor / 100)
}
