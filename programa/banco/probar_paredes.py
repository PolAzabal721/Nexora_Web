# Prueba COMPLETA de una regla de medidas (paredes) en las 40 casas: medidas -> muebles (vuelve a detectar si cambian las
# paredes, con la gráfica) -> nota. Trabaja en una copia propia (banco_pc/trabajos_paredes) para no tocar nada más.
#   python banco/probar_paredes.py '{"paredes_suelo_fuera": 0.05, "paredes_fuera_tipo": "cosas"}'
# Deja banco_pc/paredes.json: nota por casa sin la regla y con la regla; media de entreno (16) y de prueba (24).
import sys, os, json, time, shutil, io, contextlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, AQUI)
from comun import CFG, Trabajo
RAIZ = os.environ.get("BANCO_PC", r"C:\Users\Pol\Videos\pillao-render\banco_pc")
import etapa_medidas, etapa_objetos, evaluar

if __name__ == "__main__":
    regla = json.loads(sys.argv[1]); lista = json.load(open(os.path.join(AQUI, "lista.json")))
    orig, copia = CFG["trabajos"], os.path.join(RAIZ, "trabajos_paredes")
    CFG["trabajos"] = copia; CFG["recortes"] = False
    res = {}
    for i, h in enumerate(lista):
        vid = h["video_id"]; tid = f"arkit-{vid}"
        if not os.path.exists(os.path.join(orig, tid, "detecciones.pkl")): continue
        if not os.path.isdir(os.path.join(copia, tid)): shutil.copytree(os.path.join(orig, tid), os.path.join(copia, tid), ignore=shutil.ignore_patterns("recortes"))
        notas = []
        for cfg in ({k: 0 if isinstance(v, (int, float)) else v for k, v in regla.items()}, regla):
            CFG.update(cfg); t0 = time.time()
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    etapa_medidas.ejecutar(Trabajo(tid)); etapa_objetos.ejecutar(Trabajo(tid))
                    notas.append(evaluar.ejecutar(tid, os.path.join(RAIZ, "arkit", vid)).get("nota"))
            except Exception as e:
                print("fallo", vid, e, flush=True); notas.append(None)
        res[vid] = dict(entreno=i < 16, sin=notas[0], con=notas[1])
        print(time.strftime("%H:%M:%S"), vid, notas, flush=True)
        json.dump(res, open(os.path.join(RAIZ, "paredes.json"), "w"), indent=1)
    for g in (True, False):
        v = [r for r in res.values() if r["entreno"] == g and r["sin"] is not None and r["con"] is not None]
        print("ENTRENO" if g else "PRUEBA", len(v), "casas:", round(sum(r["sin"] for r in v) / max(1, len(v)), 2), "->", round(sum(r["con"] for r in v) / max(1, len(v)), 2), flush=True)
