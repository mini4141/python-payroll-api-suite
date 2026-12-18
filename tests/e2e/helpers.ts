import { expect, type Page } from '@playwright/test'

export const SHOTS = process.env.PROOF_SCREENSHOTS // set by scripts/capture-proof.sh

export async function shot(page: Page, name: string) {
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: true })
}

export async function login(page: Page) {
  await page.goto('/app')
  await page.evaluate(() => localStorage.clear())
  await page.goto('/app')
  await page.getByLabel('Password').fill(process.env.DEMO_PASSWORD || '')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: 'Recent runs' })).toBeVisible()
}
