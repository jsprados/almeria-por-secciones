import { createRequire } from 'module'; import fs from 'fs'; import path from 'path';
const require = createRequire(import.meta.url); let pw; try { pw = require('playwright') } catch { pw = require('/opt/node-tools/node_modules/playwright') } const { chromium } = pw;
const DIR = path.resolve(process.argv[2]), V = '/tmp/lf/package/dist';
const T = { '.html': 'text/html', '.json': 'application/json', '.js': 'text/javascript', '.css': 'text/css', '.webp':'image/webp', '.png':'image/png' };
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, locale: 'es-ES' }); const err = [];
await ctx.route('**/*', r => { const u = new URL(r.request().url());
  if (u.hostname === 'atlas.test') { const p = path.join(DIR, decodeURIComponent(u.pathname)); if (!fs.existsSync(p)) { err.push('404 ' + u.pathname); return r.fulfill({ status: 404, body: '' }); } return r.fulfill({ status: 200, contentType: T[path.extname(p)], body: fs.readFileSync(p) }); }
  if (u.hostname === 'cdnjs.cloudflare.com') { const f = u.pathname.endsWith('.js') ? 'leaflet.js' : u.pathname.endsWith('.css') ? 'leaflet.css' : 'images/' + path.basename(u.pathname); return r.fulfill({ status: 200, contentType: T[path.extname(f)] || 'image/png', body: fs.readFileSync(path.join(V, f)) }); }
  return r.abort(); });
const p = await ctx.newPage(); p.on('pageerror', e => err.push('pageerror ' + e.message)); p.on('console', m => { if (m.type() === 'error') err.push(m.text()); }); p.on('requestfailed', q => { if(!q.url().includes('atlas.test/fondo')) err.push('FAIL '+q.url().slice(0,140)) });
const vistas = process.argv.slice(3);
for (const v of vistas) {
  await p.goto('http://atlas.test/index.html#' + v); await p.waitForTimeout(5000);
  const r = await p.evaluate(() => { const t=document.body.innerText; const lg=[...document.querySelectorAll('.leaflet-control, .leg, .legend, [class*=leyenda]')].map(e=>e.innerText).join(' | ');
    return {h2:(document.querySelector('h2')||{}).innerText, leyenda: lg.replace(/\s+/g,' ').slice(0,600), paths: document.querySelectorAll('path.leaflet-interactive').length, rank: (t.match(/Puesto[^\n]{0,120}/)||[''])[0], fuente:(t.match(/[Tt]abla 69108[^\n]{0,100}|[Tt]abla 7002[234][^\n]{0,100}/)||[''])[0]} });
  console.log('\n==', v, JSON.stringify(r));
  await p.screenshot({ path: '/tmp/w/cap/' + v.replace(/[^a-zA-Z0-9]/g,'_') + '.png' });
}
await p.goto('http://atlas.test/index.html#metodo-rnp-municipio-04013-2024'); await p.waitForTimeout(4000);
console.log('METODO nacimiento', await p.evaluate(() => (document.getElementById('m-nacimiento')||{textContent:'SIN'}).textContent.slice(0,300)));
console.log('METODO pendiente', await p.evaluate(() => !!document.getElementById('m-pendiente')));
console.log('METODO ocupados', await p.evaluate(() => { const t=(document.getElementById('m-estudios')||{textContent:''}).textContent; const i=t.indexOf('Ocupados. '); return t.slice(i,i+260) }));
console.log('METODO ieca', await p.evaluate(() => { const t=(document.getElementById('m-ieca')||{textContent:''}).textContent; const i=t.indexOf('Nacionalidad por país.'); return t.slice(i,i+120)+' ... '+t.slice(t.indexOf('De SIMA solo'),t.indexOf('De SIMA solo')+200) }));
console.log('TABLA', await p.evaluate(() => [...document.querySelectorAll('#m-tabla tr')].map(r => r.innerText.replace(/\s+/g,' ')).filter(x => /69108|7002[234]/.test(x))));
await p.goto('http://atlas.test/index.html#buscar-rnp-municipio-04013-2024'); await p.waitForTimeout(4000);
console.log('BUSCAR', await p.evaluate(() => [...document.querySelectorAll('#fxs optgroup')].map(g=>g.label+':'+g.children.length).join(', ')));
console.log('errores', err.filter(e=>!/fondo\//.test(e))); await b.close();
