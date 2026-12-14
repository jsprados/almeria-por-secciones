import json
OUT='/home/user/sid/out/'; Y10=list(range(2015,2025)); CONS='2026-12-06'
files=json.load(open('/tmp/adrh2_vals.json'))
U=json.load(open(OUT+'datos/unidades.json'))['unidades']; P=json.load(open(OUT+'datos/pob.json'))['valores']
META={'fsal':('Peso del salario','30843','% de la renta','Fuente de ingreso: salario'),'fpen':('Peso de las pensiones','30843','% de la renta',''),'fdes':('Peso de las prestaciones por desempleo','30843','% de la renta',''),'fopr':('Peso de otras prestaciones','30843','% de la renta',''),'fotr':('Peso de otros ingresos','30843','% de la renta',''),
 'gini':('Índice de Gini','37680','índice de 0 a 100','El INE lo rotula como porcentaje; es un índice en escala de 0 a 100.'),'p8020':('Razón P80/P20','37680','veces',''),
 'u5':('Ingresos por unidad de consumo bajo 5.000 €','30844','% de la población',''),'u75':('Ingresos por unidad de consumo bajo 7.500 €','30844','% de la población',''),'u10':('Ingresos por unidad de consumo bajo 10.000 €','30844','% de la población',''),
 'r40':('Bajo el 40 % de la mediana','30847','% de la población',''),'r50':('Bajo el 50 % de la mediana','30847','% de la población',''),'r60':('Bajo el 60 % de la mediana','30847','% de la población',''),'r140':('Sobre el 140 % de la mediana','30847','% de la población',''),'r160':('Sobre el 160 % de la mediana','30847','% de la población',''),'r200':('Sobre el 200 % de la mediana','30847','% de la población',''),
 'n60e':('Bajo el 60 % de la mediana, nacionalidad española','30849','% de la población española',''),'n60x':('Bajo el 60 % de la mediana, nacionalidad extranjera','30849','% de la población extranjera','')}
rep={}
def agg(rows,pops):
    ok=[(r,p) for r,p in zip(rows,pops) if r[1] in ('dato','cota_inferior','cota_superior') and r[0] is not None]
    dirs={r[1] for r,p in ok if r[1]!='dato'}
    pt=sum(pops); po=sum(p for r,p in ok)
    if len(dirs)>1 or not pt or po/pt<0.95: return [None,'sin_dato'],round(100*po/pt,2) if pt else 0
    return [round(sum(r[0]*p for r,p in ok)/po,1),dirs.pop() if dirs else 'dato'],round(100*po/pt,2)
for k,(t,V) in files.items():
    anios=Y10
    if t=='30849':  # cobertura casi nula antes de 2024
        i=Y10.index(2024); V={l:{c:[r[i]] for c,r in d.items()} for l,d in V.items()}; anios=[2024]
    cov={}
    if t=='30844':
        i=Y10.index(2024)
        for lv,key,base in (('comarca','k','municipio'),('provincia',None,'municipio'),('arciprestazgo','a','seccion')):
            V[lv]={}
            groups=sorted({U[c][key] for c in U if U[c]['l']==base and U[c].get(key)}) if key else ['04']
            for g in groups:
                mem=[c for c in U if U[c]['l']==base and (key is None or U[c].get(key)==g)]
                if base=='municipio' and key=='a': continue
                rows=[V[base].get(c,[[None,'sin_dato']]*10)[i] for c in mem]; pops=[P[base][c][0][0] for c in mem]
                v,cv=agg(rows,pops); row=[[None,'sin_dato'] for _ in Y10]; row[i]=v; V[lv][g]=row
                cov[g]={'unidades':len(mem),'pob_cubierta_pct':cv,'excluidos':[c for c,r in zip(mem,rows) if r[1] not in ('dato','cota_inferior','cota_superior')]}
        rep[k]={g:(V[l][g][i],cov[g]['pob_cubierta_pct']) for l in ('comarca','arciprestazgo','provincia') for g in V[l]}
    t_,tab,u,aviso=META[k]
    pro={'fuente':'INE, Atlas de distribución de renta de los hogares (ADRH)','tabla':tab,'indicador':t_,'unidad':u,'niveles':list(V),'anios':anios,'consulta':CONS,'fichero_origen':f'{tab}.json aportado por el usuario el 2026-12-06'}
    if aviso and not aviso.startswith('Fuente'): pro['aviso_unidad']=aviso
    if t=='30844': pro['agregado']='Comarca, arciprestazgo y provincia, solo 2024: media ponderada por la población de 2024 (30850) de municipios (comarca, provincia) o secciones (arciprestazgo); ocultos fuera con cobertura declarada (mínimo 95 %); las cotas entran con su valor y el agregado hereda su sentido.'
    if t=='30849': pro['cobertura']='Solo 2024: antes de 2024 casi todas las unidades están ocultas por secreto estadístico.'
    d={'procedencia':pro,'anios':anios,'valores':V}
    if cov: d['cobertura_agregado']=cov
    json.dump(d,open(OUT+f'datos/{k}.json','w'),separators=(',',':'),ensure_ascii=False)
print(json.dumps(rep,ensure_ascii=False))
