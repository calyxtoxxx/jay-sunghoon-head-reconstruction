// Background Google Flow EDIT IMAGE driver (dedicated headless Edge worker on localhost:9333).
import { chromium } from 'file:///F:/jayhooncse/character-production/runtime/qa/e2e/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const OUTPUT = job.output || 'F:/jayhooncse/character-production/flow-output';
fs.mkdirSync(OUTPUT, { recursive: true });
const stamp = () => new Date().toISOString();
const log = (...a) => console.log(stamp(), ...a);
const b = await chromium.connectOverCDP('http://127.0.0.1:9333');
const p = b.contexts()[0].pages().find((x) => x.url().includes('flow.google.com')) || b.contexts()[0].pages()[0];
const record = { startedAt: stamp(), name: job.name, prompt: job.prompt, reference: job.reference, aspect: job.aspect || 'Auto', mode: 'Edit Image', downloads: [] };
try {
  await p.goto('https://flow.google.com/', { waitUntil: 'domcontentloaded', timeout: 45000 });
  await p.waitForTimeout(3500);
  const skip = p.getByRole('button', { name: 'Skip' });
  if (await skip.count()) { await skip.click(); await p.waitForTimeout(400); }
  await p.getByText('Edit Image', { exact: false }).first().click();
  await p.waitForTimeout(1500);
  const add = p.getByRole('button', { name: /Add your image/i }).first();
  const [fc] = await Promise.all([p.waitForEvent('filechooser', { timeout: 15000 }), add.click()]);
  await fc.setFiles(job.reference);
  await p.waitForTimeout(3500);
  if (job.aspect && job.aspect !== 'Auto') {
    const opt = p.locator('button[role=radio]').filter({ hasText: job.aspect });
    if (!(await opt.count())) { await p.locator('button').filter({ hasText: 'Aspect ratio' }).click(); await p.waitForTimeout(500); }
    await p.locator('button[role=radio]').filter({ hasText: job.aspect }).click();
    await p.waitForTimeout(400);
  }
  const box = p.getByRole('textbox', { name: 'Describe your edit' });
  await box.click();
  await p.keyboard.insertText(job.prompt);
  await p.waitForTimeout(1200);
  log('submitting edit', job.name, 'chars', job.prompt.length);
  await p.locator('button[aria-label="Start generation"]').click();
  await p.waitForTimeout(4500);
  record.project = p.url();
  log('project', record.project);
  let finished = false;
  for (let i = 0; i < 24; i++) {
    await p.waitForTimeout(5000);
    const info = await p.evaluate(() => ({ text: document.body.innerText, imgs: [...document.images].filter((im) => { const r = im.getBoundingClientRect(); return r.width > 50 && r.height > 50 && (im.currentSrc || im.src).includes('/asb/'); }).map((im) => ({ src: im.currentSrc || im.src, w: im.naturalWidth, h: im.naturalHeight })) }));
    const proc = (info.text.match(/Generating[^|\n]*|\d+%|Creating your image|Thinking…/g) || []).slice(-2).join(',');
    log('poll', (i + 1) * 5, 'sec', 'proc=', proc, 'imgs=', info.imgs.map((x) => x.w + 'x' + x.h).join(','));
    if (!proc && info.imgs.length >= 1 && !/Oops|Something went wrong|Failed to generate/i.test(info.text)) { finished = true; break; }
    if (/Oops|Something went wrong|Failed to generate/i.test(info.text)) break;
  }
  await p.screenshot({ path: path.join(OUTPUT, job.name + '_result.png') });
  if (!finished) throw new Error('Edit did not finish: ' + (await p.locator('body').innerText()).slice(-500).replace(/\n+/g, ' | '));
  const imgs = await p.evaluate(() => [...document.images].filter((im) => { const r = im.getBoundingClientRect(); return r.width > 50 && r.height > 50 && (im.currentSrc || im.src).includes('/asb/'); }).map((im) => ({ src: im.currentSrc || im.src, w: im.naturalWidth, h: im.naturalHeight })));
  record.images = imgs;
  log('images found', imgs.length, imgs.map((x) => x.w + 'x' + x.h).join(','));
  const generated = Math.max(1, imgs.length - 1);
  for (let i = 0; i < generated; i++) {
    if (job.maxVariants && i >= job.maxVariants) break;
    if (i > 0) { const back = p.locator('button[aria-label="Back button to go to previous page"]'); if (await back.count()) { await back.click(); await p.waitForTimeout(2500); } }
    const all = p.locator('img[src*="/asb/"]');
    await all.nth(i).click();
    await p.waitForTimeout(3500);
    const caption = (await p.locator('body').innerText()).split('\n').slice(0, 5).join(' | ');
    log('detail', i, caption);
    await p.screenshot({ path: path.join(OUTPUT, job.name + '_detail' + (i + 1) + '.png') });
    const dlBtn = p.locator('button[aria-label="Download media"]');
    await dlBtn.waitFor({ timeout: 15000 });
    await dlBtn.click();
    await p.waitForTimeout(700);
    const opt = p.locator('button').filter({ hasText: /Original size/i }).first();
    const [d] = await Promise.all([p.waitForEvent('download', { timeout: 60000 }), opt.click()]);
    const suggested = d.suggestedFilename();
    const ext = /\.jpe?g$/i.test(suggested) ? '.jpg' : '.png';
    const dest = path.join(OUTPUT, job.name + '_v' + (i + 1) + ext);
    await d.saveAs(dest);
    const raw = fs.readFileSync(dest);
    const hash = (await import('node:crypto')).createHash('sha256').update(raw).digest('hex');
    record.downloads.push({ file: dest, bytes: raw.length, suggested, sha256: hash });
    log('downloaded', dest, raw.length, suggested);
  }
  record.finishedAt = stamp();
  fs.writeFileSync(path.join(OUTPUT, job.name + '_record.json'), JSON.stringify(record, null, 2));
  log('DONE', job.name);
} catch (e) {
  record.error = String(e?.stack || e);
  fs.writeFileSync(path.join(OUTPUT, job.name + '_record.json'), JSON.stringify(record, null, 2));
  console.error('FAILED', job.name, record.error);
  await p.screenshot({ path: path.join(OUTPUT, job.name + '_error.png') }).catch(() => {});
  process.exitCode = 1;
} finally { await b.close(); }
