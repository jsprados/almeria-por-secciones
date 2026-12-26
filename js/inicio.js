// ATLAS ALMERÍA · js/inicio.js
// P12 (plan 18-12): portada «Empieza aquí», antes de la Ficha, con tres recorridos (investigar, enseñar y curiosear)
// y el índice de los grupos de bloques. Cada pregunta y cada actividad es un enlace a una vista concreta (b-i-l-c-y):
// el año es el último que la página tiene para ese indicador y ese ámbito, así que el enlace no se queda sin dato.
// Las preguntas describen áreas, no personas.
// Script clásico: lo carga js/carga.js después de barra.js (GRUPOS, bloquesDe) y metodo.js (abrirM).
// P19 (plan 18-12): recorridos guiados. Cada paso es una vista enlazada (b-i-l-c-y y sufijos) con su frase de lectura,
// que da el año y la tabla. Las cifras se comprobaron con los ficheros de la versión v 1797647731-c6fe y el banco las vuelve
// a comprobar en cada versión (pruebas/navegador/recorridos.mjs): si un dato cambia, el control falla.
// Las frases describen áreas, no personas, y no atribuyen causas.
const INI_REC=[
 {t:"Renta y desigualdad, del Poniente a la capital",d:"Siete pasos que bajan de la comarca a la sección y pasan de la renta media a su reparto dentro de cada unidad.",p:[
  ["Las siete comarcas","renta-rnp-comarca-C06-2024",
   "En 2024, la renta neta media por persona del Poniente Almeriense es de 11.343 €, la más baja de las siete comarcas; la de la comarca de Almería es de 13.347 € y la de la provincia, de 12.244 € (ADRH, tabla 30842; comarca y provincia son agregados propios, media de los municipios ponderada por la población del mismo año)."],
  ["Los municipios del Poniente","renta-rnp-municipio-04902-2024~r=comarca.0",
   "Dentro del Poniente, en 2024, la renta neta media por persona va de 9.650 € en La Mojonera a 13.865 € en Enix; El Ejido, con 10.994 €, ocupa el puesto 86 de los 102 municipios de la provincia con valor publicado (tabla 30842)."],
  ["Las secciones del Poniente","renta-rnp-seccion-0490201046-2024~r=comarca.0",
   "Las 150 secciones del Poniente tienen valor publicado en 2024. La más alta y la más baja están en el mismo municipio: El Ejido 01-046, con 19.845 €, y El Ejido 01-011, con 7.464 €, una razón de 2,7 entre ambas (tabla 30842)."],
  ["La desigualdad dentro de cada municipio","desig-gini-municipio-04902-2024",
   "El índice de Gini de 2024 de los municipios del Poniente va de 26,2 (La Mojonera) a 32,5 (Roquetas de Mar), todos por debajo del de Almería, 33,5, el quinto más alto de los 102 municipios con valor (tabla 37680). El Gini no se agrega: la comarca no tiene valor propio."],
  ["Los distritos de la capital","renta-rnp-distrito-0401302-2024~r=municipio.0",
   "Los ocho distritos censales de Almería van en 2024 de 8.750 € (distrito 03) a 21.615 € (distrito 02), que es además el primero de los 142 distritos de la provincia con valor publicado (tabla 30842)."],
  ["Las secciones de la capital","renta-rnp-seccion-0401307033-2024~r=municipio.0",
   "Las secciones de Almería van en 2024 de 25.901 € (Almería 07-033, la más alta de la provincia) a 5.850 € (Almería 06-021), una razón de 4,4. Otras cuatro secciones tienen cota inferior del INE (≤ 5.828 €): se dibujan con trama en la clase más baja y no entran en los tramos (tabla 30842)."],
  ["La desigualdad dentro de las secciones","desig-gini-seccion-0401301001-2024~r=municipio.0",
   "En 2024, 116 de las 135 secciones de Almería tienen un índice de Gini menor que el del municipio en su conjunto (33,5); el más alto es el de Almería 01-001, con 35,4 (tabla 37680)."]]},
 {t:"Envejecimiento de los municipios del interior",d:"Seis pasos. Supuesto: «interior» son las cuatro comarcas sin municipios costeros (Alpujarra Almeriense, Filabres-Tabernas, Los Vélez y Valle del Almanzora).",p:[
  ["Las comarcas","poblacion-cm65-comarca-C05-2026",
   "A 1 de enero de 2026, las cuatro comarcas del interior tienen entre un 25,8 % (Valle del Almanzora) y un 26,6 % (Los Vélez) de población de 65 y más años, frente al 16,7 % de la provincia y el 12,4 % del Poniente (Censo Anual de Población, tabla 69109; las comarcas son agregados propios, suma de recuentos)."],
  ["El índice de envejecimiento","poblacion-cenv-comarca-C02-2026",
   "En esas cuatro comarcas hay en 2026 entre 227,1 y 242,3 personas de 65 y más años por cada 100 menores de 15; en la provincia, 109,4, y en el Poniente, 74,9 (tabla 69109)."],
  ["Los municipios de la provincia","poblacion-cm65-municipio-04019-2026",
   "En 2026 Bacares encabeza los 103 municipios, con un 46,4 % de 65 y más años. De los 39 municipios con un 30 % o más, 35 están en las cuatro comarcas del interior y 4 en el Levante (tabla 69109)."],
  ["Diferencias dentro de una comarca","poblacion-cm65-municipio-04044-2026~r=comarca.0",
   "El interior no es uniforme: dentro del Valle del Almanzora, en 2026, el porcentaje va del 16,6 % de Fines, por debajo del provincial, al 46,4 % de Bacares (tabla 69109)."],
  ["La edad media","poblacion-edad-municipio-04097-2024",
   "En 2024 la edad media más alta es la de Velefique, 59,7 años, seguida de Partaloa, 59,0; la de la provincia es 41,0 y la más baja, la de Vícar, 36,8 (ADRH, tabla 30850)."],
  ["Tres fuentes, tres series","poblacion-cm65-municipio-04019-2024",
   "Para 2024 la página tiene dos fuentes del porcentaje de 65 y más años: el Atlas de renta da a Bacares un 40,4 % (tabla 30850) y el Censo Anual, un 43,5 % (tabla 69109). El Padrón continuo llega hasta 2022 (tabla 0401). La evolución las dibuja como líneas separadas: Padrón, del 29,8 % en 2011 al 43,8 % en 2022; Atlas, del 35,5 % en 2015 al 40,4 % en 2024; Censo, del 39,8 % en 2021 al 46,4 % en 2026. Con unos 200 habitantes, cada persona mueve el porcentaje casi medio punto."]]},
 {t:"Alquiler y vivienda turística en la costa",d:"Seis pasos que ponen juntos dos indicadores de fuentes distintas, primero por separado y luego en un mismo municipio.",p:[
  ["Densidad de viviendas turísticas","vtur-vtd-municipio-04100-vt202605",
   "En mayo de 2026 Vera tiene 20,18 viviendas turísticas por km², la densidad más alta de la provincia, seguida de Garrucha (18,11), Roquetas de Mar (17,36) y Mojácar (14,44); la provincia, 0,81. En la evolución, Vera pasa de 15,36 en agosto de 2020 a 21,70 en agosto de 2024 (INE, estadística experimental de viviendas turísticas, tabla 39363; la densidad es un derivado, viviendas entre superficie)."],
  ["Peso de la vivienda turística por sección","vtur-vtp-seccion-0406603001-vt202605",
   "En mayo de 2026 las proporciones más altas de viviendas turísticas sobre el total de viviendas están en Níjar 03-001 (16,08 %), Níjar 02-001 (13,01 %) y Mojácar 01-002 (11,62 %). Tienen valor 455 de las 462 secciones; 7 están ocultas por secreto estadístico (tabla 5, seccionado de 2024)."],
  ["El alquiler por municipio","alquiler-alqc_m2-municipio-04064-2024",
   "En 2024 la renta mensual mediana del alquiler de vivienda colectiva es más alta en Mojácar, 7,33 €/m², seguida de Almería, 6,77; la provincia, 5,94. Solo 36 de los 103 municipios tienen valor: 31 están ocultos, por tener menos de 10 inmuebles, y 36 no tienen ninguno (Ministerio de Vivienda y Agenda Urbana, SERPAVI)."],
  ["El alquiler por sección","alquiler-alqc_m2-seccion-0401307049-2024",
   "Por sección, en 2024, los valores más altos están en el distrito 07 de Almería: Almería 07-038, 10,16 €/m² (con solo 11 inmuebles), y Almería 07-049, 10,07. Tienen valor 306 de las 463 secciones del seccionado de 2021, con el que casa el dato (SERPAVI)."],
  ["Mojácar: vivienda turística por sección","vtur-vtp-seccion-0406401002-vt202605~r=municipio.0",
   "En Mojácar, la sección 01-002 tiene en mayo de 2026 un 11,62 % de viviendas turísticas, el doble que la 01-001, con un 5,69 % (tabla 5)."],
  ["Mojácar: alquiler por sección","alquiler-alqc_m2-seccion-0406401002-2024~r=municipio.0",
   "La misma sección 01-002 tiene en 2024 el alquiler colectivo mediano más alto del municipio, 7,61 €/m² (207 inmuebles), frente a 4,12 en la 01-001 (19 inmuebles). Son fuentes y años distintos (tabla 5, 2026; SERPAVI, 2024) y el contorno de las dos secciones es el mismo en los seccionados de 2021 y 2024; la página los muestra juntos, sin relación causal."]]}
];
const INI_SEC='0401301001';
// el enlace de una vista; null si el indicador no tiene años en el ámbito de la unidad (no se ofrece)
function iniVista(b,i,c){const u=U[c],I=IND[i];if(!u||!I||!BLK.some(x=>x.k===b&&(!x.ind||x.ind.includes(i))))return null;
 const ys=yearsFor(I,u.l);if(!ys.length)return null;return `#${b}-${i}-${u.l}-${c}-${ys[ys.length-1]}`}
// la cita sale de los metadatos de la propia página (JSON-LD de index.html), para que no haya dos versiones que mantener
function iniCita(){let d={};try{d=JSON.parse(document.querySelector('script[type="application/ld+json"]').textContent)}catch(e){}
 const nmA=(d.creator?.name||'').trim().split(/\s+/),a=nmA.length>1?`${nmA[nmA.length-1]}, ${nmA.slice(0,-1).map(x=>x[0]+'.').join(' ')}`:nmA.join(''),v=d.version?` (versión ${d.version})`:'',y=(d.dateModified||'').slice(0,4),doi=d.identifier||'';
 return {txt:`${a}${y?` (${y})`:''}. ${d.name||'ATLAS ALMERÍA: Estadísticas interactivas por sección censal'}${v} [conjunto de datos y aplicación web]. Zenodo.${doi?' '+doi:''}`,doi}}
// P19: el enlace de un paso de recorrido; null si la vista ya no existe (bloque, indicador, unidad o año), y el paso no se ofrece
function iniPaso(h){const p=h.split('~')[0].split('-');if(p.length!==5)return null;const [b,i,,c,y]=p,u=U[c],I=IND[i];
 if(!u||!I||!BLK.some(x=>x.k===b&&(!x.ind||x.ind.includes(i))))return null;return yearsFor(I,u.l).map(String).includes(y)?'#'+h:null}
// P19: la caja de recorridos guiados; cada recorrido, plegado, con sus pasos numerados (enlace y frase)
function iniRecorridos(R,tit,meta){const rs=R.map(r=>({...r,p:r.p.filter(x=>x[1])})).filter(r=>r.p.length);if(!rs.length)return '';
 return `<section class="box recg" aria-labelledby="ini-rg"><h3 id="ini-rg">${esc(tit)}</h3><p class="meta">${esc(meta)}</p>
 ${rs.map((r,n)=>`<details${n?'':' open'}><summary>${esc(r.t)}</summary><p class="meta">${esc(r.d)}</p><ol>${r.p.map(([t,h,f])=>`<li><a href="${esc(h)}">${esc(t)}</a>. ${esc(f)}</li>`).join('')}</ol></details>`).join('')}
 </section>`}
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
 const rec=INI_REC.map(r=>({t:r.t,d:r.d,p:r.p.map(([t,h,f])=>[t,iniPaso(h),f])}));
 const ci=iniCita(),gr=GRUPOS.map(G=>[G,bloquesDe(G)]).filter(([,bs])=>bs.length);
 const ext=(h,t)=>`<a href="${esc(h)}" target="_blank" rel="noopener">${esc(t)}<span class="sr">${EN()?' (opens in a new window)':' (se abre en una ventana nueva)'}</span></a>`;
 // P17: en inglés, los mismos enlaces con los textos de INI_EN (js/idioma.js)
 if(EN()){const qE=q.map(([,h,n])=>[INI_EN.q[n],h]),aE=act.map(([,h,,n])=>[INI_EN.act[n][0],h,INI_EN.act[n][1]]);const rE=INI_REC_EN.map((r,k)=>({t:r.t,d:r.d,p:r.p.map(([t,f],j)=>[t,rec[k].p[j][1],f])}));$('view').innerHTML=inicioEN(qE,aE,gr,ext,iniRecorridos(rE,'Guided tours','Three tours of six or seven steps; each step opens a linked view and a sentence on what it shows, with its year and table.'))}else
 $('view').innerHTML=`<div class="inicio">
 <div class="box"><h2>Empieza aquí</h2><p>Este atlas reúne estadísticas oficiales por sección censal, la unidad más fina que publica el INE, y las lleva hasta el municipio, la comarca y la provincia. Elige una unidad en la barra de arriba y un grupo de bloques, o sigue uno de estos tres recorridos. Los datos describen áreas, no a las personas que viven en ellas.</p></div>
 <div class="rec">
 <section class="box" aria-labelledby="ini-inv"><h3 id="ini-inv">Investigar</h3><p class="meta">Fuentes, descarga y cita.</p><ul>
  <li><button type="button" class="lnk" data-m="m-fuentes">Fuentes y niveles</button>: qué tablas del INE, del IECA y de los resultados electorales usa la página, y con qué seccionado se casa cada año.</li>
  <li><button type="button" class="lnk" data-m="m-tabla">Tabla de fuentes</button>: de dónde sale cada indicador y cómo se agrega.</li>
  <li><button type="button" class="lnk" data-m="m-secreto">Secreto estadístico</button> y <button type="button" class="lnk" data-m="m-agregados">agregados propios</button>: qué valores no se publican y cómo se calculan comarca y provincia.</li>
  <li>Descarga: ${ext('https://github.com/jsprados/atlasalmeria.es/tree/main/datos','los ficheros de datos en el repositorio')}; cada uno declara su tabla de origen, sus años y su fecha de consulta.</li>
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
 ${iniRecorridos(rec,'Recorridos guiados','Tres recorridos de seis o siete pasos; cada paso abre una vista enlazada y una frase sobre lo que muestra, con su año y su tabla.')}
 <nav class="box" aria-labelledby="ini-blq"><h3 id="ini-blq" style="margin:0">Todos los bloques</h3><ul class="grpl">${gr.map(([G,bs])=>`<li><b>${esc(G.t)}</b>: ${bs.map(b=>`<button type="button" class="lnk" data-b="${b.k}">${esc(b.t)}</button>`).join(', ')}</li>`).join('')}</ul></nav>
 </div>`;
 $('view').querySelectorAll('button[data-b]').forEach(x=>x.onclick=()=>{abrirB(x.dataset.b);arriba()});
 // H20 (Auditoría 6): un enlace hace lo mismo que esos botones: la vista se abre por su principio y el foco va a su pestaña. El enlace pulsado
 // desaparece, así que la vista quedaba a la altura en la que estaba y el foco, en nada
 const alBloque=()=>{arriba();$('tabs').querySelector('[aria-selected=true]')?.focus({preventScroll:true})};
 $('view').querySelectorAll('a[href^="#"]').forEach(x=>x.onclick=e=>{if(!(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey))addEventListener('hashchange',alBloque,{once:true})});
 $('view').querySelectorAll('button[data-m]').forEach(x=>x.onclick=async()=>{const id=x.dataset.m;S.b='metodo';await go();const t=$(id);if(t){abrirM(t,true);t.scrollIntoView({block:'start'});(t.querySelector('h3 button.mpl')||t.querySelector('h3'))?.focus({preventScroll:true})}});
}
