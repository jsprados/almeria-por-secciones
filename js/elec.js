// ATLAS ALMERÍA · js/elec.js
// P10: bloque «Elecciones». Lee las convocatorias de datos/elec/<id>.json (recuentos por unidad) y calcula al pintar los porcentajes,
// la fuerza más votada y el censo electoral, con el mismo formato que los demás ficheros (valores[nivel][código] = [[valor, estado, nota], ...]),
// para que frase, KPI, mapa, ranking y evolución se reutilicen sin cambios.
// Script clásico: lo carga js/carga.js después de metodo.js y antes de estado.js. Sin M.fuentes.elec no hace nada.
const EL=M.fuentes.elec||null;
// medidas: numerador y denominador sobre los campos del fichero de la convocatoria
// participación y abstención sobre censo; blanco y candidaturas sobre voto válido (blancos + votos a candidaturas); nulo sobre votantes
const EMED={
 epar:{t:'Participación',num:r=>r.votantes,den:r=>r.censo,dn:'censo'},
 eabs:{t:'Abstención',num:r=>r.censo-r.votantes,den:r=>r.censo,dn:'censo'},
 eblc:{t:'Voto en blanco',num:r=>r.blancos,den:r=>r.validos??(r.blancos+r.candidaturas),dn:'voto válido'},
 enul:{t:'Voto nulo',num:r=>r.nulos,den:r=>r.votantes,dn:'votantes'}
};
const ECONV=EL?EL.convocatorias.map(c=>c.id):[];
const ETIPOS=EL?[...new Set(EL.convocatorias.map(c=>c.tipo))]:[];
const ETIPON={generales:'Generales (Congreso)',autonomicas:'Autonómicas (Parlamento de Andalucía)',senado:'Generales (Senado)',municipales:'Municipales',europeas:'Europeas'};
const EFAM=EL?EL.familias:[];
// P12: tipo activo; los periodos ofrecidos se limitan a ese tipo (no se mezclan tipos de elección). Se lee de la dirección si trae una convocatoria.
const convT=t=>EL?EL.convocatorias.filter(c=>c.tipo===t).map(c=>c.id):[];
const ETFU={generales:['Ministerio del Interior','Elecciones (Ministerio del Interior)'],senado:['Ministerio del Interior','Elecciones (Ministerio del Interior)'],municipales:['Ministerio del Interior','Elecciones (Ministerio del Interior)'],europeas:['Ministerio del Interior','Elecciones (Ministerio del Interior)'],autonomicas:['SIEL','Elecciones (SIEL, Junta de Andalucía)']};
let ETIPO=EL?(()=>{const m=decodeURIComponent(location.hash).match(/[gsmea]\d{8}/g)||[];const c=EL.convocatorias.find(x=>m.includes(x.id));return c?c.tipo:ETIPOS.includes('generales')?'generales':ETIPOS[0]})():null;
// niveles con dato electoral: los que traen las convocatorias (origen ieca) y los agregados propios (suma de recuentos)
const ENIV=EL?ALL.filter(l=>LV[l].origen.elec):[];
const ES=f=>({f,anios:[],niv:ENIV,g:'elec',get tabla(){return (ETFU[ETIPO]||ETFU.generales)[0]},get fu(){return (ETFU[ETIPO]||ETFU.generales)[1]},
 get orig(){return (EL.origen_tipo||{})[ETIPO]||null},get per(){return perF(f).filter(p=>convT(ETIPO).includes(p))},get ay(){return this.per}});
if(EL){
 const DERM={epar:'votantes entre censo',eabs:'censo menos votantes, entre censo',eblc:'votos en blanco entre voto válido (blancos más votos a candidaturas)',enul:'votos nulos entre votantes'};
 const derM=k=>`${EMED[k].t}: ${DERM[k]}, por 100, calculado al pintar desde los recuentos de la fuente de cada convocatoria. Comarcas y demás agrupaciones: suma de los recuentos de sus municipios o, si parten alguno, de las secciones que componen su territorio en el seccionado de la convocatoria, y después el porcentaje.`;
 for(const k of Object.keys(EMED))IND[k]={aviso:()=>avisoElec(),t:EMED[k].t,f:pct,u:k==='eblc'?'% del voto válido':k==='enul'?'% de los votantes':'% del censo',src:[ES(k)],der:derM(k),elec:true};
 IND.ecen={aviso:()=>avisoElec(),parte:true,mapa:'epar',t:'Censo electoral',f:v=>nf(v),u:'electores',src:[ES('ecen')],der:'Electores del censo de la convocatoria, sin residentes ausentes (CERA). Agregados: suma de sus municipios o, si parten alguno, de sus secciones.',
  nomap:'Un recuento absoluto no se pinta en coropleta: el mapa muestra la participación.',elec:true};
 IND.efue={aviso:()=>avisoElec(),t:'Fuerza más votada',f:v=>v,u:'candidatura',src:[ES('efue')],elec:true,der:`Candidatura con más votos en la unidad. Si dos o más empatan en el máximo, la unidad se marca como empate. Comarcas y demás agrupaciones: sobre la suma de los votos de sus municipios o, si parten alguno, de sus secciones.`};
 for(const fa of EFAM){const k='ep'+fa.id;IND[k]={aviso:()=>avisoElec(),t:`Voto a ${fa.nombre}`,ts:fa.sigla,f:pct,u:'% del voto válido',src:[ES(k)],elec:true,der:`Votos a la candidatura entre voto válido (blancos más votos a candidaturas), por 100. Candidaturas comparadas entre convocatorias por familia: ${[...fa.nombres.map(x=>`${x.nombre} (${perC(x.conv)})`),...Object.entries(fa.estados||{}).map(([cv,e])=>`${perC(cv)}: ${e.nota}`)].join('; ')}. Si no concurrió figura «no concurrió», nunca 0.`};SUJ[k]=[`el voto a ${fa.sigla}`,'m']}
 Object.assign(SUJ,{epar:['la participación','f'],eabs:['la abstención','f'],eblc:['el voto en blanco','m'],enul:['el voto nulo','m'],efue:['la fuerza más votada','f'],
  ecen:['el censo electoral','m']});
 UNF.ecen=1;
 const bi=BLK.findIndex(b=>b.k==='buscar');
 BLK.splice(bi<0?BLK.length:bi,0,{k:'elec',t:'Elecciones',elec:true,ind:['epar','eabs','eblc','enul','efue',...EFAM.map(fa=>'ep'+fa.id),'ecen'],
  grupos:[['Participación y voto',['epar','eabs','eblc','enul','ecen']],['Resultado',['efue']],['Candidaturas',EFAM.map(fa=>'ep'+fa.id)]]});
}
// selector de tipo de elección: hoy solo generales; se pinta encima de los grupos de medidas
const tipoCtl=()=>EL?`<div class="fila"><label class="lbl" for="etipo">Tipo de elección</label><select id="etipo">${ETIPOS.map(t=>`<option value="${t}"${t===ETIPO?' selected':''}>${esc(ETIPON[t]||t)}</option>`).join('')}</select></div>`:'';
// P12: cambiar de tipo lleva a la última convocatoria de ese tipo
if(EL)document.addEventListener('change',e=>{if(e.target&&e.target.id==='etipo'){ETIPO=e.target.value;const ids=convT(ETIPO);if(ids.length)S.y=ids[ids.length-1];go()}});
// una dirección con una convocatoria de otro tipo cambia el tipo antes de que estado.js la lea
if(EL)window.addEventListener('hashchange',()=>{const m=decodeURIComponent(location.hash).match(/[gsmea]\d{8}/g)||[];const c=EL.convocatorias.find(x=>m.includes(x.id));if(c)ETIPO=c.tipo});
// ---------- carga: las convocatorias se leen una vez y producen todos los ficheros virtuales a la vez
let EBUILT=null;const ERES={};
// H12 (auditoría 6): recuentos de origen con más votantes que electores, por convocatoria y nivel. Se publican como vienen y la vista lo dice
const EMAS={};
const masVotantes=()=>['epar','eabs','ecen'].includes(S.i)?(EMAS[S.y]?.[effLv()]||[]).map(([c,v,n])=>`El recuento de la fuente da más votantes (${nf(v)}) que electores (${nf(n)}) ${deUnidad(c).replace(/^del /,'en el ').replace(/^de /,'en ')}, así que su participación pasa del 100 % y su abstención sale negativa. Es la cifra de origen, sin corregir, y con ella ocupa su puesto en el ranking.`):[];
// v1.1: una convocatoria con resultado provisional lleva aviso visible en el bloque (calc lo muestra en #av1)
const avisoElec=()=>{const r=ERES[S.y],fa=EFAM.find(f=>'ep'+f.id===S.i),e=fa?.estados?.[S.y],t=masVotantes();
 if(r&&r.estado==='sin_cuadre_oficial')t.push('Resultado del SIEL pendiente de contrastar con el resultado oficial publicado en el BOJA.');
 if(r&&r.estado==='provisional')t.push(`Resultado provisional (${r.fuente}, ${fechas([r.fecha])}): se sustituirá por el definitivo cuando se publique.`);
 if(e&&e.estado==='en_resto')t.push(`En ${perL(S.y)} ${e.nota}.`);return t.join(' ')};
async function elecBuild(){
 if(EBUILT)return EBUILT;
 const CV=await Promise.all(EL.convocatorias.map(c=>get(c.fichero)));
 const out={},mk=k=>out[k]={periodos:ECONV.map(id=>({id})),valores:{},procedencia:{fuente:EL.fuente,convocatorias:EL.convocatorias.map(c=>c.fichero)}};
 for(const k of [...Object.keys(EMED),'ecen','efue',...EFAM.map(fa=>'ep'+fa.id)])mk(k);
 CV.forEach((D,i)=>{
  const ci=D.campos.indexOf.bind(D.campos),cand=D.candidaturas;
  for(const lv of Object.keys(D.valores))for(const [c,a] of Object.entries(D.valores[lv])){
   const par=D.parciales?.[lv]?.[c];
   if(par){for(const k of [...Object.keys(EMED),'ecen','efue',...EFAM.map(fa=>'ep'+fa.id)]){const V=out[k].valores[lv]??={};(V[c]??=ECONV.map(()=>[null,'sin_dato']))[i]=[null,'no_procede',par]}continue}
   const r={censo:a[ci('censo')],votantes:a[ci('votantes')],nulos:a[ci('nulos')],blancos:a[ci('blancos')],candidaturas:a[ci('votos_candidaturas')],validos:ci('validos')>=0?a[ci('validos')]:null};
   if(r.votantes>r.censo)((EMAS[ECONV[i]]??={})[lv]??=[]).push([c,r.votantes,r.censo]);
   const put=(k,v)=>{const V=out[k].valores[lv]??={};(V[c]??=ECONV.map(()=>[null,'sin_dato']))[i]=v};
   put('ecen',[r.censo,'dato']);
   for(const k of Object.keys(EMED)){const d=EMED[k].den(r);put(k,d>0?[100*EMED[k].num(r)/d,'dato']:[null,'no_calculable',`${EMED[k].dn} 0`])}
   const vf={};for(const x of cand){const v=a[ci('v_'+x.id)];if(x.familia)vf[x.familia]=(vf[x.familia]||0)+v}
   const val=r.validos??(r.blancos+r.candidaturas);
   for(const fa of EFAM){const k='ep'+fa.id,es=fa.estados?.[ECONV[i]];if(es){put(k,es.estado==='no_concurrio'?[null,'no_procede',es.nota]:[null,'sin_dato',es.nota]);continue}
    if(!(fa.id in vf)){put(k,[null,'sin_dato','sin columna en la fuente']);continue}put(k,val>0?[100*vf[fa.id]/val,'dato']:[null,'no_calculable','voto válido 0'])}
   // fuerza más votada entre todas las candidaturas de la unidad (las que no tienen familia cuentan por su id)
   const tv={};for(const x of cand){if(x.agregado)continue;const id=x.familia||(CATN[ECONV[i]+':'+x.id]??=(x.siglas||x.nombre),ECONV[i]+':'+x.id);tv[id]=(tv[id]||0)+a[ci('v_'+x.id)]}
   const mx=Math.max(0,...Object.values(tv)),top=Object.keys(tv).filter(id=>tv[id]===mx);
   put('efue',mx<=0?[null,'no_calculable','sin votos a candidaturas']:top.length>1?['empate','dato',top]:[top[0],'dato']);
  }
 });
 CV.forEach((D,i)=>{for(const [lv,m] of Object.entries(D.sin_dato||{}))for(const [c,mot] of Object.entries(m))for(const k of Object.keys(out)){const V=out[k].valores[lv]??={};
  (V[c]??=ECONV.map(()=>[null,'sin_dato']))[i]=[null,'sin_dato',mot]}});
 CV.forEach((D,i)=>{for(const c of D.secciones_en_comparativas||[])for(const k of Object.keys(out)){const V=out[k].valores.seccion??={};
  (V[c]??=ECONV.map(()=>[null,'sin_dato']))[i]=[null,'no_procede','sus votos están en una sección comparativa del IECA, que agrupa secciones sin composición publicada']}});
 // P12 (v1.3 propuesto): «no_procede» = unidades del seccionado que no existían el día de la elección, con su motivo
 CV.forEach((D,i)=>{for(const [lv,m] of Object.entries(D.no_procede||{}))for(const [c,mot] of Object.entries(m))for(const k of Object.keys(out)){const V=out[k].valores[lv]??={};
  (V[c]??=ECONV.map(()=>[null,'sin_dato']))[i]=[null,'no_procede',mot]}});
 for(const [k,D] of Object.entries(out)){D.ids=ECONV.slice();cache['d:'+k]=D}
 CV.forEach((D,i)=>{ERES[ECONV[i]]=D.convocatoria?.resultado||null});
 return EBUILT=out}
// los ficheros electorales son virtuales: loadF los construye desde las convocatorias
{const base=loadF;loadF=async f=>{if(EL&&M.ficheros[f]?.virtual==='elec'){await elecBuild();return cache['d:'+f]}return base(f)}}
// ---------- método: procedencia, correcciones, secciones comparativas y CERA, desde el manifiesto
function metodoElec(){
 if(!EL)return '';
 const cv=EL.convocatorias.map(c=>`${esc(may(perL(c.id)))}: ${esc(c.fuente_fichero)} (aportado el ${esc(fechas([c.aportado]))}), casado con el ${esc(seccT({g:'elec'},BASEN,c.id)||`seccionado de ${c.seccionado}`)}; ${esc(c.casado_txt)}`);
 return `<section id="m-elec" aria-labelledby="h-m-elec"><h3 id="h-m-elec" tabindex="-1">Elecciones: recuentos oficiales por mesa, sumados por sección y por ámbito</h3><p>${esc(EL.fuente)}. Convocatorias cargadas:</p><ul class="mlist">${cv.map(x=>`<li>${x}.</li>`).join('')}</ul><p>${EL.notas.map(esc).join(' ')}</p><p>Candidaturas comparadas entre convocatorias por familia:</p><ul class="mlist">${EFAM.map(fa=>`<li><b>${esc(fa.sigla)}</b>: ${esc([...fa.nombres.map(x=>`${x.nombre}, ${perC(x.conv)}`),...Object.entries(fa.estados||{}).map(([cv,e])=>`${perC(cv)}: ${e.nota}`)].join('; '))}.</li>`).join('')}</ul><p>Una candidatura que no concurrió a una convocatoria figura como «no concurrió», nunca como 0.</p><p>Base pequeña electoral: unidades de menos de ${nf(BASE)} electores en el censo de la convocatoria, con marca y filtro como en los demás bloques. Los datos describen secciones, no votantes: no permiten inferir el voto de ninguna persona ni de ningún grupo.</p></section>`}
