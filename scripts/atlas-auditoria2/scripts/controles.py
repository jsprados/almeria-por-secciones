import json,sys,collections
R=sys.argv[1];J=lambda f:json.load(open(f'{R}/datos/{f}.json'))
UJ=json.load(open(f'{R}/datos/unidades.json'));U=UJ['unidades']
def ser(D):return [str(x['id']) for x in D['periodos']] if D.get('periodos') else [str(a) for a in D['anios']]
# 1 controles de población
for f in ['pob','cpob']:
    D=J(f);ids=ser(D);V=D['valores'];bad=0;tot=0;ej=[]
    for i,y in enumerate(ids):
        sm=collections.Counter();inc=set()
        for c,a in V['seccion'].items():
            r=a[i]
            if r and r[1]=='dato':sm[c[:5]]+=r[0]
            elif r and r[1]!='sin_dato':inc.add(c[:5])
        for m,a in V['municipio'].items():
            r=a[i]
            if not r or r[1]!='dato' or m in inc or m not in sm:continue
            tot+=1
            if abs(sm[m]-r[0])>0:bad+=1;ej.append((y,m,sm[m],r[0]))
        pv=list(V['provincia'].values())[0][i]
        smm=sum(a[i][0] for a in V['municipio'].values() if a[i] and a[i][1]=='dato')
        print(f,y,'provincia',pv[0] if pv else None,'suma municipios',smm,'dif',(pv[0]-smm) if pv and pv[0] is not None else None)
    print(f,'municipios comparados',tot,'distintos',bad,ej[:8])
# 2 recálculo rnp/rbp comarca y provincia (media ponderada por población de municipios)
pob=J('pob');ip=ser(pob)
for f,w in [('rnp','p'),('rbp','p'),('rnh','h'),('rbh','h')]:
    D=J(f);ids=ser(D);th=J('thog');dif=[];n=0
    for lv,key in [('comarca','k'),('provincia',None)]:
        for c,a in D['valores'][lv].items():
            for i,y in enumerate(ids):
                r=a[i]
                if not r or r[1]!='dato':continue
                ms=[m for m,u in U.items() if u['l']=='municipio' and (key is None or u.get(key)==c)]
                num=den=0
                for m in ms:
                    v=D['valores']['municipio'].get(m,[None]*20)[i];pp=pob['valores']['municipio'].get(m,[None]*20)[ip.index(y)]
                    if not v or v[1]!='dato' or not pp or pp[1]!='dato':continue
                    ww=pp[0]
                    if w=='h':
                        t=th['valores']['municipio'].get(m)[ser(th).index(y)]
                        if not t or t[1]!='dato':continue
                        ww=pp[0]/t[0]
                    num+=v[0]*ww;den+=ww
                calc=num/den;n+=1
                if abs(calc-r[0])>1:dif.append((lv,c,y,round(calc,1),r[0]))
    print(f,'agregados recalculados',n,'con diferencia > 1 €',len(dif),dif[:6])
# 3 signo de las brechas
for f,a,b in [('bpn','n60x','n60e')]:
    D=J(f);A=J(a);B=J(b);bad=[];n=0
    for lv in D['valores']:
        for c,s in D['valores'][lv].items():
            r=s[0];x=A['valores'][lv].get(c,[None])[0];e=B['valores'][lv].get(c,[None])[0]
            if not r or r[1] in('oculto','sin_dato','no_procede','no_calculable'):continue
            n+=1;exp={('dato','dato'):'dato',('cota_inferior','dato'):'cota_inferior',('cota_superior','dato'):'cota_superior',('dato','cota_inferior'):'cota_superior',('dato','cota_superior'):'cota_inferior'}.get((x[1],e[1]))
            if exp!=r[1] or abs((x[0]-e[0])-r[0])>0.051:bad.append((lv,c,x,e,r))
    print(f,'brechas comprobadas',n,'incoherentes',len(bad),bad[:4])
