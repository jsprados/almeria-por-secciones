import json, pickle, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
lab=np.load('/tmp/bw/lab.npy'); S=4; H,W=lab.shape
a=np.asarray(Image.open('/tmp/bw/notext.png').convert('RGB')).astype(int)
alm=pickle.load(open('/tmp/bw/alm.pkl','rb'))
p=json.load(open('/tmp/bw/ajustes.json'))['afin']; A=np.array([[p[0],p[1]],[p[3],p[4]]]); Ai=np.linalg.inv(A)
REG={21:'La Chanca-Pescadería',33:'Centro Rambla',24:'Santa Rita',20:'Plaza de Toros',13:'Esperanza',16:'Fuentecica-Quemadero',34:'Nicolás Salmerón',30:'Centro Histórico',26:'Cerro San Cristóbal',31:'Centro Paseo',35:'Oliveros',32:'Altamira',25:'Regiones',28:'Nueva Andalucía',15:'Barrio Alto',102:'Ciudad Jardín',506:'Zapillo',45:'500 Viviendas',29:'Cortijo Grande',170:'Nueva Almería',8:'Los Ángeles',36:'Tagarete',17:'San Félix',3:'Cruz de Caravaca',2:'Los Almendros',5:'Piedra Redonda',9:'Araceli',12:'San Luis',27:'Diezmo',18:'Los Molinos',14:'Chocillas',6:'Villablanca',4:'Torrecárdenas',7:'El Puche'}
cols={'A':(0xd5,0xff,0xe6),'B':(0xf4,0xd7,0xd7),'D':(0xee,0xff,0xaa),'E':(0xe5,0xd5,0xff),'F':(0xe3,0xf4,0xd7),'G':(0xf4,0xe3,0xd7)}
zona={}
for r,nm in REG.items():
    m=lab==r; c=a[m].mean(0); zona[nm]=min(cols,key=lambda z:np.abs(c-np.array(cols[z])).sum())
    zona[nm+'_px']=int(m.sum())
sl={k:v for k,v in zona.items() if not k.endswith('_px')}
print(sorted(sl.items(),key=lambda x:x[1]))
res={}
for c,s in sorted(alm.items()):
    img=Image.new('I',(W,H),0); d=ImageDraw.Draw(img)
    for g in getattr(s,'geoms',[s]):
        pts=[tuple((Ai@np.array([x-p[2],y-p[5]]))*S) for x,y in g.exterior.coords]
        d.polygon(pts,fill=1)
        for h in g.interiors: d.polygon([tuple((Ai@np.array([x-p[2],y-p[5]]))*S) for x,y in h.coords],fill=0)
    m=np.asarray(img)>0
    tot_px_area=s.area  # m2
    px_m2=abs(np.linalg.det(A))/S/S
    inside_canvas=m.sum()*px_m2
    vals,cnt=np.unique(lab[m],return_counts=True)
    share={REG[v]:n*px_m2 for v,n in zip(vals,cnt) if v in REG}
    res[c]=dict(area=s.area,lienzo=inside_canvas,barrios=share)
json.dump(dict(res=res,zona=zona),open('/tmp/bw/overlap.json','w'),ensure_ascii=False)
