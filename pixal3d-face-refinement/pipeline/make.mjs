// Background Google Flow generation driver. Connects only to the dedicated
// headless Edge worker on localhost:9333; never touches the desktop windows.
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
const record = { startedAt: stamp(), name: job.name, prompt: job.prompt, reference: job.reference, aspect: job.aspect || 'Auto', model: 'Flow Agent / Nano Banana via flow.google.com', downloads: [] };
try {
  await p.goto('https://flow.google.com/', { waitUntil: 'domcontentloaded', timeout: 45000 });
  await p.waitForTimeout(3500);
  const skip = p.getByRole('button', { name: 'Skip' });
  if (await skip.count()) { await skip.click(); await p.waitForTimeout(400); }
  await p.getByRole('button', { name: /Create Image/ }).first().click();
  await p.waitForTimeout(1000);
  const add = p.getByText('Add a reference', { exact: false }).first();
  const [fc] = await Promise.all([p.waitForEvent('filechooser', { timeout: 15000 }), add.click()]);
  await fc.setFiles(job.reference);
  await p.waitForTimeout(3500);
  if (job.aspect && job.aspect !== 'Auto') {
    const opt = p.locator('button[role=radio]').filter({ hasText: job.aspect });
    if (!(await opt.count())) { await p.locator('button').filter({ hasText: 'Aspect ratio' }).click(); await p.waitForTimeout(500); }
    await p.locator('button[role=radio]').filter({ hasText: job.aspect }).click();
    await p.waitForTimeout(400);
  }
  const box = p.getByRole('textbox', { name: 'Describe the image you want' });
  await box.click();
  await p.keyboard.insertText(job.prompt);
  await p.waitForTimeout(1200);
  log('submitting', job.name, 'chars', job.prompt.length, 'aspect', job.aspect || 'Auto');
  await p.locator('button[aria-label="Start generation"]').click();
  await p.waitForTimeout(4500);
  record.project = p.url();
  log('project', record.project);
  const handleQuota = async () => {
    const txt = await p.locator('body').innerText();
    if (!/remaining daily quota|daily quota|quota|remaining generations|requesting \d+ images?, which will use/i.test(txt)) return false;
    if (job.altModel) {
      const sw = p.getByText(new RegExp('(Switch to|Use).*' + job.altModel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'i')).first();
      if (await sw.count()) { log('quota dialog: switching model to', job.altModel); await sw.click(); await p.waitForTimeout(1200); }
      const gen = p.getByText(/Generate \d+ images? with/i).first();
      if (await gen.count()) { log('quota dialog: clicking generate'); await gen.click(); await p.waitForTimeout(1500); }
      const sb = p.locator('button[aria-label="Start generation"]');
      if (await sb.count()) { log('quota dialog: starting with alt model'); await sb.click(); await p.waitForTimeout(1500); }
      return true;
    }
    const btn = p.getByText(/Generate \d+ images? with/i).first();
    if (await btn.count()) { log('quota dialog: accepting generate with current model'); await btn.click(); await p.waitForTimeout(1500); return true; }
    return false;
  };
  await handleQuota();
  let finished = false;
  for (let i = 0; i < 24; i++) {
    await p.waitForTimeout(5000);
    if (i < 4) await handleQuota();
    const info = await p.evaluate(() => ({ text: document.body.innerText, imgs: [...document.images].filter((im) => { const r = im.getBoundingClientRect(); return r.width > 50 && r.height > 50 && (im.currentSrc || im.src).includes('/asb/'); }).map((im) => ({ src: im.currentSrc || im.src, w: im.naturalWidth, h: im.naturalHeight })) }));
    const proc = (info.text.match(/Generating[^|\n]*|\d+%|Creating your image|Thinking…/g) || []).slice(-2).join(',');
    log('poll', (i + 1) * 5, 'sec', 'proc=', proc, 'imgs=', info.imgs.map((x) => x.w + 'x' + x.h).join(','));
    if (!proc && info.imgs.length >= 2 && !/Oops|Something went wrong|Failed to generate/i.test(info.text)) { finished = true; break; }
    if (/Oops|Something went wrong|Failed to generate/i.test(info.text)) break;
  }
  await p.screenshot({ path: path.join(OUTPUT, job.name + '_result.png') });
  if (!finished) throw new Error('Generation did not finish: ' + (await p.locator('body').innerText()).slice(-500).replace(/\n+/g, ' | '));
  const imgs = await p.evaluate(() => [...document.images].filter((im) => { const r = im.getBoundingClientRect(); return r.width > 50 && r.height > 50 && (im.currentSrc || im.src).includes('/asb/'); }).map((im) => ({ src: im.currentSrc || im.src, w: im.naturalWidth, h: im.naturalHeight })));
  record.images = imgs;
  // Generated images come first; the uploaded reference is last.
  const generated = Math.max(1, imgs.length - 1);
  for (let i = 0; i < generated; i++) {
    if (job.maxVariants && i >= job.maxVariants) break;
    // Reset to project grid for stable index selection.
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
