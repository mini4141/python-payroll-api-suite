import type { Meta, StoryObj } from '@storybook/react-vite'

import { CategoryBadge } from './CategoryBadge'

const meta: Meta<typeof CategoryBadge> = { title: 'Payroll/CategoryBadge', component: CategoryBadge }
export default meta

export const Llm: StoryObj<typeof CategoryBadge> = { args: { category: 'salaries', source: 'llm' } }
export const Fallback: StoryObj<typeof CategoryBadge> = { args: { category: 'benefits', source: 'fallback' } }
