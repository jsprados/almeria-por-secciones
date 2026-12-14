"""Genera config/ieca_consultas.yaml desde config/anexo_a.yaml, con metainfo real de cada id."""
import json, sys, yaml, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b
R = Path(__file__).resolve().parents[2]
A = yaml.safe_load(open(R / 'config/anexo_a.yaml', encoding='utf-8'))
ESTADO = {'epabra': 'incorporar', 'itaepa': 'aplazado', 'sima_censo': 'incorporar', 'sima_padron': 'solo consulta',
          'sima_edad_media_por_sexo': 'solo consulta', 'sima_elecciones': 'aplazado', 'mortalidad_cohortes': 'aplazado'}
ORDEN = {'epabra': ['demográficos', 'pensiones', 'actividad', 'hogares'],
         'sima_censo_3': ['sexo', 'edad quinquenal', 'nacionalidad', 'lugar de nacimiento'],
         'sima_censo_5': ['sexo', 'edad quinquenal', 'continente', 'país', 'lugar de nacimiento'],
         'sima_padron': ['sexo', 'edad quinquenal', 'continente', 'país', 'lugar de nacimiento'],
         'generales': ['censo', 'votantes', 'votos y abstenciones', 'candidaturas'],
         'locales': ['censo', 'votantes', 'votos y abstenciones', 'candidaturas'],
         'autonomicas_almeria': ['censo-votantes-abstenciones', 'candidaturas']}
ESPERADAS = {('epabra', 2024): 462, ('epabra', 2023): 459, ('epabra', 2022): 461, ('epabra', 2021): 463, ('epabra', 2020): 463,
             ('epabra', 2019): 463, ('epabra', 2018): 460, ('epabra', 2017): 460, ('epabra', 2016): 460}
filas = []
def add(grupo, sub, anio, id_, tema):
    filas.append(dict(grupo=grupo, sub=sub, anio=anio, id=id_, tema=tema))
for g, v in A.items():
    if g in ('establecimientos',): continue
    for k, x in v.items():
        if isinstance(x, int): add(g, None, k if isinstance(k, int) else None, x, k if not isinstance(k, int) else None)
        elif isinstance(x, list):
            o = ORDEN.get(g) or (ORDEN['sima_censo_%d' % (3 if len(x) == 4 else 5)] if g == 'sima_censo' else None)
            for i, id_ in enumerate(x): add(g, None, k, id_, o[i] if o else None)
        elif isinstance(x, dict):
            for k2, x2 in x.items():
                if isinstance(x2, int): add(g, k, k2 if isinstance(k2, int) else None, x2, k2 if not isinstance(k2, int) else None)
                else:
                    o = ORDEN.get(k)
                    for i, id_ in enumerate(x2): add(g, k, k2, id_, o[i] if o else None)
out = []
for f in filas:
    e = {'id': f['id'], 'grupo': f['grupo']}
    if f['sub']: e['subgrupo'] = f['sub']
    if f['anio']: e['anio_referencia'] = f['anio']
    if f['tema']: e['tema'] = f['tema']
    try:
        m = b.metainfo(f['id']); mi = m['metainfo']
        e['titulo'] = mi['title']; e['subtitulo'] = mi.get('subtitle') or ''
        e['actividad'] = mi['activity']
        try:
            h = b.jerarquia_territorial(m); e['jerarquia'] = {'alias': h['alias'], 'des': h['des']}
        except b.BadeaError as er:
            e['jerarquia'] = {'aviso': str(er), 'todas': [x['des'] for x in m['hierarchies']]}
        e['medidas'] = [x['des'] for x in m['measures']]
    except b.BadeaError as er:
        e['error'] = str(er)
    if (f['grupo'], f['anio']) in ESPERADAS and f['grupo'] == 'epabra': e['secciones_esperadas'] = ESPERADAS[(f['grupo'], f['anio'])]
    e['estado'] = 'incorporar' if f['grupo'] == 'alquiler' and f['sub'] in ('seccion_distrito_seccionado_2021', 'municipio_provincia') else ('aplazado' if f['grupo'] == 'alquiler' else ESTADO[f['grupo']])
    out.append(e)
    print(e['id'], e.get('titulo', e.get('error')), '|', e.get('jerarquia'), flush=True)
cab = '# Catálogo BADEA generado por scripts/ieca/catalogo.py desde config/anexo_a.yaml, con metainfo consultada el %s.\n' % b._ahora()
(R / 'config/ieca_consultas.yaml').write_text(cab + yaml.safe_dump({'consultas': out}, allow_unicode=True, sort_keys=False, width=200), encoding='utf-8')
