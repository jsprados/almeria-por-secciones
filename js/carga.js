// ATLAS ALMERÍA · js/carga.js
// Utilidades comunes y carga: lee datos/manifiesto.json y datos/unidades.json y después carga, en este orden, los demás
// scripts (scripts clásicos: comparten el ámbito global, como antes compartían el bloque del script único).
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// H16 (Auditoría 6): el signo de un negativo es «−» y no un guion, y lo que se redondea a cero no lleva signo
const nf=(v,d=0)=>{const t=v.toLocaleString('es-ES',{minimumFractionDigits:d,maximumFractionDigits:d,useGrouping:'always'});return t[0]!=='-'?t:(/[1-9]/.test(t)?'−':'')+t.slice(1)};
// P01: los años, las tablas y las fechas salen de datos/manifiesto.json, que mantiene construir/actualiza.py; aquí no se escriben
let M, UJ;
{
 const MODULOS = ["datos", "fuentes", "idioma", "ayuda", "barra", "fondo", "mapa", "tabla", "bloques", "evolucion", "compara", "metodo", "zona", "elec", "bbvv", "eracis", "inicio", "estado", "informe", "salida", "calle"];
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
