// ATLAS ALMERÍA · js/idioma.js
// P17 (plan 18-12): versión mínima en inglés. Traduce los títulos de los grupos y de los bloques, la portada «Empieza aquí»,
// un resumen de Método y la forma de citar; el resto de la página (indicadores, datos, nombres de lugar, fichas, leyendas,
// notas de método) sigue en español, y así se avisa en la propia página.
// Se activa con el selector ES/EN de la cabecera, con ?lang=en o con el sufijo ~lang=en de la dirección (lo añade la propia
// página, para que una vista compartida se abra en el mismo idioma también dentro del visor de Claude, que no pasa ?lang).
// El documento sigue declarado en español (lang="es"): cada texto traducido lleva lang="en" en su elemento.
// Los nombres de los indicadores conservan entre paréntesis su nombre oficial en la tabla de origen (INE o IECA).
// Script clásico: lo carga js/carga.js después de datos.js y antes de barra.js; usa $ y esc de carga.js.
let LANG=/(^|~)lang=en(~|$)/.test(location.hash.slice(1))?'en':PORTADA.lang; // PORTADA.lang: el de ?lang o el elegido en la portada (js/portada.js)
const EN=()=>LANG==='en';
const ENB={inicio:'Start here',ficha:'Profile',poblacion:'Population',hogares:'Households and residence',estudios:'Education and activity',renta:'Income',desig:'Inequality',umbrales:'Income thresholds',
 segreg:'Segregation',trayect:'Trajectory',vulner:'Vulnerability',vivienda:'Housing',vtur:'Tourist housing',alquiler:'Housing rentals',empleo:'Employment and pensions',
 nacion:'Nationality by country',urban:'Degree of urbanisation',activ:'Economic activity',elec:'Elections',buscar:'Search',zona:'Custom area',metodo:'Method'};
const ENG={inicio:'Home',pob:'Population and households',renta:'Income and inequality',trab:'Work and economy',viv:'Housing and territory',elec:'Elections',herr:'Tools'};
// título de un bloque o de un grupo en el idioma activo; un bloque sin traducción conserva el español (y su lang)
const tB=b=>EN()&&ENB[b.k]?ENB[b.k]:b.t;
const tG=G=>EN()&&ENG[G.g]?ENG[G.g]:G.t;
const lB=b=>EN()&&ENB[b.k]?' lang="en"':'';
const lG=G=>EN()&&ENG[G.g]?' lang="en"':'';
const langSuf=()=>EN()?'~lang=en':'';
function langLee(sufs){if(sufs.includes('lang=en'))LANG='en'}
const ENAVISO='Minimal English version: group and block titles, the start page, a summary of the method and how to cite. Everything else, including indicator names, data, place names, profiles and the full method notes, is in Spanish.';
// cabecera, pie, selector y portada de entrada: lo que no repinta go()
const ES0={sum:null,p:null,h:null,fue:null};
function idiomaFijo(){
 const d=$('subd'),s=d?.querySelector('summary'),p=d?.querySelector('p'),h=$('hsub');
 if(h){ES0.h??=h.textContent;h.textContent=EN()?'Interactive statistics by census tract':ES0.h;EN()?h.setAttribute('lang','en'):h.removeAttribute('lang')}
 if(s&&ES0.sum===null){ES0.sum=s.textContent;ES0.p=p?p.textContent:''}
 if(s){s.textContent=EN()?'What it contains and its sources':ES0.sum;EN()?s.setAttribute('lang','en'):s.removeAttribute('lang')}
 if(p){p.textContent=EN()?'Income, population, employment, rentals, economic activity and election results by census tract, aggregated up to the province: the Household Income Distribution Atlas (Atlas de distribución de renta de los hogares) the Annual Population Census (Censo Anual de Población) and the municipal population register (Padrón continuo) of the Spanish National Statistics Institute (INE), the Ministry of the Interior, the Regional Government of Andalusia and its Institute of Statistics and Cartography (IECA), and the Ministry of Housing and Urban Agenda.':ES0.p;EN()?p.setAttribute('lang','en'):p.removeAttribute('lang')}
 // el aviso de versión mínima va dentro del resumen plegado, para no alargar la cabecera (P13); la portada y Método lo repiten
 let a=$('enav');if(EN()){if(!a){a=document.createElement('p');a.id='enav';a.className='enav';a.lang='en';$('subd')?.append(a)}a.textContent=ENAVISO}else a?.remove();
 let f=$('pie-en');if(EN()){if(!f){f=document.createElement('p');f.id='pie-en';f.lang='en';$('pie')?.after(f)}f.textContent='Census tract boundaries provided by the Spanish National Statistics Institute (Seccionado cedido por el Instituto Nacional de Estadística). Tables, years, access dates and links of every source are listed under Sources, in Spanish.'}else f?.remove();
 const u=$('fuentes')?.querySelector('summary');if(u){ES0.fue??=u.textContent;u.textContent=EN()?'Sources (click to learn more)':ES0.fue;EN()?u.setAttribute('lang','en'):u.removeAttribute('lang')}
 for(const b of document.querySelectorAll('#idio button'))b.setAttribute('aria-pressed',String(b.dataset.lang===LANG));
 PORTADA.idioma(LANG);
}
// la dirección: ?lang lo lleva urlLang (js/portada.js); el sufijo lo pone go()
function ponLang(l){if(l===LANG)return;LANG=l;urlLang(l);
 idiomaFijo();if(typeof go==='function'&&Object.keys(U).length)go()}
{const g=document.createElement('div');g.id='idio';g.className='idio';g.setAttribute('role','group');g.setAttribute('aria-label','Idioma · Language');
 g.innerHTML='<button type="button" class="ch" data-lang="es" lang="es" aria-label="ES, español">ES</button><button type="button" class="ch" data-lang="en" lang="en" aria-label="EN, English">EN</button>';
 g.onclick=e=>{const b=e.target.closest('button[data-lang]');if(b)ponLang(b.dataset.lang)};
 document.querySelector('header.top')?.append(g);idiomaFijo()}
// ---------- cita en inglés (APA 7: título original con su traducción entre corchetes), de los mismos metadatos JSON-LD
function citaEN(){let d={};try{d=JSON.parse(document.querySelector('script[type="application/ld+json"]').textContent)}catch(e){}
 const nmA=(d.creator?.name||'').trim().split(/\s+/),a=nmA.length>1?`${nmA[nmA.length-1]}, ${nmA.slice(0,-1).map(x=>x[0]+'.').join(' ')}`:nmA.join(''),v=d.version?` (Version ${d.version})`:'',y=(d.dateModified||'').slice(0,4),doi=d.identifier||'';
 return {txt:`${a}${y?` (${y})`:''}. ${d.name||'ATLAS ALMERÍA: Estadísticas interactivas por sección censal'} [ATLAS ALMERÍA: Interactive statistics by census tract]${v} [Data set and web application]. Zenodo.${doi?' '+doi:''}`,doi}}
// ---------- portada en inglés (la llama inicio() de js/inicio.js con las mismas vistas que la española)
function inicioEN(q,act,gr,ext,rec=''){const ci=citaEN();
 return `<div class="inicio" lang="en">
 <div class="box"><h2>Start here</h2><p>This atlas brings together official statistics by census tract (sección censal), the finest unit published by the Spanish National Statistics Institute (INE), and carries them up to the municipality, the comarca and the province of Almería. Choose a unit in the bar above and a group of blocks, or follow one of these three routes. The data describe areas, not the people who live in them.</p><p class="meta">${esc(ENAVISO)}</p></div>
 <div class="rec">
 <section class="box" aria-labelledby="ini-inv"><h3 id="ini-inv">Research</h3><p class="meta">Sources, download and citation.</p><ul>
  <li><button type="button" class="lnk" data-m="m-en">Method summary in English</button>: sources, territorial levels, statistical confidentiality and aggregation rules.</li>
  <li><button type="button" class="lnk" data-m="m-fuentes">Fuentes y niveles</button> (sources and levels, in Spanish): which tables of the INE, the IECA and the official election results the page uses, and which census tract map each year is matched with.</li>
  <li><button type="button" class="lnk" data-m="m-tabla">Tabla de fuentes</button> (table of sources, in Spanish): where each indicator comes from and how it is aggregated.</li>
  <li>Download: ${ext('https://github.com/jsprados/atlasalmeria.es/tree/main/datos','the data files in the repository')}; each one states its source table, years and access date.</li>
  <li>Cite as:<p class="cita">${esc(ci.txt)}</p>Data and texts under a CC BY-SA 4.0 licence; code under the MIT licence.</li>
 </ul></section>
 <section class="box" aria-labelledby="ini-ens"><h3 id="ini-ens">Teach</h3><p class="meta">Activities and linked views. The address of each view stores the block, the indicator, the unit and the year: when shared, it opens the same view on any device.</p><ul>
  ${act.map(([t,h,d])=>`<li><a href="${esc(h)}">${esc(t)}</a>. ${esc(d)}</li>`).join('')}
  <li><button type="button" class="lnk" data-b="zona">Custom area</button> (Zona a medida): select several census tracts and see how an area is aggregated with the same rules as the comarca.</li>
 </ul></section>
 <section class="box" aria-labelledby="ini-cur"><h3 id="ini-cur">Explore</h3><p class="meta">Four questions; each one opens the map and the ranking of the census tracts of the province.</p><ul>
  ${q.map(([t,h])=>`<li><a href="${esc(h)}">${esc(t)}</a></li>`).join('')}
 </ul><p class="meta">The ranking leaves out, and counts separately, the census tracts with a hidden value or a bound.</p></section>
 </div>
 ${rec}
 <nav class="box" aria-labelledby="ini-blq"><h3 id="ini-blq" style="margin:0">All blocks</h3><ul class="grpl">${gr.map(([G,bs])=>`<li><b${lG(G)}>${esc(tG(G))}</b>: ${bs.map(b=>`<button type="button" class="lnk" data-b="${b.k}"${lB(b)}>${esc(tB(b))}</button>`).join(', ')}</li>`).join('')}</ul></nav>
 </div>`}
// textos de las preguntas y actividades de la portada en inglés, en el mismo orden que las españolas de js/inicio.js
const INI_EN={
 q:['Which census tracts have the highest share of people aged 65 and over (Población de 65 y más años, INE, Annual Population Census, table 69109)?',
  'In which census tracts is mean net income per person highest (Renta neta media por persona, INE, ADRH, table 30842)?',
  'In which census tracts is the registered unemployment rate highest (Tasa de desempleo registrado, IECA, EPABRA)?',
  'In which census tracts do tourist dwellings weigh most in the total stock of dwellings (Viviendas turísticas sobre el total de viviendas, INE, experimental statistics, table 5)?'],
 act:[['Read a profile','The headline data of the city of Almería against the province: in which indicators it differs most, and which table each one comes from.'],
  ['Place a unit in a ranking','Mean net income per person (Renta neta media por persona, INE table 30842) of the municipalities: the position of each one in the province and, changing the scope of the ranking, in its comarca.'],
  ['Follow a series','The population (Población, INE table 30850) of a municipality year by year, compared with that of the units that contain it.'],
  ['Compare scales','The same income by census district (distrito censal): how much the map changes when moving down from the municipality to the district and, from the bar, to the census tract.']]};
// P19: recorridos guiados en inglés, en el mismo orden y con los mismos enlaces que INI_REC de js/inicio.js
const INI_REC_EN=[
 {t:'Income and inequality, from the Poniente to the city of Almería',d:'Seven steps that move down from the comarca to the census tract and from mean income to its distribution within each unit.',p:[
  ['The seven comarcas','In 2024, mean net income per person (Renta neta media por persona) in the Poniente Almeriense is €11,343, the lowest of the seven comarcas; in the comarca of Almería it is €13,347 and in the province, €12,244 (INE, ADRH, table 30842; comarca and province are the page\'s own aggregates, the mean of the municipalities weighted by the population of the same year).'],
  ['The municipalities of the Poniente','Within the Poniente, in 2024, mean net income per person ranges from €9,650 in La Mojonera to €13,865 in Enix; El Ejido, with €10,994, ranks 86th of the 102 municipalities of the province with a published value (table 30842).'],
  ['The census tracts of the Poniente','All 150 census tracts of the Poniente have a published value in 2024. The highest and the lowest are in the same municipality: El Ejido 01-046, with €19,845, and El Ejido 01-011, with €7,464, a ratio of 2.7 between them (table 30842).'],
  ['Inequality within each municipality','The 2024 Gini index (Índice de Gini) of the municipalities of the Poniente ranges from 26.2 (La Mojonera) to 32.5 (Roquetas de Mar), all below that of Almería, 33.5, the fifth highest of the 102 municipalities with a value (table 37680). The Gini index is not aggregated: the comarca has no value of its own.'],
  ['The census districts of the city','The eight census districts of Almería range in 2024 from €8,750 (district 03) to €21,615 (district 02), which is also first among the 142 districts of the province with a published value (table 30842).'],
  ['The census tracts of the city','The census tracts of Almería range in 2024 from €25,901 (Almería 07-033, the highest in the province) to €5,850 (Almería 06-021), a ratio of 4.4. Four other census tracts carry an INE ceiling (≤ €5,828): they are drawn hatched in the lowest class and do not enter the class breaks (table 30842).'],
  ['Inequality within the census tracts','In 2024, 116 of the 135 census tracts of Almería have a Gini index lower than that of the municipality as a whole (33.5); the highest is that of Almería 01-001, at 35.4 (table 37680).']]},
 {t:'Ageing in the inland municipalities',d:'Six steps. Assumption: «inland» means the four comarcas with no coastal municipality (Alpujarra Almeriense, Filabres-Tabernas, Los Vélez and Valle del Almanzora).',p:[
  ['The comarcas','On 1 January 2026, the four inland comarcas have between 25.8 % (Valle del Almanzora) and 26.6 % (Los Vélez) of their population aged 65 and over (Población de 65 y más años), against 16.7 % in the province and 12.4 % in the Poniente (INE, Annual Population Census, table 69109; the comarcas are the page\'s own aggregates, summing counts).'],
  ['The ageing index','In those four comarcas there are in 2026 between 227.1 and 242.3 people aged 65 and over per 100 under 15 (Índice de envejecimiento); in the province, 109.4, and in the Poniente, 74.9 (table 69109).'],
  ['The municipalities of the province','In 2026 Bacares heads the 103 municipalities, with 46.4 % aged 65 and over. Of the 39 municipalities at 30 % or more, 35 are in the four inland comarcas and 4 in the Levante (table 69109).'],
  ['Differences within a comarca','The inland area is not uniform: within the Valle del Almanzora, in 2026, the share ranges from 16.6 % in Fines, below the provincial figure, to 46.4 % in Bacares (table 69109).'],
  ['Mean age','In 2024 the highest mean age (Edad media de la población) is that of Velefique, 59.7 years, followed by Partaloa, 59.0; the province is at 41.0 and the lowest, Vícar, at 36.8 (INE, ADRH, table 30850).'],
  ['Three sources, three series','For 2024 the page has two sources for the share aged 65 and over: the Income Atlas gives Bacares 40.4 % (table 30850) and the Annual Census, 43.5 % (table 69109). The municipal register (Padrón continuo) ends in 2022 (table 0401). The series chart draws them as separate lines: Padrón, from 29.8 % in 2011 to 43.8 % in 2022; Atlas, from 35.5 % in 2015 to 40.4 % in 2024; Census, from 39.8 % in 2021 to 46.4 % in 2026. With about 200 inhabitants, each person moves the share by almost half a point.']]},
 {t:'Rents and tourist dwellings on the coast',d:'Six steps that bring together two indicators from different sources, first separately and then within one municipality.',p:[
  ['Density of tourist dwellings','In May 2026 Vera has 20.18 tourist dwellings per km² (Viviendas turísticas por km²), the highest density in the province, followed by Garrucha (18.11), Roquetas de Mar (17.36) and Mojácar (14.44); the province, 0.81. In the series chart, Vera goes from 15.36 in August 2020 to 21.70 in August 2024 (INE, experimental statistics on tourist dwellings, table 39363; the density is derived, dwellings divided by area).'],
  ['Weight of tourist dwellings by census tract','In May 2026 the highest shares of tourist dwellings in the total stock of dwellings are in Níjar 03-001 (16.08 %), Níjar 02-001 (13.01 %) and Mojácar 01-002 (11.62 %). 455 of the 462 census tracts have a value; 7 are hidden by statistical confidentiality (table 5, 2024 census tract map).'],
  ['Rents by municipality','In 2024 the median monthly rent per m² of rented flats (Renta mensual mediana por m², vivienda colectiva) is highest in Mojácar, €7.33/m², followed by Almería, €6.77; the province, €5.94. Only 36 of the 103 municipalities have a value: 31 are hidden, because they have fewer than 10 properties, and 36 have none (Ministry of Housing and Urban Agenda, SERPAVI).'],
  ['Rents by census tract','By census tract, in 2024, the highest values are in district 07 of Almería: Almería 07-038, €10.16/m² (with only 11 properties), and Almería 07-049, €10.07. 306 of the 463 census tracts of the 2021 map, with which the data are matched, have a value (SERPAVI).'],
  ['Mojácar: tourist dwellings by census tract','In Mojácar, census tract 01-002 has 11.62 % tourist dwellings in May 2026, twice the 5.69 % of tract 01-001 (table 5).'],
  ['Mojácar: rents by census tract','The same tract 01-002 has in 2024 the highest median rent for flats in the municipality, €7.61/m² (207 properties), against €4.12 in tract 01-001 (19 properties). They are different sources and years (table 5, 2026; SERPAVI, 2024), and both tracts have the same outline in the 2021 and 2024 maps; the page shows them side by side, with no causal link.']]}
];
// ---------- resumen de Método en inglés (al principio de Método; enlaza con los apartados españoles)
const ctEN=go_=>{const C=CMP?.contornos;if(!C)return '';const ys=Object.entries(C.secciones).filter(([k])=>k!=='campos').flatMap(([,v])=>v.flatMap(x=>[x[0],x[1]]));
 return ` In ${C.grupos} groups of tracts, the INE map of some year between ${Math.min(...ys)} and ${Math.max(...ys)} gives a code the outline of the neighbouring tract, and a later INE map puts it right. The Atlas, the Padrón and the elections count by code, so they are drawn, and their densities computed, with that later outline; the census, the rental prices, the tourist dwellings and the IECA employment data count by outline and keep the INE map of their year (${go_('m-contornos','Contornos corregidos')}).`};
function metodoEN(){if(!EN())return '';const ci=citaEN(),A=M.fuentes.adrh,C=M.fuentes.censo,r=a=>a&&a.length?(a.length>1?`${a[0]}-${a[a.length-1]}`:`${a[0]}`):'';
 // casado del ADRH por sección, del manifiesto: año del dato y año del seccionado con que casa
 const cs=A?.casado?.seccion||{},ys=Object.keys(cs).sort(),sig=ys.filter(y=>cs[y]?.seccionado===+y+1),otr=ys.filter(y=>cs[y]?.seccionado&&cs[y].seccionado!==+y+1);
 const ly=a=>a.length>1?a.slice(0,-1).join(', ')+' and '+a[a.length-1]:a.join('');
 const adrhT=!ys.length?'':!otr.length?'the data of year t go with the map of year t+1':`the data of year t go with the map of year t+1, except ${ly(otr)}, which go with the ${otr.length>1?'maps':'map'} of ${ly(otr.map(y=>cs[y].seccionado))}${otr.length>1?' respectively':''}`;
 const go_=(id,t)=>`<a href="#${id}" lang="es">${esc(t)}</a>`;
 return `<section id="m-en" lang="en" aria-labelledby="h-m-en"><h3 id="h-m-en" tabindex="-1">Method summary in English</h3>
 <p>${esc(ENAVISO)} Each paragraph below points to the Spanish section with the full detail and the checks.</p>
 <p><b>Sources.</b> The statistical base is the Household Income Distribution Atlas of the Spanish National Statistics Institute (INE, Atlas de distribución de renta de los hogares, ADRH), ${esc(r(A?.anios))}, by municipality, census district and census tract, and the INE Annual Population Census (Censo Anual de Población), ${esc(r(C?.anios))}.${M.fuentes.padron?` For the years that neither covers, the population indicators come from the INE municipal population register (Padrón continuo), ${esc(r(M.fuentes.padron.anios))}, a discontinued series drawn as a line of its own and never chained with the census (${go_('m-padron','Padrón continuo')}).`:''} Other official sources are added block by block: the Institute of Statistics and Cartography of Andalusia (IECA), the Ministry of Housing and Urban Agenda (SERPAVI rental prices), the INE experimental statistics on tourist dwellings and the official election results of the Ministry of the Interior. Every data file states its table, agency, indicator, unit, levels, years and access date (${go_('m-fuentes','Fuentes')}, ${go_('m-tabla','Tabla de fuentes')}).</p>
 <p><b>Territorial levels.</b> Census tract, census district, municipality, comarca and province, plus the page's own groupings (deaneries, social services areas and zones, judicial districts, health districts and basic health zones, neighbourhoods of the city of Almería and ERACIS disadvantaged areas). Census tract, district and municipality show the value the INE publishes for each level; they are not recomputed from the census tracts, except where the source publishes only tracts (the Census district; in the Padrón, every level but the province), and there the page says so. Comarca, province and the other groupings are the page's own aggregates and are labelled as such, with their formula; the comarcas are those of the Order of 14 March 2003 of the Regional Government of Andalusia, with Balanegra in the Poniente Almeriense (${go_('m-niveles','Niveles')}, ${go_('m-agregados','Agregados')}).</p>
 <p><b>Matching data and maps.</b> The census tract map changes every year and a code can change its outline, so each year of data is matched with the census tract map of the INE whose codes match those of the data, and the match is checked year by year${adrhT?`; for the ADRH, ${esc(adrhT)}`:''}. Before a map is drawn, the codes of the data and of the geometry are crossed and the matched and unmatched units are counted; no map is published with unexplained unmatched codes or with a match ratio below 99.5 % (${go_('m-casado','Casado de códigos')}).${ctEN(go_)}</p>
 <p><b>Statistical confidentiality.</b> The INE protects small units in four ways: the published value is a ceiling (the real value is equal or lower) or a floor (equal or higher), or the value is hidden, because of the size of the unit or to protect another unit. Bounds never enter class breaks, means or filters, and enter an aggregate only when the result is also a bound; hidden values enter none of them. Both are drawn apart, and in lists the bounds carry «≤» or «≥». A ceiling at or below the lowest published value, or a floor at or above the highest, of the same file, level and year is placed at that end of the ranking and in the extreme map class, hatched and keeping its sign. Hidden values are never estimated or rebuilt by difference (${go_('m-secreto','Secreto estadístico')}).</p>
 <p><b>Aggregation rules.</b> A count is summed. A proportion is aggregated with its denominator. A mean per person is weighted by the population of the same year; a mean per household or per consumption unit, only by the number of households or consumption units of the same year. A median, a Gini index or a P80/P20 ratio is not aggregated. Units with a bound or a hidden value are left out, and the aggregate states the units and the population it covers. Below 95 % population coverage it is published only as a bound (≤ or ≥), and only when every unit has a value or a bound in the same direction (${go_('m-agregados','Agregados')}, ${go_('m-nocalc','No calculable')}).</p>
 <p><b>Maps, rankings and series.</b> Each map legend states its classification method and adds up the units drawn; fixed classes are used to compare years, and an absolute count is mapped only as a rate or density. Rankings order units of the same level within a scope and count separately those left out by a bound, a hidden value or no data. A census tract series is limited to the years with a published value and warns that the outline may have changed; district or municipality series are more robust (${go_('m-mapa','Clases del mapa')}, ${go_('m-series','Series robustas')}).</p>
 <p><b>Reading the data.</b> The data describe areas, not people: no individual or causal inference should be drawn from them. Census tract boundaries provided by the Spanish National Statistics Institute (Seccionado cedido por el Instituto Nacional de Estadística). The interface follows the model of SIDAMUN, the municipal data system of the Spanish Ministry for the Ecological Transition and the Demographic Challenge, starting from the census tract instead of the municipality.</p>
 <p><b>How to cite.</b></p><p class="cita">${esc(ci.txt)}</p><p>Data and texts under a CC BY-SA 4.0 licence; code under the MIT licence.</p>
 </section>`}
