// Comprueba que los js/*.js dicen lo mismo que el script único: quita comentarios, deshace las uniones `+\n` y '+\n'
// introducidas al partir líneas y compara ambos textos sin espacios ni paréntesis.
import { createRequire } from 'module'; import fs from 'fs'; import path from 'path';
const require = createRequire(import.meta.url); const acorn = require('/opt/node-tools/node_modules/acorn');
const [, , REF, DIR] = process.argv;
const L = fs.readFileSync(REF, 'utf8').split('\n');
const sinCom = s => { const c = []; acorn.parse(s, { ecmaVersion: 'latest', allowReturnOutsideFunction: true, onComment: (b, t, a, e) => c.push([a, e]) }); let o = '', p = 0; for (const [a, e] of c) { o += s.slice(p, a); p = e; } return o + s.slice(p); };
const norm = s => s.replace(/[\s()]/g, '');
// misma reordenación que scripts/partir.mjs: la línea 927 (function tramos) pasa al final de datos.js (línea 394)
const ord = L.slice(200, 1056).map((t, i) => [i + 201, t]).filter(([n]) => n !== 927); ord.splice(ord.findIndex(([n]) => n === 394) + 1, 0, [927, L[926]]);
const orig = sinCom(ord.map(x => x[1]).join('\n'));
const MODS = ['datos', 'barra', 'mapa', 'bloques', 'evolucion', 'metodo', 'estado'];
let nuevo = MODS.map(m => sinCom(fs.readFileSync(path.join(DIR, 'js', m + '.js'), 'utf8'))).join('\n');
nuevo = nuevo.replace(/([`'"])\+\n\1/g, '');
const a = norm(orig), b = norm(nuevo);
if (a === b) console.log(`equivalentes: ${a.length} caracteres significativos iguales`);
else { let i = 0; while (a[i] === b[i]) i++; console.log('DISTINTOS en', i, '\nantes: ', a.slice(i - 80, i + 80), '\ndespués:', b.slice(i - 80, i + 80)); process.exit(1); }
// carga.js: las tres utilidades salen sin cambios
const c = fs.readFileSync(path.join(DIR, 'js', 'carga.js'), 'utf8');
for (const n of [196, 197, 198]) if (!c.includes(L[n - 1])) { console.log('carga.js no contiene la línea', n); process.exit(1); }
console.log('carga.js: utilidades $, esc y nf idénticas');
