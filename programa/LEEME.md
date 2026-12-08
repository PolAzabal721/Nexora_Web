# Salón 3D automático

Subes vídeos de una habitación desde la web y el ordenador de Pol la construye solo en Blender y la deja en un visor 360° personalizable.

## Qué hace, paso a paso
1. **Fotogramas**: saca los más nítidos de cada vídeo (`etapa_fotos.py`).
2. **COLMAP**: sitúa cada foto en 3D y calcula la nube densa y la profundidad (`etapa_colmap.py`).
3. **Medidas**: encuentra suelo, techo y paredes y lo pasa todo a metros (`etapa_medidas.py`). Usa la altura del techo que pongas en la web (si no, 2,50 m).
4. **Muebles**: separa cada mueble de la nube, lo mide y reconoce qué es con CLIP (`etapa_objetos.py`).
5. **Texturas reales**: proyecta tus fotos sobre paredes, suelo, techo y cada cara de los muebles quitando lo que tapa (`etapa_escena.py`).
6. **Blender**: construye cada mueble con su plantilla y sus medidas (`constructor_blender.py`).
7. **Revisión mueble a mueble**: compara la silueta del modelo con la real en varias fotos; si no cuadra lo reajusta solo, y si aun así no cuadra usa la malla real. Si un mueble se ve poco, pide exactamente qué grabar (`etapa_revision.py`).
8. **Render 360 en 8K** desde los sitios donde se grabó girando, más las capas de luz para poder cambiar suelo, paredes, techo y cortinas (`etapa_visor.py`).

## Instalar (una vez)
1. Ejecuta `INSTALAR.bat`.
2. En `config.json` cambia el `pin` (el código que tendrá que poner quien suba vídeos) y, si hace falta, la ruta de Blender.
3. Para que la web sepa la dirección del PC: pon en `config.json` un `github_token` (token con permiso de escritura solo en Nexora_Web), o una `url_publica` fija si tienes un túnel con nombre.

## Usar
- Ejecuta `ARRANCAR.bat` y deja la ventana abierta.
- Abre la página `subir-video` de la web de Nexora, pon el código y sube los vídeos.
- Los resultados quedan en `trabajos\<id>\resultado\visor\`.

El modelo prototipo «a mano» del salón (piso3d\blender_salon) es la referencia de calidad que debe alcanzar el programa.
