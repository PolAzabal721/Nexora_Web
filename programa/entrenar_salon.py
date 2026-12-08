# Ronda de entrenamiento con el salón de prueba: rehace muebles y escena, fichas con corrección de color,
# y fotografía el salón hecho a mano desde las mismas cámaras para medir con el mismo listón.
import sys, os, subprocess, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import Trabajo, CFG
import etapa_objetos, etapa_escena, etapa_fichas, tuberia
t = Trabajo("prueba-salon"); pasos = sys.argv[1:] or ["objetos", "escena", "fichas", "fichas", "fichas", "ref"]
A_MANO = r"C:\Users\Pol\Videos\pillao-render\piso3d\blender_salon\salon_v2.blend"
for p in pasos:
    t0 = time.time(); print("==", p, flush=True)
    if p == "objetos": o = etapa_objetos.ejecutar(t); print([(x["id"], x["tipo"], round(x["caja"]["z1"], 2)) for x in o])
    elif p == "escena": etapa_escena.ejecutar(t)
    elif p == "fichas": tuberia.blender(t, "fichas"); print(etapa_fichas.ejecutar(t))
    elif p == "ref":
        t.run(tuberia.ruta_blender(), "-b", A_MANO, "-P", os.path.join(os.path.dirname(os.path.abspath(__file__)), "estandar_blender.py"), "--", t.dir, t.ruta("a_mano.json"))
        etapa_fichas.ejecutar(t, False); print(json.dumps(t.leer("estandar.json"), ensure_ascii=True))
    print("== fin", p, round(time.time() - t0), "s", flush=True)
print("FIN", flush=True)
