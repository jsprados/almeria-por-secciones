#!/usr/bin/env python3
"""D2. Comprobación de extremos de las cotas del INE (excepción D2 a la regla 5).

Reconstruido el 10-12-2026 (cierra el pendiente A7 del informe P05 en lo que toca a este script).

Regla (decidida por el usuario el 10-12-2026: primero desigualdad estricta y después, el mismo día, empate conjunto en el borde):
en cada fichero de datos/, nivel publicado por el INE (sección, distrito y municipio) y periodo, las unidades con cota se colocan
en su extremo si toda cota inferior es menor o igual que el mínimo publicado y toda cota superior mayor o igual que el máximo
publicado. Si una cota es igual al extremo, las unidades publicadas con ese valor comparten el bloque de empate (empate conjunto).
Si una sola cota cae dentro del intervalo publicado, ninguna se coloca (cambio de régimen). Las cotas nunca entran en cortes,
medias, agregados ni filtros. En los niveles agregados propios no debe quedar ninguna cota (regla 4).

Uso: python3 -I d2_extremos.py <carpeta del sitio> [--escribir] [--comparar <extremos.json anterior>]
Sin --escribir solo informa. La salida es determinista: mismas entradas, mismos bytes. La misma regla está en js/datos.js, función extremos().
"""
import json, os, sys, glob, argparse, hashlib

INE = ['seccion', 'distrito', 'municipio']

def periodos(d):
    if d.get('periodos'):
        return [str(p['id']) for p in d['periodos']]
    return [str(a) for a in d['anios']]

def anio(p):
    return int(p) if p.isdigit() else p

def analiza(sitio):
    comb = []          # una fila por fichero, nivel INE y periodo con alguna cota
    agregados = []     # cotas en niveles que no publica el INE
    acotadas = 0
    ficheros = sorted(glob.glob(os.path.join(sitio, 'datos', '*.json')))
    leidos = 0
    huella = hashlib.sha256()
    for ruta in ficheros:
        d = json.load(open(ruta, encoding='utf-8'))
        if not (isinstance(d, dict) and 'valores' in d and ('anios' in d or 'periodos' in d)):
            continue
        leidos += 1
        f = os.path.basename(ruta)[:-5]
        huella.update(f.encode() + b'\0' + open(ruta, 'rb').read() + b'\0')
        ps = periodos(d)
        for lv, unidades in d['valores'].items():
            for i, p in enumerate(ps):
                pub, ci, cs = [], [], []
                for c, serie in unidades.items():
                    r = serie[i] if i < len(serie) else None
                    if not r or r[0] is None or isinstance(r[0], str):
                        continue
                    e = r[1]
                    if e == 'dato': pub.append(r[0])
                    elif e == 'cota_inferior': ci.append((c, r[0]))
                    elif e == 'cota_superior': cs.append((c, r[0]))
                if not ci and not cs:
                    continue
                if lv not in INE:
                    agregados.append({'fichero': f, 'nivel': lv, 'anio': anio(p), 'cotas': len(ci) + len(cs)})
                    continue
                acotadas += len(ci) + len(cs)
                mn = min(pub) if pub else None
                mx = max(pub) if pub else None
                mal_i = [(c, v) for c, v in ci if mn is None or v > mn]
                mal_s = [(c, v) for c, v in cs if mx is None or v < mx]
                comb.append({'fichero': f, 'nivel': lv, 'anio': anio(p), 'publicados': len(pub),
                             'minimo_publicado': mn, 'maximo_publicado': mx,
                             'cotas_inferiores': len(ci), 'cotas_superiores': len(cs),
                             'mayor_cota_inferior': max((v for _, v in ci), default=None),
                             'menor_cota_superior': min((v for _, v in cs), default=None),
                             'cumple': not mal_i and not mal_s and mn is not None,
                             'cotas_en_el_borde': sum(1 for _, v in ci if v == mn) + sum(1 for _, v in cs if v == mx),
                             'publicadas_en_el_borde': (sum(1 for v in pub if v == mn) if any(v == mn for _, v in ci) else 0) + (sum(1 for v in pub if v == mx) if any(v == mx for _, v in cs) else 0),
                             'incumplen': [c for c, _ in mal_i + mal_s]})
    return leidos, comb, agregados, acotadas, huella.hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sitio'); ap.add_argument('--escribir', action='store_true'); ap.add_argument('--comparar')
    a = ap.parse_args()
    leidos, comb, agregados, acotadas, huella = analiza(a.sitio)
    no = [c for c in comb if not c['cumple']]
    campos = ('fichero', 'nivel', 'anio', 'minimo_publicado', 'mayor_cota_inferior', 'maximo_publicado', 'menor_cota_superior', 'incumplen')
    out = {
        'procedencia': {
            'script': 'scripts/d2_extremos.py',
            'descripcion': 'D2. Comprobación de extremos de las cotas del INE, con empate conjunto en el borde (excepción D2 a la regla 5).',
            'regla': 'cota inferior <= mínimo publicado y cota superior >= máximo publicado, por fichero, nivel publicado por el INE y periodo; con igualdad, las unidades publicadas con el valor del borde comparten el bloque de empate; si una sola cota cae dentro del intervalo publicado, ninguna se coloca en el extremo (cambio de régimen)',
            'decision': 'Excepción D2 aprobada por el usuario el 10-12-2026 con desigualdad estricta; el mismo día eligió el empate conjunto en el borde para las cotas iguales al extremo.',
            'ficheros_leidos': leidos,
            'sha256_entradas': huella,
            'determinista': 'sin fecha ni reloj: la salida depende solo del contenido de datos/*.json con valores (extremos.json no se lee)',
        },
        'resumen': {
            'regla': 'cota inferior <= mínimo publicado y cota superior >= máximo publicado, con empate conjunto en el borde, por fichero, ámbito y año',
            'combinaciones_con_cotas': len(comb) + len(agregados),
            'combinaciones_con_cotas_ine': len(comb),
            'cumplen_ine': len(comb) - len(no),
            'no_cumplen_ine': [{k: c[k] for k in campos} for c in no],
            'combinaciones_con_cotas_agregados': len(agregados),
            'unidades_acotadas_ine': acotadas,
            'empate_en_borde_ine': sum(1 for c in comb if c['cumple'] and c['cotas_en_el_borde']),
            'cotas_en_el_borde_ine': sum(c['cotas_en_el_borde'] for c in comb if c['cumple']),
            'publicadas_en_el_borde_ine': sum(c['publicadas_en_el_borde'] for c in comb if c['cumple']),
        },
        'combinaciones': [{k: c[k] for k in ('fichero', 'nivel', 'anio', 'publicados', 'cotas_inferiores', 'cotas_superiores', 'cumple', 'cotas_en_el_borde', 'publicadas_en_el_borde')} for c in comb],
    }
    print(f"ficheros con valores: {leidos}; combinaciones con cotas (INE): {len(comb)}; cumplen: {len(comb)-len(no)}; no cumplen: {len(no)}; "
          f"celdas acotadas: {acotadas}; combinaciones con cotas en agregados: {len(agregados)}")
    for c in no:
        print('  no cumple:', c['fichero'], c['nivel'], c['anio'], 'min', c['minimo_publicado'], 'max cota inf', c['mayor_cota_inferior'],
              'max', c['maximo_publicado'], 'min cota sup', c['menor_cota_superior'], 'incumplen', len(c['incumplen']))
    if a.comparar:
        prev = json.load(open(a.comparar, encoding='utf-8'))['resumen']
        k = lambda x: (x['fichero'], x['nivel'], x['anio'])
        antes = {k(x) for x in prev.get('no_cumplen_ine', [])}; ahora = {k(x) for x in no}
        print('comparación con el anterior:', {'antes': {kk: prev.get(kk) for kk in ('combinaciones_con_cotas_ine', 'cumplen_ine', 'unidades_acotadas_ine')},
              'pasan_a_no_cumplir': sorted(ahora - antes), 'pasan_a_cumplir': sorted(antes - ahora)})
    if agregados:
        print('AVISO: cotas en niveles agregados (regla 4 incumplida):', agregados[:10])
    if a.escribir:
        json.dump(out, open(os.path.join(a.sitio, 'datos', 'extremos.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('escrito datos/extremos.json')
    return 1 if agregados else 0

if __name__ == '__main__':
    sys.exit(main())
