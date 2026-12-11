#!/usr/bin/env node
// Load a page in headless Chrome the way HTML Reader does (srcdoc inside a parent that has
// `app`), at phone, tablet and desktop widths. Report script errors, external requests,
// horizontal overflow, dead menu links and tabs, and note links that do not reach Obsidian. A page
// of panes or topics is pictured one view (pane and topic) at a time.
//
//   browser_check.mjs PAGE [--out DIR]
//
// Needs Node 22+ and Chrome (override the binary with CHROME).
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const args = process.argv.slice(2);
const outAt = args.indexOf('--out');
const out = outAt >= 0 ? resolve(args.splice(outAt, 2)[1]) : mkdtempSync(join(tmpdir(), 'vh-shots-'));
if (args.length !== 1) {
  console.error('usage: browser_check.mjs PAGE [--out DIR]');
  process.exit(2);
}
const page = resolve(args[0]);
const chrome = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const WIDTHS = [['phone', 390, 800], ['tablet', 820, 1100], ['desktop', 1280, 900]];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

mkdirSync(out, { recursive: true });
const profile = mkdtempSync(join(tmpdir(), 'vh-chrome-'));
// A parent that stands in for Obsidian: window.app records the links the page opens.
const host = join(profile, 'host.html');
const source = JSON.stringify(readFileSync(page, 'utf8')).replace(/</g, '\\u003c');
writeFileSync(host, `<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<style>html,body{margin:0;height:100%}iframe{border:0;width:100%;height:100%}</style><body>
<script>
window.opened = [];
window.app = { workspace: { openLinkText: function (name) { window.opened.push(name); } } };
var f = document.createElement('iframe'); f.srcdoc = ${source};
// the same patches HTML Reader applies after loading a page
f.onload = function () {
  var d = f.contentDocument;
  d.documentElement.style.transformOrigin = 'left top';
  d.documentElement.style.transform = 'scale(1)';
  d.body.style.overflowX = 'auto'; d.body.style.overflowY = 'auto'; d.body.style.maxWidth = '100%';
};
document.body.appendChild(f);
</script>`);

const browser = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
  '--no-first-run', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
const problems = [];
let socket;

try {
  const portFile = join(profile, 'DevToolsActivePort');
  for (let i = 0; i < 100 && !existsSync(portFile); i += 1) await sleep(100);
  const port = readFileSync(portFile, 'utf8').split('\n')[0];
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket = new WebSocket(targets.find((t) => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((ok, fail) => { socket.onopen = ok; socket.onerror = fail; });

  let nextId = 0;
  const waiting = new Map();
  socket.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (message.id) { waiting.get(message.id)(message); waiting.delete(message.id); return; }
    const p = message.params;
    if (message.method === 'Runtime.exceptionThrown') {
      problems.push(`script error: ${p.exceptionDetails.exception?.description || p.exceptionDetails.text}`);
    }
    if (message.method === 'Runtime.consoleAPICalled' && p.type === 'error') {
      problems.push(`console error: ${p.args.map((a) => a.value || a.description).join(' ')}`);
    }
    if (message.method === 'Network.requestWillBeSent' && /^https?:/.test(p.request.url)) {
      problems.push(`external request: ${p.request.url}`);
    }
  };
  const send = (method, params = {}) => new Promise((ok, fail) => {
    nextId += 1;
    waiting.set(nextId, (m) => (m.error ? fail(new Error(`${method}: ${m.error.message}`)) : ok(m.result)));
    socket.send(JSON.stringify({ id: nextId, method, params }));
  });
  const evaluate = async (expression) => {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  const inPage = (body) => evaluate(`(() => { const w = document.querySelector('iframe').contentWindow, d = w.document; ${body} })()`);

  await send('Runtime.enable');
  await send('Network.enable');
  await send('Page.enable');

  for (const [label, width, height] of WIDTHS) {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
    await send('Page.navigate', { url: pathToFileURL(host).href });
    await sleep(900);

    const state = await inPage(`
      return {
        menu: d.querySelectorAll('.vh-toc a').length,
        menuOpen: !!d.querySelector('.vh-toc')?.open,
        diagrams: d.querySelectorAll('svg[id^="vh-dg-"]').length,
        checks: d.querySelectorAll('details.vh-check').length,
      };`);
    // The menu must stay put: only the text column scrolls, never the document.
    const pinned = await inPage(`
      const sc = d.querySelector('.vh-main'), menu = d.querySelector('.vh-toc>summary');
      const before = menu.getBoundingClientRect().top;
      sc.scrollTop = sc.scrollHeight; w.scrollTo(0, 1e6);
      const result = { moved: Math.abs(menu.getBoundingClientRect().top - before), document: w.scrollY,
        extra: d.documentElement.scrollHeight - w.innerHeight, column: sc.scrollTop,
        long: sc.scrollHeight > sc.clientHeight + 2 };
      sc.scrollTop = 0; w.scrollTo(0, 0);
      return result;`);
    if (pinned.moved > 1 || pinned.document > 0 || pinned.extra > 1) {
      problems.push(`${label}: the side menu does not stay in place: ${JSON.stringify(pinned)}`);
    }
    // a short pane or topic has nothing to scroll; a long one must scroll
    if (pinned.long && pinned.column <= 0) problems.push(`${label}: the text column does not scroll`);
    const dead = await inPage(`
      return (async () => {
        const dead = [];
        for (const a of d.querySelectorAll('.vh-toc a')) {
          const target = d.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));
          d.querySelector('.vh-toc').open = true;
          a.click();
          await new Promise((r) => setTimeout(r, 60));
          const sc = d.querySelector('.vh-main');
          const atEnd = Math.ceil(sc.scrollTop + sc.clientHeight) >= sc.scrollHeight - 2;
          const top = target ? target.getBoundingClientRect().top - sc.getBoundingClientRect().top : null;
          if (top === null || top < -2 || (!atEnd && top > 100)) dead.push(a.textContent + ' (top=' + top + ')');
        }
        d.querySelector('.vh-main').scrollTop = 0;
        return dead;
      })();`);
    dead.forEach((item) => problems.push(`${label}: menu link does not reach its section: ${item}`));

    // Every tab opens what it names, and is marked as the open one.
    const deadTabs = await inPage(`
      const dead = [];
      for (const a of d.querySelectorAll('.vh-tabs a')) {
        a.click();
        const target = d.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));
        if (!target || target.offsetParent === null || !a.classList.contains('cur')) dead.push(a.textContent);
      }
      const first = d.querySelector('.vh-tabs a'); if (first) first.click();
      d.querySelector('.vh-main').scrollTop = 0;
      return dead;`);
    deadTabs.forEach((item) => problems.push(`${label}: tab does not open its pane or topic: ${item}`));

    // Every step-through figure shows exactly one state, whichever control is used.
    const stuck = await inPage(`
      const bad = [];
      d.querySelectorAll('figure.vh-states').forEach((f, n) => {
        const states = [...f.querySelectorAll(':scope > .vh-state')];
        const shown = () => states.filter((s) => w.getComputedStyle(s).display !== 'none');
        const buttons = [...f.querySelectorAll('.vh-controls button')];
        const clicks = f.hasAttribute('data-steps') ? states.slice(1).map(() => buttons[1]) : buttons;
        if (shown().length !== 1) bad.push(n + ': ' + shown().length + ' states at start');
        clicks.forEach((b, i) => {
          b.click();
          const want = states[f.hasAttribute('data-steps') ? i + 1 : i];
          if (shown().length !== 1 || shown()[0] !== want) bad.push(n + ': control ' + i);
        });
        (f.hasAttribute('data-steps') ? states.slice(1).map(() => buttons[0]) : [buttons[0]]).forEach((b) => b.click());
      });
      return bad;`);
    stuck.forEach((item) => problems.push(`${label}: step-through figure ${item}`));

    const link = await inPage(`
      const a = d.querySelector('a.wl'); if (!a) return null;
      a.click(); return a.getAttribute('data-note');`);
    if (link !== null) {
      const opened = await evaluate('window.opened');
      if (!opened.includes(link)) problems.push(`${label}: note link did not call openLinkText: ${link}`);
    }

    const views = await inPage(`
      const views = [];
      const panes = [...d.querySelectorAll('.vh-panetabs a')].map((a) => a.getAttribute('href'));
      for (const pane of (panes.length ? panes : [null])) {
        const row = [...d.querySelectorAll('.vh-topictabs')].find((r) => pane === null || r.getAttribute('data-pane') === pane.slice(1));
        const topics = row ? [...row.querySelectorAll('a')].map((a) => a.getAttribute('href')) : [];
        for (const topic of (topics.length ? topics : [null])) views.push([pane, topic]);
      }
      return views;`);
    // Overflow and diagram fit are measured in every view: a closed pane or topic measures 0x0.
    const openView = (pane, topic) => inPage(`for (const h of ${JSON.stringify([pane, topic])}) {
        if (h) d.querySelector('.vh-tabs a[href="' + h + '"]').click();
      }
      w.scrollTo(0, 0);`);
    for (const [pane, topic] of views) {
      await openView(pane, topic);
      const where = views.length > 1 ? ` (view ${[pane, topic].filter(Boolean).join(' ')})` : '';
      const fit = await inPage(`
        const sc = d.querySelector('.vh-main');
        const wide = Math.max(d.documentElement.scrollWidth - w.innerWidth, sc.scrollWidth - sc.clientWidth);
        // labels draw outside their box (overflow: visible), so a few pixels over is harmless
        const clipped = [...d.querySelectorAll('.vh-diagram foreignObject')].filter((f) => {
          const c = f.firstElementChild;
          return f.getBoundingClientRect().width > 0 && c && f.width.baseVal.value > 0 && (c.scrollWidth > f.width.baseVal.value + 6);
        }).length;
        // A diagram drawn about 480 wide must fit its box, in every state of a step figure.
        const s = d.createElement('style');
        s.textContent = '.vh-js .vh-states>.vh-state{display:block!important}';
        d.head.appendChild(s);
        const cut = [];
        d.querySelectorAll('svg[id^="vh-dg-"]').forEach((svg) => {
          if (svg.viewBox.baseVal.width > 500 || svg.getBoundingClientRect().width === 0) return;
          const box = svg.closest('.vh-states, figure');
          if (box && box.scrollWidth > box.clientWidth + 2) cut.push(svg.id + ' (' + (box.scrollWidth - box.clientWidth) + 'px)');
        });
        s.remove();
        return { wide, clipped, cut };`);
      if (fit.wide > 1) problems.push(`${label}${where}: the page scrolls sideways by ${fit.wide}px`);
      fit.cut.forEach((item) => problems.push(`${label}${where}: a diagram does not fit and is cut off: ${item}`));
      if (fit.clipped) problems.push(`${label}${where}: ${fit.clipped} diagram label(s) wider than their box`);
    }
    if (views.length > 1) await openView(views[0][0], views[0][1]);

    // One tall picture per view (each pane and topic; the whole page when it has none), read by a
    // person or an agent. For reading: every state and every closed answer is shown.
    await inPage(`const t = d.querySelector('.vh-toc'); if (t) t.open = w.innerWidth >= 900;
      d.querySelectorAll('.vh-main details').forEach((x) => { x.open = true; });
      const s = d.createElement('style');
      s.textContent = 'html,body,.vh-layout{height:auto!important}body{display:block!important}.vh-main,.vh-toc{overflow:visible!important}'
        + '.vh-js .vh-states>.vh-state{display:block!important}.vh-js .vh-states>.vh-state::before{content:attr(data-label)!important;display:block;font-weight:700}';
      d.head.appendChild(s);`);
    let tallest = 0;
    for (const [n, [pane, topic]] of views.entries()) {
      await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
      await openView(pane, topic);
      await sleep(100);
      // Several pictures of a screenful or two each, so that they stay readable.
      const total = await inPage('return d.documentElement.scrollHeight;');
      const full = Math.min(total, 16000);
      tallest = Math.max(tallest, full);
      await send('Emulation.setDeviceMetricsOverride', { width, height: full, deviceScaleFactor: 1, mobile: false });
      await sleep(200);
      const view = views.length > 1 ? `-v${String(n + 1).padStart(2, '0')}` : '';
      const parts = Math.ceil(full / 1800);
      for (let i = 0; i < parts; i += 1) {
        const clip = { x: 0, y: i * 1800, width, height: Math.min(1800, full - i * 1800), scale: 1 };
        const shot = await send('Page.captureScreenshot', { format: 'png', clip, captureBeyondViewport: true });
        writeFileSync(join(out, `${label}${view}-${String(i + 1).padStart(2, '0')}.png`), Buffer.from(shot.data, 'base64'));
      }
      if (total > full) console.log(`${label}${view}: pictures stop at ${full}px of ${total}px`);
    }
    const full = tallest;
    console.log(`${label} ${width}px: menu ${state.menu}, views ${views.length}, diagrams ${state.diagrams}, check questions ${state.checks}, height ${full}px`);
  }
} finally {
  socket?.close();
  browser.kill();
  await sleep(300);
  rmSync(profile, { recursive: true, force: true });
}

console.log(`screenshots: ${out}`);
if (problems.length) {
  [...new Set(problems)].forEach((p) => console.log(`  PROBLEM ${p}`));
  process.exit(1);
}
console.log('no problems found');
