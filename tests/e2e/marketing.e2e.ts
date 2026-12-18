import { expect, test } from '@playwright/test'

import { shot } from './helpers'

test('home and pricing come from the CMS; the CTA variant is sticky and its click is counted', async ({ page, context }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  const cookie = (await context.cookies()).find((c) => c.name === 'cta_variant')
  expect(cookie?.value).toMatch(/^[AB]$/)
  await expect(page.locator(`button[data-variant="${cookie!.value}"]`)).toBeVisible()
  await shot(page, '01-home')

  await page.goto('/pricing')
  await expect(page.getByTestId('plan')).toHaveCount(3)
  await shot(page, '02-pricing')

  const count = async () => {
    const res = await page.request.post('/graphql', { data: { query: '{ ctaCounts { variant clicks } }' } })
    const rows: { variant: string; clicks: number }[] = (await res.json()).data.ctaCounts
    return rows.find((r) => r.variant === cookie!.value)?.clicks ?? 0
  }
  const before = await count()
  await page.locator('button[data-variant]').click()
  await expect(page).toHaveURL(/\/app$/)
  expect(await count()).toBe(before + 1)
})
