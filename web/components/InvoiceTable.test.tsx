import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { engineeringInvoice } from './fixtures'
import { InvoiceTable } from './InvoiceTable'

describe('InvoiceTable', () => {
  it('renders the cost centre total and one row per categorised line', () => {
    render(<InvoiceTable invoice={engineeringInvoice} />)
    const section = screen.getByRole('region', { name: 'Invoice Engineering' })
    expect(within(section).getByTestId('invoice-total').textContent).toBe('€82,143.50')
    expect(within(section).getAllByRole('row')).toHaveLength(5) // header + 4 lines
    expect(within(section).getByText('salaries')).toBeTruthy()
  })
})
