import json
OUT='/home/user/sid/out/'
U=json.load(open(OUT+'datos/unidades.json'))['unidades']
A=[c for c,u in U.items() if u['l']=='arciprestazgo']
pob=json.load(open(OUT+'datos/pob.json')); P=pob['valores']['seccion']
rep={}
for k in ('pob','ext','den'):
    f=OUT+f'datos/{k}.json'; d=json.load(open(f)); d['valores']['arciprestazgo']={}
    for a in A:
        ss=[s for s in P if U.get(s,{}).get('a')==a]; assert ss
        ok=all(P[s][0][1]=='dato' for s in ss); tot=sum(P[s][0][0] for s in ss)
        if k=='pob': v=[tot,'dato'] if ok else [None,'sin_dato']
        elif k=='ext':
            E=d['valores']['seccion']; ok2=ok and all(E[s][0][1]=='dato' for s in ss)
            v=[round(sum(P[s][0][0]*E[s][0][0] for s in ss)/tot,1),'dato'] if ok2 else [None,'sin_dato']
        else: v=[round(tot/U[a]['km2'],1),'dato'] if ok else [None,'sin_dato']
        d['valores']['arciprestazgo'][a]=[v]
    d['procedencia']['niveles']=list(d['valores']); d['procedencia']['arciprestazgo']='Suma o media ponderada de las secciones asignadas a cada arciprestazgo.'
    json.dump(d,open(f,'w'),separators=(',',':'),ensure_ascii=False)
    rep[k]={a:d['valores']['arciprestazgo'][a][0] for a in A}
rep['control_pob_arc']=sum(v[0] for v in rep['pob'].values())
for k in ('rnp','rbp'):
    f=OUT+f'datos/{k}.json'; d=json.load(open(f)); i=d['anios'].index(2024); R=d['valores']['seccion']; d['valores']['arciprestazgo']={}
    cov=d.setdefault('cobertura_agregado',{})
    for a in A:
        ss=[s for s in P if U.get(s,{}).get('a')==a]; okk=[s for s in ss if R[s][i][1]=='dato']
        pt=sum(P[s][0][0] for s in ss); po=sum(P[s][0][0] for s in okk)
        row=[[None,'sin_dato'] for _ in d['anios']]
        cot=[s for s in ss if R[s][i][1] in ('cota_inferior','cota_superior')]; est={R[s][i][1] for s in cot}
        if cot and len(est)==1:   # la cota se propaga: el agregado es otra cota del mismo sentido
            inc=okk+cot; row[i]=[round(sum(R[s][i][0]*P[s][0][0] for s in inc)/sum(P[s][0][0] for s in inc)),est.pop()]; okk=inc; po=sum(P[s][0][0] for s in okk)
        else: row[i]=[round(sum(R[s][i][0]*P[s][0][0] for s in okk)/po),'dato']
        d['valores']['arciprestazgo'][a]=row
        cov[a]={'secciones':len(ss),'con_dato':len(okk),'excluidos':[s for s in ss if s not in okk],'pob_cubierta_pct':round(100*po/pt,2)}
    d['procedencia']['niveles']=list(d['valores'])
    d['procedencia']['agregado_arciprestazgo']='Arciprestazgo, solo 2024: media de las secciones ponderada por su población de 2024 (30850); secciones con cota u oculto fuera, con la población cubierta declarada.'
    json.dump(d,open(f,'w'),separators=(',',':'),ensure_ascii=False)
    rep[k]={a:(d['valores']['arciprestazgo'][a][i][0],cov[a]['pob_cubierta_pct'],cov[a]['excluidos']) for a in A}
print(json.dumps(rep,ensure_ascii=False,indent=0))
json.dump(rep,open('/home/user/sid/informe_arc_adrh.json','w'),ensure_ascii=False,indent=1)
