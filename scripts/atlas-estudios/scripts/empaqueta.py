"""Agrupa los 24 ficheros de indicador en 4 paquetes, uno por tabla del INE (límite de 512 ficheros por versión del artefacto).
Uso: python3 -I empaqueta.py DIR_INDICADORES SALIDA"""
import json,sys,glob,os,collections
D,OUT=sys.argv[1:3]
P=collections.defaultdict(dict)
for f in sorted(glob.glob(D+'/*.json')):
    k=os.path.basename(f)[:-5]; x=json.load(open(f)); P[x['procedencia']['tabla']][k]=x
for t,inds in P.items():
    pr={'contenido':f'Paquete de los indicadores derivados de la tabla {t} del INE (Censo Anual de Población). Cada indicador conserva su procedencia completa dentro de «indicadores»; el paquete solo reduce el número de ficheros servidos.',
        'tabla':t,'indicadores':sorted(inds),'calculado':'atlas-estudios/scripts/empaqueta.py, 2026-12-14'}
    json.dump({'procedencia':pr,'indicadores':inds},open(f'{OUT}/censo_{t}.json','w'),ensure_ascii=False,separators=(',',':'))
    print(t,sorted(inds),os.path.getsize(f'{OUT}/censo_{t}.json'))
