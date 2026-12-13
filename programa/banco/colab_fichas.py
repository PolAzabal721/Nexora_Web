# Comprobar una casa ya renderizada en Colab: foto real | modelo mueble a mueble, y nota frente a las medidas de Apple.
#   python programa/banco/colab_fichas.py [video_id]
import sys, os
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI); sys.path.insert(0, PROG); sys.path.insert(0, AQUI)
import tuberia, etapa_fichas, evaluar
from comun import Trabajo

VID = sys.argv[1] if len(sys.argv) > 1 else "41254555"
BASE = "/content" if os.path.isdir("/content") else os.path.expanduser("~")
t = Trabajo("arkit-" + VID)
inf = evaluar.ejecutar(t.id, os.path.join(BASE, "arkit", VID))
print("NOTA", inf.get("nota"), "| faltan:", inf.get("faltan"), "| sobran:", inf.get("sobran"))
print("OTRO TIPO:", [(m["apple"], m["programa"]) for m in inf.get("muebles", []) if not m["tipo_bien"]])
tuberia.blender(t, "fichas"); etapa_fichas.ejecutar(t, ajustar_luz=False)
print("FICHAS", t.ruta("fichas", "montaje.jpg"))
