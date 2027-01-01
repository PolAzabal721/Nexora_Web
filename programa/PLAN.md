# PLAN VIGENTE (1 ene 2027, 17:12 UTC, lo pide Pol) — manda sobre lo de abajo
**Meta de Pol:** meter un vídeo (o vídeo y fotos) de una casa que el programa no ha visto y que salga bien del tirón, sin aprenderse casas.

## Dónde estamos, sin adornos
- **Casas bien a la primera: 8 de 137** (primera vez que se dibuja cada casa, rondas 1-23; bien = muebles ≥ 90 y parecido ≥ 60). Rondas 20-23: 4 de 32. La media de muebles (82) lo tapaba.
- **Con solo vídeo no se ha medido nunca.** Las rondas usan la profundidad del láser y las posiciones de Apple. Con un vídeo normal será peor.
- **241 de las 363 reglas de `banco/reparto.json` no están comprobadas en una casa distinta de aquella con la que se hicieron.** Ese es el riesgo de «memoria».
- Lo que más se nota a la vista es la planta: faltan bloques de pared (42444474: se ve una puerta suelta que parece nevera) y miradores (45261598, dibujado casi plano). Después, sofás en L partidos en piezas y muebles de sobra (75 armarios, 34 muebles bajos, 29 sillas en la última pasada de 147 casas).

## La nota que manda desde hoy
**Casas bien a la primera**, en casas nuevas. En cada ronda se dicen esa y la de solo vídeo antes que ninguna media.

## Fases, en este orden
1. **Solo vídeo.** Las mismas fotos sin láser ni posiciones de Apple: posiciones y nube sacadas de las imágenes (COLMAP o Depth Anything 3 Base, licencia Apache 2.0). Primero 3 casas, luego las 8 que tienen vídeo. Sale: cuánto se pierde, y qué se rompe. Todo lo que venga detrás se mide también así.
2. **Planta de verdad.** Bloques que sobresalen, miradores, tabiques. Nota nueva: cuánto coinciden las paredes dibujadas con las de la nube. Se hace con unas casas y se comprueba en otras.
3. **Sofás y muebles de una pieza.** El sofá en L, uno solo; nada de piezas pegadas que son el mismo mueble. Y fuera lo que no está.
4. **Limpieza de reglas.** Cada regla sin comprobar se prueba en casas donde no nació: si no mejora, se apaga. No se añade ninguna hecha con una sola casa.
5. **Detector.** Si tras la fase 1 lo que falla es reconocer, hace falta reentrenarlo: Pol dio permiso para usar su PC y su gráfica (1 ene, 17:15 UTC: «utilízalo y ponte a hacer lo que tengas que hacer»). Si el PC no está enlazado con el chat, en GitHub. En GitHub no hay gráfica gratis: 4 núcleos y 6 horas por tarea, así que entrenamiento ligero (solo la parte final del detector, con las fotos que fallan) y a tramos, guardando y siguiendo. Mirados: SpatialLM (no comercial, descartado) y WildDet3D (licencia SAM, su página dice investigación y educación; 1.200 millones de parámetros, pide gráfica).
6. Texturas, respaldos y remates, al final.

## Normas contra la memoria
- Casas de ajustar y casas de examen no se mezclan. Las 10 nuevas de cada ronda son examen: se puntúan antes de mirarlas.
- Una regla entra si mejora en casas distintas de las que la inspiraron y no empeora más de las que mejora.
- Nada de umbrales afinados al decimal para que entre una casa.

# Plan para llegar a 80-85 (escrito el 13 dic 2026)

## Punto de partida (39 casas de prueba, resultados_mesas_4.json)
- Nota **61,2**. Con detector perfecto: **72,2** (≈75 arreglando paredes).
- Nota = (muebles de Apple con tipo correcto / total) × √(precisión). NO mide medidas finas ni si se ve bonito.
- De 497 muebles de Apple: **124 no encontrados**, **24 con tipo mal**; además **88 de sobra** (32 armarios, 24 sillas).
- Los 124 que faltan: 43 tapados por otro mueble nuestro (juntados o mal tipo), 32 fuera de la habitación medida,
  31 tocando otro mueble (mal medidos o colocados), **solo 18 sin nada en su sitio**.
- Entre los tapados, lo más repetido son **11 sillas bajo una mesa**: hay que ver si el detector no las ve o si una regla las quita.
- Para 82 hacen falta ≈ faltan ≤ 50, tipo mal ≤ 15, sobran ≤ 45.
- Las pruebas usan la profundidad LiDAR y la posición de Apple. Con un vídeo de móvil (COLMAP) la nota real
  **no está medida** y probablemente sea más baja.

## Fases (las notas son objetivos, no promesas)
| Fase | Qué se hace | Objetivo | Necesita |
|---|---|---|---|
| 0. Medir bien | Pasar de 40 a 80 casas (ninguna usada en entrenar); 40 para ajustar y 40 solo para comprobar. Medir además el proceso real con vídeo en las 8 casas con vídeo | saber la nota de verdad | GitHub; la parte de vídeo necesita gráfica |
| 1. Paredes | 32 muebles fuera de la habitación (5.ª ronda en marcha) | 64-66 | GitHub |
| 2. Separar y colocar | 43 tapados + 31 tocando: no juntar sillas/mesas/armarios distintos, medir mejor la caja | 68-72 | GitHub |
| 3. Sobrantes | 88 de sobra: armarios y sillas repetidos; segunda comprobación por foto | 72-75 | GitHub |
| 4. Detector | Reentrenar con casos difíciles (sillas, armarios, mesas), casas nuevas elegidas por eso, y fotos de móvil corregidas a mano | 76-79 | gráfica (PC con permiso o Colab) |
| 5. Remate | Mesa que sale como mueble bajo, muebles medio tapados, modelo más grande si sigue faltando | 80-85 | gráfica |

Si una fase no llega a su objetivo, se vuelve a contar dónde se pierden los puntos antes de seguir.

## Regla para aceptar un cambio
Sube la media en los dos grupos de casas y no baja más casas de las que sube. Pruebas en verde. Al final se confirma
en las casas que no se han usado para ajustar.

## Calidad visual (aparte de la nota)
En cada fase: 3-4 casas renderizadas en Blender (Colab) y comparadas foto real ↔ modelo.

## Avisos
- Los datos de ARKitScenes parecen ser solo para uso no comercial: revisar la licencia antes de vender nada.
- Ningún entrenamiento se lanza sin permiso. Nada a `main` ni a la web.

## Cómo se trabaja (pedido el 14 dic)
1. Seguir las fases poco a poco, una tanda de cambios cada vez.
2. De vez en cuando, añadir casas nuevas (salas de Validation no usadas) para encontrar fallos nuevos. Cuando una tanda ya se
   ha usado para ajustar reglas, deja de ser «nueva».
3. `lista_val.json` es el examen: nunca se ajusta con ella. `lista.json` la vio el detector (nota inflada).
4. Dar la nota después de cada cambio. Entrenar el detector solo con permiso.
