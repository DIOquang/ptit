import { createRequire } from 'module';
import { spawn } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const require = createRequire('/Users/quang/Downloads/do_an_ptit/smart-whiteboard-digitizer/package.json');
const WebSocket = require('ws');
const here = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(here, '..', 'assets');
const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const proc = spawn(chrome, ['--headless=new', '--remote-debugging-port=9333', '--hide-scrollbars', '--user-data-dir=' + (process.env.SHOT_PROFILE || '/tmp/shots_profile'), '--no-first-run', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 60; i++) { try { await fetch('http://127.0.0.1:9333/json'); break; } catch { await sleep(500); } }
await sleep(1000);
const list = await (await fetch('http://127.0.0.1:9333/json')).json();
const target = list.find(t => t.type === 'page');
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise(r => ws.on('open', r));
let id = 0; const pending = {};
ws.on('message', m => { const d = JSON.parse(m); if (d.id && pending[d.id]) { pending[d.id](d.result); delete pending[d.id]; } });
const send = (method, params = {}) => new Promise(r => { const i = ++id; pending[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
const BASE = process.env.SHOT_BASE || 'http://127.0.0.1:3000';
async function shot(name, url, role, actions = '', wait = 1800, size, crop) {
  if (size) await send('Emulation.setDeviceMetricsOverride', { width: size[0], height: size[1], deviceScaleFactor: size[2] || 1, mobile: !!size[3] });
  await send('Page.navigate', { url: BASE + '/login' });
  await sleep(900);
  const user = role === 'teacher' ? { id: 't1', email: 'giaovien@ptit.edu.vn', full_name: 'Nguyễn Văn An', role: 'teacher', avatar_color: '#0068FF' } : { id: 's1', email: 'hocsinh@ptit.edu.vn', full_name: 'Trần Thị Bình', role: 'student', avatar_color: '#10B981' };
  if (role) await send('Runtime.evaluate', { expression: `localStorage.setItem('boardvision_token','${role}'); localStorage.setItem('boardvision_user', ${JSON.stringify(JSON.stringify(user))});` });
  else await send('Runtime.evaluate', { expression: `localStorage.clear()` });
  await send('Page.navigate', { url: BASE + url });
  await sleep(wait);
  if (actions) { await send('Runtime.evaluate', { expression: actions, awaitPromise: true }); await sleep(1500); }
  let clip;
  if (crop) clip = (await send('Runtime.evaluate', { returnByValue: true, expression: `(()=>{const r=document.querySelector(${JSON.stringify(crop)}).getBoundingClientRect();return {x:r.x-6,y:r.y-6,width:r.width+12,height:r.height+12,scale:2}})()` })).result.value;
  const r = await send('Page.captureScreenshot', { format: 'png', ...(clip && { clip }) });
  fs.writeFileSync(path.join(out, name + '.png'), Buffer.from(r.data, 'base64'));
  console.log('saved', name);
}
const jobs = JSON.parse(process.argv[2]);
for (const j of jobs) await shot(j.name, j.url, j.role, j.actions || '', j.wait || 1800, j.size, j.crop);
ws.close(); proc.kill();
process.exit(0);
