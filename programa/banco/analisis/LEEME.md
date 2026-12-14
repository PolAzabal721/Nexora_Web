# Análisis de las rondas (ejecutar desde programa/banco)
- `an.py resultados_mesas.json`: media de cada ajuste en los dos grupos y cuántas casas suben/bajan.
- `perdidas.py`: dónde se pierden puntos (faltan, tipo mal, sobran).
- `porque.py`, `sobran.py`, `sillas.py`: por qué falta o sobra cada mueble (leen resultados_mesas_4.json).
  `sobran.py` y `sillas.py` usan funciones de `porque.py`: cambiar la ruta /tmp/claude-0/porque.py por analisis/porque.py.
