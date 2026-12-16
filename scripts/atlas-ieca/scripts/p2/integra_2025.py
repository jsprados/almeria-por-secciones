"""EPABRA 2025 (16-12-2026): lleva al sitio los i*.json regenerados por build_p2.py (2016-2025, regla de topes corregida)
y actualiza manifiesto, comprobaciones, Método y README.
Uso: python3 integra_2025.py SALIDA_BUILD INFORME_P2 SITIO"""
import json, sys, re, collections as C
from pathlib import Path
OUT, INF, S = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
I2 = json.load(open(INF, encoding='utf-8'))
EP = ['iact', 'iemp', 'ides', 'idld', 'ipld', 'ip60', 'ipco', 'ipaf', 'ipme', 'ipso', 'iemd', 'ianc', 'idnh', 'iesu', 'ifes']  # isol retenido
HOY = '2026-12-16'
rd = lambda p: json.load(open(p, encoding='utf-8'))
def wr(p, d, compacto=True):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':') if compacto else None, indent=None if compacto else 1)
# formato del manifiesto y de comprobaciones: el que ya tienen
def fmt(p):
    t = open(p, encoding='utf-8').read(); return {'indent': 1} if t.startswith('{\n') else {'separators': (',', ':')}
cambios = C.Counter()
for k in EP:
    nuevo = rd(OUT / f'datos/{k}.json'); viejo = rd(S / f'datos/{k}.json')
    for c, vv in viejo['valores']['seccion'].items():
        for a, x, y in zip(viejo['anios'], vv, nuevo['valores']['seccion'][c]):
            if x != y: cambios[(k, a, x[1], y[1])] += 1
    (S / f'datos/{k}.json').write_bytes((OUT / f'datos/{k}.json').read_bytes())
M = rd(S / 'datos/manifiesto.json'); fm = fmt(S / 'datos/manifiesto.json')
e = M['fuentes']['epabra']
an = sorted(int(y) for y in I2['casado'])
geo = lambda y: 'geo/seccion_2026.json' if y == 2026 else M['geometria']['seccion'][str(y)]['fichero']
e['consultas'] = {str(y): [I2['medidas'][k][str(y)]['consulta'] for k in ('iemd', 'ipme', 'iact', 'ipso') if str(y) in I2['medidas'][k]] for y in an}
e['anios'] = an; e['ultimo'] = an[-1]; e['consulta'] = ['2026-12-13', HOY]
e['pie'] = 'Empleo y pensiones: IECA, EPABRA, indicadores por secciones censales, 2016 a 2025 (CC BY 4.0), consultas BADEA del 13 de diciembre de 2026 (2016 a 2024) y del 16 de diciembre de 2026 (2025)'
e['casado'] = {'seccion': {str(y): {'seccionado': I2['casado'][str(y)]['seccionado'], 'fichero': geo(I2['casado'][str(y)]['seccionado']), 'ratio': I2['casado'][str(y)]['ratio'],
                                    'codigos_identicos': I2['casado'][str(y)]['seccionado'] == y or y == 2025} for y in an}}
e['casado']['seccion']['2025']['nota'] = 'Seccionado de 2025 del INE (Secciones_2025, API Features, 469 secciones); la página no lo carga y dibuja 2025 con el de 2026, de códigos idénticos (469 de 469).'
for k in EP:
    d = rd(S / f'datos/{k}.json')
    M['ficheros'][k].update({'tabla': ', '.join(str(v['consulta']) for v in d['procedencia']['consultas_badea'].values()), 'anios': d['anios'], 'consulta': HOY})
json.dump(M, open(S / 'datos/manifiesto.json', 'w', encoding='utf-8'), ensure_ascii=False, **fm)
CP = rd(S / 'datos/comprobaciones.json'); fc = fmt(S / 'datos/comprobaciones.json')
ce = CP['ieca']['epabra']
ce['casado'] = I2['casado']; ce['estados_2025'] = {k: I2['estados'][k].get('2025') for k in EP}
ce['estados_2024'] = {k: I2['estados'][k].get('2024') for k in EP}
ce['coherencia_fichero_espacial'] = {k: {a: v['distintas'] for a, v in I2['coherencia_shp'][k].items()} for k in EP}
ce['isol'] = I2['isol']; ce['sin_medida'] = I2['sin_medida']
ce['topes'] = 'p2/topes_andalucia.json (los 16 controles de 2024 del usuario coinciden). 2025: fichero espacial 077-...-4l0z.zip (sha256 415a851e...; 2016-2024 idénticos byte a byte al 1a5e).'
ce['regla_topes_16_12_2026'] = {'regla': 'El IECA no sustituye los ceros por la cota: si el mínimo es 0 y lo comparten menos de 15 secciones andaluzas, la cota inferior es el menor valor positivo cuando lo comparten 15 o más.',
    'celdas_que_pasan_de_dato_a_cota_inferior': {f'{k} {a}': n for (k, a, x, y), n in sorted(cambios.items()) if x == 'dato' and y == 'cota_inferior'},
    'otros_cambios_2016_2024': {f'{k} {a} {x}>{y}': n for (k, a, x, y), n in sorted(cambios.items()) if not (x == 'dato' and y == 'cota_inferior')},
    'contraste_csv_usuario_2025': 'EPABRA_2025_Almeria_secciones.csv (consultas 128003-128006): valor y estado iguales en 7.504 de 7.504 celdas de los 16 indicadores con código del atlas.'}
json.dump(CP, open(S / 'datos/comprobaciones.json', 'w', encoding='utf-8'), ensure_ascii=False, **fc)
# Método
p = S / 'js/metodo.js'; t = open(p, encoding='utf-8').read()
reps = [('indicadores por sección censal de 2016 a 2024, a 1 de enero,', 'indicadores por sección censal de 2016 a 2025, a 1 de enero,'),
        ('salvo 2022, con el de 2023 (458 de 459 secciones; sin fila: 0406603002).', 'salvo 2022, con el de 2023 (458 de 459 secciones; sin fila: 0406603002). 2025 casa con el seccionado de 2025 (469 de 469) y se dibuja con el de 2026, de códigos idénticos.'),
        ('el 0 natural de un indicador es un dato exacto.', 'el 0 natural de un indicador es un dato exacto. El IECA no sustituye los ceros: si el mínimo es 0 y lo comparten menos de 15 secciones, el tope inferior es el menor valor positivo cuando lo comparten 15 o más (regla corregida el 16 de diciembre de 2026; con ella pasan a cota «≤» 39 valores de 2016 a 2024 que figuraban como dato exacto, en el índice de ancianidad, el desempleo de larga duración, los parados de larga duración y la feminización de los estudios superiores).'),
        ('Los 60.212 valores comparados entre BADEA y el fichero espacial coinciden en 60.212.', 'Los 67.636 valores comparados entre BADEA y el fichero espacial coinciden en 67.636.'),
        ('falla la coherencia en 28 de 457 secciones de Almería y en 993 de 6.003 de Andalucía (2024); está consultado al IECA.', 'falla la coherencia en 28 de 457 secciones de Almería y en 993 de 6.003 de Andalucía (2024), y en 34 de 464 y 994 de 6.021 (2025); está consultado al IECA.')]
for a, b in reps:
    assert t.count(a) == 1, a; t = t.replace(a, b)
open(p, 'w', encoding='utf-8').write(t)
p = S / 'README.md'; t = open(p, encoding='utf-8').read()
a = '| Empleo y pensiones | IECA, Explotación estadística del Padrón y registros administrativos de Andalucía (EPABRA) | 2016-2024 |'
assert t.count(a) == 1; open(p, 'w', encoding='utf-8').write(t.replace(a, a.replace('2016-2024', '2016-2025')))
print(sum(cambios.values()), dict(cambios))
