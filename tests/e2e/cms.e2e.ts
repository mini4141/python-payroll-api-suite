import { expect, test } from '@playwright/test'

import { shot } from './helpers'

/** Edit the Growth plan price in Payload admin, publish, and see the live /pricing page change. */
test('publishing a pricing block in Payload changes the live page', async ({ page }) => {
  await page.goto('/pricing')
  const price = page.getByTestId('plan-price').nth(1)
  const before = (await price.textContent())!.trim()
  const after = before === '€49' ? '€45' : '€49'
  await shot(page, '04-cms-before')

  await page.goto('/admin/login')
  await page.locator('#field-email').fill(process.env.CMS_ADMIN_EMAIL || 'admin@payroll.local')
  await page.locator('#field-password').fill(process.env.CMS_ADMIN_PASSWORD || '')
  await page.getByRole('button', { name: 'Login' }).click()
  await page.waitForURL(/\/admin$/)
  await page.goto('/admin/collections/pages')
  await page.getByRole('link', { name: 'Pricing' }).first().click()
  const field = page.locator('#field-layout__0__plans__1__price')
  await expect(field).toHaveValue(before)
  await field.fill(after)
  await shot(page, '04b-cms-editor')
  await page.getByRole('button', { name: 'Publish changes' }).click()
  await expect(page.getByText(/Updated successfully|published successfully/i).first()).toBeVisible()

  await expect(async () => {
    await page.goto('/pricing')
    await expect(page.getByTestId('plan-price').nth(1)).toHaveText(after, { timeout: 2_000 })
  }).toPass({ timeout: 30_000 })
  await shot(page, '05-cms-after')
})
