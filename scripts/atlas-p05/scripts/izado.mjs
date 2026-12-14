// Detecta funciones que el código de carga de un tramo llama antes de que su tramo se cargue (P05). Uso: node scripts/izado.mjs <index.html de referencia>
import { createRequire } from 'module'; import fs from 'fs';
const require = createRequire(import.meta.url);
const acorn = require('/opt/node-tools/node_modules/acorn'); const walk = require('/opt/node-tools/node_modules/acorn-walk');
const L = fs.readFileSync(process.argv[2], 'utf8').split('\n');
const MOD = [['datos', 201, 394], ['barra', 395, 475], ['mapa', 476, 646], ['bloques', 647, 829], ['evolucion', 830, 923], ['metodo', 924, 1023], ['estado', 1024, 1056]];
const def = {}; const cuerpo = {}; const carga = [];
MOD.forEach(([n, a, b], i) => {
  const src = L.slice(a - 1, b).join('\n');
  const ast = acorn.parse(src, { ecmaVersion: 'latest', allowReturnOutsideFunction: true });
  const enCarga = new Set();
  for (const st of ast.body) {
    if (st.type === 'FunctionDeclaration') { def[st.id.name] = { i, tipo: 'funcion', n }; cuerpo[st.id.name] = refs(st.body); continue; }
    if (st.type === 'VariableDeclaration') for (const d of st.declarations) {
      if (d.id.type === 'Identifier') { def[d.id.name] = { i, tipo: st.kind, n };
        if (d.init && /Function|Arrow/.test(d.init.type)) { cuerpo[d.id.name] = refs(d.init); continue; } }
      if (d.init) refsCarga(d.init, enCarga);
      continue;
    }
    refsCarga(st, enCarga);
  }
  carga.push(enCarga);
});
function refs(node) { const s = new Set(); walk.full(node, x => { if (x.type === 'Identifier') s.add(x.name); }); return s; }
function refsCarga(node, s) { // identificadores fuera de funciones; las funciones que se pasan como argumento se cuentan también (pueden llamarse ya)
  // solo se cuentan las funciones que se ejecutan ya: argumentos de map, forEach... y las que se invocan al momento
  const ya = new Set(['map','forEach','filter','flatMap','some','every','reduce','find','findIndex','sort','replace']);
  walk.recursive(node, null, {
    Identifier(x) { s.add(x.name); },
    ArrowFunctionExpression() {}, FunctionExpression() {},
    CallExpression(x, st, c) {
      const m = x.callee.type === 'MemberExpression' && !x.callee.computed && ya.has(x.callee.property.name);
      if (/Function|Arrow/.test(x.callee.type)) for (const r of refs(x.callee.body)) s.add(r); else c(x.callee, st);
      for (const a of x.arguments) { if (/Function|Arrow/.test(a.type)) { if (m) for (const r of refs(a.body)) s.add(r); } else c(a, st); }
    }
  });
}
const mover = {};
carga.forEach((set, i) => {
  const vis = new Set(), pila = [...set];
  while (pila.length) { const n = pila.pop(); if (vis.has(n)) continue; vis.add(n); if (cuerpo[n]) pila.push(...cuerpo[n]); }
  for (const n of vis) if (def[n] && def[n].i > i) {
    if (def[n].tipo === 'funcion') (mover[n] ??= []).push(MOD[i][0]); else console.log('TDZ posible', n, 'definida en', def[n].n, 'usada al cargar', MOD[i][0]);
  }
});
console.log(JSON.stringify(Object.fromEntries(Object.entries(mover).map(([k, v]) => [k + '@' + def[k].n, v]))));
