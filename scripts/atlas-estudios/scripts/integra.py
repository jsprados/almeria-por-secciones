import json,sys
S=sys.argv[1]; HOY='2026-12-14'
IDS={'66637':['cedpri','ceds1','ceds2','cedsup','cedsupH','cedsupM','cedbg'],'66638':['cedsupE','cedsupX','cedpriX'],
 '66639':['caocu','caact','capar','capen','caest','caina','caocuH','caocuM','caparH','caparM'],'66640':['caocuE','caocuX','caparE','caparX']}
CONT={'66637':'sexo y nivel de formación alcanzado','66638':'nacionalidad y nivel de formación alcanzado','66639':'sexo y relación con la actividad','66640':'nacionalidad y relación con la actividad'}
Y=[2021,2022,2023,2024]
m=json.load(open(f'{S}/datos/manifiesto.json'))
for t,ks in IDS.items():
    for k in ks: m['ficheros'][k]={'fuente':'censo','consulta':HOY,'tabla':t,'agregado_propio':Y,'anios':Y,'ultimo':2024,'aportado':HOY}
    tb=m['fuentes']['censo']['tablas']; assert not any(x['tabla']==t for x in tb)
    tb.append({'tabla':t,'ficheros':ks,'anios':Y,'agregado_propio':Y,'consulta':[HOY],'aportado':[HOY],'contenido':CONT[t]})
c=m['fuentes']['censo']; c['consulta']=sorted(set(c['consulta'])|{HOY}); c['aportado']=sorted(set(c['aportado'])|{HOY})
json.dump(m,open(f'{S}/datos/manifiesto.json','w'),ensure_ascii=False,separators=(',',':'))
cp=json.load(open(f'{S}/datos/comprobaciones.json'))
cp['estudios_actividad']={'tablas':['66637','66638','66639','66640'],'casado_y_control':json.load(open('/tmp/w/control_censo_estudios.json')),
  'agregados':json.load(open('/tmp/w/control_agregados_estudios.json'))['info'],'fallos_control_agregados':json.load(open('/tmp/w/control_agregados_estudios.json'))['fallos_control'],
  'umbral_grupo':50,'calculado':'atlas-estudios/scripts/build_estudios.py y control.py, '+HOY}
json.dump(cp,open(f'{S}/datos/comprobaciones.json','w'),ensure_ascii=False,separators=(',',':'))
# datos.js
p=f'{S}/js/datos.js'; s=open(p).read()
ANCLA=" cism:{t:'Índice de aislamiento de la población marroquí'"
assert s.count(ANCLA)==1
NUEVO=r""" // Nivel de formación y relación con la actividad (Censo 66637-66640, 2021-2024): recuentos sumados por unidad (atlas-estudios/scripts/build_estudios.py)
 cedpri:{t:'Población de 15 y más años con educación primaria e inferior',ts:'Primaria e inferior',f:pct,u:'% de 15 y más años',src:[C('cedpri')],der:`Derivado: personas de 15 y más años con educación primaria e inferior entre el total de 15 y más años, por 100 (tabla ${MF('cedpri').tabla}). ${ODAP}`},
 ceds1:{t:'Población de 15 y más años con primera etapa de secundaria',ts:'Primera etapa de secundaria',f:pct,u:'% de 15 y más años',src:[C('ceds1')],der:`Derivado: personas de 15 y más años con primera etapa de educación secundaria y similar entre el total de 15 y más años, por 100. ${ODAP}`},
 ceds2:{t:'Población de 15 y más años con segunda etapa de secundaria o postsecundaria no superior',ts:'Segunda etapa de secundaria',f:pct,u:'% de 15 y más años',src:[C('ceds2')],der:`Derivado: personas de 15 y más años con segunda etapa de educación secundaria o educación postsecundaria no superior entre el total de 15 y más años, por 100. ${ODAP}`},
 cedsup:{t:'Población de 15 y más años con educación superior',ts:'Educación superior',f:pct,u:'% de 15 y más años',src:[C('cedsup')],der:`Derivado: personas de 15 y más años con educación superior entre el total de 15 y más años, por 100. ${ODAP}`,aviso:CEDAV},
 cedsupH:{t:'Hombres de 15 y más años con educación superior',ts:'Superior, hombres',f:pct,u:'% de los hombres de 15 y más años',src:[C('cedsupH')],der:`Derivado: hombres de 15 y más años con educación superior entre los hombres de 15 y más años, por 100. ${ODAP} ${CUMB}`},
 cedsupM:{t:'Mujeres de 15 y más años con educación superior',ts:'Superior, mujeres',f:pct,u:'% de las mujeres de 15 y más años',src:[C('cedsupM')],der:`Derivado: mujeres de 15 y más años con educación superior entre las mujeres de 15 y más años, por 100. ${ODAP} ${CUMB}`},
 cedbg:{t:'Diferencia entre mujeres y hombres en educación superior',ts:'Diferencia mujeres y hombres',f:v=>nf(v,1)+' puntos',u:'puntos porcentuales',src:[C('cedbg')],der:`Derivado: porcentaje de mujeres de 15 y más años con educación superior menos el de hombres, en puntos porcentuales. Positivo: mayor proporción en las mujeres. ${ODAP} ${CUMB}`,aviso:'La diferencia compara la composición por edad de cada sexo además de su formación: donde hay más mujeres mayores, con menos estudios superiores en su generación, la diferencia baja.'},
 cedsupE:{t:'Población de nacionalidad española de 15 y más años con educación superior',ts:'Superior, nacionalidad española',f:pct,u:'% de la población española de 15 y más años',src:[C('cedsupE')],der:`Derivado: personas de nacionalidad española de 15 y más años con educación superior entre las de nacionalidad española de 15 y más años, por 100 (tabla ${MF('cedsupE').tabla}). ${ODAP} ${CUMB}`},
 cedsupX:{t:'Población de nacionalidad extranjera de 15 y más años con educación superior',ts:'Superior, nacionalidad extranjera',f:pct,u:'% de la población extranjera de 15 y más años',src:[C('cedsupX')],der:`Derivado: personas de nacionalidad extranjera de 15 y más años con educación superior entre las de nacionalidad extranjera de 15 y más años, por 100 (tabla ${MF('cedsupX').tabla}). ${ODAP} ${CUMB}`,aviso:CEDAV},
 cedpriX:{t:'Población de nacionalidad extranjera de 15 y más años con educación primaria e inferior',ts:'Primaria e inferior, nacionalidad extranjera',f:pct,u:'% de la población extranjera de 15 y más años',src:[C('cedpriX')],der:`Derivado: personas de nacionalidad extranjera de 15 y más años con educación primaria e inferior entre las de nacionalidad extranjera de 15 y más años, por 100. ${ODAP} ${CUMB}`,aviso:CEDAV},
 caocu:{t:'Población ocupada de 16 y más años',ts:'Ocupados',f:pct,u:'% de 16 y más años',src:[C('caocu')],der:`Derivado: personas de 16 y más años en la categoría «Ocupado/a» entre el total de 16 y más años, por 100 (tabla ${MF('caocu').tabla}). ${ODAP}`,aviso:CACAV},
 caact:{t:'Tasa de actividad del Censo',ts:'Tasa de actividad',f:pct,u:'% de 16 y más años',src:[C('caact')],der:`Derivado: ocupados más parados entre el total de 16 y más años, por 100. ${ODAP}`,aviso:CACAV},
 capar:{t:'Tasa de paro del Censo',ts:'Tasa de paro',f:pct,u:'% de los activos',src:[C('capar')],der:`Derivado: parados entre ocupados más parados de 16 y más años, por 100. ${ODAP}`,aviso:CACAV},
 capen:{t:'Población de 16 y más años perceptora de pensión',ts:'Perceptores de pensión',f:pct,u:'% de 16 y más años',src:[C('capen')],der:`Derivado: personas de 16 y más años en la categoría «Perceptor/a pensión de incapacidad, jubilación, prejubilación» entre el total de 16 y más años, por 100. ${ODAP}`,aviso:CACAV},
 caest:{t:'Población estudiante de 16 y más años',ts:'Estudiantes',f:pct,u:'% de 16 y más años',src:[C('caest')],der:`Derivado: personas de 16 y más años en la categoría «Estudiante» entre el total de 16 y más años, por 100. ${ODAP}`,aviso:CACAV},
 caina:{t:'Población de 16 y más años en otra situación de inactividad',ts:'Otra inactividad',f:pct,u:'% de 16 y más años',src:[C('caina')],der:`Derivado: personas de 16 y más años en la categoría «Otra situación de inactividad» entre el total de 16 y más años, por 100. ${ODAP}`,aviso:CACAV},
 caocuH:{t:'Hombres ocupados de 16 y más años',ts:'Ocupados, hombres',f:pct,u:'% de los hombres de 16 y más años',src:[C('caocuH')],der:`Derivado: hombres ocupados entre los hombres de 16 y más años, por 100. ${ODAP} ${CUMB}`,aviso:CACAV},
 caocuM:{t:'Mujeres ocupadas de 16 y más años',ts:'Ocupadas, mujeres',f:pct,u:'% de las mujeres de 16 y más años',src:[C('caocuM')],der:`Derivado: mujeres ocupadas entre las mujeres de 16 y más años, por 100. ${ODAP} ${CUMB}`,aviso:CACAV},
 caparH:{t:'Tasa de paro del Censo: hombres',ts:'Tasa de paro, hombres',f:pct,u:'% de los hombres activos',src:[C('caparH')],der:`Derivado: hombres parados entre hombres ocupados más parados, por 100. ${ODAP} ${CUMB}`,aviso:CACAV},
 caparM:{t:'Tasa de paro del Censo: mujeres',ts:'Tasa de paro, mujeres',f:pct,u:'% de las mujeres activas',src:[C('caparM')],der:`Derivado: mujeres paradas entre mujeres ocupadas más paradas, por 100. ${ODAP} ${CUMB}`,aviso:CACAV},
 caocuE:{t:'Población ocupada de 16 y más años: nacionalidad española',ts:'Ocupados, nacionalidad española',f:pct,u:'% de la población española de 16 y más años',src:[C('caocuE')],der:`Derivado: ocupados de nacionalidad española entre la población de nacionalidad española de 16 y más años, por 100 (tabla ${MF('caocuE').tabla}). ${ODAP} ${CUMB}`,aviso:CACAV},
 caocuX:{t:'Población ocupada de 16 y más años: nacionalidad extranjera',ts:'Ocupados, nacionalidad extranjera',f:pct,u:'% de la población extranjera de 16 y más años',src:[C('caocuX')],der:`Derivado: ocupados de nacionalidad extranjera entre la población de nacionalidad extranjera de 16 y más años, por 100 (tabla ${MF('caocuX').tabla}). ${ODAP} ${CUMB}`,aviso:CACAV},
 caparE:{t:'Tasa de paro del Censo: nacionalidad española',ts:'Tasa de paro, nacionalidad española',f:pct,u:'% de los activos españoles',src:[C('caparE')],der:`Derivado: parados de nacionalidad española entre ocupados más parados de nacionalidad española, por 100. ${ODAP} ${CUMB}`,aviso:CACAV},
 caparX:{t:'Tasa de paro del Censo: nacionalidad extranjera',ts:'Tasa de paro, nacionalidad extranjera',f:pct,u:'% de los activos extranjeros',src:[C('caparX')],der:`Derivado: parados de nacionalidad extranjera entre ocupados más parados de nacionalidad extranjera, por 100. ${ODAP} ${CUMB}`,aviso:CACAV},
"""
s=s.replace(ANCLA,NUEVO+ANCLA)
# constantes antes de IND: junto a ODAP
A2="const ODAP="
assert s.count(A2)==1
CONS=r"""const CUMB='No se calcula donde el grupo del denominador tiene menos de 50 personas en la unidad: umbral propio de fiabilidad del atlas, no secreto del INE (la unidad figura como no calculable).';
const CEDAV='Censo, 15 y más años con el nivel de formación alcanzado. No es comparable con «Estudios superiores» de Empleo y pensiones (IECA), que se refiere a la población de 25 a 64 años: la población de 15 a 24 años, en parte aún estudiando, y la de 65 y más bajan aquí el porcentaje.';
const CACAV='Censo, relación con la actividad a 1 de enero de la población de 16 y más años, con las categorías del INE. La tasa de paro del Censo no es la de la Encuesta de Población Activa ni el paro registrado: mide otra cosa con otra fuente y no se comparan entre sí.';
"""
s=s.replace(A2,CONS+A2)
B="{k:'renta',t:'Renta',"
assert s.count(B)==1
BL="""{k:'estudios',t:'Estudios y actividad',ind:['cedsup','cedpri','ceds1','ceds2','cedsupM','cedsupH','cedbg','cedsupE','cedsupX','cedpriX','caocu','caact','capar','capen','caest','caina','caocuM','caocuH','caparM','caparH','caocuE','caocuX','caparE','caparX'],grupos:[['Nivel de formación (15 y más años)',['cedsup','cedpri','ceds1','ceds2']],['Formación por sexo y nacionalidad',['cedsupM','cedsupH','cedbg','cedsupE','cedsupX','cedpriX']],['Relación con la actividad (16 y más años)',['caocu','caact','capar','capen','caest','caina']],['Actividad por sexo y nacionalidad',['caocuM','caocuH','caparM','caparH','caocuE','caocuX','caparE','caparX']]]},
 """
s=s.replace(B,BL+B)
open(p,'w').write(s)
# bloques.js: sujetos de las frases
p=f'{S}/js/bloques.js'; s=open(p).read(); A3='const SUJ={'
assert s.count(A3)==1
s=s.replace(A3,A3+"caact:['la tasa de actividad del Censo','f'],capar:['la tasa de paro del Censo','f'],caparH:['la tasa de paro de los hombres','f'],caparM:['la tasa de paro de las mujeres','f'],caparE:['la tasa de paro de la población española','f'],caparX:['la tasa de paro de la población extranjera','f'],cedbg:['la diferencia entre mujeres y hombres en educación superior','f'],")
open(p,'w').write(s)
# metodo.js: apartado y enlace
p=f'{S}/js/metodo.js'; s=open(p).read()
A4='<li><a href="#m-llegada">Año de llegada</a></li>'; assert s.count(A4)==1
s=s.replace(A4,A4+'<li><a href="#m-estudios">Estudios y actividad</a></li>')
A5=' <section id="m-llegada"'; assert s.count(A5)==1
SEC=r""" <section id="m-estudios" aria-labelledby="h-m-estudios"><h3 id="h-m-estudios" tabindex="-1">Estudios y actividad: nivel de formación y relación con la actividad del Censo</h3><p>Tablas ${esc(MF(`cedsup`).tabla)} y ${esc(MF(`cedsupX`).tabla)} (población de 15 y más años por nivel de formación alcanzado, por sexo y por nacionalidad española o extranjera) y ${esc(MF(`caocu`).tabla)} y ${esc(MF(`caocuX`).tabla)} (población de 16 y más años por relación con la actividad, por sexo y por nacionalidad) del Censo Anual de Población, a 1 de enero de ${rango(MF(`cedsup`).anios)}, por sección censal, municipio y provincia, sin secreto estadístico. Los cuatro niveles de formación (primaria e inferior, primera etapa de secundaria, segunda etapa de secundaria y postsecundaria no superior, y superior) suman el total de 15 y más años, y las cinco situaciones (ocupado, parado, perceptor de pensión de incapacidad, jubilación o prejubilación, estudiante y otra inactividad) el de 16 y más años. Las secciones suman el municipio y los municipios la provincia en los cuatro años, y la población de 15 y más años coincide con la de la tabla ${esc(MF(`cm15`).tabla)} menos los menores de 15.</p><p>Cada indicador es el peso de una categoría en su grupo; la tasa de paro del Censo es parados entre ocupados más parados y la de actividad, ocupados más parados entre la población de 16 y más años. Son indicadores derivados. Los ámbitos que no publica el INE, también el distrito, suman los recuentos de sus secciones con el mismo control y las mismas exclusiones que el resto del Censo. En los cruces por sexo y por nacionalidad no se calcula el porcentaje donde el grupo del denominador tiene menos de 50 personas en la unidad: es un umbral propio de fiabilidad, no secreto del INE. La tasa de paro del Censo no equivale a la de la Encuesta de Población Activa ni al paro registrado, y el porcentaje de estudios superiores se refiere a toda la población de 15 y más años, no a la de 25 a 64 que usa el IECA. Los datos describen áreas, no personas.</p></section>
"""
s=s.replace(A5,SEC+A5)
open(p,'w').write(s)
print('ok')
