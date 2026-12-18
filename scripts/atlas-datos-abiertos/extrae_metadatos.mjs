// Almería por secciones · fase P06 (datos abiertos), paso 1 de 3.
// Abre la página en Chromium sin cabeza, sin red, y copia de su propia configuración lo que el paquete de datos
// abiertos necesita y que no está en datos/: qué indicadores tiene cada bloque, el rótulo, la unidad y la fórmula
// de cada indicador, qué fichero de datos/ lo alimenta, el origen de cada nivel (valor publicado, suma de secciones
// o agregado propio) y el nombre que la página da a cada código. Así el paquete usa los mismos rótulos que la página.
// Uso (desde la raíz del repositorio, con las dependencias de pruebas/navegador instaladas):
//   node scripts/atlas-datos-abiertos/extrae_metadatos.mjs --dir . --out /tmp/metadatos.json
import fs from 'fs'; import path from 'path';
import { lanza, sirve, escucha, arg } from '../../pruebas/navegador/comun.mjs';

const DIR = path.resolve(arg('--dir') || '.'), OUT = arg('--out') || 'metadatos.json';

// códigos de todos los ficheros de datos/ (y de datos/elec/), para pedir a la página su nombre
const codigos = new Set();
const anota = v => { for (const lv of Object.values(v || {})) for (const c of Object.keys(lv || {})) codigos.add(c); };
for (const d of ['datos', 'datos/elec']) for (const f of fs.readdirSync(path.join(DIR, d))) {
  if (!f.endsWith('.json')) continue;
  const J = JSON.parse(fs.readFileSync(path.join(DIR, d, f), 'utf8'));
  if (J.valores) anota(J.valores);
  if (J.indicadores) for (const x of Object.values(J.indicadores)) anota(x.valores);
  if (J.u) for (const c of Object.keys(J.u)) codigos.add(c); // perfil.json: por código
}

const browser = await lanza();
const ctx = await browser.newContext({ locale: 'es-ES', timezoneId: 'Europe/Madrid' });
const red = [], errores = [];
await sirve(ctx, DIR, red);
const page = await ctx.newPage();
escucha(page, errores);
await page.goto('http://atlas.test/index.html', { waitUntil: 'load' });
await page.waitForFunction(() => typeof BLK !== 'undefined' && typeof IND !== 'undefined' && typeof nm === 'function' && Object.keys(U || {}).length > 0, null, { timeout: 60000 });

const meta = await page.evaluate(cods => {
  const txt = x => (typeof x === 'function' ? (() => { try { return x(); } catch (e) { return null; } })() : x) ?? null;
  const niveles = NIV.map(n => ({ id: n.id, nombre: n.nombre, plural: n.plural, origen: n.origen, contenido_en: n.contenido_en }));
  const ind = {};
  for (const [k, I] of Object.entries(IND)) {
    ind[k] = {
      titulo: I.t, unidad: I.u ?? null, definicion: txt(I.der), no_se_agrega: txt(I.noagg), elec: !!I.elec,
      fuentes: (I.src || []).map(s => ({
        f: s.f, g: s.g, tabla: (() => { try { return s.tabla ?? null; } catch (e) { return null; } })(),
        tabla_nivel: s.tablaN || {}, niveles: s.niv,
        origen: Object.fromEntries(ALL.map(l => [l, (() => { try { return orig(s, l) ?? null; } catch (e) { return null; } })()])),
        fuente_corta: (() => { try { return fuC(s); } catch (e) { return null; } })()
      }))
    };
  }
  const bloques = BLK.filter(b => b.ind).map(b => ({ k: b.k, titulo: b.t, indicadores: b.ind, grupos: b.grupos || null }));
  const nombres = {};
  const nivel_codigo = {};
  for (const c of cods) { try { nombres[c] = nm(c); } catch (e) { nombres[c] = null; } nivel_codigo[c] = levelOf(c); }
  const unidades = Object.fromEntries(Object.keys(U).map(c => [c, { nivel: U[c].l, nombre: nm(c), pertenece: parents(c) }]));
  return { pagina: M.pagina, niveles, raiz: RAIZ, bloques, indicadores: ind, nombres, nivel_codigo, unidades };
}, [...codigos]);
await browser.close();

if (errores.length) { console.error('Errores de consola al abrir la página:\n' + errores.join('\n')); process.exit(1); }
fs.writeFileSync(OUT, JSON.stringify(meta, null, 1));
console.error(`${meta.bloques.length} bloques, ${Object.keys(meta.indicadores).length} indicadores, ${Object.keys(meta.nombres).length} códigos con nombre, ${Object.keys(meta.unidades).length} unidades → ${OUT}`);
