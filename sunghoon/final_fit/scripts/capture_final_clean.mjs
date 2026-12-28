import { chromium } from '../../../adventure-time-threejs/node_modules/playwright-core/index.mjs';
const browser = await chromium.launch({ headless: true, executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', args: ['--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--disable-gpu-sandbox'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', e => errors.push(String(e)));
await page.goto('http://127.0.0.1:8766/', { waitUntil: 'domcontentloaded' });
await page.waitForFunction('window.__SUNGHOON_NATIVE_PREVIEW_READY__ === true', null, { timeout: 90000 });
await page.waitForTimeout(1500);
const outDir = 'F:/jhcse/jay/sunghoon/showcase/final_capture_';
for (const [view, name] of [['front', 'front'], ['threeq', 'threeq'], ['side', 'side'], ['back', 'back']]) {
  await page.click(`[data-view="${view}"]`);
  await page.waitForTimeout(1100);
  await page.screenshot({ path: outDir + name + '.png' });
}
const info = await page.evaluate(() => ({ title: document.title, status: document.getElementById('status').textContent, ready: window.__SUNGHOON_NATIVE_PREVIEW_READY__, canvas: [document.querySelector('canvas').width, document.querySelector('canvas').height] }));
console.log(JSON.stringify({ info, errors }, null, 2));
await browser.close();
if (errors.length) process.exit(2);
