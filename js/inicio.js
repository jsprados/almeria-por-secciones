// Almería por secciones · js/inicio.js
// P12 (plan 18-12): portada «Empieza aquí», antes de la Ficha, con tres recorridos (investigar, enseñar y curiosear)
// y el índice de los grupos de bloques. Cada pregunta y cada actividad es un enlace a una vista concreta (b-i-l-c-y):
// el año es el último que la página tiene para ese indicador y ese ámbito, así que el enlace no se queda sin dato.
// Las preguntas describen áreas, no personas.
// Script clásico: lo carga js/carga.js después de barra.js (GRUPOS, bloquesDe) y metodo.js (abrirM).
const INI_SEC='0401301001';
// el enlace de una vista; null si el indicador no tiene años en el ámbito de la unidad (no se ofrece)
function iniVista(b,i,c){const u=U[c],I=IND[i];if(!u||!I||!BLK.some(x=>x.k===b&&(!x.ind||x.ind.includes(i))))return null;
 const ys=yearsFor(I,u.l);if(!ys.length)return null;return `#${b}-${i}-${u.l}-${c}-${ys[ys.length-1]}`}
// la cita sale de los metadatos de la propia página (JSON-LD de index.html), para que no haya dos versiones que mantener
function iniCita(){let d={};try{d=JSON.parse(document.querySelector('script[type="application/ld+json"]').textContent)}catch(e){}
 const nmA=(d.creator?.name||'').trim().split(/\s+/),a=nmA.length>1?`${nmA[nmA.length-1]}, ${nmA.slice(0,-1).map(x=>x[0]+'.').join(' ')}`:nmA.join(''),v=d.version?` (versión ${d.version})`:'',y=(d.dateModified||'').slice(0,4),doi=d.identifier||'';
 return {txt:`${a}${y?` (${y})`:''}. ${d.name||'Almería por secciones'}${v} [conjunto de datos y aplicación web]. Zenodo.${doi?' '+doi:''}`,doi}}
async function inicio(){
 const q=[
  ['¿Qué secciones tienen mayor porcentaje de población de 65 y más años?','poblacion','cm65'],
  ['¿En qué secciones es más alta la renta neta media por persona?','renta','rnp'],
  ['¿En qué secciones es más alta la tasa de desempleo registrado?','empleo','ides'],
  ['¿En qué secciones pesan más las viviendas turísticas sobre el total de viviendas?','vtur','vtp']
 ].map(([t,b,i],n)=>[t,iniVista(b,i,INI_SEC),n]).filter(x=>x[1]);
 const act=[
  ['Leer una ficha','ficha','rnp','04013','Los datos titulares de Almería capital frente a la provincia: en qué indicadores se separa más y de qué tabla sale cada uno.'],
  ['Situar una unidad en un ranking','renta','rnp','04013','La renta neta media por persona de los municipios: el puesto de cada uno en la provincia y, cambiando el ámbito del ranking, en su comarca.'],
  ['Seguir una serie','poblacion','pob','04013','La población de un municipio año a año, comparada con la de las unidades que lo contienen.'],
  ['Comparar escalas','renta','rnp','0401301','La misma renta por distrito censal: cuánto cambia el mapa al bajar del municipio al distrito y, desde la barra, a la sección.']
 ].map(([t,b,i,c,d],n)=>[t,iniVista(b,i,c),d,n]).filter(x=>x[1]);
 const ci=iniCita(),gr=GRUPOS.map(G=>[G,bloquesDe(G)]).filter(([,bs])=>bs.length);
 const ext=(h,t)=>`<a href="${esc(h)}" target="_blank" rel="noopener">${esc(t)}<span class="sr">${EN()?' (opens in a new window)':' (se abre en una ventana nueva)'}</span></a>`;
 // P17: en inglés, los mismos enlaces con los textos de INI_EN (js/idioma.js)
 if(EN()){const qE=q.map(([,h,n])=>[INI_EN.q[n],h]),aE=act.map(([,h,,n])=>[INI_EN.act[n][0],h,INI_EN.act[n][1]]);$('view').innerHTML=inicioEN(qE,aE,gr,ext)}else
 $('view').innerHTML=`<div class="inicio">
 <div class="box"><h2>Empieza aquí</h2><p>Este atlas reúne estadísticas oficiales por sección censal, la unidad más fina que publica el INE, y las lleva hasta el municipio, la comarca y la provincia. Elige una unidad en la barra de arriba y un grupo de bloques, o sigue uno de estos tres recorridos. Los datos describen áreas, no a las personas que viven en ellas.</p></div>
 <div class="rec">
 <section class="box" aria-labelledby="ini-inv"><h3 id="ini-inv">Investigar</h3><p class="meta">Fuentes, descarga y cita.</p><ul>
  <li><button type="button" class="lnk" data-m="m-fuentes">Fuentes y niveles</button>: qué tablas del INE, del IECA y de los resultados electorales usa la página, y con qué seccionado se casa cada año.</li>
  <li><button type="button" class="lnk" data-m="m-tabla">Tabla de fuentes</button>: de dónde sale cada indicador y cómo se agrega.</li>
  <li><button type="button" class="lnk" data-m="m-secreto">Secreto estadístico</button> y <button type="button" class="lnk" data-m="m-agregados">agregados propios</button>: qué valores no se publican y cómo se calculan comarca y provincia.</li>
  <li>Descarga: ${ext('https://github.com/jsprados/almeria-por-secciones/tree/main/datos','los ficheros de datos en el repositorio')}; cada uno declara su tabla de origen, sus años y su fecha de consulta.</li>
  <li>Cita:<p class="cita">${esc(ci.txt)}</p>Datos y textos con licencia CC BY-SA 4.0; código con licencia MIT.</li>
 </ul></section>
 <section class="box" aria-labelledby="ini-ens"><h3 id="ini-ens">Enseñar</h3><p class="meta">Actividades y vistas enlazadas. La dirección de cada vista guarda el bloque, el indicador, la unidad y el año: compartida, abre lo mismo en cualquier equipo.</p><ul>
  ${act.map(([t,h,d])=>`<li><a href="${esc(h)}">${esc(t)}</a>. ${esc(d)}</li>`).join('')}
  <li><button type="button" class="lnk" data-b="zona">Zona a medida</button>: elegir varias secciones y ver cómo se agrega una zona con las mismas reglas que la comarca.</li>
 </ul></section>
 <section class="box" aria-labelledby="ini-cur"><h3 id="ini-cur">Curiosear</h3><p class="meta">Cuatro preguntas; cada una abre el mapa y el ranking de las secciones de la provincia.</p><ul>
  ${q.map(([t,h])=>`<li><a href="${esc(h)}">${esc(t)}</a></li>`).join('')}
 </ul><p class="meta">El ranking deja fuera, y cuenta aparte, las secciones con valor oculto o con cota.</p></section>
 </div>
 <nav class="box" aria-labelledby="ini-blq"><h3 id="ini-blq" style="margin:0">Todos los bloques</h3><ul class="grpl">${gr.map(([G,bs])=>`<li><b>${esc(G.t)}</b>: ${bs.map(b=>`<button type="button" class="lnk" data-b="${b.k}">${esc(b.t)}</button>`).join(', ')}</li>`).join('')}</ul></nav>
 </div>`;
 $('view').querySelectorAll('button[data-b]').forEach(x=>x.onclick=()=>{abrirB(x.dataset.b);arriba()});
 $('view').querySelectorAll('button[data-m]').forEach(x=>x.onclick=async()=>{const id=x.dataset.m;S.b='metodo';await go();const t=$(id);if(t){abrirM(t,true);t.scrollIntoView({block:'start'});(t.querySelector('h3 button.mpl')||t.querySelector('h3'))?.focus({preventScroll:true})}});
}
