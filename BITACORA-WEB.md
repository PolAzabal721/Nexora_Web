# Bitácora de la web de Nexora

## 13 dic 2026: ejemplo Obra Nueva (reformas) más fluido
- `ejemplos/obra-nueva`: el baño pasa de obra a terminado al hacer scroll. 240 fotogramas sacados de un vídeo de Gemini (Veo) de 20 s, imágenes base con Nano Banana. Entre dos fotogramas se funden para que no salte; texto por fase (obra, alicatado, acabados, terminado).
- Fotogramas: `frames/d` (1920×1080, ordenador) y `frames/m` (1080×1080, recorte del centro, móvil), ampliados con lanczos + nitidez, WebP calidad 74; el lienzo dibuja con imageSmoothingQuality alto (antes se veía pixelado). El vídeo de origen es 720p: si Gemini deja, generarlo en 1080p.
- **Pendiente:** generar el vídeo en vertical (9:16) para el móvil, porque el recorte del horizontal se ve muy cerrado. Mismos prompts, añadiendo «formato vertical 9:16».
- Siguientes, cuando haya vídeos: Bol & Co, Golpe Box e Hilo Studio con el mismo sistema (prompts en el chat del 13 dic: 4 imágenes con el mismo encuadre + vídeos de un paso a otro).
