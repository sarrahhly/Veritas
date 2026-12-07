import { test, expect } from '@playwright/test';

test.describe('Veritas Auditor Working Paper Platform E2E Tests', () => {

  test('1. Landing page displays ruled index with 8 companies, comparable fiscal years, and disclaimer', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // Header & Masthead
    await expect(page.locator('h1')).toContainText('Indian Listed Company Financial Screening');
    await expect(page.locator('text=Signals, Never Verdicts').first()).toBeVisible();
    await expect(page.locator('text=LEGAL NOTICE').first()).toBeVisible();

    // The Three Analytical Questions
    await expect(page.locator('text=1. Solvency Strain')).toBeVisible();
    await expect(page.locator('text=2. Reporting Distortion')).toBeVisible();
    await expect(page.locator('text=3. Cross-Sectional Ranking')).toBeVisible();

    // Screened companies ruled index table
    const rows = page.locator('table.ledger-table tbody tr');
    await expect(rows).toHaveCount(8);

    // Verify Bhushan Steel shows latest comparable year FY 2018 Pre-Takeover (excluding post-acquisition 2019-2021)
    const bhushanRow = rows.filter({ hasText: 'Bhushan Steel' });
    await expect(bhushanRow).toBeVisible();
    await expect(bhushanRow).toContainText('FY 2018');
    await expect(bhushanRow).toContainText('-2.59');
    await expect(bhushanRow).toContainText('-5.75');

    // Verify Tata Steel shows Peer Only tag
    const tataRow = rows.filter({ hasText: 'Tata Steel' });
    await expect(tataRow).toContainText('Peer Only');

    // Verify DHFL shows Incompatible Type
    const dhflRow = rows.filter({ hasText: 'Dewan Housing Finance Corporation' });
    await expect(dhflRow).toContainText('Incompatible');
  });

  test('2. Company Search page tests name, ticker, sector, and unknown company empty state', async ({ page }) => {
    await page.goto('/companies');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('Company Search & Directory');
    const tableRows = page.locator('table.ledger-table tbody tr');
    await expect(tableRows).toHaveCount(8);

    const searchInput = page.locator('input[placeholder*="Type company name"]');

    // A. Filter by company name: "Bhushan"
    await searchInput.fill('Bhushan');
    await expect(page.locator('table.ledger-table tbody tr')).toHaveCount(1);
    await expect(page.locator('table.ledger-table tbody tr')).toContainText('Bhushan Steel');

    // B. Filter by ticker symbol: "TATASTEEL"
    await searchInput.fill('TATASTEEL');
    await expect(page.locator('table.ledger-table tbody tr')).toHaveCount(1);
    await expect(page.locator('table.ledger-table tbody tr')).toContainText('Tata Steel');

    // C. Filter by sector: "airline"
    await searchInput.fill('airline');
    await expect(page.locator('table.ledger-table tbody tr')).toHaveCount(1);
    await expect(page.locator('table.ledger-table tbody tr')).toContainText('Kingfisher Airlines');

    // D. Filter by sector: "nbfc"
    await searchInput.fill('nbfc');
    await expect(page.locator('table.ledger-table tbody tr')).toHaveCount(1);
    await expect(page.locator('table.ledger-table tbody tr')).toContainText('Dewan Housing Finance Corporation');

    // E. Test unknown company -> clear empty state
    await searchInput.fill('XYZ Nonexistent Corporation 999');
    await expect(page.locator('text=No Matching Companies Found')).toBeVisible();
    await expect(page.locator('text=No registered record matches query')).toBeVisible();

    // Clear search
    await page.getByRole('button', { name: 'Clear' }).click();
    await expect(page.locator('table.ledger-table tbody tr')).toHaveCount(8);
  });

  test('3. Ctrl+K modal search and keyboard navigation', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // Trigger modal via search button or keyboard shortcut
    await page.getByRole('button', { name: /search/i }).first().click();
    await expect(page.locator('text=INDEX //')).toBeVisible();

    const modalInput = page.locator('input[placeholder*="Search by company name"]');
    await modalInput.fill('JSW');
    await expect(page.locator('.fixed').getByText('JSW Steel')).toBeVisible();

    // Test keyboard selection with Enter
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/company\/4/);
    await expect(page.locator('h1')).toContainText('JSW Steel');

    // Re-open with Ctrl+K and close with Escape
    await page.keyboard.press('Control+k');
    await expect(page.locator('text=INDEX //')).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page.locator('text=INDEX //')).not.toBeVisible();
  });

  test('4. Bhushan Steel profile asserts exact scores, FY switching, and no "—" on data years', async ({ page }) => {
    await page.goto('/company/2');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('Bhushan Steel');

    const yearSelect = page.locator('select');
    await expect(yearSelect).toBeVisible();

    // FY 2013 -> Altman Z = 1.08, Beneish M = -1.55
    await yearSelect.selectOption('2013');
    await expect(page.getByText('1.08', { exact: true })).toBeVisible();
    await expect(page.getByText('-1.55', { exact: true })).toBeVisible();

    // FY 2014 -> Altman Z = 0.83, Beneish M = -2.58
    await yearSelect.selectOption('2014');
    await expect(page.getByText('0.83', { exact: true })).toBeVisible();
    await expect(page.getByText('-2.58', { exact: true })).toBeVisible();

    // FY 2017 -> Altman Z = 0.18, Beneish M = -2.89
    await yearSelect.selectOption('2017');
    await expect(page.getByText('0.18', { exact: true })).toBeVisible();
    await expect(page.getByText('-2.89', { exact: true })).toBeVisible();

    // FY 2012 -> Altman Z = 1.22, Beneish M has no prior year so shows Not Computable
    await yearSelect.selectOption('2012');
    await expect(page.getByText('1.22', { exact: true })).toBeVisible();
    await expect(page.getByText('Score Not Computable')).toBeVisible();
  });

  test('5. Kingfisher Airlines asserts exact values across FY2011 and FY2012', async ({ page }) => {
    await page.goto('/company/5');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('Kingfisher Airlines');
    const yearSelect = page.locator('select');

    // FY 2011 -> Altman Z = 0.46, Beneish M = -3.17
    await yearSelect.selectOption('2011');
    await expect(page.getByText('0.46', { exact: true })).toBeVisible();
    await expect(page.getByText('-3.17', { exact: true })).toBeVisible();

    // FY 2012 -> Altman Z = -0.81, Beneish M = -2.33
    await yearSelect.selectOption('2012');
    await expect(page.getByText('-0.81', { exact: true })).toBeVisible();
    await expect(page.getByText('-2.33', { exact: true })).toBeVisible();
  });

  test('6. Satyam Computer Services asserts intentional Altman FN and Beneish detection', async ({ page }) => {
    await page.goto('/company/6');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('Satyam Computer Services');
    const yearSelect = page.locator('select');

    // FY 2007 -> Altman Z = 11.09 (Safe / False Negative), Beneish M = -1.61 (Elevated)
    await yearSelect.selectOption('2007');
    await expect(page.getByText('11.09', { exact: true })).toBeVisible();
    await expect(page.getByText('-1.61', { exact: true })).toBeVisible();

    // FY 2008 -> Altman Z = 9.21 (Safe / False Negative), Beneish M = -5.60
    await yearSelect.selectOption('2008');
    await expect(page.getByText('9.21', { exact: true })).toBeVisible();
    await expect(page.getByText('-5.60', { exact: true })).toBeVisible();
  });

  test('7. JSW Steel control profile asserts exact values', async ({ page }) => {
    await page.goto('/company/4');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('JSW Steel');
    const yearSelect = page.locator('select');

    // FY 2018 -> Altman Z = 2.29, Beneish M = -2.42
    await yearSelect.selectOption('2018');
    await expect(page.getByText('2.29', { exact: true })).toBeVisible();
    await expect(page.getByText('-2.42', { exact: true })).toBeVisible();
  });

  test('8. Dewan Housing Finance Corporation (DHFL) asserts Incompatible Type for Bank/NBFC (FR-7, FR-8)', async ({ page }) => {
    await page.goto('/company/7');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('Dewan Housing Finance Corporation');
    await expect(page.getByText('Incompatible Entity Type').first()).toBeVisible();
    await expect(page.getByText('Model structurally inapplicable to banks and NBFCs')).toBeVisible();
  });

  test('9. Ratio Breakdown toggles between Plain Auditor and Technical Forensic decompositions', async ({ page }) => {
    await page.goto('/company/2/ratios/2017');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('Ratio Breakdown — FY 2017');
    await expect(page.locator('text=Altman Z-Score (1968) // Z = 0.18')).toBeVisible();
    await expect(page.locator('text=Beneish M-Score (1999) // M = -2.89')).toBeVisible();

    // Toggle to Forensic Technical mode
    const techBtn = page.getByRole('button', { name: /Forensic \(Technical\)/i });
    await techBtn.click();
    await expect(page.getByText('Forensic Rationale (Technical Decomposition)').first()).toBeVisible();

    // Toggle back to Auditor Plain mode
    const plainBtn = page.getByRole('button', { name: /Auditor \(Plain\)/i });
    await plainBtn.click();
    await expect(page.getByText('Auditor Narrative (Plain Language)').first()).toBeVisible();
  });

  test('10. Time Travel 3D scene and ledger twin plot all data points', async ({ page }) => {
    await page.goto('/company/2/history');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('Time-Travel History');

    // Ensure 3D canvas is present
    await expect(page.locator('canvas')).toBeVisible();

    // Ensure ledger twin table rows are present and populated
    const twinRows = page.locator('table.ledger-table').first().locator('tbody tr');
    await expect(twinRows).toHaveCount(10);
  });

  test('11. Sector Comparison displays 3D scatter and ranked peer cohort size', async ({ page }) => {
    await page.goto('/sector/manufacturing/2017');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('manufacturing — FY 2017');
    await expect(page.locator('canvas')).toBeVisible();
    await expect(page.locator('table.ledger-table').first()).toBeVisible();
    await expect(page.locator('text=ranked among').first()).toBeVisible();
  });

  test('12. Case Studies & Backtest displays dual contingency tables and detection lead times', async ({ page }) => {
    await page.goto('/case-studies');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('Ground-Truth Case Studies & Backtest Audit');
    await expect(page.locator('text=Definition 1: Headline (Elevated Only)')).toBeVisible();
    await expect(page.locator('text=Definition 2: Inclusive (Elevated + Gray)')).toBeVisible();
    await expect(page.locator('text=JSW Steel Control Benchmark')).toBeVisible();
    await expect(page.locator('text=Satyam Computer Services vs. Operational Solvency Cases')).toBeVisible();
  });

  test('13. Data Limitations page displays dynamic data counts and GMI 0.528 without continuity note', async ({ page }) => {
    await page.goto('/data-limitations');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1')).toContainText('Model Specifications, Data Quality & Known Limitations');
    await expect(page.getByText('8 companies', { exact: true })).toBeVisible();
    await expect(page.locator('text=N = 6 case studies')).toBeVisible();
    await expect(page.locator('text=0.528').first()).toBeVisible();
    // Verify the "dashboard continuity" note is absent
    const pageText = await page.innerText('body');
    expect(pageText).not.toContain('dashboard continuity');
  });

});
