import { expect, test } from '@playwright/test'

import { login, shot } from './helpers'

test('payroll run for 50 employees ends as categorised, searchable invoices', async ({ page }) => {
  await login(page)
  const started = Date.now()
  await page.getByRole('button', { name: /Run payroll/ }).click()
  await expect(page.getByTestId('run-status')).toHaveText('invoiced', { timeout: 60_000 })
  const seconds = (Date.now() - started) / 1000
  console.log(`run invoiced and on screen in ${seconds.toFixed(1)} s`)
  expect(seconds).toBeLessThan(60)
  await expect(page.getByTestId('payslip-count')).toHaveText('50')
  await expect(page.getByRole('region', { name: /^Invoice / })).toHaveCount(5)
  await expect(page.getByText(/categorised by the LLM/)).toBeVisible()
  await shot(page, '03-run-page')

  await page.getByRole('link', { name: 'Search' }).click()
  await page.getByLabel('Search invoices').fill('health insurance Engineering')
  await page.getByRole('button', { name: 'Search' }).click()
  await expect(page.getByTestId('search-hit').first()).toContainText('Engineering')
  await page.getByTestId('facet-benefits').click()
  await expect(page.getByTestId('facet-benefits')).toHaveClass(/bg-brand-700/)
  await shot(page, '03b-search')
})
