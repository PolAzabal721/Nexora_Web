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
