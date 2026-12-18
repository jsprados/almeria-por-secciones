# P10. Zonas desfavorecidas ERACIS en Almería como agrupación

Fecha de consulta: 18-12-2026. Pública y main no se han tocado: este trabajo es solo informe.

## 1. Qué zonas hay

La Estrategia (Acuerdo de 28-8-2018, BOJA 172 de 5-9-2018) y la ERACIS+ (Orden de 15-11-2023, BOJA extraordinario 25 de 16-11-2023, anexo I; vigencia ampliada por Acuerdo de 14-11-2023, BOJA 236) listan las mismas 11 zonas en Almería, con código = municipio INE + ordinal [VERIFICADO, texto de los tres BOJA y del documento de la Estrategia, ESTRATEGIA_ZONAS_2018_01_24.pdf, anexo de indicadores]:

| Código | Municipio | Zona | Pob. zona, Censo 2011 (Estrategia) |
|---|---|---|---|
| 040131 | Almería | Araceli-Piedras Redondas-Los Almendros | 8.820 |
| 040132 | Almería | El Puche | 13.255 |
| 040133 | Almería | Fuentecica-Quemadero | 12.265 |
| 040134 | Almería | La Chanca-Pescadería | 11.170 |
| 049021 | El Ejido | El Ejido Centro | 14.610 |
| 049022 | El Ejido | Las Norias-San Agustín | 14.175 |
| 049023 | El Ejido | Pampanico (100 viviendas) | 4.480 |
| 049031 | La Mojonera (Diputación) | Venta del Viso | 8.475 (de 8.993 del municipio) |
| 040661 | Níjar | El Barranquete | 12.390 |
| 040791 | Roquetas de Mar | Ctra. La Mojonera-Roquetas | 12.990 |
| 041021 | Vícar | La Gangosa-Vistasol (la Orden escribe «Gargosa») | 11.430 |

Método de la Estrategia (cap. 6.1): agrupaciones de secciones del Censo 2011 contiguas de 3.500 a 30.000 habitantes, «de una amplitud superior a las propias zonas desfavorecidas», llamadas zonas para simplificar. La lista de secciones de cada área no se publica en el documento ni en los BOJA [VERIFICADO, búsqueda en el texto]. Esto explica cifras como El Barranquete con 12.390 habitantes, cuando el plan de Níjar delimita solo el núcleo de la barriada.

## 2. Planes locales, por municipio

| Municipio | Plan leído | ¿Lista de secciones? | Delimitación que da | Qué falta |
|---|---|---|---|---|
| Almería | PLIZD 2018 (115 pp.) y PLIZD 2024/2027 (35 pp., aprobado en Junta de Gobierno 24-5-2024), almeriaciudad.es | No | Descriptiva: El Puche entre el Andarax, la vía férrea, la carretera de Níjar y el Sector 20; La Chanca entre el cerro, la Alcazaba y el puerto; Araceli junto al polígono San Carlos; Fuentecica sin límites. El plan 2024 rotula 40133 y 40134 con el mismo nombre en la portada (errata; p. 30 corrige) | Lista de secciones o capa de la Junta |
| El Ejido | PLIZD 2019 y «Definitivo PLZD» 2024, serviciossociales.elejido.es | No. Dice que explotó el padrón «de las secciones censales de cada zona» y que la delimitación regional no coincide con el padrón, pero no da los códigos | Tres mapas con un polígono a nivel de calle (mapas 1 a 3, pp. 55-60 del plan 2024), tomados del I Plan | Los códigos de sección que usó la Unidad de Gestión de Población |
| La Mojonera | Ninguno localizado | No | No hay. La Diputación renunció a la convocatoria de 2018 (noticia del 12-12-2018); la Orden de 2023 vuelve a asignar la zona a la Diputación (802.050 €), sin plan publicado encontrado | El plan de la Diputación, si existe |
| Níjar | PLIZD ERACIS+ 2024-2028 (140 pp.), nijar.es | No | Mapa del núcleo de El Barranquete entre las ramblas del Hornillo y del Artal, con callejero (p. 17) | Lista de secciones; el núcleo es mucho menor que el área de 12.390 hab. de la Estrategia |
| Roquetas de Mar | 1.er PLIZD, firmado 15-11-2018, roquetasdemar.es (anexos, 40 pp.) | **Sí**: 15 secciones (distritos 1 y 2), con población de la zona y total de cada sección del padrón municipal | La zona se construyó por sección, distrito y vía: varias secciones entran solo en parte | Plan ERACIS+ 2024 no localizado |
| Vícar | PLIZD 2018-2022 y ERACIS+ 2024-2028 en vicar.es | No se ha podido leer | | Los dos PDF devuelven 404 hoy; hace falta que me los pases |

## 3. Roquetas de Mar: casado [VERIFICADO]

Script `scripts/roquetas_eracis.py`, resultado en `roquetas_secciones_2018.csv`.

- Las 15 secciones del anexo casan con el seccionado INE 2018: 15/15. Las 47 secciones del «Total padrón» del anexo coinciden una a una con las 47 de Roquetas en el seccionado 2018.
- Zona: 25.223 personas del padrón municipal (la Estrategia daba 12.990 del Censo 2011: es otra delimitación).
- Cuota de cada sección dentro de la zona (misma fuente): 9 secciones al 96-100 %; 02029 al 51,9 %; 02015 al 38,3 %; 01001 al 13,9 %; 01002, 02002 y 02008 por debajo del 3 %.
- Con la regla de mayoría de población que ya usamos para el barrio, entran 10 secciones (01003, 01004, 01006, 01007, 01008, 01009, 01012, 01015, 01018, 02029), que reúnen 24.036 de las 25.223 personas de la zona (95,3 %).
- Contorno: 9 de esas 10 tienen la misma geometría en 2024 y 2026; 01008 cambia [VERIFICADO, comparación de geometrías de las capas del proyecto].
- [INFERENCIA] La 02029 queda en el límite (51,9 %). Con la regla, entra; con otra regla (por ejemplo, dos tercios), quedarían 9 secciones y el 92,0 % de la población.

## 4. Conclusión

Solo Roquetas tiene delimitación por secciones con fuente citada. Para los otros cinco municipios no hay lista de secciones publicada: Almería, El Ejido y Níjar delimitan con texto o con mapa, Vícar no se puede leer y La Mojonera no tiene plan localizado. Siguiendo la regla del barrio, el nivel ERACIS quedaría desactivado con su motivo, salvo que decidas activarlo solo para Roquetas.

## 5. Fuentes que podrían cerrarlo

1. La capa del «sistema de información georreferenciado de la Estrategia» (apartado de contenido de los planes locales, contexto municipal), que según el documento se hizo sobre secciones del Censo 2011 con el IECA. No consta publicada: habría que pedirla a la Consejería de Inclusión Social o al IECA.
2. Las listas de secciones que El Ejido dice haber usado (Unidad de Gestión de Población del Ayuntamiento).
3. Los PDF de Vícar.

Digitalizar los mapas de El Ejido y Níjar y cruzarlos con el seccionado sería una delimitación propia, no la de la fuente. No lo he hecho.
