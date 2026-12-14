#!/usr/bin/env python3
"""P10 · integra el bloque Elecciones sobre una copia del sitio (la pública o la de otro hilo).

Uso: python3 -I e9_integrar.py <sitio_destino> <aporte>
  <aporte> (atlas-p10/aporte) trae los ficheros nuevos (js/elec.js, datos/elec/*.json y, si existen, geo/comparativa_*.json)
  y lo que e2_modelo.py añade al manifiesto (elec_manifiesto.json) y al registro de niveles (elec_origen.json).
Idempotente: cada parche lleva la marca P10 y no se aplica dos veces. Cada sustitución declara cuántas veces debe
encontrar su texto; si no lo encuentra exactamente así, el script se detiene sin escribir nada.
"""
import json, re, shutil, sys
from pathlib import Path

dst, src = Path(sys.argv[1]), Path(sys.argv[2])
cambios, textos = [], {}

def leer(rel):
    if rel not in textos:
        textos[rel] = (dst / rel).read_text(encoding='utf-8')
    return textos[rel]

def sust(rel, viejo, nuevo, n=1, marca=None):
    t = leer(rel)
    if marca and marca in t:
        return
    k = t.count(viejo)
    if k == 0 and nuevo in t:
        return
    if k != n:
        sys.exit(f'PARADA: {rel}: se esperaban {n} apariciones y hay {k} de {viejo[:80]!r}')
    textos[rel] = t.replace(viejo, nuevo)
    cambios.append(f'{rel}: {viejo[:50]!r} x{n}')

# 1. carga: elec antes de estado (ancla: "estado", no la posición)
t = leer('js/carga.js')
if '"elec"' not in t:
    m = re.search(r'const MODULOS = \[(.*?)\];', t)
    mods = json.loads('[' + m.group(1) + ']')
    mods.insert(mods.index('estado'), 'elec')
    textos['js/carga.js'] = t.replace(m.group(0), 'const MODULOS = ' + json.dumps(mods) + ';')
    cambios.append('js/carga.js: MODULOS + elec')

# 2. datos.js: población de referencia y rótulos de fuente para g='elec'
sust('js/datos.js', "const pobR=(s,lv,c,y)=>recF(s&&s.g==='censo'?'cpob':'pob',lv,c,y);",
     "// P10: en el bloque Elecciones la base es el censo electoral (ecen)\n"
     "const pobR=(s,lv,c,y)=>recF(s&&s.g==='elec'?'ecen':s&&s.g==='censo'?'cpob':'pob',lv,c,y);\n"
     "const fuC=s=>s.g==='adrh'?'Atlas':s.g==='elec'?'IECA':'Censo',pobL=s=>s&&s.g==='elec'?'Electores':'Habitantes',"
     "fuT=s=>s.g==='elec'?`IECA, ${s.fu}`:`INE, ${s.fu}, tabla ${s.tabla}`;", marca='P10: en el bloque')

# 3. bloques.js: rótulos de fuente, columna de población, selector de tipo de elección
B = 'js/bloques.js'
sust(B, "${s?` <span class=\"src\">${s.g==='adrh'?'Atlas':'Censo'}</span>`:''}", "${s?` <span class=\"src\">${fuC(s)}</span>`:''}")
sust(B, "${perC(S.y)} (${s.g==='adrh'?'Atlas':'Censo'})", "${perC(S.y)} (${fuC(s)})", n=2)
sust(B, "<span class=\"n\">Unidad</span><span class=\"h\">Habitantes</span>", "<span class=\"n\">Unidad</span><span class=\"h\">${pobL(s)}</span>", n=2)
sust(B, "'Puesto\\tCódigo\\tUnidad\\tHabitantes\\tValor'", "`Puesto\\tCódigo\\tUnidad\\t${pobL(s)}\\tValor`")
sust(B, "'Código\\tUnidad\\tHabitantes\\tCategoría'", "`Código\\tUnidad\\t${pobL(s)}\\tCategoría`")
sust(B, "Fuente: INE, ${s.fu}, tabla ${s.tabla}, ${perC(S.y)}", "Fuente: ${fuT(s)}, ${perC(S.y)}", n=2)
sust(B, " t+=` Habitantes: población ${s.g==='adrh'?'del Atlas':'del Censo'} de ${perC(S.y)}${npq?(`; ${npq===1?'1 unidad tiene':npq+' unidades tienen'} menos `+\n`de ${nf(BASE)} habitantes,",
     " t+=` ${s.g==='elec'?'Electores: censo electoral':'Habitantes: población '+(s.g==='adrh'?'del Atlas':'del Censo')} de ${perC(S.y)}${npq?(`; ${npq===1?'1 unidad tiene':npq+' unidades tienen'} menos `+\n`de ${nf(BASE)} ${s.g==='elec'?'electores':'habitantes'},")
sust(B, " const grs=B.grupos||[['Indicador',B.ind]];\n return `<div class=\"solo-d\">",
     " const grs=B.grupos||[['Indicador',B.ind]];\n return (B.elec?tipoCtl():'')+`<div class=\"solo-d\">", marca='B.elec?tipoCtl()')

# 3b. recuentos electorales como parte de la unidad que los contiene; mapa alternativo de un recuento
sust('js/barra.js', "if(k==='pob'||k==='cpob')return", "if(k==='pob'||k==='cpob'||IND[k]?.parte)return")
sust(B, "${d.t} de `+\n`la población de ${ref(c)}`", "${d.t} de `+\n`${I.parte?'los electores':'la población'} de ${ref(c)}`")
sust(B, "await thematic(I.nomap?'den':S.i);", "await thematic(I.nomap?(I.mapa||'den'):S.i);")

# 4. evolución: el título de cada punto nombra la fuente
sust('js/evolucion.js', "(${x.s.g===('ad'+\n'rh')?('At'+", "(${x.s.g==='elec'?'IECA':x.s.g===('ad'+\n'rh')?('At'+", marca="x.s.g==='elec'")

# 5. método: sección Elecciones antes de la tabla de fuentes
sust('js/metodo.js', " <section id=\"m-tabla\" aria-labelledby=\"h-m-tabla\">", " ${typeof metodoElec==='function'?metodoElec():''}\n <section id=\"m-tabla\" aria-labelledby=\"h-m-tabla\">", marca='metodoElec()')

# 6. pie: mención del IECA si hay convocatorias
sust('js/datos.js', "Anual de Población, tablas ${tablasTxt(c.tablas.map(t=>t.tabla))}, ${rango(c.anios)}, ficheros aportados el ${fechas(c.consulta)}.",
     "Anual de Población, tablas ${tablasTxt(c.tablas.map(t=>t.tabla))}, ${rango(c.anios)}, ficheros aportados el ${fechas(c.consulta)}.${M.fuentes.elec?' '+M.fuentes.elec.pie+'.':''}",
     marca='M.fuentes.elec.pie')

# 7. manifiesto y unidades: el aporte de e2_modelo.py (aporte/elec_manifiesto.json y aporte/elec_origen.json)
man = json.loads((dst / 'datos/manifiesto.json').read_text(encoding='utf-8'))
ap = json.loads((src / 'elec_manifiesto.json').read_text(encoding='utf-8'))
man['fuentes']['elec'] = ap['fuente']
man.setdefault('periodos', {}).update(ap['periodos'])
man['ficheros'].update(ap['ficheros'])
uj = json.loads((dst / 'datos/unidades.json').read_text(encoding='utf-8'))
orig = json.loads((src / 'elec_origen.json').read_text(encoding='utf-8'))
for e in uj['esquemas']['lista']:
    for n in e['niveles']:
        if n['id'] in orig:
            n['origen']['elec'] = orig[n['id']]
uj['unidades'].update(ap.get('unidades', {}))
textos['datos/manifiesto.json'] = json.dumps(man, ensure_ascii=False, separators=(',', ':'))
textos['datos/unidades.json'] = json.dumps(uj, ensure_ascii=False, separators=(',', ':'))

# escritura: solo si todo lo anterior ha pasado
for rel, t in textos.items():
    (dst / rel).write_text(t, encoding='utf-8')
shutil.copy2(src / 'js/elec.js', dst / 'js/elec.js')
(dst / 'datos/elec').mkdir(exist_ok=True)
for f in sorted((src / 'datos/elec').glob('*.json')):
    shutil.copy2(f, dst / 'datos/elec' / f.name)
for f in sorted((src / 'geo').glob('comparativa_*.json')):
    shutil.copy2(f, dst / 'geo' / f.name)
print('\n'.join(cambios) or 'sin cambios (ya integrado)')
