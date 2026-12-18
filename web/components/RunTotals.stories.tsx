import type { Meta, StoryObj } from '@storybook/react-vite'

import { runTotals } from './fixtures'
import { RunTotals } from './RunTotals'

const meta: Meta<typeof RunTotals> = { title: 'Payroll/RunTotals', component: RunTotals }
export default meta

export const FiftyEmployees: StoryObj<typeof RunTotals> = { args: { totals: runTotals, payslips: 50 } }
