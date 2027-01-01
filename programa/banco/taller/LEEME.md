# Taller: guiones de trabajo del chat A (sin datos ni claves)
Llevan rutas fijas de su máquina (`/home/claude/w`, `/home/claude/polazabal721/sv`): hay que cambiarlas.
- `casa_nueva.py bajar <casa>` → `hazmed.py` → `montar.py <casa> <carpeta de la ronda>` → `cadena.py <casa>` (escena entera, 25-45 min sin gráfica) → `dibuja.sh <casa> <letra> <fotos…>`.
- **OJO con `montar.py`:** copia `objetos.json`, que es el resultado FINAL de la ronda. Para probar lo que de verdad entra, copiar encima `objetos_det.json` como `objetos.json`. Por no hacerlo se midieron mal tres reglas.
- `hasta.py <casas>`: el programa de verdad hasta que los muebles están colocados (1-3 min por casa), contra Apple. Es la forma buena de medir reglas de tamaño.
- `hue.py` (huecos de techo y suelo), `mir.py` (miradores), `jun3.py` (sofá en L), `ent_t.py`/`ent_s.py` (largo de muebles y sofás): cada regla en todas las casas que haya.
- `cerrar.py`: cierra una ronda y elige las casas de la siguiente. `baja_dib.py <pasada>`: baja y descifra; necesita la clave privada, que no está en el repo.
- `bateria.sh`: la batería. Contar las líneas con «failed» o «error»; no filtrar por «passed», que esconde los fallos.
- `solo_video/`: posiciones y distancias sin láser (COLMAP con pycolmap y Depth Anything 3 Base).
