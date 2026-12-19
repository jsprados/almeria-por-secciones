// Almería por secciones · js/eracis.js
// P10: zonas desfavorecidas de la ERACIS (Junta de Andalucía). Desde el 19-12-2026 son un nivel propio («eracis» en datos/unidades.json),
// reconstruido por secciones desde los planes locales (scripts/atlas-p10-eracis/nivel/). Este módulo da, en el bloque Vulnerabilidad,
// la tabla de las 11 zonas con su fuente, su regla de paso a secciones y su control de población, y la de los planes locales;
// lee datos/agrupaciones_desactivadas.json (registro de la Estrategia) y las unidades del nivel.
// Las agrupaciones que sigan desactivadas se listan en la barra sin poder elegirse.
// Script clásico: lo carga js/carga.js antes de estado.js.
const ERAF='datos/agrupaciones_desactivadas.json';
let ERA=null;
const ERADL={secciones:'Lista de secciones',barrios:'Barrios con nombre',mapa:'Mapa y callejero',entidad:'Entidad singular (nombre)',texto:'Descripción con texto',sin_plan:'Sin plan localizado',no_accesible:'Plan no accesible'};
// barra: un grupo por agrupación desactivada, con una opción que no se puede elegir y dice el motivo
const eraOpt=()=>ERA?ERA.agrupaciones.filter(a=>a.estado==='desactivado').map(a=>`<optgroup label="${esc(a.nombre)}"><option value="" disabled title="${esc(a.motivo)}">No disponible: falta la delimitación por secciones</option></optgroup>`).join(''):'';
get(ERAF).then(d=>{ERA=d;if(typeof bar==='function'&&$('lv')&&$('lv').innerHTML)bar()}).catch(()=>{});
const eraFecha=s=>String(s).split('-').reverse().join('-');
async function eracis(){
 const g=GEN,el=$('erb');if(!el)return;
 let D;try{D=await get(ERAF)}catch(e){el.innerHTML=`<h2>Zonas desfavorecidas (ERACIS)</h2><p class="aviso" role="note">No se pudo cargar el registro (${esc(e.message)}).</p>`;return}
 if(g!==GEN)return;
 const A=D.agrupaciones.find(a=>a.id==='eracis');if(!A){el.remove();return}
 const Z=A.zonas,act=A.estado==='activo'&&!!LV.eracis,ns=Z.reduce((s,z)=>s+(z.secciones||0),0);
 const fila=z=>{const u=act?U[z.nivel]:null;return `<tr><td>${esc(z.codigo)}</td><td>${esc(z.municipio_nombre)}</td><td>${esc(z.zona)}</td><td>${esc(ERADL[z.delimitacion]||z.delimitacion)}</td><td class="r">${u?nf(u.ns):''}</td><td>${u?esc(u.regla):''}</td><td>${u&&u.control?esc(u.control):'Sin cifra de la zona en la fuente'}</td><td class="r">${nf(z.pob_2016_area??z.pob_censo2011)}</td></tr>`};
 el.innerHTML=`<h2 id="ert">Zonas desfavorecidas de la ERACIS${act?'':': nivel desactivado'}</h2>
 <p class="aviso" role="note">${act?`<b>Reconstrucción propia por secciones.</b> ${esc(A.motivo)} ${esc(A.regla)} El nivel «${esc(LV.eracis.nombre)}» se elige en la barra; su ficha, su mapa y su ranking usan las secciones de la tabla.`:`<b>No disponible como división territorial.</b> ${esc(A.motivo)} ${esc(A.regla)}`}</p>
 <div class="scroll" tabindex="0" role="region" aria-label="Tabla de las zonas de la ERACIS en Almería"><table id="ertab"><caption class="meta" style="text-align:left;padding:0 0 6px">${nf(Z.length)} zonas en ${nf(new Set(Z.map(z=>z.municipio)).size)} municipios${act?`; ${nf(ns)} secciones del seccionado de 2026 en zona`:''}.</caption>
 <thead><tr><th scope="col">Código</th><th scope="col">Municipio</th><th scope="col">Zona</th><th scope="col">Delimitación en la fuente</th><th scope="col" class="r">Secciones</th><th scope="col">Paso a secciones</th><th scope="col">Control de población</th><th scope="col" class="r">Población del área de la Estrategia, Padrón 2016</th></tr></thead>
 <tbody>${Z.map(fila).join('')}</tbody></table></div>
 <ul class="meta">${A.planes.map(p=>`<li><b>${esc(p.municipio_nombre)}.</b> ${p.plan?(p.url?`<a href="${esc(p.url)}" rel="noopener" target="_blank">${esc(p.plan)}</a>`:esc(p.plan))+'. ':''}${esc(p.nota)}</li>`).join('')}</ul>
 <p class="meta">La última columna es la población del área estadística con la que la Estrategia identificó cada zona (Padrón a 1 de enero de 2016, anexo I del documento aprobado en 2018): secciones contiguas que, según la propia Estrategia, abarcan más que la zona. No se dibuja ni se agrega. Fuente: ${esc(D.procedencia.fuentes.join('; '))}. Consultado el ${esc(eraFecha(D.procedencia.consulta))}.</p>`;
}
