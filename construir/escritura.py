"""Documentos de datos/ que genera la cadena: procedencia, años, valores y cobertura."""
import json
import os

MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()
FUENTE = 'INE, Atlas de distribución de renta de los hogares (ADRH)'
UNIDAD = {'Euros': 'euros', 'Porcentaje': 'porcentaje', 'Personas': 'personas', 'Años': 'años', 'Número': 'número'}
PONDERADOR = {
    'p': 'la población del mismo año (tabla 30850)',
    'h': 'el número de hogares del mismo año (población / tamaño medio del hogar, tabla 30850)',
    'rb': 'la renta bruta total del mismo año (renta bruta media por persona, tabla 30842, por población, tabla 30850)',
    'esp': 'la población española del mismo año (población por el porcentaje del grupo, tabla 30850)',
    'ext': 'la población extranjera del mismo año (población por el porcentaje del grupo, tabla 30850)',
    'a18': 'la población menor de 18 años del mismo año (población por el porcentaje del grupo, tabla 30850)',
    'a65': 'la población de 65 y más años del mismo año (población por el porcentaje del grupo, tabla 30850)',
    'a1864': 'la población de 18 a 64 años del mismo año (100 menos los dos porcentajes anteriores, tabla 30850)',
}
POR_SEXO = ('; {} de cada unidad según el reparto por sexo de ese grupo a 1 de enero del año siguiente en el Padrón continuo (hasta 2020 y '
            'en 2022) o en el Censo Anual (tablas 69109 y 66475), porque el Atlas no publica la población por sexo')


COTA = 'por debajo, «≤» o «≥» si todas las unidades tienen dato o una cota del mismo signo'


def texto_agregado(modo, decimales):
    """Cómo se calcula el agregado propio de un indicador del Atlas (adrh.especificacion_agregado)."""
    if modo == 'suma':
        return ('Agregado propio: suma de las unidades miembro del mismo año; las que parten un municipio, con las secciones '
                'del seccionado de cada año que componen el mismo territorio. Cotas y ocultos fuera (regla 4), con la '
                f'población cubierta declarada: la que tienen los demás miembros en el Padrón de la misma fecha (mínimo 95 %); {COTA}.')
    grupo, _, sexo = modo.partition(':')
    peso = PONDERADOR[grupo] + (POR_SEXO.format({'H': 'los hombres', 'M': 'las mujeres'}[sexo]) if sexo else '')
    return (f'Agregado propio: media de los municipios (o de las secciones, en las unidades que parten un '
            f'municipio) ponderada por {peso}. Cotas y ocultos fuera (regla 4), con la cobertura '
            f'del ponderador declarada (mínimo 95 %); {COTA}. Redondeo a {decimales} {"decimal" if decimales == 1 else "decimales"}.')


def procedencia(k, sp, niveles, anios, registro, agregado=None, provincia=None, derivado=None):
    t = sp['tabla']
    reg = registro.get(t, {})
    p = {'fuente': FUENTE, 'tabla': t, 'indicador': ' · '.join(sp['filtro'].values()),
         'unidad': UNIDAD.get(sp['unidad'], sp['unidad']), 'niveles': niveles, 'anios': anios,
         'consulta': (reg.get('fecha') or '')[:10] or None,
         'fichero_origen': reg.get('url', f'https://www.ine.es/jaxiT3/files/t/es/json/{t}.json'),
         'sha256_crudos': {t: reg.get('sha256')}, 'construido_por': 'construir/todo.py'}
    if sp.get('transforma') == 'complemento_100':
        p['derivado'] = '100 menos «Porcentaje de población española»; una cota se invierte de sentido'
    if derivado:
        p['derivado'] = derivado
    if agregado:
        p['agregado'] = texto_agregado(*agregado)
    if provincia:
        rp = registro.get(provincia, {})
        p['provincia_publicada'] = {'tabla': provincia, 'consulta': (rp.get('fecha') or '')[:10] or None,
                                    'sha256_crudos': rp.get('sha256'),
                                    'texto': 'Provincia: valor que publica el INE en los resultados nacionales, por '
                                             'comunidades autónomas y provincias del Atlas; no es un agregado de la página.'}
    return p


def fecha(iso):
    """«21 de diciembre de 2026», de AAAA-MM-DD."""
    a, m, d = map(int, iso.split('-'))
    return f'{d} de {MESES[m - 1]} de {a}'


def numero(x, decimales=0):
    """«1.727,95», con punto de miles y coma decimal."""
    return f'{x:,.{decimales}f}'.translate(str.maketrans(',.', '.,'))


def escribe(ruta, obj):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(',', ':')))


def paquete(nombre, docs, tablas):
    que = {'cruce': 'los cruces por edad y nacionalidad del Atlas de distribución de renta de los hogares (INE) para un umbral y un sexo',
           'padron': 'los indicadores del Padrón continuo (INE), resultados por secciones censales',
           }.get(nombre.split('_')[0], f'los indicadores derivados de la tabla {" y ".join(tablas)} del INE (Censo Anual de Población)')
    return {'procedencia': {'contenido': f'Paquete de {que}. Cada indicador conserva su procedencia completa dentro de «indicadores».',
                            'tabla': ', '.join(tablas), 'indicadores': list(docs), 'construido_por': 'construir/todo.py'},
            'indicadores': docs}
