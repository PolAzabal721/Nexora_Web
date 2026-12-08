# Pasa el programa (fotogramas -> COLMAP -> medidas -> muebles) por todas las habitaciones del banco y las puntúa.
#   python banco/correr.py <carpeta_banco> [solo_evaluar]
# Cada habitación es un trabajo "arkit-<id>"; si se corta, al relanzar sigue donde iba (cada etapa deja su archivo).
import sys, os, json, shutil, time, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comun import Trabajo
import etapa_fotos, etapa_colmap, etapa_medidas, etapa_objetos
import importlib.util
spec = importlib.util.spec_from_file_location("evaluar", os.path.join(os.path.dirname(os.path.abspath(__file__)), "evaluar.py"))
evaluar = importlib.util.module_from_spec(spec); spec.loader.exec_module(evaluar)


def una(B, vid, rehacer_objetos=True):
    t = Trabajo(f"arkit-{vid}"); d = os.path.join(B, vid)
    os.makedirs(t.ruta("videos"), exist_ok=True)
    if not os.listdir(t.ruta("videos")): shutil.copy(os.path.join(d, f"{vid}.mov"), t.ruta("videos", f"{vid}.mov"))
    t.guardar_estado(nombre=f"Banco ARKit {vid}", altura_techo=2.5)
    if not os.path.isdir(t.ruta("fotos")) or not os.listdir(t.ruta("fotos")): etapa_fotos.ejecutar(t)
    if not os.path.exists(t.ruta("colmap.json")): etapa_colmap.ejecutar(t)
    if not os.path.exists(t.ruta("medidas.json")): etapa_medidas.ejecutar(t)
    if rehacer_objetos or not os.path.exists(t.ruta("objetos.json")): etapa_objetos.ejecutar(t)
    return evaluar.ejecutar(t.id, d)


if __name__ == "__main__":
    B = sys.argv[1]; lista = json.load(open(os.path.join(B, "banco.json"))); res = []
    for h in lista:
        t0 = time.time()
        try:
            r = una(B, h["video_id"]); r["clase"] = h["clase"]; r["minutos"] = round((time.time() - t0) / 60, 1)
            corto = {k: v for k, v in r.items() if k != "muebles"}; print("HAB", json.dumps(corto, ensure_ascii=True), flush=True)
            res.append(r)
        except Exception as e:
            traceback.print_exc(); print("HAB_FALLO", h["video_id"], e, flush=True)
            res.append(dict(video=h["video_id"], clase=h["clase"], error=str(e)))
        json.dump(res, open(os.path.join(B, "resultados.json"), "w"), ensure_ascii=False, indent=1)
    notas = [r["nota"] for r in res if "nota" in r]
    print("NOTA_MEDIA", round(sum(notas) / max(1, len(notas)), 1), "de", len(res), "habitaciones", flush=True)
