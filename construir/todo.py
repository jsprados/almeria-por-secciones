#!/usr/bin/env python3
"""Cadena reproducible de datos/ desde las tablas de origen. Fase 1: el Atlas de
distribución de renta de los hogares (ADRH) del INE. Fase 2: Censo Anual de
Población, bloque de población (tablas 69106, 69107 y 69109).

Uso:
  python3 construir/todo.py --crudos <carpeta> [--descargar] [--salida <carpeta>] [--esperadas <json>]

  --crudos      carpeta con las tablas del INE en JSON (<id>.json): 30842 a 30850 y 37680,
                las provinciales 53688, 53689, 53690 y 53776, y las del Censo 69106, 69107 y 69109. Allí se guarda registro.json
                con la URL, la fecha, los bytes y la huella sha256 de cada tabla (no va al repositorio).
  --descargar   descarga de www.ine.es/jaxiT3/files/t/es/json/<id>.json las tablas que falten
                (con --forzar, todas).
  --salida      carpeta donde se escriben datos/ generados y el informe (por omisión, ./salida_construir).
  --esperadas   informe de diferencias ya presentadas: la orden termina con error solo si
                aparece una diferencia que no está en él. Sin este argumento, cualquier diferencia es error.

Insumos territoriales, leídos del repositorio y no de las tablas: datos/unidades.json,
datos/manifiesto.json (casado año-seccionado), geo/seccion_anual.json y geo/seccion_2026.json,
construir/insumos/asignacion_p06.json y construir/insumos/asignacion_capital_p07.json.

No toca datos/ del repositorio: escribe en --salida y compara con datos/ valor a valor y estado a estado.
"""
import argparse
import datetime
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import adrh  # noqa: E402
import agregados as ag  # noqa: E402
import censo  # noqa: E402
import compara  # noqa: E402
import derivados  # noqa: E402
import escritura  # noqa: E402
import ine  # noqa: E402
import manifiesto  # noqa: E402

# Indicadores del ADRH que la página publica en zona ERACIS (fase P10, 19-12-2026). El resto llega a ERACIS
# en la fase 2 del plan del 21-12-2026 (G1), con el sí del responsable; hasta entonces la cadena no lo genera.
ERACIS_PUBLICADO = {'pob', 'edad', 'm18', 'm65a', 'thog', 'unip', 'ext', 'rnp', 'rbp', 'rnh', 'rbh', 'u5', 'u75', 'u10'}

FUERA = {
    'den': 'densidad: necesita la superficie de cada unidad en el seccionado de cada año, sin simplificar (fase cartográfica)',
    'itniv, itdif, ittipo': 'índice de nivel y trayectoria: combina el ADRH con EPABRA (IECA), fuera de esta fase',
    'perfil, ficha, extremos, comprobaciones': 'compendios derivados de varios ficheros de datos/, para una fase posterior',
}


def registro_de(crudos, tablas, descargar, forzar):
    ruta = os.path.join(crudos, 'registro.json')
    reg = json.load(open(ruta, encoding='utf-8')) if os.path.exists(ruta) else {}
    for t in tablas:
        f = os.path.join(crudos, f'{t}.json')
        if descargar and (forzar or not os.path.exists(f)):
            print(f'descarga {t}', flush=True)
            reg[t] = ine.descargar(t, crudos)
        elif not os.path.exists(f):
            raise SystemExit(f'falta {f}: tabla {t} del INE ({ine.URL.format(id=t)}); use --descargar o apórtela')
        h = ine.sha256(f)
        if t not in reg or reg[t].get('sha256') != h:
            mt = datetime.datetime.fromtimestamp(os.path.getmtime(f), datetime.timezone.utc)
            reg[t] = {'tabla': t, 'url': ine.URL.format(id=t), 'fecha': mt.strftime('%Y-%m-%dT%H:%M:%SZ'),
                      'fecha_origen': 'fecha de modificación del fichero', 'bytes': os.path.getsize(f), 'sha256': h}
    with open(ruta, 'w', encoding='utf-8') as fo:
        json.dump(reg, fo, ensure_ascii=False, indent=1)
    return reg


def anios_nuevos(crudos):
    """{tabla: [años]} publicados en los crudos y que la cadena no conoce todavía (adrh.ANIOS, censo.ANIOS).
    Un año nuevo necesita casarse con su seccionado (instrucciones, <como_trabajar> 3): la cadena no lo añade sola."""
    out = {}
    for t, conocidos in [(t, adrh.ANIOS) for t in adrh.TABLAS] + [(t, censo.ANIOS) for t in censo.TABLAS]:
        ys = {x['Anyo'] for s in json.load(open(os.path.join(crudos, f'{t}.json'), encoding='utf-8')) for x in s['Data']}
        nuevos = sorted(y for y in ys if y not in conocidos)
        if nuevos:
            out[t] = nuevos
    return out


def construye(crudos, registro):
    S = {t: ine.leer(os.path.join(crudos, f'{t}.json')) for t in adrh.TABLAS}
    S.update({t: ine.leer(os.path.join(crudos, f'{t}.json'), solo_provincia=adrh.PROVINCIA)
              for t in adrh.TABLAS_PROVINCIA.values()})
    G = lambda n: {f['properties']['c'] for f in json.load(open(os.path.join(RAIZ, 'geo', n), encoding='utf-8'))['features']}
    dib = {'seccion': G('seccion_2026.json'), 'distrito': G('distrito_2026.json'), 'municipio': G('municipio_lim2026.json')}
    V, avisos = adrh.niveles_ine(S, dib)
    T = ag.Territorio(RAIZ, os.path.join(AQUI, 'insumos'))
    P = ag.Ponderador(V)
    cat = adrh.catalogo()
    docs, cobs = {}, {}
    for k, sp in cat.items():
        an = sp.get('anios', adrh.ANIOS)
        vals = dict(V[k])
        espec = adrh.especificacion_agregado(k)
        if espec:
            niv = [nv for nv in ag.PROPIOS if not (nv == 'provincia' and 'provincia' in vals)
                   and not (nv == 'eracis' and k not in ERACIS_PUBLICADO)]
            o, cob = ag.agrega(T, V[k], an, espec[0], espec[1], P, adrh.ANIOS, niv)
            vals.update(o)
            cobs[k] = cob
        prov = adrh.TABLAS_PROVINCIA.get(sp['tabla']) if 'provincia' in V[k] else None
        d = {'procedencia': escritura.procedencia(k, sp, list(vals), an, registro, espec, prov), 'anios': an, 'valores': vals}
        if espec:
            d['cobertura_agregado'] = cobs[k]
        if k in avisos:
            d['procedencia']['aviso_unidad'] = avisos[k]
        docs[k] = d
    # derivados
    UJ = json.load(open(os.path.join(RAIZ, 'datos', 'unidades.json'), encoding='utf-8'))
    der = {
        'rrh': ('30842', derivados.rrh(docs['rnh']['valores'], adrh.ANIOS, UJ), adrh.ANIOS,
                'Renta neta media por hogar de la unidad entre la de su municipio, por 100.'),
        'bpn': ('30849', {**derivados.brechas(docs['n60x']['valores'], docs['n60e']['valores']),
                          **derivados.brechas_propias(docs['n60x']['valores'], docs['n60e']['valores'], ag.PROPIOS)}, [2024],
                'Porcentaje bajo el 60 % de la mediana de n60x menos el de n60e, en puntos; en los ámbitos propios, '
                'diferencia de los dos agregados propios, solo si los dos tienen valor.'),
        'bps': ('30848', derivados.brechas(docs['xr60Ma1864']['valores'], docs['xr60Ha1864']['valores']), [2024],
                'Porcentaje bajo el 60 % de la mediana de xr60Ma1864 menos el de xr60Ha1864, en puntos. No se agrega.'),
    }
    for k, (t, vals, an, txt) in der.items():
        if k not in ERACIS_PUBLICADO:
            vals.pop('eracis', None)
        sp = {'tabla': t, 'filtro': {'derivado': k}, 'unidad': 'índice' if k == 'rrh' else 'puntos porcentuales'}
        docs[k] = {'procedencia': escritura.procedencia(k, sp, list(vals), an, registro, derivado=txt), 'anios': an, 'valores': vals}
    return docs, avisos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--crudos', required=True)
    ap.add_argument('--descargar', action='store_true')
    ap.add_argument('--forzar', action='store_true')
    ap.add_argument('--salida', default='salida_construir')
    ap.add_argument('--esperadas')
    a = ap.parse_args()
    tablas = adrh.TABLAS + list(adrh.TABLAS_PROVINCIA.values()) + censo.TABLAS
    reg = registro_de(a.crudos, tablas, a.descargar, a.forzar)
    docs, avisos = construye(a.crudos, reg)
    for k, d in censo.construye(RAIZ, os.path.join(AQUI, 'insumos'), a.crudos, ag.PROPIOS).items():
        t = d['procedencia']['tabla']
        d['procedencia'].update({'consulta': (reg[t].get('fecha') or '')[:10] or None,
                                 'fichero_origen': reg[t]['url'], 'sha256_crudos': {t: reg[t]['sha256']}})
        docs[k] = d
    cat = adrh.catalogo()
    sal = os.path.join(a.salida, 'datos')
    paquetes = {}
    for k, d in docs.items():
        pq = cat.get(k, {}).get('paquete')
        if pq:
            paquetes.setdefault(pq, {})[k] = d
        else:
            escritura.escribe(os.path.join(sal, f'{k}.json'), d)
    for pq, dd in paquetes.items():
        escritura.escribe(os.path.join(sal, f'{pq}.json'), escritura.paquete(pq, dd, sorted({d['procedencia']['tabla'] for d in dd.values()})))
    main_ind = compara.indicadores(os.path.join(RAIZ, 'datos'))
    inf = compara.compara(compara.indicadores(sal), main_ind)
    base = json.load(open(os.path.join(RAIZ, 'datos', 'manifiesto.json'), encoding='utf-8'))
    ent = manifiesto.entradas(sal)
    inf['manifiesto'] = {'entradas': len(ent), 'diferencias_estructurales': manifiesto.compara_con(ent, base)}
    inf['avisos_unidad'] = avisos
    inf['crudos'] = {t: {c: reg[t][c] for c in ('url', 'fecha', 'bytes', 'sha256')} for t in tablas}
    inf['fuera_de_esta_fase'] = FUERA
    inf['anios_nuevos'] = anios_nuevos(a.crudos)
    escritura.escribe(os.path.join(a.salida, 'informe_diferencias.json'), inf)
    with open(os.path.join(a.salida, 'informe_diferencias.md'), 'w', encoding='utf-8') as f:
        f.write(compara.markdown(inf, FUERA))
    print(f'indicadores {inf["indicadores_generados"]}, celdas {inf["celdas_comparadas"]}, iguales {inf["celdas_iguales"]}, '
          f'diferencias {inf["diferencias"]}, manifiesto con diferencias {len(inf["manifiesto"]["diferencias_estructurales"])}')
    if inf['anios_nuevos']:
        print('años nuevos en las tablas de origen, sin casar con su seccionado:', json.dumps(inf['anios_nuevos']))
        return 4
    if a.esperadas:
        esp = json.load(open(a.esperadas, encoding='utf-8'))
        nuevas = {t: v for t, v in inf['tipos'].items() if esp.get('tipos', {}).get(t) != v}
        nuevas_m = {k: v for k, v in inf['manifiesto']['diferencias_estructurales'].items()
                    if esp.get('manifiesto', {}).get(k) != v}
        if nuevas or nuevas_m:
            print('diferencias no presentadas:', json.dumps({'datos': nuevas, 'manifiesto': nuevas_m}, ensure_ascii=False)[:4000])
            return 1
        return 0
    return 1 if inf['diferencias'] or inf['manifiesto']['diferencias_estructurales'] else 0


if __name__ == '__main__':
    sys.exit(main())
