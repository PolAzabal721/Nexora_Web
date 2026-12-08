# Lanza etapas sueltas sobre un trabajo: python probar_etapas.py <id> medidas objetos escena blender revision render visor
import sys, os, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import Trabajo
import tuberia, etapa_medidas, etapa_objetos, etapa_escena, etapa_revision, etapa_visor
t = Trabajo(sys.argv[1])
for e in sys.argv[2:]:
    t0 = time.time(); print("== etapa", e, flush=True)
    try:
        if e == "medidas": print(etapa_medidas.ejecutar(t))
        elif e == "objetos": o = etapa_objetos.ejecutar(t); print([(x["id"], x.get("tipo"), round(x.get("confianza", 0), 2), x["puntos"]) for x in o])
        elif e == "escena": etapa_escena.ejecutar(t)
        elif e == "blender": tuberia.blender(t, "solo_escena")
        elif e == "revision": print("cambios", etapa_revision.ejecutar(t, int(os.environ.get("RONDA", "0"))))
        elif e == "render": tuberia.blender(t, "todo")
        elif e == "visor": etapa_visor.ejecutar(t)
    except Exception:
        traceback.print_exc(); break
    print("== fin", e, round(time.time() - t0), "s", flush=True)
