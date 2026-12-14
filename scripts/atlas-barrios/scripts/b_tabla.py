"""Barrios: tabla sección-unidad final (tras b_periferia.py). Uso: python3 -I b_tabla.py ASIGNACION_BARRIOS.json CSV"""
import json, csv, sys
X = json.load(open(sys.argv[1])); BAR, SEC = X['barrios'], X['secciones']
with open(sys.argv[2], 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['CUSEC', 'unidad_codigo', 'unidad', 'tipo_unidad', 'zona_mapa', 'estado', 'cuota_barrio_principal', 'fraccion_seccion_dentro_del_mapa',
        'otros_barrios_del_plano', 'entidad_singular_callejero_2024', 'pct_tramos_entidad_2024', 'poblacion_censo_2026', 'superficie_ha'])
    for c, s in sorted(SEC.items()):
        b = s['barrio']; cl = s.get('callejero_2024', {})
        w.writerow([c, b, BAR[b]['n'], 'unidad periférica (callejero INE 31-12-2024)' if BAR[b].get('tipo') == 'periferica' else 'barrio del plano',
            BAR[b]['zona'], s['estado'], s['cuota_principal'], s['fraccion_en_mapa'],
            '; '.join(f"{BAR[k]['n']} {v:.0%}" for k, v in s['cuotas'].items() if k != b),
            cl.get('entidad_mayoritaria', ''), cl.get('cuota', ''), int(s['pob_2026']), s['area_ha']])
