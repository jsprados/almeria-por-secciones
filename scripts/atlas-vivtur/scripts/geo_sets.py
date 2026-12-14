import json,sys
B=sys.argv[1]
def sets(nivel):
    g=json.load(open(f'{B}/geo/{nivel}_anual.json'))
    out={y:{g['features'][i]['properties']['c'] for i in v['f']} for y,v in g['anios'].items()}
    g26=json.load(open(f'{B}/geo/{nivel}_2026.json'))
    out['2026']={f['properties']['c'] for f in g26['features']}
    return out
