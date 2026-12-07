import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';
import { spawn } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '..');
const ARTIFACT_DIR = process.env.VERITAS_ARTIFACT_DIR || path.join(ROOT_DIR, 'playwright-report');
const SHOT_1440_DIR = path.join(ARTIFACT_DIR, 'screenshots_1440');
const SHOT_375_DIR = path.join(ARTIFACT_DIR, 'screenshots_375');
fs.mkdirSync(SHOT_1440_DIR, { recursive: true });
fs.mkdirSync(SHOT_375_DIR, { recursive: true });

async function isUp(url) {
  try {
    const res = await fetch(url);
    return res.ok;
  } catch {
    return false;
  }
}

async function waitUntilUp(url, label, timeoutMs = 45000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    if (await isUp(url)) return;
    await new Promise(r => setTimeout(r, 400));
  }
  throw new Error(`Timed out waiting for ${label} at ${url}`);
}

function killTree(proc) {
  if (!proc || proc.killed) return;
  try {
    if (process.platform === 'win32') {
      spawn('taskkill', ['/pid', String(proc.pid), '/f', '/t'], { stdio: 'ignore' });
    } else {
      proc.kill('SIGTERM');
    }
  } catch {
    // ignore
  }
}

async function main() {
  const spawned = [];
  const mode = process.argv[2] || 'all'; // 'walkthrough', 'stress', or 'all'

  try {
    // Start backend if not already up
    if (!(await isUp('http://127.0.0.1:8000/api/health'))) {
      console.log('Starting FastAPI backend...');
      const pyExe = path.join(ROOT_DIR, 'venv', 'Scripts', 'python.exe');
      const backend = spawn(pyExe, ['-m', 'uvicorn', 'veritas_api.main:app', '--host', '127.0.0.1', '--port', '8000'], {
        cwd: ROOT_DIR,
        env: { ...process.env, VERITAS_SKIP_DHFL_SEED: '0' },
        stdio: 'ignore',
      });
      spawned.push(backend);
      await waitUntilUp('http://127.0.0.1:8000/api/health', 'FastAPI backend');
    }

    // Ensure DHFL exists if backend was already running without it
    const companiesRes = await fetch('http://127.0.0.1:8000/api/companies');
    const companies = await companiesRes.json();
    const bhushan = companies.find(c => c.name.includes('Bhushan')) || companies[0];
    const dhfl = companies.find(c => c.name.includes('Dewan Housing') || c.sector === 'nbfc');
    console.log(`Found ${companies.length} companies. Bhushan ID=${bhushan?.id}, DHFL ID=${dhfl?.id}`);

    // Start Vite dev server if not already up
    if (!(await isUp('http://127.0.0.1:5173/'))) {
      console.log('Starting Vite frontend...');
      const viteBin = path.join(__dirname, 'node_modules', 'vite', 'bin', 'vite.js');
      const vite = spawn(process.execPath, [viteBin, '--host', '127.0.0.1', '--port', '5173'], {
        cwd: __dirname,
        stdio: 'ignore',
      });
      spawned.push(vite);
      await waitUntilUp('http://127.0.0.1:5173/', 'Vite frontend');
    }

    const browser = await chromium.launch({
      headless: true,
      args: [
        '--enable-precise-memory-info',
        '--use-gl=angle',
        '--use-angle=swiftshader',
        '--enable-webgl',
        '--ignore-gpu-blocklist',
      ],
    });

    if (mode === 'all' || mode === 'walkthrough') {
      const screens = [
        { name: '01_landing', url: 'http://127.0.0.1:5173/', wait: 'text=Screened' },
        { name: '02_company_search', url: 'http://127.0.0.1:5173/companies', wait: 'text=Company Search' },
        { name: '03_company_profile', url: `http://127.0.0.1:5173/company/${bhushan.id}`, wait: 'text=Dual Model Screening' },
        { name: '04_ratio_breakdown', url: `http://127.0.0.1:5173/company/${bhushan.id}/ratios/2013`, wait: 'text=Ratio Breakdown' },
        { name: '05_time_travel_3d', url: `http://127.0.0.1:5173/company/${bhushan.id}/history`, wait: 'canvas' },
        { name: '06_sector_comparison_3d', url: 'http://127.0.0.1:5173/sector/manufacturing/2017', wait: 'canvas' },
        { name: '07_case_studies_backtest', url: 'http://127.0.0.1:5173/case-studies', wait: 'text=Case Studies' },
        { name: '08_data_limitations', url: 'http://127.0.0.1:5173/data-limitations', wait: 'text=Model Specifications' },
      ];
      if (dhfl) {
        screens.push({
          name: '09_dhfl_profile',
          url: `http://127.0.0.1:5173/company/${dhfl.id}`,
          wait: 'text=Altman Z-Score is inapplicable to banks/NBFCs (FR-7, FR-8). Data pending.',
        });
      }

      const axeResults = {};
      const layoutIssues = [];
      const consoleIssues = [];

      for (const vp of [{ label: '1440', width: 1440, height: 900, dir: SHOT_1440_DIR }, { label: '375', width: 375, height: 812, dir: SHOT_375_DIR }]) {
        const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height } });
        const page = await context.newPage();
        page.on('console', msg => {
          if (msg.type() === 'error') consoleIssues.push({ viewport: vp.label, url: page.url(), text: msg.text() });
        });
        page.on('pageerror', err => {
          consoleIssues.push({ viewport: vp.label, url: page.url(), text: err.message });
        });

        for (const s of screens) {
          await page.goto(s.url, { waitUntil: 'networkidle' });
          await page.waitForSelector(s.wait, { timeout: 15000 });
          await page.waitForTimeout(700);

          const overflow = await page.evaluate(() => ({
            scrollWidth: document.documentElement.scrollWidth,
            innerWidth: window.innerWidth,
          }));
          if (overflow.scrollWidth > overflow.innerWidth) {
            layoutIssues.push({ viewport: vp.label, screen: s.name, ...overflow });
          }

          await page.screenshot({ path: path.join(vp.dir, `${s.name}.png`), fullPage: true });

          // Run axe-core WCAG 2.0 A & AA audit (focus on color-contrast + all AA rules)
          const axe = await new AxeBuilder({ page })
            .withTags(['wcag2a', 'wcag2aa'])
            .exclude('canvas')
            .analyze();

          axeResults[`${vp.label}_${s.name}`] = {
            url: s.url,
            violations: axe.violations.map(v => ({
              id: v.id,
              impact: v.impact,
              description: v.description,
              nodes: v.nodes.map(n => ({
                html: n.html,
                target: n.target,
                failureSummary: n.failureSummary,
              })),
            })),
          };
        }
        await context.close();
      }

      const report = { layoutIssues, consoleIssues, axeResults };
      fs.writeFileSync(path.join(ARTIFACT_DIR, 'axe_report.json'), JSON.stringify(report, null, 2));

      let totalViolations = 0;
      const summary = {};
      for (const [k, val] of Object.entries(axeResults)) {
        totalViolations += val.violations.length;
        if (val.violations.length > 0) {
          summary[k] = val.violations.map(v => `${v.id} (${v.nodes.length} nodes)`);
        }
      }
      console.log('WALKTHROUGH_SUMMARY:', JSON.stringify({
        layoutIssues,
        consoleErrorCount: consoleIssues.length,
        totalViolations,
        violationsByScreen: summary,
      }, null, 2));
    }

    if (mode === 'all' || mode === 'stress') {
      const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
      const page = await context.newPage();
      const consoleErrors = [];
      const consoleWarnings = [];
      const pageErrors = [];

      page.on('console', msg => {
        const text = msg.text();
        if (msg.type() === 'error') consoleErrors.push(text);
        if (msg.type() === 'warning' && (text.toLowerCase().includes('unmount') || text.toLowerCase().includes('three') || text.toLowerCase().includes('webgl'))) {
          consoleWarnings.push(text);
        }
      });
      page.on('pageerror', err => pageErrors.push(err.message));

      const iterations = [];
      await page.goto(`http://127.0.0.1:5173/company/${bhushan.id}`, { waitUntil: 'networkidle' });
      await page.waitForSelector('text=Dual Model Screening');

      for (let i = 1; i <= 15; i++) {
        // 1. Click History
        await page.click('a:has-text("Time-Travel History")');
        await page.waitForSelector('canvas', { timeout: 10000 });
        await page.waitForTimeout(250);
        const histCanvas = await page.evaluate(() => {
          const c = document.querySelector('canvas');
          const r = c ? c.getBoundingClientRect() : null;
          return r ? { width: r.width, height: r.height } : null;
        });

        // 2. Navigate to Sector Comparison via SPA NavLink
        await page.click('a:has-text("Sector Peers")');
        await page.waitForSelector('canvas', { timeout: 10000 });
        await page.waitForTimeout(250);
        const secCanvas = await page.evaluate(() => {
          const c = document.querySelector('canvas');
          const r = c ? c.getBoundingClientRect() : null;
          return r ? { width: r.width, height: r.height } : null;
        });

        // 3. Click back to Profile via SPA link in peer table (or Index/Company link)
        const bhushanLink = page.locator(`table a:has-text("${bhushan.name}")`).first();
        if (await bhushanLink.count() > 0) {
          await bhushanLink.click();
        } else {
          await page.locator('table a').first().click();
        }
        await page.waitForSelector('text=Dual Model Screening', { timeout: 10000 });
        await page.waitForTimeout(150);

        const mem = await page.evaluate(() => {
          if (performance.memory) {
            return {
              usedJSHeapSizeMB: Number((performance.memory.usedJSHeapSize / (1024 * 1024)).toFixed(2)),
              totalJSHeapSizeMB: Number((performance.memory.totalJSHeapSize / (1024 * 1024)).toFixed(2)),
            };
          }
          return null;
        });

        iterations.push({ iteration: i, histCanvas, secCanvas, memory: mem });
      }

      const stressReport = {
        iterationsCount: iterations.length,
        allCanvasesRendered: iterations.every(it => it.histCanvas?.width > 0 && it.histCanvas?.height > 0 && it.secCanvas?.width > 0 && it.secCanvas?.height > 0),
        startHeapMB: iterations[0]?.memory?.usedJSHeapSizeMB ?? null,
        endHeapMB: iterations[iterations.length - 1]?.memory?.usedJSHeapSizeMB ?? null,
        maxHeapMB: Math.max(...iterations.map(it => it.memory?.usedJSHeapSizeMB ?? 0)),
        consoleErrors,
        consoleWarnings,
        pageErrors,
        iterations,
      };

      fs.writeFileSync(path.join(ARTIFACT_DIR, 'nav_stress_report.json'), JSON.stringify(stressReport, null, 2));
      console.log('STRESS_SUMMARY:', JSON.stringify({
        iterationsCount: stressReport.iterationsCount,
        allCanvasesRendered: stressReport.allCanvasesRendered,
        startHeapMB: stressReport.startHeapMB,
        endHeapMB: stressReport.endHeapMB,
        maxHeapMB: stressReport.maxHeapMB,
        consoleErrorsCount: consoleErrors.length,
        consoleWarningsCount: consoleWarnings.length,
        pageErrorsCount: pageErrors.length,
      }, null, 2));

      await context.close();
    }

    await browser.close();
  } finally {
    for (const p of spawned) killTree(p);
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
