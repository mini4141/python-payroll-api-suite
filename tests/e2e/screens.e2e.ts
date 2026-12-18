import { test } from '@playwright/test'

/** Proof-only screenshots that are not part of a flow (Storybook, CI). Skipped unless capture-proof sets the env. */
const shots = process.env.PROOF_SCREENSHOTS

test('storybook: InvoiceTable story', async ({ page }) => {
  test.skip(!shots || !process.env.STORYBOOK_URL, 'proof capture only')
  await page.goto(`${process.env.STORYBOOK_URL}/?path=/story/payroll-invoicetable--engineering`)
  await page.frameLocator('#storybook-preview-iframe').getByText('Engineering').first().waitFor()
  await page.screenshot({ path: `${shots}/06-storybook.png` })
})

test('ci: GitHub Actions run on main', async ({ page }) => {
  test.skip(!shots || !process.env.CI_RUN_URL, 'proof capture only')
  await page.goto(process.env.CI_RUN_URL!)
  await page.getByText(/Success|completed successfully/i).first().waitFor({ timeout: 30_000 })
  await page.screenshot({ path: `${shots}/07-ci.png` })
})
