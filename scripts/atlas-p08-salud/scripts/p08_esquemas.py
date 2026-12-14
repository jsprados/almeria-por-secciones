"""P08 · Amplía los esquemas JSON y el validador de P07 con los niveles dsalud (SD1-SD3) y zbs (ZB01-ZB20).
Uso: python3 -I p08_esquemas.py ESQUEMAS_ORIGEN ESQUEMAS_DESTINO VALIDA_ORIGEN VALIDA_DESTINO"""
import json, sys, os, re
SRC, DST, VS, VD = sys.argv[1:5]
os.makedirs(DST, exist_ok=True)
NEWL = ['dsalud', 'zbs']; PAT = {'dsalud': '^SD[0-9]$', 'zbs': '^ZB[0-9]{2}$'}
def walk(x):
    if isinstance(x, dict):
        for k, v in list(x.items()):
            if k == 'enum' and isinstance(v, list) and 'zonacap' in v:
                i = v.index('zonacap') + 1; x[k] = v[:i] + [n for n in NEWL if n not in v] + v[i:]
            elif k == 'pattern' and isinstance(v, str) and 'ZC[0-9]{2}' in v:
                v = v.replace('ZC[0-9]{2}', 'ZC[0-9]{2}|SD[0-9]|ZB[0-9]{2}'); x[k] = v.replace('SINZONA', 'SINZONA|SINSALUD')
            elif k == 'properties' and isinstance(v, dict) and 'zonacap' in v and isinstance(v['zonacap'], dict) and 'propertyNames' in v['zonacap']:
                for n in NEWL: v[n] = {**json.loads(json.dumps(v['zonacap'])), 'propertyNames': {'pattern': PAT[n]}}
            elif k == 'properties' and isinstance(v, dict) and 'zonacap' in v and v['zonacap'] == {'$ref': '#/$defs/geo_fija'}:
                for n in NEWL: v[n] = {'$ref': '#/$defs/geo_fija'}
            elif k == 'properties' and isinstance(v, dict) and 'zc' in v and 'sa' in v:
                v['ds'] = {'type': ['string', 'null'], 'pattern': '^SD[0-9]$', 'description': 'distrito de atención primaria; null = sin distrito en la fuente'}
                v['zb'] = {'type': ['string', 'null'], 'pattern': '^ZB[0-9]{2}$', 'description': 'zona básica de salud; null = sin zona en la fuente'}
                v['nz'] = {'type': 'integer', 'minimum': 1}
                v['ags'] = {'type': 'string', 'minLength': 1}
            walk(x[k])
    elif isinstance(x, list):
        for v in x: walk(v)
for f in os.listdir(SRC):
    if not f.endswith('.json'): continue
    s = json.load(open(f'{SRC}/{f}')); walk(s); json.dump(s, open(f'{DST}/{f}', 'w'), ensure_ascii=False, indent=1)
v = open(VS).read()
v = re.sub(r"(NIVELES = \[[^\]]*'zonacap'(?:, '[a-z]+')*?)(, 'municipio')", lambda m: m.group(1) + ", 'dsalud', 'zbs'" + m.group(2), v, count=1)
v = re.sub(r"(set\(ca\) <= \{[^}]*'zonacap'[^}]*)\}", lambda m: m.group(1) + ", 'dsalud', 'zbs'}", v, count=1)
assert v.count('dsalud') == 2, v.count('dsalud')
open(VD, 'w').write(v)
