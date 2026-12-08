# Salón 3D automático

Subes vídeos de una habitación desde la web y el ordenador de Pol la construye solo en Blender y la deja en un visor 360° personalizable.

## Qué hace, paso a paso
1. **Fotogramas**: saca los más nítidos de cada vídeo (`etapa_fotos.py`).
2. **COLMAP**: sitúa cada foto en 3D y calcula la nube densa y la profundidad (`etapa_colmap.py`).
3. **Medidas**: encuentra suelo, techo y paredes y lo pasa todo a metros (`etapa_medidas.py`). Usa la altura del techo que pongas en la web (si no, 2,50 m).
4. **Muebles**: separa cada mueble de la nube, lo reconoce en las fotos con GroundingDINO + SAM, lo mide y une los trozos (mesa partida, sofá en L…); la tele se saca de la foto de la pared (`etapa_objetos.py`).
5. **Texturas reales**: proyecta tus fotos sobre paredes, suelo, techo y cada cara de los muebles quitando lo que tapa (`etapa_escena.py`).
6. **Blender**: construye cada mueble con su plantilla y sus medidas (`constructor_blender.py`).
7. **Revisión mueble a mueble**: compara la silueta del modelo con la real en varias fotos; si no cuadra lo reajusta solo, y si aun así no cuadra usa la malla real. Si un mueble se ve poco, pide exactamente qué grabar (`etapa_revision.py`).
8. **Render 360 en 8K** desde los sitios donde se grabó girando, más las capas de luz para poder cambiar suelo, paredes, techo y cortinas (`etapa_visor.py`).

## Instalar (una vez)
1. Ejecuta `INSTALAR.bat`.
2. En `config.json` cambia el `pin` (el código que tendrá que poner quien suba vídeos).
3. Blender: si es el de la Microsoft Store, el programa hace solo una copia normal en `herramientas\blender_copia` (la de la Store no se deja lanzar desde otro programa).
4. (Opcional) `github_token` en `config.json`: el PC escribe su dirección en la rama `subir-video` (nunca en `main`) para que la página de la web la encuentre sola.

## Usar
- Ejecuta `ARRANCAR.bat` y deja la ventana abierta.
- La ventana muestra la dirección pública (`https://….trycloudflare.com/subir`): ábrela desde cualquier móvil u ordenador, pon el código y sube los vídeos. En el propio PC: http://localhost:8765/subir
- Cuando se publique en la web de Nexora, también desde `…/Nexora_Web/subir-video/`.
- Los resultados quedan en `trabajos\<id>\resultado\visor\`.

El modelo prototipo «a mano» del salón (piso3d\blender_salon) es la referencia de calidad que debe alcanzar el programa.
