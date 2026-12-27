// Headless check of a built session report: node check_report.mjs <report.html> [screenshot-dir]
// Serves the one file on 127.0.0.1 and opens it in headless Chrome at 1440 and 390 px and checks: no horizontal overflow,
// each filter chip changes the list, search narrows it, ticking a box moves the open count, the Copy prompt buttons copy
// a full request (and still show it when copying is blocked), no console errors.
// Prints one JSON receipt with the checked hash, viewport results and failures.
// Needs Node 22+ and Chrome. Exits 0 on pass, 1 on fail. Starts its own Chrome profile, so it never collides
// with a browser another session holds.
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { mkdtempSync, mkdirSync, writeFileSync, existsSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, join, resolve } from 'node:path';

const [file, shots] = process.argv.slice(2);
if (!file || !existsSync(file)) { console.log('usage: node check_report.mjs <report.html> [screenshot-dir]'); process.exit(2); }
const CHROME = [process.env.CHROME_PATH, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].find(p => p && existsSync(p));
if (!CHROME) { console.log('FAIL: Chrome not found (set CHROME_PATH)'); process.exit(1); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const page = resolve(file), name = basename(page);
const reportBytes = await readFile(page);
const sha256 = createHash('sha256').update(reportBytes).digest('hex');
const server = createServer((req, res) => { // serves the one file only
  let p; try { p = decodeURIComponent(new URL(req.url, 'http://x').pathname); } catch { p = ''; }
  if (p !== '/' + name) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': 'text/html' }); res.end(reportBytes);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/${encodeURIComponent(name)}`;
const profile = mkdtempSync(join(tmpdir(), 'report-check-'));
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + profile, '--no-first-run', '--disable-background-networking', '--disable-component-update', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const exited = new Promise(r => chrome.once('exit', r));
let ws; const done = async c => { try { ws?.close(); } catch {} chrome.kill(); server.close();
  await Promise.race([exited, sleep(3000)]); try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch {} process.exit(c); };
setTimeout(() => { console.log('FAIL: timed out after 80 s'); done(1); }, 80000).unref();
const wsUrl = await new Promise(res => { let b = ''; chrome.stderr.on('data', d => { b += d; const m = b.match(/DevTools listening on (ws:\/\/\S+)/); if (m) res(m[1]); }); });
const port = new URL(wsUrl).port;
let tgt; for (let i = 0; i < 40 && !tgt; i++) { try { tgt = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); } catch {} if (!tgt) await sleep(250); }
if (!tgt) { console.log('FAIL: Chrome opened no page target'); await done(1); }
ws = new WebSocket(tgt.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const pend = new Map(), errs = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m.result || m.error); pend.delete(m.id); }
  if (m.method === 'Runtime.exceptionThrown') errs.push(m.params.exceptionDetails.text); if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errs.push('console.error'); };
const send = (method, params = {}) => new Promise(r => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const ev = async x => (await send('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true })).result?.value;
await send('Runtime.enable'); await send('Page.enable');
if (shots) mkdirSync(shots, { recursive: true });
const viewports = [];
const failures = [];
const ok = (passed, label) => { if (!passed) failures.push(label); };
const finish = () => {
  console.log(JSON.stringify({ sha256, passed: failures.length === 0, viewports, failures }));
  return done(failures.length ? 1 : 0);
};
for (const w of [1440, 390]) {
  const failuresBeforeViewport = failures.length;
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: 900, deviceScaleFactor: 1, mobile: w < 500 });
  await send('Page.navigate', { url }); await sleep(1500);
  const r = await ev(`(()=>{const d=document.documentElement,q=s=>document.querySelector(s),boxes=()=>[...document.querySelectorAll('#list input[type=checkbox]')].filter(x=>x.offsetParent);
    const over=[...document.querySelectorAll('body *')].filter(e=>e.offsetParent&&!e.closest('svg')&&e.getBoundingClientRect().right>innerWidth+1).length;
    const out={scrollW:d.scrollWidth,innerW:innerWidth,over,all:boxes().length,chips:[],open0:q('#openN').textContent};
    for(const c of document.querySelectorAll('.chip')){c.click();out.chips.push(c.textContent.trim()+'='+boxes().length)}
    // Search in the All view: a word from an item shows every card whose detail holds it and no card without it,
    // a word no item holds empties the list, and clearing brings every item back. The first view must find the
    // same cards. A shorter list is no test: a report can hold one item. The word comes from a detail or a title,
    // because the page does not search the rest of a card.
    const first=q('.chip'),all=q('.chip[data-f=all]'),s=q('#q');all.click();
    const total=boxes().length,details=[...document.querySelectorAll('#list .it h3+p')];
    const text=q('#list .it h3+p code')?.textContent||q('#list .it input').getAttribute('aria-label').slice('Mark handled: '.length);
    const word=text.trim().split(/[\\r\\n]/)[0].slice(0,12).trim().toLowerCase();
    const find=t=>{s.value=t;s.dispatchEvent(new Event('input',{bubbles:true}));return [...document.querySelectorAll('#list .it')]};
    const holds=c=>(c.textContent+' '+c.closest('section').querySelector('h2').textContent).toLowerCase().includes(word);
    // The page searches the detail as written, backticks included, so put them back before counting.
    const written=p=>{const c=p.cloneNode(true);c.querySelectorAll('code').forEach(k=>k.textContent='\\u0060'+k.textContent+'\\u0060');return c.textContent.toLowerCase()};
    const due=details.filter(p=>written(p).includes(word)).length,hits=find(word);
    const none=find('zq no item holds this zq').length,back=find('').length;
    first.click();
    const here=find(word).length,want=hits.filter(c=>first===all||!c.querySelector('.t-done')).length;find('');
    out.search=hits.length>0&&hits.length>=due&&hits.every(holds)&&none===0&&back===total&&here===want;
    // A missing or disabled control on an open card is a failure, even if
    // the displayed count is also broken. Re-query after each possible render.
    const cards=[...document.querySelectorAll('#list .it')];
    const pending=cards.filter(c=>!c.querySelector('.t-done'));
    const enabled=boxes().filter(b=>!b.disabled);
    out.checkbox='FAIL';
    if(cards.length===out.all && String(pending.length)===out.open0 &&
       enabled.length===pending.length && cards.every(c=>{
         const controls=c.querySelectorAll('input[type=checkbox]');
         return controls.length===1 && controls[0].disabled===!!c.querySelector('.t-done');
       })){
      if(!pending.length) out.checkbox='SKIP';
      else {
        const id=enabled[0].dataset.id;
        const current=()=>boxes().find(b=>b.dataset.id===id && !b.disabled);
        if(id && !enabled[0].checked){
          enabled[0].click();
          const checked=current();
          const decreased=checked?.checked && q('#openN').textContent===String(pending.length-1);
          checked?.click();
          if(decreased && current()?.checked===false && q('#openN').textContent===out.open0)
            out.checkbox='PASS';
        }
      }
    }
    return out})()`);
  const g = await ev(`(async()=>{const all=s=>[...document.querySelectorAll(s)],q=s=>document.querySelector(s),wait=()=>new Promise(r=>setTimeout(r,60));
    const open=all('#list .it').filter(x=>!x.querySelector('.t-done')),bare=open.filter(x=>!x.querySelector('.dg')&&!x.querySelector('.why')).length;
    const doneWith=all('#list .it').filter(x=>x.querySelector('.t-done')&&x.querySelector('.dg')).length,out={open:open.length,bare,doneWith,n:all('.dg').length};
    out.excluded = all('#list .it').filter(x=>x.querySelector('.t-done')||x.querySelector('.why')?.textContent.startsWith('Nothing to delegate.')).every(x=>!x.querySelector('.pk,.dg'));
    if(!out.n)return out;
    let got='';const set=f=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:f}});
    set(async t=>{got=t});const t0=all('.dg')[0].getAttribute('aria-label').slice('Copy prompt: '.length);all('.dg')[0].click();await wait();
    out.one=got.includes(t0)&&got.includes('Do: ')&&got.includes('Done when: ')&&!got.includes('undefined')&&q('#copied').value===got&&!q('#sheet').hidden;
    out.over=document.documentElement.scrollWidth>innerWidth||all('#sheet *').some(e=>e.offsetParent&&e.getBoundingClientRect().right>innerWidth+1);
    set(async()=>{throw new Error('blocked')});q('#dgSel').click();await wait();out.blocked=q('#copied').value.includes(t0)&&q('#say').textContent.includes('blocked');
    q('#dgEnd').click();out.closed=q('#sheet').hidden;
    q('#pickAll').click();q('#previewPrompt').click();
    const dt=new DataTransfer();q('#dragPrompt').dispatchEvent(new DragEvent('dragstart',{dataTransfer:dt}));
    out.batch=!q('#copied').hidden&&q('#copied').value===dt.getData('text/plain')&&all('.pk').every(b=>b.getAttribute('aria-pressed')==='true'&&q('#copied').value.includes(b.getAttribute('aria-label').slice(8)));
    q('#dgEnd').click();
    const search=q('#q'), filter=t=>{search.value=t;search.dispatchEvent(new Event('input'))};
    const title=all('.pk')[0].getAttribute('aria-label').slice(8);
    filter(title);q('#pickAll').click();
    const selected=all('.pk').length;
    filter('');out.filtered=all('.pk[aria-pressed=true]').length===selected;
    const handled=all('.pk[aria-pressed=true]')[0].closest('.it').querySelector('input');
    handled.click();out.filtered=out.filtered&&all('.pk[aria-pressed=true]').length===selected-1;
    handled.click();q('#dgEnd').click();
    const p=all('.pk').slice(0,2);out.want=p.length;p.forEach(b=>b.click());set(async t=>{got=t});q('#dgSel').click();await wait();
    out.many=p.every(b=>got.includes(b.getAttribute('aria-label').slice(8)));q('#dgEnd').click();out.clear=!all('.pk[aria-pressed=true]').length;return out})()`);
  if (!r || !g) {
    ok(false, `${w}px: report did not expose the expected controls`);
    viewports.push({ width: w, passed: false });
    continue;
  }
  ok(g.excluded, `${w}px: closed and reason-only items cannot be copied or selected`);
  ok(g.bare === 0 && g.doneWith === 0, `${w}px: all ${g.open} open items have a Copy prompt button or a reason, and no done item has one`);
  if (g.n) { ok(g.one && !g.over, `${w}px: Copy prompt copies a full request and shows it without overflow`);
    ok(g.blocked && g.closed, `${w}px: when copying is blocked the text stays on screen, and Clear hides it`);
    ok(g.filtered, `${w}px: filtered selection survives search and excludes handled cards`);
    ok(g.batch, `${w}px: select all, preview and plain-text drag agree`);
    ok(g.many && g.clear, `${w}px: Copy prompt combines ${g.want} selected item(s), and Clear resets them`); }
  if (shots) { const s = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true }); writeFileSync(join(shots, `report-${w}.png`), Buffer.from(s.data, 'base64')); }
  ok(r.scrollW <= r.innerW && r.over === 0, `${w}px: no horizontal overflow (${r.scrollW} <= ${r.innerW}, ${r.over} elements past the edge)`);
  ok(r.all > 0 && new Set(r.chips.map(x => x.split('=').pop())).size > 1, `${w}px: ${r.all} items; the filter chips change the list (${r.chips.join(', ')})`);
  ok(r.search, `${w}px: search does not filter the item list correctly`);
  ok(['PASS','SKIP'].includes(r.checkbox), `${w}px: missing, disabled or broken checkbox or incorrect open count`);
  viewports.push({
    width: w,
    passed: failures.length === failuresBeforeViewport,
    openItems: Number(r.open0),
    checkbox: r.checkbox,
    overflow: r.over,
  });
}
ok(errs.length === 0, `${errs.length} browser console error(s) or exception(s)`);
await finish();
