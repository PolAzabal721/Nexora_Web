# Plan sin el PC (noche del 12 dic 2026) — Salón 3D automático

Pol apaga el PC. Solo se trabaja en GitHub (rama `subir-video`, NUNCA `main`) y en la nube. Cada tanda de la tarea programada
hace UN punto de esta lista (el primero sin marcar), lo comprueba, lo apunta en BITACORA.md y lo marca aquí con [x].
Mañana, con el PC encendido, se prueba todo en el salón de Pol y en las 40 casas (banco_pc, comparar.py).

Estado al apagar (12 dic, 01:00): banco del PC (39 casas, RT-DETRv2) **60,52**. Render del salón con mesa, sillas
ordenadas, escalera por peldaños, pilar de ladrillo, aire acondicionado, tele medida y paredes limpias.

## Lista

- [x] 1. (LEÍDO 12 dic 05:45: defecto 57,46 → 56,75 en 38 casas; culpables visto_frac 0,8 y la mesa que crece; ver bitácora) Lanzar el banco de GitHub con el código de hoy: cambiar `programa/banco/lanzar_propio.txt`. Tarda horas y usa
      el modelo de la rama `modelos`. En una tanda posterior, leer `programa/banco/resultados_propio.json`, compararlo con
      `resultados_propio_5.json` (el último) y apuntarlo. Si baja alguna casa por algo nuevo de hoy, buscar qué regla es.
- [x] 2. Pruebas sintéticas (`programa/pruebas/test_formas.py`, con pytest y sin datos de Apple). Una nube de puntos
      inventada para cada regla nueva: baldas_por_geometria (cortas junto a buenas, sin cadena), escalera_por_peldanos
      (dirección, huella, sentido), columnas_por_geometria, aires_por_geometria, ajustar_mesas (alargar y parar en la silla
      de la cabecera), ordenar_sillas (cuántas, lados, completar a 4 solo si caben), partir_escalonados y limpiar_detras
      (no copia en espejo si hay baldas o cuadros).
- [x] 3. (HECHO 12 dic 03:55, 19 pruebas pasan) Muebles con patas («se integran mal con el suelo»). Si bajo la planta de un mueble bajo no hay puntos entre 3 y
      12 cm del suelo y sí en el contorno de las esquinas, el cuerpo empieza a la altura del hueco y lleva 4 patas finas
      (en modelos_pro / constructor_blender, mueble_caja). Con su prueba sintética. Mañana se mira en el salón.
- [x] 4. (HECHO 12 dic 07:44 con el detalle de resultados_propio_6.json, 21 pruebas pasan; columnas más finas, aires sin armario debajo) Revisar las reglas nuevas en las casas del banco con los registros que deje el banco de GitHub (proceso.log):
      cuántos aires, columnas, baldas y muebles partidos salen por casa. Si una casa saca muchos, endurecer la regla.
- [x] 5. (HECHO 12 dic 09:43, pruebas/test_visor.py, 23 pruebas pasan) Visor: prueba de que `abrir_aqui.html` se genera (etapa_visor) y lleva piso.json y las imágenes dentro.
- [ ] 6. Si queda tiempo: costados y tapa de los muebles con la textura del frente estirada solo en el borde (no un
      color liso de golpe), y el canto superior del frente sin lo que haya encima (recortar la franja de arriba si
      cambia mucho de color).
- [ ] 7. Cuando esté leída la comparación 6 (NO relanzar el banco antes: el workflow cancela la tanda en curso), lanzar otra
      con `mesa_alargar_margen: 0.03` y `mesa_hueco_avanza: true` (ajustar_mesas, apagadas por defecto; ver la bitácora del
      12 dic 01:41). Si el banco no baja, encenderlas por defecto. En el salón la mesa debería quedar ~1,0 de ancho (salía 1,17).

## Reglas

- Español siempre. Nada a `main`. Nunca imágenes de ARKitScenes al repo.
- No usar el PC de Pol (está apagado). `git pull --rebase` antes de cada push.
- No decir que algo está hecho sin probarlo (como mínimo la prueba sintética).
