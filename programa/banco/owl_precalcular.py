# Llena la caché de OWLv2 (detecciones_owl.pkl) de las casas del banco, con la gráfica, y la copia a la copia del afinador
# (banco_pc/trabajos_afinar). No toca objetos.json (solo detecta): puede ir a la vez que el bucle y el afinador.
#   python banco/owl_precalcular.py
import sys, os, json, time
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI)
sys.path.insert(0, PROG); sys.path.insert(0, AQUI)
RAIZ = os.environ.get("BANCO_PC", r"C:\Users\Pol\Videos\pillao-render\banco_pc")
from comun import CFG, Trabajo
import etapa_objetos
import shutil
AF = os.path.join(RAIZ, "trabajos_afinar")
CFG["trabajos"] = os.path.join(RAIZ, "trabajos"); DET = sys.argv[1] if len(sys.argv) > 1 else "owlv2"   # «owlv2» o «propio» (python banco/owl_precalcular.py propio <modelo.pth>)
if len(sys.argv) > 2: CFG["modelo_propio"] = sys.argv[2]
CFG["detector"] = DET; CFG["solo_detectar"] = True
for h in json.load(open(os.path.join(AQUI, "lista.json"))):
    tid = f"arkit-{h['video_id']}"
    if not os.path.exists(os.path.join(CFG["trabajos"], tid, "detecciones.pkl")): continue
    t0 = time.time()
    try:
        gr = etapa_objetos.ejecutar(Trabajo(tid))
        if os.path.isdir(os.path.join(AF, tid)): shutil.copy(etapa_objetos.cache_propio(Trabajo(tid)) if DET == 'propio' else os.path.join(CFG["trabajos"], tid, f"detecciones_{'owl' if DET == 'owlv2' else DET}.pkl"), os.path.join(AF, tid))
        import collections
        print(time.strftime("%H:%M:%S"), h["video_id"], len(gr), "grupos", dict(collections.Counter(x["tipo"] for x in gr)), round(time.time() - t0), "s", flush=True)
    except Exception as e:
        print("fallo", h["video_id"], e, flush=True)
print("PRECALCULADO", DET, flush=True)
