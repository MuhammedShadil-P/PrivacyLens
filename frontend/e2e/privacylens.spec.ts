import { expect, test } from '@playwright/test';

/**
 * End-to-end flow: Register -> Try a sample APK -> Wait for live report -> Download PDF -> Cleanup.
 * Run against a live or local stack with:
 *   $env:E2E_BASE_URL = "https://privacy-lens-pi.vercel.app"
 *   npx playwright test
 */
test('signup, sample APK analysis, report view, PDF download, and cleanup', async ({ page }) => {
  const uniqueEmail = `pw-e2e-${Date.now()}@example.com`;
  const password = 'PlaywrightTestPassword123!';

  // 1. Register new user
  await page.goto('/login');
  await page.getByRole('button', { name: 'Register' }).click();
  await page.getByPlaceholder('Your name').fill('Playwright E2E');
  await page.getByPlaceholder('you@example.com').fill(uniqueEmail);
  await page.getByPlaceholder('At least 8 characters').fill(password);
  await page.getByRole('button', { name: 'Create Account' }).click();
  await expect(page).toHaveURL(/\/settings/);
  await expect(page.getByText(uniqueEmail)).toBeVisible();

  // 2. One-click Try a sample APK
  await page.goto('/upload');
  await page.getByRole('button', { name: /Try a sample APK/i }).click();
  await expect(page.getByText('PrivacyLensSampleDemo.apk')).toBeVisible({ timeout: 30_000 });

  // 3. Open live report and wait for analysis completion
  await page.getByRole('link', { name: /View Report/i }).click();
  await expect(page).toHaveURL(/\/reports\//);
  await expect(page.getByText(/What should I do\?/i)).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText(/APK analysis · (completed|partial)/i)).toBeVisible({
    timeout: 60_000,
  });

  // 4. Download PDF and verify application/pdf response
  const pdfLink = page.locator('a[href*="/pdf"]').first();
  const pdfHref = await pdfLink.getAttribute('href');
  expect(pdfHref).toBeTruthy();
  const pdfRes = await page.request.get(pdfHref!);
  expect(pdfRes.status()).toBe(200);
  expect(pdfRes.headers()['content-type']).toContain('application/pdf');

  // 5. Cleanup temporary account
  await page.goto('/settings');
  page.on('dialog', (dialog) => dialog.accept());
  await page.getByPlaceholder('Confirm your password to delete account').fill(password);
  await page.getByRole('button', { name: /Delete My Account/i }).click();
  await expect(page.getByText(/currently browsing as a Guest/i)).toBeVisible({ timeout: 15_000 });
});
