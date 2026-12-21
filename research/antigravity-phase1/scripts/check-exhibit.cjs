/**
 * Browser verification script for Antigravity Phase 1 Exhibition (Engineering Step K).
 * Usage: node check-exhibit.cjs <http_url> <msedge|chrome> <out_dir>
 */
const assert = require('node:assert/strict');
const { mkdir, writeFile } = require('node:fs/promises');
const { join } = require('node:path');

const pwPath = process.env.PLAYWRIGHT_MODULE ||
  'C:\\Users\\tetsu\\.gemini\\antigravity\\brain\\46e80e52-8ecc-4bbb-82a8-03398a5714bd\\scratch\\pw\\node_modules\\playwright-core';
const { chromium } = require(pwPath);

const [url, channel = 'msedge', outDir = './browser-evidence'] = process.argv.slice(2);
if (!url) throw new Error('URL required');

async function main() {
  await mkdir(outDir, { recursive: true });
  const launchOpts = {
    channel: channel === 'chrome' ? 'chrome' : 'msedge',
    headless: true,
    args: ['--no-sandbox', '--enable-webgl'],
  };
  const browser = await chromium.launch(launchOpts);
  const report = {
    browserChannel: launchOpts.channel,
    browserVersion: browser.version(),
    url,
    viewports: {},
    fallbacks: {},
    modelsTested: [],
  };

  try {
    for (const [label, w, h] of [['pc', 1280, 850], ['mobile', 390, 844]]) {
      const page = await browser.newPage({ viewport: { width: w, height: h }, hasTouch: w === 390 });
      const errors = [];
      page.on('pageerror', e => errors.push('PAGEERR: ' + String(e)));
      page.on('console', m => { if (m.type() === 'error') errors.push('CONSOLE: ' + m.text()); });
      page.on('requestfailed', req => errors.push(`REQFAIL: ${req.url()} (${req.failure()?.errorText})`));
      page.on('response', res => { if (res.status() >= 400) errors.push(`HTTP${res.status()}: ${res.url()}`); });

      await page.goto(url, { waitUntil: 'networkidle' });
      try {
        await page.waitForFunction(() => window.__antExhibit?.getState().status === 'ready', null, { timeout: 30000 });
      } catch (e) {
        console.error(`Timeout waiting for ready on ${label}. Errors:`, errors, 'State:', await page.evaluate(() => ({ hasHook: !!window.__antExhibit, status: document.querySelector('#status')?.textContent })));
        throw e;
      }

      const scrollW = await page.evaluate(() => document.documentElement.scrollWidth);
      assert(scrollW <= w, `Horizontal overflow at ${w}px: scrollWidth=${scrollW}`);

      const st0 = await page.evaluate(() => window.__antExhibit.getState());
      if (label === 'pc') {
        // Test all 6 models + variants + camera + armor parts + tabs
        const ids = ['ANT-crate', 'ANT-yumi-nuriyumi', 'ANT-yumi-shigetou', 'ANT-armor-commander', 'ANT-armor-ashigaru', 'ANT-matchlock'];
        for (const id of ids) {
          for (const variant of ['display', 'light', 'v1']) {
            await page.evaluate(([i, v]) => window.__antExhibit.loadModel(i, v), [id, variant]);
            await page.waitForFunction(([i, v]) => {
              const s = window.__antExhibit.getState();
              return s.model === i && s.variant === v && s.status === 'ready';
            }, [id, variant], { timeout: 20000 });
          }
          const st = await page.evaluate(() => window.__antExhibit.getState());
          report.modelsTested.push({ id, lastVariant: st.variant, calls: st.calls, triangles: st.triangles });
        }

        // Load commander armor display and exercise all interactive controls
        await page.evaluate(() => window.__antExhibit.loadModel('ANT-armor-commander', 'display'));
        await page.waitForFunction(() => window.__antExhibit.getState().model === 'ANT-armor-commander' && window.__antExhibit.getState().status === 'ready');

        for (const view of ['front', 'side', 'back', 'oblique']) {
          await page.locator(`[data-cam="${view}"]`).click();
        }
        await page.locator('#zoom-in').click();
        await page.locator('#zoom-out').click();
        await page.locator('#wireframe-btn').click();
        await page.locator('#material-mode').selectOption('clay');
        await page.locator('#material-mode').selectOption('normals');
        await page.locator('#material-mode').selectOption('pbr');
        await page.locator('#wireframe-btn').click();
        await page.locator('#bg-mode').selectOption('gallery');
        await page.locator('#bg-mode').selectOption('workshop');

        await page.locator('#part-select').selectOption('Kabuto');
        const kabutoTris = await page.evaluate(() => window.__antExhibit.getState().triangles);
        await page.locator('#part-select').selectOption('ALL');
        const allTris = await page.evaluate(() => window.__antExhibit.getState().triangles);
        assert(kabutoTris > 0 && kabutoTris < allTris, `Part filter failed: kabuto=${kabutoTris}, all=${allTris}`);

        await page.locator('#explode-btn').click();
        await page.screenshot({ path: join(outDir, 'browser-armor-exploded.png') });
        await page.locator('#explode-btn').click();

        for (const tab of ['sources', 'logs', 'qa', 'specs']) {
          await page.locator(`[data-tab="${tab}"]`).click();
        }
        await page.screenshot({ path: join(outDir, 'browser-pc.png'), fullPage: false });
      } else {
        await page.evaluate(() => window.__antExhibit.loadModel('ANT-armor-commander', 'light'));
        await page.waitForFunction(() => window.__antExhibit.getState().model === 'ANT-armor-commander' && window.__antExhibit.getState().status === 'ready');
        await page.screenshot({ path: join(outDir, 'browser-mobile.png'), fullPage: false });
      }

      assert.deepEqual(errors, [], `Page errors on ${label}: ${errors.join('; ')}`);
      report.viewports[label] = { width: w, height: h, scrollWidth: scrollW, gpu: st0.gpu, pass: true };
      await page.close();
    }

    // Error / corruption resilience tests
    for (const kind of ['missing-404', 'corrupt-glb']) {
      const page = await browser.newPage({ viewport: { width: 1280, height: 850 } });
      await page.route('**/ANT-crate-display.glb', route =>
        route.fulfill(kind === 'missing-404' ? { status: 404, body: 'Not Found' } : { status: 200, body: 'CORRUPTED_BYTES' })
      );
      await page.goto(url, { waitUntil: 'networkidle' });
      await page.waitForFunction(() => window.__antExhibit?.getState().status === 'error', null, { timeout: 15000 });
      const fallbackVisible = await page.locator('#fallback-img').isVisible();
      assert(fallbackVisible, `Fallback thumbnail not visible on ${kind}`);
      if (kind === 'missing-404') {
        await page.screenshot({ path: join(outDir, 'browser-fallback.png') });
      }
      report.fallbacks[kind] = { status: 'error', fallbackImageVisible: fallbackVisible, pass: true };
      await page.close();
    }

    await writeFile(join(outDir, `check-${channel}.json`), JSON.stringify(report, null, 2));
    console.log(JSON.stringify(report, null, 2));
  } finally {
    await browser.close();
  }
}

main().catch(err => { console.error(err); process.exitCode = 1; });
