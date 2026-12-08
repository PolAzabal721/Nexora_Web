# Fichas foto-vs-modelo de un trabajo: python fichas_rondas.py <id> [rondas]
# Cada ronda: Blender construye la escena y fotografía cada mueble desde su mejor foto real; luego se comparan.
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import Trabajo
import tuberia, etapa_fichas
t = Trabajo(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
for r in range(n):
    t0 = time.time(); tuberia.blender(t, "fichas")
    print("FICHAS", r, etapa_fichas.ejecutar(t), round(time.time() - t0), "s", flush=True)
print("FIN", flush=True)
