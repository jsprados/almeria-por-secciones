#!/usr/bin/env python3
"""Control, sin datos: qué mide el índice de disimilitud de un grupo de menos de 100 personas.

El índice de Duncan crece solo por azar cuando el grupo es pequeño: diez personas no pueden repartirse entre cinco secciones en
la misma proporción que miles de españoles. Para cada unidad que reúne dos secciones o más y cada una de las 26 nacionalidades de
datos/np*.json compara el índice observado con el de repartir a esas mismas personas al azar, sección a sección, con la
distribución de la población española (1.000 repartos, semilla fija). Un índice que no pasa del percentil 95 de esos repartos no se
distingue del azar.

Es el motivo del mínimo de 100 personas (MIN_PERSONAS en construir/censo_seccion.py), que vale en todos los niveles.

Uso: python3 umbral_segregacion.py REPOSITORIO [AÑO]
Necesita numpy.
"""
import json
import os
import sys

import numpy as np

TRAMOS = (1, 10, 25, 50, 100, 250, 1000, None)
REPARTOS = 1000


def main():
    raiz, anio = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2025
    sys.path.insert(0, os.path.join(raiz, 'construir'))
    import agregados
    import ambitos
    from censo_seccion import MIN_PERSONAS

    def lee(ruta):
        with open(os.path.join(raiz, ruta), encoding='utf-8') as f:
            return json.load(f)

    casado = {int(y): int(c['seccionado']) for y, c in lee('datos/manifiesto.json')['fuentes']['censo']['casado']['seccion'].items()}
    T = agregados.Territorio(raiz, os.path.join(raiz, 'construir', 'insumos'), casado)
    cpob, perfil = lee('datos/cpob.json'), lee('datos/perfil.json')['u']
    F = ambitos.Formador(T, cpob)
    azar, casos = np.random.default_rng(20261223), []
    for pais in ambitos.paises(raiz):
        doc = lee(f'datos/np{pais}.json')
        i = doc['anios'].index(anio)
        personas = {s: f[i][2] for s, f in doc['valores']['seccion'].items() if f[i] and f[i][1] == 'dato'}
        espanoles = {s: perfil[s][str(anio)]['t'] - perfil[s][str(anio)]['e'] for s in personas}
        for nivel in ambitos.CON_SECCIONES:
            for mm, _ in F.unidades(nivel, anio, personas).values():
                if not mm or len(mm) < 2 or any(w != 1 for _, w in mm):
                    continue
                x, e = (np.array([d[s] for s, _ in mm], float) for d in (personas, espanoles))
                if x.sum() and e.sum():
                    p = e / e.sum()
                    al_azar = np.abs(azar.multinomial(int(x.sum()), p, REPARTOS) / x.sum() - p).sum(1) / 2
                    casos.append((x.sum(), np.abs(x / x.sum() - p).sum() / 2, np.median(al_azar), np.quantile(al_azar, .95)))
    n, observado, mediana, p95 = np.array(casos).T
    print(f'{anio}: {len(casos)} índices de {len(ambitos.paises(raiz))} nacionalidades')
    print('personas del grupo   índices   observado (mediana)   al azar (mediana)   no se distingue del azar')
    for a, b in zip(TRAMOS, TRAMOS[1:]):
        f = (n >= a) & (n < (b or np.inf))
        if f.any():
            print(f'{f"{a} a {b - 1}" if b else f"{a} o más":<18}{f.sum():>10}{np.median(observado[f]):>22.3f}{np.median(mediana[f]):>20.3f}'
                  f'{100 * np.mean(observado[f] <= p95[f]):>25.0f} %')
    for f, texto in ((n < MIN_PERSONAS, 'menos de'), (n >= MIN_PERSONAS, 'al menos')):
        print(f'Con {texto} {MIN_PERSONAS} personas, {f.sum()} índices: el {100 * np.mean(observado[f] <= p95[f]):.0f} % no se distingue del azar')


if __name__ == '__main__':
    main()
