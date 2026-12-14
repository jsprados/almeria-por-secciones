"""P08 · Salud. Contraste de fuentes, unión por código INE con tabla de alias explícita y cobertura.
Uso: python3 -I p08_asignacion.py BASE FUENTES.json SALIDA.json
Regla: un nombre casa con un municipio solo si es idéntico al nombre INE de datos/unidades.json o figura en ALIAS (con su código).
Nada se casa por parecido: lo que no está en ninguno de los dos queda listado como sin casar y para el proceso."""
import json, sys, unicodedata, collections
BASE, FU, OUT = sys.argv[1:4]
U = json.load(open(f'{BASE}/datos/unidades.json'))['unidades']
F = json.load(open(FU))
MUN = {c: u['n'] for c, u in U.items() if u['l'] == 'municipio'}
INV = {n: c for c, n in MUN.items()}
# tabla de alias: grafía de la fuente -> código INE (motivo)
ALIAS = {
 'Albánchez': ('04004', 'tilde; INE «Albanchez»'),
 'Dalias': ('04038', 'sin tilde; INE «Dalías»'),
 'Félix': ('04043', 'tilde; INE «Felix»'),
 'Illar': ('04054', 'sin tilde; INE «Íllar»'),
 'Láujar de Andarax': ('04057', 'tilde; INE «Laujar de Andarax»'),
 'Santa Cruz': ('04080', 'nombre abreviado; INE «Santa Cruz de Marchena», único municipio Santa Cruz de la provincia'),
 'Ejido (El)': ('04902', 'artículo pospuesto entre paréntesis; INE «Ejido, El»'),
 'El Ejido': ('04902', 'artículo antepuesto; INE «Ejido, El»'),
 'Gallardos (Los)': ('04048', 'artículo entre paréntesis; INE «Gallardos, Los»'),
 'Los Gallardos': ('04048', 'artículo antepuesto; INE «Gallardos, Los»'),
 'Mojonera (La)': ('04903', 'artículo entre paréntesis; INE «Mojonera, La»'),
 'La Mojonera': ('04903', 'artículo antepuesto; INE «Mojonera, La»'),
 'Tres Villas (Las)': ('04901', 'artículo entre paréntesis; INE «Tres Villas, Las»'),
 'Las Tres Villas': ('04901', 'artículo antepuesto; INE «Tres Villas, Las»'),
 'Huércal–Overa': ('04053', 'guion largo de maquetación; INE «Huércal-Overa»'),
 'Vélez–Blanco': ('04098', 'guion largo de maquetación; INE «Vélez-Blanco»'),
 'Vélez–Rubio': ('04099', 'guion largo de maquetación; INE «Vélez-Rubio»'),
}
usados = collections.Counter()
def cod(n):
    if n in INV: return INV[n], 'idéntico'
    if n in ALIAS: usados[n] += 1; return ALIAS[n][0], 'alias'
    return None, 'sin casar'
# A: Anexo I 2002
A = {z: [cod(m) for m in ms] for z, ms in F['anexo_I_2002'].items()}
sinA = [(z, m) for z, ms in F['anexo_I_2002'].items() for m, (c, r) in zip(ms, A[z]) if c is None]
# C: PDF SAS
C = {(d, z.replace('–', '-')): [cod(m)[0] for m in ms] for d, zz in F['pdf_sas'].items() for z, ms in zz.items()}
sinC = [(d, z, m) for d, zz in F['pdf_sas'].items() for z, ms in zz.items() for m in ms if cod(m)[0] is None]
assert not sinA and not sinC, (sinA, sinC)
# nombres de zona: el Anexo I manda; equivalencias de grafía con los otros dos documentos
ZALIAS = {'Cuevas del Almanzora': 'Cuevas de Almanzora'}  # Anexo 2020 (y nombre del municipio) frente a Anexo I 2002 y PDF
zA = {z: sorted(c for c, r in v) for z, v in A.items()}
zC = {z: sorted(v) for (d, z), v in C.items()}
dC = {z: d for (d, z) in C}
dB = {}
for d in F['anexo_2020']:
    for z in d['zbs']: dB[ZALIAS.get(z, z)] = d['distrito']
dif = {'zonas_solo_anexoI': sorted(set(zA) - set(zC)), 'zonas_solo_pdf': sorted(set(zC) - set(zA)),
       'zonas_solo_anexo2020': sorted(set(dB) - set(zA)), 'zonas_anexoI_no_2020': sorted(set(zA) - set(dB)),
       'composicion_distinta_pdf': {z: {'anexoI': zA[z], 'pdf': zC[z]} for z in zA if z in zC and zA[z] != zC[z]},
       'distrito_distinto_pdf_2020': {z: [dC.get(z), dB.get(z)] for z in zA if dC.get(z) != dB.get(z)},
       'grafias_zona': {'Cuevas de Almanzora': 'Anexo I 2002 y PDF; el Anexo de 2020 escribe «Cuevas del Almanzora» (como el municipio)'}}
# asignación final
ZS = sorted(zA, key=lambda z: unicodedata.normalize('NFD', z).encode('ascii', 'ignore').decode().lower())  # orden alfabético (el del Anexo I)
DS = [d['distrito'] for d in F['anexo_2020']]
code_d = {d: f'SD{i+1}' for i, d in enumerate(DS)}
code_z = {z: f'ZB{i+1:02d}' for i, z in enumerate(ZS)}
mz = {}
for z, cs in zA.items():
    for c in cs:
        assert c not in mz, ('municipio en dos zonas', c); mz[c] = code_z[z]
# asignación posterior a la orden, con fuente citada: Balanegra (segregada de Berja en 2015) no figura en ninguna orden
PROPIAS = {'04904': {'zona': 'Berja', 'fuente': {'organismo': 'Servicio Andaluz de Salud', 'documento': 'Ficha del centro «Consultorio Balanegra» (código 24703): dependencia Distrito Poniente de Almería, zona básica Berja',
    'url': 'https://www.sspa.juntadeandalucia.es/servicioandaluzdesalud/el-sas/servicios-y-centros/informacion-por-centros/24703', 'actualizacion': '2025-11-28', 'consulta': '2026-12-08',
    'antecedente': 'Resolución de la Dirección Gerencia del SAS recogida en el Mapa de Atención Primaria (2003, p. 24): el núcleo de Balanegra (entonces de Berja) figura en la ZBS Berja, con adscripción asistencial a un centro de la ZBS El Ejido'},
    'decision': 'Decidido por el usuario el 2026-12-08: Balanegra en la ZBS Berja y el Distrito Poniente de Almería'}}
for c, x in PROPIAS.items():
    assert c in MUN and c not in mz, c; z = x['zona']; mz[c] = code_z[z]; zA[z] = sorted(zA[z] + [c])
fuera = sorted(set(MUN) - set(mz))
rep = sorted(c for c in MUN if sum(c in cs for cs in zA.values()) > 1)
res = {'fuentes': {k: F[k] for k in ('anexo_I_2002', 'anexo_2020')}, 'alias': {k: {'codigo': v[0], 'motivo': v[1], 'usos': usados[k]} for k, v in ALIAS.items()},
       'alias_sin_uso': [k for k in ALIAS if not usados[k]], 'contraste': dif,
       'distritos': {code_d[d]: {'n': d, 'ags': next(x['ags'] for x in F['anexo_2020'] if x['distrito'] == d), 'zonas': sorted(code_z[z] for z in ZS if dB[z] == d)} for d in DS},
       'zonas': {code_z[z]: {'n': z, 'distrito': code_d[dB[z]], 'municipios': zA[z]} for z in ZS},
       'municipio_zona': mz, 'asignacion_propia': {c: {'n': MUN[c], 'zona': code_z[x['zona']], **{k: x[k] for k in ('fuente', 'decision')}} for c, x in PROPIAS.items()}, 'municipios_fuera': {c: MUN[c] for c in fuera}, 'municipios_repartidos': rep}
json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: res[k] for k in ('alias_sin_uso', 'contraste', 'municipios_fuera', 'municipios_repartidos')}, ensure_ascii=False, indent=1))
print({c: (v['n'], v['ags'], len(v['zonas'])) for c, v in res['distritos'].items()})
print({c: (v['n'], v['distrito'], len(v['municipios'])) for c, v in res['zonas'].items()})
