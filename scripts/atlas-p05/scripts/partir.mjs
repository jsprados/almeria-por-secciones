// P05: parte el index.html de una sola pieza en index.html, estilos.css y js/*.js sin tocar lo que hace el código.
// Uso: node scripts/partir.mjs <index.html de referencia> <carpeta de salida>
// 1) El CSS pasa tal cual a estilos.css. 2) El cuerpo del script principal se corta en tramos contiguos (mismo orden de
// ejecución) que se cargan como scripts clásicos uno tras otro: comparten el ámbito léxico global, así que cada nombre
// sigue siendo el mismo. 3) Las líneas de más de 200 caracteres se parten solo donde el código lo admite sin cambiar su
// valor: tras , ; { ( [ && || ?? ? : = => + y, en las plantillas, en varias plantillas unidas con + (mismo texto).
import { createRequire } from 'module';
import fs from 'fs'; import path from 'path';
const require = createRequire(import.meta.url);
const acorn = require('/opt/node-tools/node_modules/acorn');
const walk = require('/opt/node-tools/node_modules/acorn-walk');
const [, , REF, OUT] = process.argv;
const L = fs.readFileSync(REF, 'utf8').split('\n');
const ln = (a, b) => L.slice(a - 1, b).join('\n');           // líneas a..b (base 1), ambas incluidas
const exp = (n, s) => { if (L[n - 1] !== s) throw new Error(`línea ${n}: se esperaba ${s} y hay ${L[n - 1].slice(0, 80)}`); };
exp(11, '<style>'); exp(173, '</style>'); exp(194, '<script>'); exp(195, '{'); exp(1058, '}'); exp(1059, '</script>');
if (!L[1056].startsWith("}).catch(e=>{$('status')")) throw new Error('línea 1057 inesperada');
if (!L[199].startsWith("Promise.all(['datos/manifiesto.json','datos/unidades.json']")) throw new Error('línea 200 inesperada');
const MAX = 200, OBJ = 170;

// ---------- partir líneas largas
function plantillas(src) {   // parte las plantillas y las cadenas cuyo texto deja líneas largas, de dentro afuera
  for (let vuelta = 0; vuelta < 40; vuelta++) {
    const ast = acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'script', allowReturnOutsideFunction: true });
    const larga = new Uint8Array(src.length + 1); let pos = 0, hay = false;
    for (const l of src.split('\n')) { if ([...l].length > MAX) { larga.fill(1, pos, pos + l.length + 1); hay = true; } pos += l.length + 1; }
    if (!hay) return src;
    const cand = [];
    walk.fullAncestor(ast, (n, _st, anc) => {
      const padre = anc[anc.length - 2];
      const plantilla = n.type === 'TemplateLiteral' && !(padre && padre.type === 'TaggedTemplateExpression');
      const cadena = n.type === 'Literal' && typeof n.value === 'string' &&
        !(padre && (padre.type === 'Property' || padre.type === 'MethodDefinition' || padre.type === 'PropertyDefinition') && padre.key === n && !padre.computed);
      if (!plantilla && !cadena) return;
      if (!larga[n.start] && !larga[n.end - 1] && !larga.subarray(n.start, n.end).some(x => x)) return;
      const trozos = plantilla ? n.quasis.map(q => [q.start, q.end]) : [[n.start + 1, n.end - 1]];
      const cortes = []; let ult = -1;
      for (const [qa, qb] of trozos) for (let i = qa + 1; i < qb; i++) {
        if (!larga[i]) continue;
        const ini = Math.max(src.lastIndexOf('\n', i - 1) + 1, ult), col = i - ini;
        if (col < OBJ - 30 || i - qa < 2 || qb - i < 2) continue;
        const prev = src.slice(qa, i);
        if ((prev.match(/\\+$/) || [''])[0].length % 2) continue;      // no partir una secuencia de escape
        if (/\\(u\{?[0-9a-fA-F]{0,5}|x[0-9a-fA-F]?)$/.test(prev)) continue;
        if (src[i - 1] === '$' || src[i] === '{' && src[i - 1] === '$') continue;
        const bueno = ' >,;.'.includes(src[i - 1]);
        if (!bueno && col < OBJ + 20) continue;
        cortes.push(i); ult = i;
      }
      if (cortes.length) cand.push({ n, cortes, q: plantilla ? '`' : src[n.start] });
    });
    if (!cand.length) return src;
    cand.sort((a, b) => (a.n.end - a.n.start) - (b.n.end - b.n.start));
    const usadas = [];
    for (const c of cand) if (!usadas.some(u => c.n.start < u.n.end && c.n.end > u.n.start)) usadas.push(c);
    usadas.sort((a, b) => b.n.start - a.n.start);
    for (const { n, cortes, q } of usadas) {
      let out = '(', last = n.start;
      for (const c of cortes) { out += src.slice(last, c) + q + '+\n' + q; last = c; }
      src = src.slice(0, n.start) + out + src.slice(last, n.end) + ')' + src.slice(n.end);
    }
  }
  return src;
}
const CORTE = new Set([',', ';', '{', '(', '[', '&&', '||', '??', '?', ':', '=', '=>', '+', '+=', '===', '!==']);
function codigo(src) {   // parte por fichas en las líneas largas que quedan
  for (let vuelta = 0; vuelta < 30; vuelta++) {
    const toks = [];
    acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'script', onToken: t => toks.push(t), onComment: () => {} });
    const lineas = src.split('\n'); let pos = 0, hecho = false; const ins = [];
    for (const l of lineas) {
      const a = pos, b = pos + l.length; pos = b + 1;
      if ([...l].length <= MAX || /^\s*\/\//.test(l)) continue;
      // última ficha de corte antes de a+OBJ cuyo final está dentro de la línea; si no hay, la primera después
      let mejor = null;
      for (const t of toks) {
        if (t.end <= a + 20 || t.end >= b - 5) continue;
        const v = t.type.label === 'template' || t.type.label === '`' ? null : (t.value ?? t.type.label);
        if (!CORTE.has(t.type.label) && !CORTE.has(v)) continue;
        if (t.type.label === 'template') continue;
        if (t.end - a <= OBJ) mejor = t; else { if (!mejor) mejor = t; break; }
      }
      if (mejor) { ins.push(mejor.end); hecho = true; }
    }
    if (!hecho) return src;
    for (const p of ins.sort((x, y) => y - x)) src = src.slice(0, p) + '\n ' + src.slice(p).replace(/^ +/, '');
  }
  return src;
}
function comentarios(src) {  // comentarios de línea largos: en varias líneas //
  return src.split('\n').map(l => {
    const m = l.match(/^(\s*)\/\/ ?(.*)$/); if (!m || [...l].length <= MAX) return l;
    const out = []; let cur = '';
    for (const w of m[2].split(' ')) { if ((m[1] + '// ' + cur + ' ' + w).length > OBJ && cur) { out.push(m[1] + '// ' + cur); cur = w; } else cur = cur ? cur + ' ' + w : w; }
    out.push(m[1] + '// ' + cur); return out.join('\n');
  }).join('\n');
}
const corto = s => comentarios(codigo(plantillas(s)));

// ---------- módulos: tramos contiguos del cuerpo (líneas 201 a 1056)
const MOD = [
  ['datos', 201, 394, 'Configuración que sale de datos/manifiesto.json y datos/unidades.json: periodos, esquemas territoriales, indicadores, bloques, caché de ficheros, unidades, fuentes, años y geometría.'],
  ['barra', 395, 475, 'Barra territorial, búsqueda de unidades, información básica, pestañas y ficha.'],
  ['mapa', 476, 646, 'Mapa: contexto, tramas, colores, clasificación (marcas P04-clasificacion) y mapa temático.'],
  ['bloques', 647, 829, 'Bloque de indicador: controles, «Cómo se calcula», frase, KPI y ranking.'],
  ['evolucion', 830, 923, 'Evolución, pirámide y Buscar.'],
  ['metodo', 924, 1023, 'Método: fuentes, comprobaciones y cautelas, calculadas desde los ficheros.'],
  ['estado', 1024, 1056, 'Foco, estado de la dirección (enrutado), cambio de tema y arranque.']
];
const cab = (n, d) => `// Almería por secciones · js/${n}.js\n// ${d}\n// Script clásico: lo carga js/carga.js, en orden, cuando ya están M (manifiesto) y UJ (unidades).\n`;
fs.mkdirSync(path.join(OUT, 'js'), { recursive: true });
const tam = {};
// Funciones declaradas en un tramo posterior que el código de carga de un tramo anterior ya llama. En el script único
// estaban izadas (hoisting); como cada script clásico iza solo las suyas, se mueven al tramo que las necesita. Se
// detectan con scripts/izado.mjs; hoy solo tramos() (línea 927, Método), que usa datos.js al cargar.
const MOVER = [[927, 'datos']];
const texto = (n, a, b) => { const l = []; for (let i = a; i <= b; i++) if (!MOVER.some(([x]) => x === i)) l.push(L[i - 1]);
  for (const [x, m] of MOVER) if (m === n) l.push(`// movida desde el bloque de Método (línea ${x} del script único): ${n}.js la usa al cargar`, L[x - 1]);
  return l.join('\n'); };
for (const [n, a, b, d] of MOD) { const s = cab(n, d) + corto(texto(n, a, b)) + '\n'; fs.writeFileSync(path.join(OUT, 'js', n + '.js'), s); tam[n] = s; }
const carga = `// Almería por secciones · js/carga.js
// Utilidades comunes y carga: lee datos/manifiesto.json y datos/unidades.json y después carga, en este orden, los demás
// scripts (scripts clásicos: comparten el ámbito global, como antes compartían el bloque del script único).
${ln(196, 199)}
let M, UJ;
{
 const MODULOS = ${JSON.stringify(MOD.map(m => m[0]))};
 const fallo = e => { $('status').textContent = 'No se pudo cargar (' + e.message + ').'; };
 // un error al ejecutar un módulo se muestra como antes (estado de la página, sin error en consola) y detiene la carga
 let roto = null;
 const vigia = ev => { if (!roto && ev.filename && ev.filename.includes('/js/')) { roto = ev.error || new Error(ev.message); ev.preventDefault(); fallo(roto); } };
 const uno = n => new Promise((ok, ko) => {
  const s = document.createElement('script'); s.src = 'js/' + n + '.js';
  s.onload = () => (roto ? ko(roto) : ok()); s.onerror = () => ko(new Error('js/' + n + '.js'));
  document.body.appendChild(s);
 });
 addEventListener('error', vigia);
 Promise.all(['datos/manifiesto.json', 'datos/unidades.json'].map(u => fetch(u).then(r => { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); })))
  .then(([m, u]) => { M = m; UJ = u; return MODULOS.reduce((p, n) => p.then(() => uno(n)), Promise.resolve()); })
  .then(() => removeEventListener('error', vigia), e => { removeEventListener('error', vigia); if (e !== roto) fallo(e); });
}
`;
fs.writeFileSync(path.join(OUT, 'js', 'carga.js'), corto(carga)); tam.carga = carga;
fs.writeFileSync(path.join(OUT, 'estilos.css'), ln(12, 172) + '\n');
const meta = '<meta name="claude:search" content="Atlas estadístico de la provincia de Almería por sección censal, distrito, municipio, comarca y arciprestazgo, con renta, población y desigualdad del INE. Se elige una unidad y un bloque y se ven su ficha, un mapa coroplético, el ranking y la evolución. Sistema de datos territoriales, al estilo de un anuario estadístico.">';
const html = [ln(1, 6), meta, ln(7, 10), '<link rel="stylesheet" href="estilos.css">', ln(174, 193), '<script src="js/carga.js"></script>', ln(1060, L.length)].join('\n');
fs.writeFileSync(path.join(OUT, 'index.html'), html);
for (const f of ['carga', ...MOD.map(m => m[0])]) {
  const s = fs.readFileSync(path.join(OUT, 'js', f + '.js'), 'utf8');
  const mx = Math.max(...s.split('\n').map(l => [...l].length));
  console.log(`js/${f}.js ${Buffer.byteLength(s)} bytes, ${s.split('\n').length} líneas, máx ${mx} caracteres`);
}
