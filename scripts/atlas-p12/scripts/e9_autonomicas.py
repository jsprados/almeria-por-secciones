#!/usr/bin/env python3
"""P12 · e9_autonomicas.py <sitio> <atlas-p12>
Integra las autonómicas en un sitio que ya tiene el bloque Elecciones (P10) con elec.js de esquema v1.2 (P11). Idempotente.
- Copia datos/elec/a*.json.
- Manifiesto: periodos, fuentes.elec (convocatorias, casado de sección y distrito, familias y estados, notas, fuente, pie), periodos de los ficheros virtuales.
- js/elec.js: tipo de elección «Autonómicas» en el selector; el selector filtra los periodos ofrecidos por tipo (no se mezclan tipos en
  año, evolución ni ranking); textos de fuente por tipo en lugar de «IECA» fijo."""
import sys, json, shutil, glob, os

sitio, p12 = sys.argv[1], sys.argv[2]
for f in sorted(glob.glob(f'{p12}/datos/elec/a*.json')): shutil.copy(f, f'{sitio}/datos/elec/')

MF = f'{sitio}/datos/manifiesto.json'
M = json.load(open(MF))
E = M['fuentes']['elec']
CONV = [('a20181202', '2018-12-02', 2018, '2 de diciembre de 2018', 'Autonómicas 2018'),
        ('a20220619', '2022-06-19', 2023, '19 de junio de 2022', 'Autonómicas 2022'),
        ('a20260517', '2026-05-17', 2026, '17 de mayo de 2026', 'Autonómicas 2026')]
BOJA = {'a20181202': 'BOJA núm. 248, de 26 de diciembre de 2018', 'a20220619': 'BOJA núm. 132, de 12 de julio de 2022',
        'a20260517': 'BOJA núm. 108, de 8 de junio de 2026, con su corrección de errores (BOJA núm. 115, de 17 de junio de 2026)'}
CAS = {'a20181202': '460 de 460 secciones casadas',
       'a20220619': '458 de 458 secciones casadas; la sección 0406603001 de 2022 se dividió después en 0406603001 y 0406603002, que figuran sin valor de sección',
       'a20260517': '469 de 469 secciones casadas'}
for cid, fecha, secc, larga, corta in CONV:
    M['periodos'][cid] = {'fecha': fecha, 'corta': corta, 'larga': f'las elecciones al Parlamento de Andalucía del {larga}'}
    D = json.load(open(f'{p12}/datos/elec/{cid}.json'))
    assert D['convocatoria']['resultado']['estado'] == 'definitiva', cid
    E['convocatorias'] = [c for c in E['convocatorias'] if c['id'] != cid] + [{
        'id': cid, 'tipo': 'autonomicas', 'fecha': fecha, 'fichero': f'datos/elec/{cid}.json',
        'fuente_fichero': 'Junta de Andalucía, SIEL (API pública ws040.juntadeandalucia.es/siel-api), resultados por mesa, sección, distrito y municipio, consultados el 8 y el 9 de diciembre de 2026; cuadran con el ' + BOJA[cid],
        'aportado': '2026-12-10', 'seccionado': secc, 'casado_txt': CAS[cid]}]
    for lv in ('seccion', 'distrito'):
        n = len(D['valores'][lv])
        E['casado'][lv][cid] = {'seccionado': secc, 'fichero': f'geo/{lv}_{secc}.json', 'ratio': 100.0}
fam = json.load(open(f'{p12}/fuentes/familias_p12.json'))['familias']
NOMB = {}
for cid, *_ in CONV:
    D = json.load(open(f'{p12}/datos/elec/{cid}.json'))
    for c in D['candidaturas']:
        if c['familia']: NOMB.setdefault(c['familia'], []).append({'conv': cid, 'nombre': c['nombre']})
for f in E['familias']:
    f['nombres'] = [x for x in f['nombres'] if not x['conv'].startswith('a')] + NOMB.get(f['id'], [])
    f.setdefault('estados', {})
    for cid, *_ in CONV:
        f['estados'].pop(cid, None)
        if any(x['conv'] == cid for x in f['nombres']): continue
        if f['id'] == 'cs':
            f['estados'][cid] = {'estado': 'no_concurrio', 'nota': 'no concurrió en la circunscripción de Almería (lista de candidaturas del SIEL y del BOJA)'}
        else:
            f['estados'][cid] = {'estado': 'sin_equivalencia', 'nota': 'sin candidatura equivalente con fuente en las autonómicas'}
E['fuente'] = ('Generales: Instituto de Estadística y Cartografía de Andalucía (IECA), resultados de las elecciones generales (Congreso) por seccionado comparativo, '
               'provincia de Almería, ficheros aportados el 8 de diciembre de 2026. Autonómicas: Junta de Andalucía, Sistema de Información Electoral de Andalucía (SIEL), '
               'resultados por mesa de la circunscripción de Almería, API pública https://ws040.juntadeandalucia.es/siel-api, consulta del 8 y el 9 de diciembre de 2026')
E['pie'] = ('Elecciones: IECA, generales de 2016 y de noviembre de 2019 por seccionado comparativo; Junta de Andalucía (SIEL), autonómicas de 2018, 2022 y 2026 por sección, '
            'cuadradas con el BOJA; sin voto CERA')
NOTAS = [
 'Autonómicas: cada nivel (sección, distrito y municipio) lleva el valor que publica el SIEL para ese nivel; la suma de las mesas, de las secciones y de los distritos coincide con el nivel superior en las tres convocatorias, sin diferencias.',
 'Autonómicas: el total de la circunscripción (provincia más CERA) coincide con el BOJA en electores, votantes, votos válidos, blancos, nulos y en cada candidatura. La cifra de «Electores» del BOJA incluye a los residentes ausentes (CERA) en 2018 y 2022 y los excluye en 2026; aquí el censo excluye siempre el CERA.',
 'Autonómicas: el CERA (759 votantes en 2018, 800 en 2022 y 2.662 en 2026) no se asigna a ninguna unidad territorial.',
 'Autonómicas de 2022: se dibujan con el seccionado de 2023, que ya recoge las tres secciones suprimidas antes de la elección; la sección 0406603001 de Níjar de junio de 2022 se dividió después en 0406603001 y 0406603002, y las dos figuran sin valor de sección (su voto cuenta en el distrito y el municipio).',
 'Autonómicas: los municipios de Benínar, Darrícal, Doña María Ocaña y Escúllar, que la API todavía lista, no existen hoy y no tienen datos.',
 'Tipos de elección: el selector «Tipo de elección» limita los periodos a un tipo; no se comparan generales con autonómicas. Familias de candidaturas en las autonómicas: PP, PSOE-A (federación andaluza del PSOE), VOX y Cs, por su denominación en la fuente; Adelante Andalucía y Por Andalucía no se asignan a familia porque su composición cambia entre convocatorias, y cuentan como candidaturas propias en la fuerza más votada.']
E['notas'] = [n for n in E['notas'] if not n.startswith(('Autonómicas', 'Tipos de elección'))] + NOTAS
ids = [c['id'] for c in E['convocatorias']]
for k, v in M['ficheros'].items():
    if v.get('virtual') == 'elec': v['periodos'] = [{'id': i} for i in ids]
json.dump(M, open(MF, 'w'), ensure_ascii=False, indent=1)

# ---- elec.js
JF = f'{sitio}/js/elec.js'
J = open(JF, encoding='utf-8').read()
def rep(a, b):
    global J
    if b in J: return
    assert J.count(a) == 1, ('ancla', a[:60], J.count(a))
    J = J.replace(a, b)
rep("const ETIPON={generales:'Generales (Congreso)',",
    "const ETIPON={generales:'Generales (Congreso)',autonomicas:'Autonómicas (Parlamento de Andalucía)',")
rep("const EFAM=EL?EL.familias:[];",
    "const EFAM=EL?EL.familias:[];\n"
    "// P12: tipo activo; los periodos ofrecidos se limitan a ese tipo (no se mezclan tipos de elección). Se lee de la dirección si trae una convocatoria.\n"
    "const convT=t=>EL?EL.convocatorias.filter(c=>c.tipo===t).map(c=>c.id):[];\n"
    "const ETFU={generales:['IECA','Elecciones (IECA)'],autonomicas:['SIEL','Elecciones (SIEL, Junta de Andalucía)']};\n"
    "let ETIPO=EL?(()=>{const m=decodeURIComponent(location.hash).match(/[gsmea]\\d{8}/g)||[];const c=EL.convocatorias.find(x=>m.includes(x.id));"
    "return c?c.tipo:ETIPOS.includes('generales')?'generales':ETIPOS[0]})():null;")
rep("const ES=f=>({f,tabla:'IECA',anios:[],per:perF(f),niv:ENIV,ay:perF(f),g:'elec',fu:'Elecciones (IECA)'});",
    "const ES=f=>({f,anios:[],niv:ENIV,g:'elec',get tabla(){return (ETFU[ETIPO]||ETFU.generales)[0]},get fu(){return (ETFU[ETIPO]||ETFU.generales)[1]},\n"
    " get per(){return perF(f).filter(p=>convT(ETIPO).includes(p))},get ay(){return this.per}});")
rep("por 100, calculado al pintar desde los recuentos del IECA.", "por 100, calculado al pintar desde los recuentos de la fuente de cada convocatoria.")
rep("`value=\"${t}\" selected>${esc(ETIPON[t]||t)}</option>`)).join('')}</select></div>`):'';",
    "`value=\"${t}\"${t===ETIPO?' selected':''}>${esc(ETIPON[t]||t)}</option>`)).join('')}</select></div>`):'';\n"
    "// P12: cambiar de tipo lleva a la última convocatoria de ese tipo\n"
    "if(EL)document.addEventListener('change',e=>{if(e.target&&e.target.id==='etipo'){ETIPO=e.target.value;const ids=convT(ETIPO);if(ids.length)S.y=ids[ids.length-1];go()}});\n"
    "// una dirección con una convocatoria de otro tipo cambia el tipo antes de que estado.js la lea\n"
    "if(EL)window.addEventListener('hashchange',()=>{const m=decodeURIComponent(location.hash).match(/[gsmea]\\d{8}/g)||[];const c=EL.convocatorias.find(x=>m.includes(x.id));if(c)ETIPO=c.tipo});")
rep("if(r&&r.estado==='provisional')",
    "if(r&&r.estado==='sin_cuadre_oficial')t.push('Resultado del SIEL pendiente de contrastar con el resultado oficial publicado en el BOJA.');\n if(r&&r.estado==='provisional')")
rep(" for(const [k,D] of Object.entries(out)){D.ids=ECONV.slice();cache['d:'+k]=D}",
    " // P12 (v1.3 propuesto): «no_procede» = unidades del seccionado que no existían el día de la elección, con su motivo\n"
    " CV.forEach((D,i)=>{for(const [lv,m] of Object.entries(D.no_procede||{}))for(const [c,mot] of Object.entries(m))for(const k of Object.keys(out)){const V=out[k].valores[lv]??={};\n"
    "  (V[c]??=ECONV.map(()=>[null,'sin_dato']))[i]=[null,'no_procede',mot]}});\n"
    " for(const [k,D] of Object.entries(out)){D.ids=ECONV.slice();cache['d:'+k]=D}")
open(JF, 'w', encoding='utf-8').write(J)
# ---- etiquetas de fuente fijas en «IECA» (datos.js, evolucion.js): pasan a la de la convocatoria (s.tabla: IECA o SIEL)
for fn, a, b in [('datos.js', "s.g==='elec'?'IECA':'Censo'", "s.g==='elec'?(s.tabla||'IECA'):'Censo'"),
                 ('datos.js', "fuT=s=>s.g==='elec'?`IECA, ${s.fu}`", "fuT=s=>s.g==='elec'?`${s.tabla||'IECA'}, ${s.fu}`"),
                 ('evolucion.js', "x.s.g==='elec'?'IECA':", "x.s.g==='elec'?(x.s.tabla||'IECA'):")]:
    q = f'{sitio}/js/{fn}'; t = open(q, encoding='utf-8').read()
    if b not in t:
        assert t.count(a) == 1, (fn, a); t = t.replace(a, b); open(q, 'w', encoding='utf-8').write(t)
print('ok', ids)
