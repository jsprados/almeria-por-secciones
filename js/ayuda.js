// Almería por secciones · js/ayuda.js
// P14: ayuda «?» donde aparece cada término. El glosario único está en datos/glosario.json; de él salen el apartado
// «Glosario» de Método y el texto de cada botón «?» (junto al indicador del mapa y de la Ficha, a cada sello de fuente
// y a cada estado de la leyenda). Los términos de nivel territorial toman nombre y definición de datos/unidades.json.
// El botón es un disclosure: aria-expanded, la ayuda se abre como diálogo no modal que recibe el foco, Escape la cierra
// y devuelve el foco al botón. Funciona con el teclado (Intro o espacio) y el lector de pantalla lee título y definición.
let GLO=null,GLOP=null;
const cargaG=()=>GLOP??=fetch('datos/glosario.json').then(r=>{if(!r.ok)throw new Error('datos/glosario.json '+r.status);return r.json()}).then(j=>{
 j.por=Object.fromEntries(j.terminos.map(t=>[t.id,t]));j.re=j.reglas.map(x=>[new RegExp(x.re),x.g]);GLO=j;return j});
// q: «i:clave» indicador; «g:id» término; «f:grupo[:origen]» sello de fuente (origen: propio o suma)
const AY=(q,nombre)=>`<button type="button" class="ayu" data-ayu="${esc(q)}" aria-label="Qué significa: ${esc(nombre)}" aria-expanded="false">?</button>`;
// texto de un elemento sin sus botones «?» (títulos y celdas que se copian, se exportan o se dibujan en una imagen)
const sinAy=(e,inner)=>{if(!e)return '';if(!e.querySelector('.ayu'))return inner?(e.innerText??e.textContent):e.textContent;const c=e.cloneNode(true);c.querySelectorAll('.ayu').forEach(b=>b.remove());return c.textContent};
// plantillas del término: {propios} y {base}, como las escribía Método
const gTxt=s=>String(s).replace('{propios}',()=>listaC(propios('adrh').map(cto),'o')).replace('{base}',()=>nf(BASE));
const gNiv=l=>LV[l]?{t:LV[l].nombre,c:fuenteT(l,LV[l].definicion||'')}:null;
const gTerm=id=>{const t=GLO.por[id];if(!t)return null;if(t.nivel)return {...gNiv(t.nivel),id};return {id,t:t.t,c:gTxt(t.c),d:gTxt(t.d||t.c)}};
const gInd=k=>{for(const [r,g] of GLO.re)if(r.test(k))return g;return []};
// lo que dice cada ayuda: título, una o dos frases y a qué entrada de Método lleva
function ayuTexto(q){const [tp,a,b]=q.split(':');
 if(tp==='i'){const I=IND[a];if(!I)return null;const g=gInd(a),t=g.length?gTerm(g[0]):null,v=g.length>1?gTerm(g[1]):null;
  return {ind:true,t:I.t,u:I.u,c:t?t.c:'',ir:t?t.id:null,irT:t?t.t:null,tam:v?v.t:null,tamId:v?v.id:null}}
 if(tp==='f'){const id=GLO.sellos[a],t=id?gTerm(id):null;if(!t)return null;const o=b==='propio'?gTerm('agregado_propio'):b==='suma'?gTerm('suma_secciones'):null;
  return {t:t.t,c:t.c,ir:t.id,irT:t.t,tam:o?o.t:null,tamId:o?o.id:null,tamC:o?o.c:null}}
 if(tp==='g'){const t=gTerm(a);return t?{t:t.t,c:t.c,ir:t.id,irT:t.t}:null}
 return null}
let ayuB=null;
function ayuCierra(foco){const p=$('ayupop');if(p)p.remove();if(ayuB){ayuB.setAttribute('aria-expanded','false');if(foco&&ayuB.isConnected)ayuB.focus()}ayuB=null}
async function ayuAbre(b){
 if(ayuB===b){ayuCierra(true);return}ayuCierra(false);ayuB=b;b.setAttribute('aria-expanded','true');
 try{await cargaG()}catch(e){if(ayuB!==b)return;GLO=null}
 if(ayuB!==b||!b.isConnected)return;
 const x=GLO?ayuTexto(b.dataset.ayu):null,p=document.createElement('div');
 p.id='ayupop';p.className='ayupop';p.setAttribute('role','dialog');p.setAttribute('aria-modal','false');p.setAttribute('aria-labelledby','ayupt');p.tabIndex=-1;
 p.innerHTML=x?`<p class="ayut" id="ayupt">${esc(x.t)}${x.u?` <span class="ayuu">(${esc(x.u)})</span>`:''}</p>${x.c?`<p>${x.ind&&x.irT?`<b>${esc(x.irT)}</b>: `:''}${esc(x.c)}</p>`:''}${x.tamC?`<p>${esc(x.tam)}: ${esc(x.tamC)}</p>`:''}<p class="ayul">${x.ir?`<button type="button" class="lnk" data-gm="${esc(x.ir)}">Más en Método: ${esc(x.irT)}</button>`:''}</p>${x.tamId&&!x.tamC?`<p class="ayul">Véase también: <button type="button" class="lnk" data-gm="${esc(x.tamId)}">${esc(x.tam)}</button></p>`:''}<button type="button" class="ayux" aria-label="Cerrar la ayuda">×</button>`
  :`<p class="ayut" id="ayupt">Ayuda no disponible</p><p>No se pudo leer el glosario (datos/glosario.json).</p><button type="button" class="ayux" aria-label="Cerrar la ayuda">×</button>`;
 b.setAttribute('aria-controls','ayupop');document.body.appendChild(p);ayuPon(p,b);p.focus()}
// debajo del botón, sin salir de la pantalla por los lados
function ayuPon(p,b){const r=b.getBoundingClientRect(),w=Math.min(340,innerWidth-16);p.style.width=w+'px';
 const izq=Math.max(8,Math.min(r.left+r.width/2-w/2,innerWidth-w-8));p.style.left=(izq+scrollX)+'px';p.style.top=(r.bottom+6+scrollY)+'px'}
async function ayuMetodo(id){ayuCierra(false);S.b='metodo';await go();const s=$('m-glosario'),t=$('g-'+id);if(s)abrirM(s,true);const d=t||s;
 if(d){d.scrollIntoView({block:'start'});(t||s.querySelector('h3 button.mpl')||s.querySelector('h3'))?.focus({preventScroll:true})}}
document.addEventListener('click',e=>{const b=e.target.closest('button.ayu');if(b){e.preventDefault();e.stopPropagation();ayuAbre(b);return}
 const p=$('ayupop');if(!p)return;const m=e.target.closest('#ayupop button[data-gm]');if(m){ayuMetodo(m.dataset.gm);return}
 if(e.target.closest('#ayupop .ayux')){ayuCierra(true);return}if(!e.target.closest('#ayupop'))ayuCierra(false)},true);
document.addEventListener('keydown',e=>{const p=$('ayupop');if(!p)return;if(e.key==='Escape'){e.preventDefault();ayuCierra(true);return}
 // el diálogo no atrapa el foco: con el tabulador, al salir por delante o por detrás, se cierra y el foco vuelve al botón «?»
 if(e.key==='Tab'&&p.contains(document.activeElement)){const fs=[...p.querySelectorAll('button')],ult=fs[fs.length-1];
  if((!e.shiftKey&&document.activeElement===ult)||(e.shiftKey&&(document.activeElement===p||document.activeElement===fs[0]))){e.preventDefault();ayuCierra(true)}}});
// al salir del diálogo con el tabulador, se cierra; un nuevo pintado de la vista que quita el botón también lo cierra
document.addEventListener('focusin',e=>{const p=$('ayupop');if(p&&!p.contains(e.target)&&e.target!==ayuB)ayuCierra(false)});
addEventListener('resize',()=>{if($('ayupop'))ayuCierra(false)});
new MutationObserver(()=>{if(ayuB&&!ayuB.isConnected)ayuCierra(false)}).observe(document.body,{childList:true,subtree:true});
// Método: el apartado Glosario, desde el mismo fichero
function glosarioM(){if(!GLO)return '<p>No se pudo leer el glosario (datos/glosario.json).</p>';const fila=(id,t,d)=>`<dt id="g-${esc(id)}" tabindex="-1">${esc(t)}</dt><dd>${esc(d)}</dd>`,h=[];
 for(const x of GLO.terminos){
  if(x.nivel){if(LV[x.nivel]&&LV[x.nivel].definicion)h.push(fila(x.id,LV[x.nivel].nombre,fuenteT(x.nivel,LV[x.nivel].definicion)));continue}
  if(x.niveles){for(const [l,t,d] of ALL.filter(l=>LV[l].esq!==ESQR&&LV[l].definicion&&!GLO.por[l]).map(l=>[l,LV[l].nombre,fuenteT(l,LV[l].definicion)]).sort((a,b)=>a[1].localeCompare(b[1],'es')))h.push(fila(l,t,d));continue}
  h.push(fila(x.id,x.t,gTxt(x.d||x.c)))}
 return `<dl>${h.join('')}</dl>`}
// cota de la leyenda: del INE o tope del IECA, según la fuente del indicador
const AYC=()=>ORG()==='IECA'?AY('g:tope_ieca','Tope del IECA'):AY('g:cota','Cota');
