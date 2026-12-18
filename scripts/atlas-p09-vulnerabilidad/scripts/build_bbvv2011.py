#!/usr/bin/env python3
"""P09: capa histórica del Catálogo de Barrios Vulnerables 2011 (Ministerio de Vivienda y Agenda Urbana, OVU; Instituto Juan de
Herrera, UPM) para Almería, Roquetas de Mar y El Ejido.

Entradas (no se suben al repositorio; se citan con su enlace y sha256):
  bbvv_2011_01_andalucia.txt y binm_2011_01_andalucia.txt: texto (pdftotext -layout, poppler) de los PDF
    https://cdn.mivau.gob.es/portal-web-drupal/vivienda/barrios_vunerables/bbvv_2011_01_andalucia.pdf (sha256 a8e68ead...0eba)
    https://cdn.mivau.gob.es/portal-web-drupal/vivienda/barrios_vunerables/binm_2011_01_andalucia.pdf (sha256 8be1e48b...d30b8d)
  Secciones_Censo_Poblacion_Viviendas_2011.json: secciones de Almería de la colección INE
    WMS_INE_SECCIONES_G01:Secciones_Censo_Poblacion_Viviendas_2011 (API OGC Features, f=geo+json, bbox de la provincia, CPRO 04)
Salida: geo/bbvv_2011.json (áreas como unión de sus secciones de 2011, con los valores tal como los publica el catálogo).

Uso: python3 build_bbvv2011.py DIR_TXT SECCIONES_2011.json RAIZ_REPO
Comprobaciones (se detiene si falla alguna): secciones extraídas = «Nº de secciones censales» de cada ficha; suma de la población
de las secciones = población del área; suma de las áreas = total del municipio en el listado; 100 % de secciones casadas con el
seccionado de 2011; áreas del listado = áreas con secciones.
"""
import json, re, sys, collections, hashlib
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

TXT, GEO11, RAIZ = sys.argv[1], sys.argv[2], sys.argv[3]
MUN = {'04013': 'Almería', '04079': 'Roquetas de Mar', '04902': 'El Ejido'}
num = lambda s: int(s.replace('.', ''))
pc = lambda s: float(s.rstrip('%').replace(',', '.'))


def listado(s, cab, n_ind):
    """Filas del listado por municipio: código, nombre, forma, población, viviendas, indicadores y marcas."""
    out = {}
    for m in re.finditer(r'^(04(?:013|079|902)\d{2,3})\s{2,}(.+)$', s, re.M):
        cod, resto = m.group(1), m.group(2)
        t = re.match(r'(.*?)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+,\d+%?)(?:\s+(\d+,\d+%?))?(?:\s+(\d+,\d+%?))?\s*(.*)$', resto)
        if not t: continue
        nom_forma = re.split(r'\s{2,}', t.group(1).strip())
        nom = nom_forma[0]; forma = nom_forma[1] if len(nom_forma) > 1 else None
        if cod in out: continue
        out[cod] = {'nombre': None if nom == cod else nom, 'forma': forma, 'pob': num(t.group(2)), 'viv': num(t.group(3)),
                    'vppal': num(t.group(4)), 'v': [pc(x) for x in t.groups()[4:7] if x], 'resto': t.group(8).split()}
    return out


def pares(s, patron):
    return sorted(set(re.findall(patron, s)))


def main():
    b = open(f'{TXT}/bbvv_2011_01_andalucia.txt', encoding='utf-8').read()
    i = open(f'{TXT}/binm_2011_01_andalucia.txt', encoding='utf-8').read()
    LB, LI = listado(b, 'CODBV', 3), listado(i, 'CODBINM', 1)
    PB = pares(b, r'Sección censal:\s+(04(?:013|079|902)\d{5})\s+AEV:\s+(\d+)')
    PI = pares(i, r'Sección censal\s+AE-INMG\s*\n\s+(04(?:013|079|902)\d{5})\s+(\d{7,8})')
    # población de cada sección en su ficha (primer «Población total» tras la cabecera de la sección)
    def pobsec(s, patron):
        d = {}
        for m in re.finditer(patron, s):
            t = re.search(r'Población total\s+([\d.]+)', s[m.end():m.end() + 2500]); d[(m.group(1), m.group(2))] = num(t.group(1))
        return d
    QB = pobsec(b, r'Sección censal:\s+(04(?:013|079|902)\d{5})\s+AEV:\s+(\d+)')
    QI = pobsec(i, r'Sección censal\s+AE-INMG\s*\n\s+(04(?:013|079|902)\d{5})\s+(\d{7,8})')
    def declaradas(s, lab):
        d = {}
        for m in re.finditer(r'Código (?:AEV|AE-INMG):\s+(04(?:013|079|902)\d+)', s):
            n = re.search(lab + r'\s+(\d+)', s[m.end():m.end() + 2500])
            if n and m.group(1) not in d: d[m.group(1)] = int(n.group(1))
        return d
    DB, DI = declaradas(b, r'Nº de secciones censales del AEV'), declaradas(i, r'Nº de secciones censales')
    G = {f['properties']['CUSEC']: f for f in json.load(open(GEO11))['features'] if f['properties']['TIPO'] == 'SECCIONADO'}
    ctl, feats = {}, []
    for cat, L, P, Q, D in (('bbvv', LB, PB, QB, DB), ('binm', LI, PI, QI, DI)):
        por = collections.defaultdict(list)
        for sc, a in P: por[a].append(sc)
        assert set(por) == set(L), (cat, sorted(set(por) ^ set(L)))
        assert {a: len(v) for a, v in por.items()} == D, (cat, 'secciones por área')
        sinc = [sc for sc, _ in P if sc not in G]; assert not sinc, (cat, sinc)
        for a, ss in por.items():
            assert sum(Q[(sc, a)] for sc in ss) == L[a]['pob'], (cat, a, 'población')
        tot = {m: sum(r['pob'] for a, r in L.items() if a[:5] == m) for m in MUN}
        ctl[cat] = {'areas': len(L), 'secciones': len(P), 'secciones_casadas': sum(sc in G for sc, _ in P),
                    'poblacion_por_municipio': tot}
        for a in sorted(L):
            r = L[a]; ss = sorted(por[a])
            U = unary_union([shape(G[sc]['geometry']) for sc in ss]).simplify(0.00012, preserve_topology=True)
            g = json.loads(json.dumps(mapping(U)), parse_float=lambda x: round(float(x), 5))
            p = {'c': a, 'cat': cat, 'mun': a[:5], 'n': r['nombre'], 'nueva': len(a) == 7, 'forma': r['forma'],
                 'pob': r['pob'], 'viv': r['viv'], 'vppal': r['vppal'], 'secc': ss}
            assert len(r['v']) == (3 if cat == 'bbvv' else 1), (a, r['v'])
            if cat == 'bbvv':
                p.update(iest=r['v'][0], ipar=r['v'][1], iviv=r['v'][2], nivel=r['resto'][-1],
                         tipo=[d for d in ('EST', 'PAR', 'VIV') if d in r['resto'][:-1]])
                assert p['nivel'] in ('VC', 'VS', 'V', 'VL'), (a, r['resto'])
            else:
                p.update(iinm=r['v'][0], nivel=r['resto'][-1]); assert p['nivel'] in ('B', 'C', 'D'), (a, r['resto'])
            feats.append({'type': 'Feature', 'properties': p, 'geometry': g})
    # totales de municipio del cuadro resumen de cada catálogo
    assert ctl['bbvv']['poblacion_por_municipio'] == {'04013': 71720, '04079': 21350, '04902': 31840}, ctl['bbvv']
    assert ctl['binm']['poblacion_por_municipio'] == {'04013': 29225, '04079': 60965, '04902': 65480}, ctl['binm']
    ctl['secciones_2011_municipios_analizados'] = sum(k[:5] in MUN for k in G)
    ctl['secciones_2011_provincia'] = len(G)
    proc = {
        'fuente': 'Ministerio de Vivienda y Agenda Urbana, Observatorio de la Vulnerabilidad Urbana: Catálogo de Barrios Vulnerables de España 2011 y Barrios de Inmigración 2011, Andalucía (Instituto Juan de Herrera, Universidad Politécnica de Madrid), edición 05/2021',
        'enlaces': ['https://cdn.mivau.gob.es/portal-web-drupal/vivienda/barrios_vunerables/bbvv_2011_01_andalucia.pdf',
                    'https://cdn.mivau.gob.es/portal-web-drupal/vivienda/barrios_vunerables/binm_2011_01_andalucia.pdf'],
        'sha256_origen': {'bbvv_2011_01_andalucia.pdf': 'a8e68eaded59c16a0a7e192a918ca65baf2c7889637f4c24db29d5ca16670eba',
                          'binm_2011_01_andalucia.pdf': '8be1e48b095df94d6afb52e3554807f2e93ef751d4e7fd7bd4819197b0d30b8d'},
        'consulta': '2026-12-18',
        'licencia': 'Aviso legal de mivau.gob.es: reutilización autorizada citando la fuente y la fecha de la última actualización, sin desnaturalizar el contenido (Ley 37/2007 y RD 1495/2011)',
        'indicador': 'Delimitación de áreas vulnerables y de inmigración de 2011 y sus indicadores básicos, tal como los publica el catálogo (no se recalculan)',
        'unidad': 'IEST, IPAR, IVIV, IINM: porcentaje; población: personas; viviendas: viviendas (Censo de Población y Viviendas 2011)',
        'niveles': ['area_catalogo_2011'], 'anios': [2011],
        'contornos': 'Unión de las secciones de cada área en la colección INE WMS_INE_SECCIONES_G01:Secciones_Censo_Poblacion_Viviendas_2011 (API OGC Features), simplificada con Douglas-Peucker 0,00012 grados, 5 decimales. Son áreas estadísticas, no los perímetros urbanísticos de los barrios del catálogo.',
        'script': 'scripts/atlas-p09-vulnerabilidad/scripts/build_bbvv2011.py',
        'controles': ctl,
        'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística'}
    out = {'type': 'FeatureCollection', 'procedencia': proc, 'features': feats}
    dest = f'{RAIZ}/geo/bbvv_2011.json'
    open(dest, 'w').write(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    print(json.dumps(ctl, ensure_ascii=False)); print(dest, hashlib.sha256(open(dest, 'rb').read()).hexdigest())


if __name__ == '__main__':
    main()
