# Bitácora de la web de Nexora

## 13 dic 2026: ejemplo Obra Nueva (reformas) más fluido
- `ejemplos/obra-nueva`: el baño pasa de obra a terminado al hacer scroll. 240 fotogramas sacados de un vídeo de Gemini (Veo) de 20 s, imágenes base con Nano Banana. Entre dos fotogramas se funden para que no salte; texto por fase (obra, alicatado, acabados, terminado).
- Fotogramas: `frames/d` (1920×1080, ordenador) y `frames/m` (1080×1080, recorte del centro, móvil), ampliados con lanczos + nitidez, WebP calidad 74; el lienzo dibuja con imageSmoothingQuality alto (antes se veía pixelado). El vídeo de origen es 720p: si Gemini deja, generarlo en 1080p.
- **Pendiente:** generar el vídeo en vertical (9:16) para el móvil, porque el recorte del horizontal se ve muy cerrado. Mismos prompts, añadiendo «formato vertical 9:16».
- Siguientes, cuando haya vídeos: Bol & Co, Golpe Box e Hilo Studio con el mismo sistema (prompts en el chat del 13 dic: 4 imágenes con el mismo encuadre + vídeos de un paso a otro).

## 13 dic 2026: Obra Nueva ampliada con IA
- Fotogramas ampliados con Real-ESRGAN x4 en el PC (RTX 3080, ComfyUI portable, por trozos de 256 px): ordenador 2560×1440, móvil 1440×1440, WebP q78. Unos 29 MB + 19 MB.
- Script en el PC: Videos\pillao-render\nexora\ampliar\ampliar2.bat (sirve para los próximos ejemplos cambiando el vídeo).

## 23 dic 2026: apartado «Propuestas» con las 26 webs de muestra
- `index.html`: sección `#propuestas` justo después de `#sectores`. Una calle de tiendas: cada rótulo con su letra y color; al tocarlo sube la persiana y se despliega un panel con vídeo del recorrido, foto en móvil, dos ideas y el botón «Abrir la web». Clases propias con prefijo o nombre nuevo (`.pr-tienda`, porque `.tienda` ya existía en «historia»).
- `propuestas/<negocio>/`: la web de cada negocio (`index.html` + `f/d` y `f/m` con los fotogramas), más `muestra.mp4`, `muestra.webp` y `movil.webp` para el desplegable. `propuestas/letras/`: solo las letras de cada rótulo.
- Las 26 llevan `noindex` y la cinta «Propuesta de Nexora · no es la web oficial»; los formularios no envían nada. Usan el nombre y los datos públicos de negocios reales: si alguno pide que se quite, borrar su carpeta y su botón en `index.html` (y su ficha en `const PR`).
- Probado en 12 tamaños simulados (de 320 a 1920 px).

## 24 dic 2026: las 26 webs de «Propuestas», rehechas enteras
- Sustituyen a las del 23 dic en las mismas carpetas (`propuestas/<negocio>/`), así que los enlaces no cambian. Cada una tiene portada, mecánica al bajar, letras y colores propios; ningún vídeo se repite entre dos webs.
- Los fondos son grabaciones reales de archivo (Mixkit y Coverr, licencia libre comprobada clip a clip), algunas ampliadas con Real-ESRGAN. No son de los negocios: cada web lo dice en el bloque de Nexora del final.
- No son vídeo, sino imágenes hechas con código: el mueble de Torres, la mesa de Simo, la barra de Handlebar y las prendas de M. Angeles.
- `index.html`: mismos rótulos y persianas, con los colores, letras, frases y grabaciones nuevas.
- Siguen con `noindex`, con la cinta «Propuesta de Nexora · no es la web oficial» y con formularios de muestra que no envían nada.
- Pesan 314 MB en total (antes 109). GitHub Pages admite hasta 1 GB publicado: tenerlo en cuenta antes de añadir más vídeos.
- Probado en 12 tamaños simulados, con todos los botones, y las 26 persianas abiertas una a una. Sin probar en móviles de verdad.
- Detalle anterior a esto y sin tocar: a 320 px la tarjeta «Ventas de este mes» de la portada sobresale 4 px.
