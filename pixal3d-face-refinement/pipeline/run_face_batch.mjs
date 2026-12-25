import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
const dir = 'F:/jayhooncse/character-production/flow-worker';
const names = ['jay_face_ultra_3q_left','jay_face_ultra_3q_right','jay_face_ultra_profile','jay_face_grid_2x2_ultra','jay_face_macro_eyes','jay_face_macro_mouth','jay_face_clay_grid_2x2'];
const log = (...a) => { const line = new Date().toISOString() + ' ' + a.join(' '); console.log(line); fs.appendFileSync(dir + '/face-batch.log', line + '\n'); };
for (const name of names) {
  const t0 = Date.now();
  log('=== START', name);
  const r = spawnSync(process.execPath, [dir + '/make.mjs', dir + '/jobs/' + name + '.json'], { encoding: 'utf8' });
  const tail = ((r.stdout || '') + (r.stderr || '')).trim().split('\n').slice(-3).join(' | ');
  log('=== END', name, 'exit', r.status, ((Date.now()-t0)/1000).toFixed(0)+'s', tail.slice(0, 300));
}
log('FACE_BATCH_DONE');
