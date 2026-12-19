// Almería por secciones · js/compara.js
// P15 (plan 18-12): comparador de dos unidades cualesquiera en la Ficha. La unidad elegida en la barra (A) y otra de cualquier nivel (B),
// en columnas paralelas, con los indicadores titulares de la Ficha. Para cada indicador se toma el último periodo que las dos tienen
// en el mismo fichero (mismo indicador, mismo año y misma fuente). Solo se comparan valores publicados: si una de las dos tiene cota,
// oculto o no tiene dato, se dice y no se resta. Para los recuentos se da el peso de cada unidad en la provincia (y en la otra, si la
// contiene), no la diferencia. La unidad B es la misma de «Comparar con otra unidad» de la Evolución y viaja en la dirección (~v=código).
// Script clásico: lo carga js/carga.js después de js/evolucion.js (usa cmpNom y cmpEngancha) y antes de js/estado.js.
// parte en porcentaje; por debajo del 1 %, con dos decimales para que una sección pequeña no salga como 0,0 %
const cmpPc=(a,b)=>{const p=100*a/b;return `${nf(p,p<1?2:1)} %`};
const cmpEsRec=k=>k==='pob'||k==='cpob'||!!IND[k]?.parte;
// último periodo que las dos unidades tienen en el mismo fichero
function cmpPer(I,la,lb){const yb=new Set(yearsFor(I,lb)),ya=yearsFor(I,la);
 for(let i=ya.length-1;i>=0;i--){const y=ya[i];if(!yb.has(y))continue;const sa=srcFor(I,la,y),sb=srcFor(I,lb,y);if(sa&&sb&&sa.f===sb.f)return {y,s:sa}}return null}
// estado de un valor en palabras, para decir por qué no se resta
const cmpEst=r=>{const s=st(r);return s==='ci'?'cota inferior':s==='cs'?'cota superior':s==='oc'?'valor oculto por secreto estadístico':s==='nc'?'valor no calculable':s==='np'?'valor que no procede':'sin dato'};
// B contiene a A en el esquema de la raíz (sección, distrito, municipio, comarca, provincia): solo ahí la contención es entera
const cmpDentro=(a,b)=>LV[U[a].l]?.esq===ESQR&&LV[U[b].l]?.esq===ESQR&&(b===RC||parents(a).includes(b));
function cmpFila(k,A,B){const I=IND[k],la=U[A].l,lb=U[B].l,ab=`<button type="button" class="lnk" data-b="${bloqueDe(k)}" data-k="${k}">${esc(I.t)}</button>${AY('i:'+k,I.t)}`;
 const no=t=>`<tr role="row"><th scope="row" role="rowheader">${ab}</th><td colspan="5" role="cell" data-l="Diferencia o peso">${esc(t)}</td></tr>`;
 if(!okLev(I,la)&&!okLev(I,lb))return {h:no(`Sin dato en ninguno de los dos ámbitos`),n:'fuera'};
 if(!okLev(I,la)||!okLev(I,lb)){const l=okLev(I,la)?lb:la;return {h:no(`Sin dato en el ámbito ${min(LVN[l])}${I.noagg?': no se agrega':''}`),n:'fuera'}}
 const p=cmpPer(I,la,lb);if(!p)return {h:no(`Sin un periodo común en la misma fuente`),n:'fuera'};
 const {y,s}=p,ra=recF(s.f,la,A,y),rb=recF(s.f,lb,B,y),sa=st(ra),sb=st(rb);
 const ag=(lv,r)=>orig(s,lv)==='propio'&&['ok','ci','cs'].includes(st(r))?'<small class="ap">agregado propio</small>':'';
 let t='',n='comparado';
 if(sa!=='ok'||sb!=='ok'){n='sin_restar';const m=[[A,sa,ra],[B,sb,rb]].filter(x=>x[1]!=='ok').map(([c,,r])=>`${nm(c)} tiene ${cmpEst(r)}`);t=`No se compara: ${listaC(m,'y')}`}
 else if(typeof ra[0]!=='number'||typeof rb[0]!=='number'){n='sin_restar';t='Categorías: no se restan'}
 else if(cmpEsRec(k)){n='peso';const pp=[];
  if(cmpDentro(A,B)&&rb[0]>0)pp.push(`${nm(A)} es el ${cmpPc(ra[0],rb[0])} de ${nm(B)}`);else if(cmpDentro(B,A)&&ra[0]>0)pp.push(`${nm(B)} es el ${cmpPc(rb[0],ra[0])} de ${nm(A)}`);
  const sp=srcFor(I,RAIZ,y),rp=sp&&sp.f===s.f?recF(s.f,RAIZ,RC,y):null;
  // la provincia contiene a todas las unidades: si una de las dos es la provincia, el peso de la otra es su parte
  if(st(rp)==='ok'&&rp[0]>0&&!pp.length){if(A===RC||B===RC){const o=A===RC?B:A,ro=A===RC?rb:ra;pp.push(`${nm(o)} es el ${cmpPc(ro[0],rp[0])} de ${art(RAIZ)} ${cto(RAIZ)}`)}}
  if(st(rp)==='ok'&&rp[0]>0&&A!==RC&&B!==RC)pp.push(`peso en ${art(RAIZ)} ${cto(RAIZ)}: ${cmpPc(ra[0],rp[0])} y ${cmpPc(rb[0],rp[0])}`);
  t=pp.length?may(pp.join('; ')):'Recuento: sin una referencia común para dar el peso'}
 else{const d=difer(k,ra,rb);t=d.cero?'Iguales':`${d.t}`}
 return {h:`<tr role="row"><th scope="row" role="rowheader">${ab}</th><td class="r" role="cell" data-l="${esc(nm(A))}">${esc(fmt(I,ra))}${ag(la,ra)}</td><td class="r" role="cell" data-l="${esc(nm(B))}">${esc(fmt(I,rb))}${ag(lb,rb)}</td><td role="cell" data-l="Diferencia o peso">${esc(t)}</td><td class="r" role="cell" data-l="Periodo">${esc(perC(y))}</td><td class="fu" role="cell" data-l="Fuente">${(s.g===`adrh`?`Atlas`:`Censo`)+', '+esc(tablaL(s,la))+(tablaL(s,lb)!==tablaL(s,la)?' y '+esc(tablaL(s,lb)):'')+AY('f:'+s.g,s.fu||(s.g===`adrh`?`Atlas`:`Censo`))}</td></tr>`,n}}
// caja de la Ficha: control y, con una unidad elegida, la tabla paralela
async function fichaCmp(){const box=$('fcmp');if(!box||S.b!=='ficha')return;const g=GEN,A=S.c,B=CMPV&&U[CMPV]&&CMPV!==A?CMPV:null;
 const ctl=`<div class="cmpv"><label class="lbl" for="cmpq">Otra unidad, de cualquier nivel</label><div class="cmpf"><input id="cmpq" type="text" list="cmpl" autocomplete="off" spellcheck="false" value="${B?esc(cmpNom(B)):''}" aria-describedby="cmph"><button type="button" class="ch" id="cmpa">Comparar</button>${B?'<button type="button" class="ch" id="cmpx">Quitar</button>':''}</div><small id="cmph" class="meta">Por ejemplo, una sección con un municipio. Es la misma unidad que la Evolución dibuja en morado, y la dirección de la página la guarda.</small><p id="cmpe" class="err" role="alert"></p></div>`;
 if(!B){box.innerHTML=`<h2>Comparar con otra unidad</h2>${ctl}<p class="meta" id="cmps" aria-live="polite"></p>`;cmpEngancha(fichaCmp);return}
 box.innerHTML=`<h2>Comparar con ${esc(nm(B))}</h2>${ctl}<p class="meta prog" id="cmps" aria-live="polite">Cargando los datos de las dos unidades…</p>`;cmpEngancha(fichaCmp);
 await Promise.all(FICHA.map(loadInd));if(g!==GEN||S.c!==A||CMPV!==B||!$('fcmp'))return;
 const F=FICHA.map(k=>cmpFila(k,A,B)),cu=x=>F.filter(f=>f.n===x).length,nA=kpiT(U[A].l,A,nm(A)),nB=kpiT(U[B].l,B,nm(B));
 const pie=[cu('comparado')?`${cu('comparado')} con diferencia`:'',cu('peso')?`${cu('peso')} recuento con su peso`:'',cu('sin_restar')?`${cu('sin_restar')} sin restar por cota, oculto o sin dato`:'',cu('fuera')?`${cu('fuera')} sin dato en algún ámbito o sin periodo común en la misma tabla`:''].filter(Boolean);
 box.innerHTML=`<h2>Comparar con ${esc(nm(B))}</h2>${ctl}<div class="scroll" tabindex="0" role="region" aria-label="Tabla de la comparación, desplazable"><table class="ftab" id="cmpt" role="table"><caption class="meta" style="text-align:left;padding:0 0 6px">${esc(nA)} frente a ${esc(nB)}. Para cada indicador, el último periodo que las dos tienen en la misma tabla. Diferencia de ${esc(nm(A))} respecto de ${esc(nm(B))}: en puntos para porcentajes, en años para edades y en porcentaje para el resto; para la población, el peso de cada una.</caption><thead><tr role="row"><th scope="col" role="columnheader">Indicador</th><th scope="col" role="columnheader" class="r">${esc(nm(A))}</th><th scope="col" role="columnheader" class="r">${esc(nm(B))}</th><th scope="col" role="columnheader">Diferencia o peso</th><th scope="col" role="columnheader" class="r">Periodo</th><th scope="col" role="columnheader">Fuente</th></tr></thead><tbody>${F.map(f=>f.h).join('')}</tbody></table></div>
 <p class="meta" id="cmps" aria-live="polite">${esc(FICHA.length)} indicadores: ${esc(listaC(pie,'y'))}.</p>
 <p class="meta" style="margin:4px 0 0">Solo se comparan valores publicados por el INE para cada nivel o agregados propios a partir de ellos, del mismo indicador, periodo y tabla. Una cota («≤» o «≥») o un valor oculto no se resta. Dos unidades de niveles distintos se comparan como áreas: el valor de cada una describe su conjunto, no a las personas que viven en ella. ${ANUAL.includes(U[A].l)||ANUAL.includes(U[B].l)?'El contorno de una sección o un distrito puede cambiar entre seccionados: el periodo de la tabla es el que se compara.':''}</p>`;
 cmpEngancha(fichaCmp);
 box.querySelectorAll('button[data-b]').forEach(x=>x.onclick=()=>{const k=x.dataset.k,I=IND[k],ys=yearsFor(I,S.l);if(ys.length)S.y=ys[ys.length-1];abrirB(x.dataset.b,k)})}
