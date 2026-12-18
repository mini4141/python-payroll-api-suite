import type { Meta, StoryObj } from '@storybook/react-vite'

import { engineeringInvoice } from './fixtures'
import { InvoiceTable } from './InvoiceTable'

const meta: Meta<typeof InvoiceTable> = { title: 'Payroll/InvoiceTable', component: InvoiceTable }
export default meta

export const Engineering: StoryObj<typeof InvoiceTable> = { args: { invoice: engineeringInvoice } }
