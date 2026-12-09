# Llena la caché de OWLv2 (detecciones_owl.pkl) de las casas que usa el afinador (banco_pc/trabajos_afinar), con la gráfica.
# No toca objetos.json (solo detecta), así que puede ir a la vez que el afinador.
#   python banco/owl_precalcular.py
import sys, os, json, time
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI)
sys.path.insert(0, PROG); sys.path.insert(0, AQUI)
RAIZ = os.environ.get("BANCO_PC", r"C:\Users\Pol\Videos\pillao-render\banco_pc")
from comun import CFG, Trabajo
import etapa_objetos
CFG["trabajos"] = os.path.join(RAIZ, "trabajos_afinar"); CFG["detector"] = "owlv2"; CFG["solo_detectar"] = True
for h in json.load(open(os.path.join(AQUI, "lista.json"))):
    tid = f"arkit-{h['video_id']}"
    if not os.path.isdir(os.path.join(CFG["trabajos"], tid)): continue
    t0 = time.time()
    try:
        gr = etapa_objetos.ejecutar(Trabajo(tid))
        import collections
        print(time.strftime("%H:%M:%S"), h["video_id"], len(gr), "grupos", dict(collections.Counter(x["tipo"] for x in gr)), round(time.time() - t0), "s", flush=True)
    except Exception as e:
        print("fallo", h["video_id"], e, flush=True)
print("OWL TERMINADO", flush=True)
