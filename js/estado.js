// ATLAS ALMERÍA · js/estado.js
// Foco, estado de la dirección (enrutado), cambio de tema y arranque.
// Script clásico: lo carga js/carga.js, en orden, cuando ya están M (manifiesto) y UJ (unidades).
// ---------- foco (D5): tras cada repintado vuelve al control equivalente
function foco(){const a=document.activeElement;if(!a||a===document.body)return null;if(a.id)return {id:a.id};const g=a.parentElement?.closest('[id]');if(!g)return null;
 if(a.dataset.k!=null)return {g:g.id,k:a.dataset.k};if(a.dataset.c!=null)return {g:g.id,c:a.dataset.c};if(a.dataset.b!=null)return {g:`tabs`,k:a.dataset.b};return null}
function reFoco(f){if(!f)return;const q=f.id?$(f.id):$(f.g)?.querySelector(f.k!=null?`[data-k="${CSS.escape(f.k)}"]`:`[data-c="${CSS.escape(f.c)}"]`);const el=q||document.querySelector(`#tabs [aria-selected=true]`);if(el&&document.activeElement!==el)el.focus({preventScroll:true})}
// ---------- enrutado
// M05: la dirección también guarda el ámbito del ranking y la población mínima (~r=ámbito.mínimo), además de los tramos (~t=); las direcciones antiguas siguen valiendo
const rkSuf=()=>(S.a&&S.a!==RAIZ)||PMIN?`~r=${S.a||RAIZ}.${PMIN||0}`:'';
// M15: unidad de comparación libre de la Evolución, en el sufijo ~v=código
const cvSuf=()=>CMPV&&U[CMPV]&&CMPV!==S.c?`~v=${CMPV}`:'';
function cvLee(sufs){const v=sufs.find(x=>x.startsWith('v='));CMPV=v&&U[v.slice(2)]?v.slice(2):null}
const H=()=>[S.b,S.i,S.l,S.c,S.y].join('-')+tmSuf()+rkSuf()+cvSuf()+langSuf();
// HV: la última dirección que la página ha leído o escrito. Si la del navegador es otra, hay un cambio por atender y lo pinta hashchange:
// mientras tanto no se sobrescribe. Con la portada a la vista (js/portada.js) la dirección se queda sin vista
let HV=location.hash;
const marcaH=()=>{try{if(enPortada()||location.hash!==HV)return;if(HV.slice(1)!==H())history.replaceState(null,'','#'+H())}catch(e){}HV=location.hash;if(uQ()&&uQ()!==S.c)uSuelta()};
function rkLee(sufs){S.a=RAIZ;PMIN=0;const r=sufs.find(x=>x.startsWith('r='));if(!r)return;const m=/^r=([a-z]+)\.(\d+)$/.exec(r);if(!m)return;if(LV[m[1]])S.a=m[1];if([0,BASE,2*BASE,10*BASE,25,50,250].includes(+m[2]))PMIN=+m[2]}
// H08 (Auditoría 6): título de la vista, de lo particular a lo general: indicador y periodo (o pestaña), unidad y nombre del atlas
const tituloVista=()=>{const B=BLK.find(b=>b.k===S.b),u=['inicio','buscar','zona','metodo'].includes(S.b)?'':nm(S.c)+' · ';return `${B.ind?`${ind().t}, ${perC(S.y)}`:tB(B)} · ${u}ATLAS ALMERÍA`};
let GEN=0;
// D1 c): el estado se normaliza antes de pintar; devuelve los avisos para #wl
function norm(){
 const av=[];if(!BLK.some(b=>b.k===S.b))S.b='ficha';
 const B=BLK.find(b=>b.k===S.b);if(!U[S.c])S.c=RC;S.l=U[S.c].l;S.fb=null;
 if(B.ind){
  if(!B.ind.includes(S.i)){const o=IND[S.i];S.i=B.ind[0];if(o)av.push(`${o.t} no pertenece al bloque ${B.t}: se muestra ${IND[S.i].t}.`)}
  const I=ind();
  if(levOff(I,S.l)){S.fb=sustituto(I,S.c);const pv=S.l===RAIZ;av.push(`${pv?nm(S.c):LVN[S.l]+' '+nm(S.c)}: sin dato ${deX(sujeto(S.i)[0])}. ${levOff(I,S.l)}`+(S.fb.lv?` El mapa y el ranking muestran ${S.fb.codes.length===1?`${pv?art(S.fb.lv):'su'} ${art(S.fb.lv)==='la'?'única':'único'} ${min(LV[S.fb.lv].nombre)}`:`${pv?(FEM.includes(S.fb.lv)?'las':'los'):'sus'} ${S.fb.codes.length} ${PL[S.fb.lv]}`}${pv?` de ${art(RAIZ)} ${cto(RAIZ)}`:''}.`:` Ningún ámbito inferior tiene dato.`))}
  const lv=effLv();if(lv){const ys=yearsFor(I,lv);if(ys.length&&!ys.includes(S.y)){const o=S.y;S.y=ys.includes(UA)?UA:ys[ys.length-1];av.push(`${I.t} no tiene dato de ${perC(o)} en este ámbito: se muestra ${perC(S.y)}.`)}}
 }
 return av}
// H11 (Auditoría 6): devuelve el aviso de lo que la dirección pide y no existe (una sección suprimida, un indicador mal escrito); antes se
// abría otra vista sin decir nada
function fromHash(){const h=location.hash.slice(1);if(!h)return '';const [h0,...sufs]=h.split('~'),p=h0.split('-');if(p.length!==5)return `El enlace «#${h0.slice(0,60)}» no corresponde a ninguna vista del atlas.`;
 tmLee(sufs.find(x=>x.startsWith('t=')),p[1]);rkLee(sufs);cvLee(sufs);langLee(sufs);const b=VIEJO[p[0]]||p[0];
 const no=[!BLK.some(x=>x.k===b)&&`el bloque «${p[0]}»`,!IND[p[1]]&&`el indicador «${p[1]}»`,!U[p[3]]&&`la unidad «${p[3]}»`].filter(Boolean);
 if(no.length)return `El enlace pide ${no.join(' y ')}, que no ${no.length>1?'existen':'existe'} en esta versión del atlas${!U[p[3]]&&/^\d{10}$/.test(p[3])?' (los códigos de las secciones cambian con el seccionado de cada año)':''}.`;
 S.b=b;S.i=p[1];S.l=U[p[3]].l;S.c=p[3];const n=+p[4];S.y=n?String(n):PER[p[4]]?p[4]:UA;return ''}
async function go(aviso){
 if(GEN&&enPortada())return; // detrás de la portada se pinta una sola vez, al cargar; al entrar se repinta, ya con medidas
 const f=foco(),g=++GEN,av=norm();if(aviso)av.unshift(aviso);
 const B=BLK.find(b=>b.k===S.b);tabs();head();bar();$('wl').textContent=av.join(' ');$('status').textContent='';
 marcaH();if(!enPortada())titula(tituloVista());
 document.documentElement.classList.remove('cargando'); // H07: la cabecera ya tiene su alto
 reFoco(f);
 $('view').classList.remove('espera'); // la pone bloque() mientras espera los datos; si se cambia de vista entre medias, no se queda puesta
 try{if(S.b==='inicio')await inicio();else if(S.b==='ficha')await ficha();else if(S.b==='buscar')await buscar();else if(S.b==='zona')await zona();else if(S.b==='metodo')await metodo();else await bloque(B)}
 catch(e){if(g===GEN)$('status').textContent='No se pudo cargar ('+e.message+').'}
 if(g===GEN)reFoco(f);
}
window.addEventListener('hashchange',()=>{if(enPortada()){HV='';return}if(!Object.keys(U).length||location.hash===HV)return;HV=location.hash;const av=HV.slice(1)!==H()?fromHash():'';go(av&&`${av} Se muestra la última vista.`)});
// los colores que se calculan al pintar (mapa, tramas, gráficos) se vuelven a calcular si cambia el tema
const reTema=()=>{if(Object.keys(U).length)go()};
try{matchMedia('(prefers-color-scheme: dark)').addEventListener('change',reTema)}catch(e){}
new MutationObserver(reTema).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
// ?u=<código> sin vista (index.html): la Ficha de esa unidad, con su descripción para los buscadores. Un código que no existe
// deja la Ficha de la provincia, quita ?u= y lo dice
function deU(u){S.b='ficha';if(!U[u]){uSuelta();return `La dirección pide la unidad «${u}», que no existe en esta versión del atlas${/^\d{10}$/.test(u)?' (los códigos de las secciones cambian con el seccionado de cada año)':''}.`}
 S.c=u;S.l=U[u].l;const d=document.querySelector('meta[name=description]'),n=nm(u);
 if(d)d.content=LANG==='en'?`${n}: ATLAS ALMERÍA profile with population, household income, inequality and other official indicators, compared with the units that contain it.`
  :`${n}: ficha de ATLAS ALMERÍA con población, renta de los hogares, desigualdad y demás indicadores oficiales, comparada con las unidades que la contienen.`;return ''}
// P12: sin dirección se ve la portada (js/portada.js), que lleva a «Empieza aquí» con la provincia y el último año; con una dirección que no se puede leer (unidad que ya no existe), la Ficha
// T01: unidades.json ya lo leyó carga.js (UJ); comprobaciones.json solo lo usa Método y se pide al abrirlo
Promise.all([loadF('pob'),loadF('den'),loadF('cpob')]).then(()=>{U=UJ.unidades;UP=UJ.procedencia||{};
 indexar();indexQ();PORTADA.vista([S.b,S.i,S.l,S.c,S.y].join('-'));HV=location.hash;if(HV.length>1)S.b='ficha';let av=fromHash();if(!av&&HV.length<2&&uQ())av=deU(uQ());go(av&&`${av} Se muestra la Ficha de ${art(RAIZ)} ${cto(RAIZ)}.`)}).catch(e=>{$(`status`).textContent=`No se pudo cargar (`+e.message+').'});
