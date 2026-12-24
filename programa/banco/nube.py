# Una habitación del banco en la nube (GitHub Actions, sin GPU): bajar de Apple, preparar, medir, buscar muebles y puntuar.
#   python banco/nube.py <video_id> <fold> <carpeta_salida>
import sys, os, json, zipfile, urllib.request, time, traceback
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI)
sys.path.insert(0, PROG); sys.path.insert(0, AQUI)
URL = "https://docs-assets.developer.apple.com/ml-research/datasets/arkitscenes/v1/raw"


def bajar(url, dst):
    if os.path.exists(dst): return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for k in range(4):                                                        # (24 dic) los paquetes pesan 1 GB y a veces se corta: se repite antes de dar la casa por perdida
        try: urllib.request.urlretrieve(url, dst + ".tmp"); break
        except OSError:
            if k == 3: raise
            time.sleep(5 * (k + 1))
    os.replace(dst + ".tmp", dst)


def main(vid, fold, salida):
    os.makedirs(salida, exist_ok=True); H = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "arkit", vid)
    t0 = time.time(); r = dict(video=vid)
    try:
        for f in (f"{vid}_3dod_annotation.json", "lowres_wide.traj"): bajar(f"{URL}/{fold}/{vid}/{f}", os.path.join(H, f))
        for z in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"):
            if not os.path.isdir(os.path.join(H, z)):
                bajar(f"{URL}/{fold}/{vid}/{z}.zip", os.path.join(H, z + ".zip"))
                zipfile.ZipFile(os.path.join(H, z + ".zip")).extractall(H); os.remove(os.path.join(H, z + ".zip"))
        print("bajado", round(time.time() - t0), "s", flush=True)
        import desde_arkit, etapa_medidas, etapa_objetos, evaluar
        from comun import Trabajo
        tid = f"arkit-{vid}"; desde_arkit.main(H, tid)
        t = Trabajo(tid); etapa_medidas.ejecutar(t); print("medidas", t.leer("medidas.json")["ancho"], t.leer("medidas.json")["fondo"], flush=True)
        obj = etapa_objetos.ejecutar(t)
        import etapa_escala
        if etapa_escala.ejecutar(t, obj):
            print("escala corregida: techo", t.estado().get("altura_techo"), flush=True)
            etapa_medidas.ejecutar(t); etapa_objetos.ejecutar(t)
        try:   # diagnóstico: qué ha detectado GroundingDINO (por tipo) y qué muebles han salido
            import pickle, collections
            d_ = pickle.load(open(t.ruta("detecciones.pkl"), "rb"))
            print("DETECCIONES", dict(collections.Counter(g_["tipo"] for g_ in d_["grupos"])), flush=True)
            print("ETIQUETAS", sorted(etapa_objetos.ETIQ_CRUDAS.items(), key=lambda x: -x[1])[:25], flush=True)
            print("MUEBLES", dict(collections.Counter(o_["tipo"] for o_ in t.leer("objetos.json"))), flush=True)
        except Exception as e_: print("sin diagnóstico", e_)
        r = evaluar.ejecutar(tid, H)
        json.dump(t.leer("objetos.json"), open(os.path.join(salida, f"{vid}_objetos.json"), "w"))
    except Exception as e:
        traceback.print_exc(); r["error"] = str(e)
    r["minutos"] = round((time.time() - t0) / 60, 1)
    json.dump(r, open(os.path.join(salida, f"{vid}.json"), "w"), ensure_ascii=False, indent=1)
    print("RESULTADO", json.dumps({k: v for k, v in r.items() if k != "muebles"}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
