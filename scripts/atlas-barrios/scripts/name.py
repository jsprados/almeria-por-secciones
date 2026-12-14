import json, numpy as np
from scipy import ndimage
lab=np.load('/tmp/bw/lab.npy'); regs=json.load(open('/tmp/bw/regs.json')); S=4
tx=json.load(open('/tmp/bw/textos.json'))
names={4:'La Chanca',5:'Pescadería',6:'Centro Rambla',7:'Santa Rita',8:'Plaza de Toros',9:'Esperanza',10:'Fuentecica-Quemadero',12:'Nicolás Salmerón',13:'Centro Histórico',14:'Cerro San Cristóbal',15:'Centro Paseo',17:'Oliveros',18:'Altamira',19:'Regiones',20:'Nueva Andalucía',22:'Barrio Alto',23:'Ciudad Jardín',24:'Zapillo',25:'500 Viviendas',26:'Cortijo Grande',27:'Nueva Almería',28:'Los Ángeles',29:'Tagarete',30:'San Félix',32:'Cruz de Caravaca',33:'Los Almendros',34:'Piedra Redonda',35:'Araceli',37:'San Luis',38:'Diezmo',39:'Los Molinos',40:'Chocillas',41:'Villablanca',42:'Torrecárdenas',43:'El Puche'}
big=set(int(k) for k in regs)
res={}
for i,nm in names.items():
    g,bb=tx[i]; x0,y0,x1,y1=[int(v*S) for v in bb]
    sub=lab[y0:y1,x0:x1]; vals,cnt=np.unique(sub[np.isin(sub,list(big))],return_counts=True)
    res[nm]=sorted(zip(cnt.tolist(),vals.tolist()),reverse=True)
    print(nm, res[nm][:3])
used={v for r in res.values() for c,v in r[:1]}
print('sin etiqueta:',[(k,v['size'],[round(c) for c in v['c']]) for k,v in regs.items() if int(k) not in used])
