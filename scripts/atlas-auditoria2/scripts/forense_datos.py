import json,sys,os,collections,glob
R=sys.argv[1]
J=lambda p:json.load(open(os.path.join(R,p)))
M=J('datos/manifiesto.json');UJ=J('datos/unidades.json');U=UJ['unidades']
LV={n['id']:n for e in UJ['esquemas']['lista'] for n in e['niveles']}
LOW=[l for l in LV if LV[l]['origen'].get('adrh')=='ine']
EST={'dato','cota_inferior','cota_superior','oculto','sin_dato','no_procede','no_calculable'}
out=collections.defaultdict(list)
def add(k,msg):out[k].append(msg)
files=sorted(M['ficheros'])
for f in files:
    p=f'datos/{f}.json'
    if not os.path.exists(os.path.join(R,p)):add('falta_fichero',f);continue
    D=J(p);pr=D.get('procedencia',{})
    for k in ['fuente','tabla','indicador','unidad','niveles','consulta']:
        if not pr.get(k):add('procedencia_incompleta',f'{f}:{k}')
    ids=[str(x['id']) for x in D['periodos']] if D.get('periodos') else [str(a) for a in D.get('anios',[])]
    for lv,cc in D.get('valores',{}).items():
        if lv not in LV:add('nivel_desconocido',f'{f}:{lv}');continue
        for c,arr in cc.items():
            if not isinstance(c,str):add('codigo_no_texto',f'{f}:{c}')
            if c not in U and not (lv=='seccion' or lv=='distrito'):add('codigo_sin_unidad',f'{f}:{lv}:{c}')
            if len(arr)!=len(ids):add('longitud_serie',f'{f}:{lv}:{c}:{len(arr)}!={len(ids)}')
            for i,r in enumerate(arr):
                if r is None:continue
                v,e=r[0],r[1]
                if e not in EST:add('estado_raro',f'{f}:{lv}:{c}:{ids[i]}:{e}')
                if e=='dato' and v is None:add('dato_nulo',f'{f}:{lv}:{c}:{ids[i]}')
                if e in('oculto','sin_dato') and v is not None:add('oculto_con_valor',f'{f}:{lv}:{c}:{ids[i]}:{v}')
                if e.startswith('cota') and v is None:add('cota_sin_valor',f'{f}:{lv}:{c}:{ids[i]}')
                if e.startswith('cota') and lv not in LOW and LV[lv]['origen'].get(pr.get('fuente','')[:0] or 'adrh')!='ine':
                    add('cota_en_agregado_propio',f'{f}:{lv}:{ids[i]}')
    ca=D.get('cobertura_agregado')
    if ca:
        for lv,cc in ca.items():
            if not isinstance(cc,dict):continue
            for c,yy in cc.items():
                if not isinstance(yy,dict):continue
                for y,o in yy.items():
                    if isinstance(o,dict) and isinstance(o.get('pob_cubierta_pct'),(int,float)) and o['pob_cubierta_pct']<95:
                        i=ids.index(str(y)) if str(y) in ids else None
                        r=D['valores'].get(lv,{}).get(c,[None]*99)[i] if i is not None else None
                        if r and r[1]=='dato':add('agregado_publicado_bajo_95',f'{f}:{lv}:{c}:{y}:{o["pob_cubierta_pct"]}')
# resumen
res={k:{'n':len(v),'ej':v[:12]} for k,v in out.items()}
# cotas en agregados: agrupar
agg=collections.Counter(x.rsplit(':',1)[0] for x in out.get('cota_en_agregado_propio',[]))
res['cota_en_agregado_propio_por_fichero_nivel']=dict(agg.most_common(40))
json.dump(res,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
for k,v in res.items():print(k, v if k.endswith('nivel') else v['n'], '' if k.endswith('nivel') else v['ej'][:4])
