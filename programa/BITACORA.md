# Bitácora del programa «Salón 3D automático» (Nexora)

Qué es: vídeo(s) de una habitación -> COLMAP -> medidas -> muebles -> Blender (modelos buenos) -> revisión mueble a mueble -> 360 8K con visor.
Listón de calidad: el salón hecho a mano (piso3d\blender_salon\salon_v2.blend). NUNCA se guarda ni se toca ese .blend.
Normas de Pol: avisar en español cada poco; no decir que algo está hecho sin comprobarlo; nada a la web principal sin su «súbelo»;
los vídeos de ARKitScenes solo para probar por dentro, nunca se publican.

## Cómo se trabaja (desde una sesión con acceso al PC)
- Los programas de Windows se lanzan desde el Blender abierto de Pol (MCP de Blender) con subprocess.Popen y un .log; se mira el log con device_bash.
- Python: C:\Users\Pol\Videos\pillao-render\ComfyUI_windows_portable\python_embeded\python.exe  (cwd = programa_salon3d)
- Salón de prueba (trabajo prueba-salon): `python -u entrenar_salon.py` (objetos, escena, 3 rondas de fichas, ref a mano) -> salon3d_trabajos\prueba-salon\estandar.json y fichas\montaje.jpg
- Banco ARKitScenes: `python -u banco\descargar.py ..\banco_arkit 8` y `python -u banco\correr.py ..\banco_arkit` -> banco_arkit\resultados.json (nota por habitación)

## Estado (9 dic 2026, 00:15)
- Fichas: eligen la foto donde el mueble se ve entero (rayos en Blender). Comparan solo dentro de la silueta real (roja).
- Listón: fichas_ref = salón a mano desde las mismas cámaras; liston.json = nota del salón a mano por tipo (para casas nuevas). Margen 15 %.
- Corrección de color mueble a mueble (corr_color) y exposición global, automáticas en cada ronda de fichas.
- Medidas: altura por la tapa real (mesa 0,75, mueble alto 1,17, aparador 0,80, mueble TV 0,43); radiador por caída de puntos.
- Lámpara de pie: se separa de lo que tenga pegado (columna que baja al suelo) y se construye como la de Pol (tubos + 3 cubos de luz).
- Salón de prueba: 17/17 muebles pasan el listón. A OJO todavía peor que a mano: sofá (muy blanco, cojines pálidos, sin manta), sillas (cojín gris-malva).
- Banco ARKit: 8 casas en ..\banco_arkit (banco.json): 2 salones, 2 dormitorios, 2 cocinas, 1 comedor/despacho, 1 baño.
  `banco\correr.py` lanzado a las 00:17 del 9-dic en el PC (no depende de Blender una vez lanzado). Cada casa = trabajo salon3d_trabajos\arkit-<id>.
  Se instaló imageio-ffmpeg en programa_salon3d\libs (faltaba). comun.py ya funciona desde Linux (device_bash) para probar sin Blender.
- Tarea programada: una vez a las 04:20 del 9-dic, solo banco de casas y SIN Blender (Pol lo pidió así).

## Siguiente
1. Resultados del banco ARKit: arreglar lo que más falle (tipos, medidas, escala del techo supuesto 2,50 m).
2. Endurecer la nota para que el sofá y las sillas no aprueben si a ojo están peor.
3. Opción «rehacer una zona» con un vídeo nuevo solo de esa parte.
4. Infinigen para muebles sin modelo bueno (camas, escritorios…).
5. Subir el código a GitHub (Nexora_Web, rama subir-video, nunca main).
