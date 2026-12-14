import csv,glob,sys,collections
U=sys.argv[1]
for f in sorted(glob.glob(f'{U}/*viv_turistica*')):
    rows=list(csv.DictReader(open(f,encoding='utf-8'))); per=rows[0]['PERIODO']
    D={r['CODIGO']:r for r in rows if r['NIVEL']=='Distritos'}
    s=collections.defaultdict(lambda:[0,0,[]])
    for r in rows:
        if r['NIVEL']=='Secciones':
            x=s[r['CODIGO'][:7]]; x[0]+=int(r['VIVIENDA TURISTICA']); x[1]+=int(r['PLAZAS']); x[2].append(r['CODIGO'])
    bad=[(d,int(D[d]['VIVIENDA TURISTICA']) if d in D else None,s[d][0],int(D[d]['PLAZAS']) if d in D else None,s[d][1],s[d][2]) for d in sorted(set(D)|set(s)) if d not in D or d not in s or int(D[d]['VIVIENDA TURISTICA'])!=s[d][0] or int(D[d]['PLAZAS'])!=s[d][1]]
    tv=sum(int(r['VIVIENDA TURISTICA']) for r in D.values()); ts=sum(s[d][0] for d in s)
    print(per,'VT distritos',tv,'VT secciones',ts,'plazas dis',sum(int(r['PLAZAS']) for r in D.values()),'discrepancias',len(bad))
    for b in bad: print('   ',b)
