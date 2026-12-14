import json,sys,csv,glob,os
B,U=sys.argv[1:3]
def sets(nivel):
    g=json.load(open(f'{B}/geo/{nivel}_anual.json'))
    out={y:{g['features'][i]['properties']['c'] for i in v['f']} for y,v in g['anios'].items()}
    g26=json.load(open(f'{B}/geo/{nivel}_2026.json'))
    out['2026']={f['properties']['c'] for f in g26['features']}
    return out
S=sets('seccion'); D=sets('distrito')
print('seccionado', {y:len(v) for y,v in S.items()}, {y:len(v) for y,v in D.items()})
for f in sorted(glob.glob(f'{U}/*viv_turistica*')):
    rows=list(csv.DictReader(open(f,encoding='utf-8')))
    per=rows[0]['PERIODO']
    sec={r['CODIGO'] for r in rows if r['NIVEL']=='Secciones'}
    dis={r['CODIGO'] for r in rows if r['NIVEL']=='Distritos'}
    print('==',per,len(sec),len(dis))
    for y in sorted(S):
        a=len(sec&S[y]); 
        print(f'  sec {y}: casadas {a}, solo dato {len(sec-S[y])}, solo geo {len(S[y]-sec)}, ratio {a/len(sec)*100:.2f}%  | dis casados {len(dis&D[y])} solo dato {len(dis-D[y])} solo geo {len(D[y]-dis)}')
