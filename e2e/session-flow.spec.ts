import { test, expect } from '@playwright/test'
import { API_BASE_URL, E2E_EMAIL, E2E_PASSWORD, registerE2EUser } from './fixtures/auth'

test.describe('Critical session flow', () => {
  test.beforeAll(async ({ request }) => {
    await registerE2EUser(request)
  })

  test('login → dashboard → add session → sessions list', async ({ page }) => {
    await page.goto('/login')

    await page.getByTestId('login-email').fill(E2E_EMAIL)
    await page.getByTestId('login-password').fill(E2E_PASSWORD)
    await page.getByTestId('login-submit').click()

    await expect(page).toHaveURL(/\/dashboard/)
    await expect(page.getByTestId('add-session-btn')).toBeVisible()

    await page.getByTestId('add-session-btn').click()
    await expect(page.getByTestId('add-session-modal')).toBeVisible()
    await expect(page.getByTestId('quick-last-night')).toBeVisible()

    const saveResponse = page.waitForResponse(
      (response) =>
        response.url().includes('/sessions') &&
        response.request().method() === 'POST',
      { timeout: 30000 }
    )

    await page.getByTestId('session-save').click()
    const response = await saveResponse
    expect(response.status()).toBe(201)

    await expect(page.getByTestId('add-session-modal')).not.toBeVisible()

    await page.getByRole('link', { name: /сесії|sessions/i }).click()
    await expect(page).toHaveURL(/\/sessions/)

    const table = page.getByTestId('sessions-table')
    await expect(table).toBeVisible()
    await expect(table.locator('tbody tr')).toHaveCount(1)

    const durationCell = table.locator('tbody tr').first().locator('td').nth(2)
    await expect(durationCell).toContainText(/8/)
  })
})
