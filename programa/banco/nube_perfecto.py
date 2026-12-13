# Una casa del banco con el detector perfecto, en GitHub:  python banco/nube_perfecto.py <video_id> <fold> <carpeta_salida>
import sys, os, json, time, traceback, io, contextlib, zipfile
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI)
sys.path.insert(0, PROG); sys.path.insert(0, AQUI)
from nube import bajar, URL

# las mismas reglas que con el detector propio; y las mismas sin filtros de «pocas fotos», para ver cuánto quitan
REGLAS = {"detector": "perfecto", "recortes": False, "min_detecciones": 3, "voto_frac": 0.2, "voto_max": 4, "min_det_tipo": {"silla": 4}}
# 3.ª ronda (13 dic): las paredes (con muebles perfectos quedaban 33 de Apple fuera de la habitación medida)
COMBIS = [{}, {"paredes_suelo_fuera": 0.02}, {"paredes_suelo_fuera": 0.12}, {"paredes_fuera_tipo": "suelo"},
          {"paredes_altura_min": 0}, {"paredes_altura_min": 1.5}, {"paredes_margen": 0.3},
          {"lampara_ancho_max": 0.45, "mesa_estrecha_max": 0.35}]


def main(vid, fold, salida):
    os.makedirs(salida, exist_ok=True); H = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "arkit", vid)
    t0 = time.time(); r = dict(video=vid)
    try:
        for f in (f"{vid}_3dod_annotation.json", "lowres_wide.traj"): bajar(f"{URL}/{fold}/{vid}/{f}", os.path.join(H, f))
        for z in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"):
            if not os.path.isdir(os.path.join(H, z)):
                bajar(f"{URL}/{fold}/{vid}/{z}.zip", os.path.join(H, z + ".zip"))
                zipfile.ZipFile(os.path.join(H, z + ".zip")).extractall(H); os.remove(os.path.join(H, z + ".zip"))
        from comun import CFG, Trabajo
        import desde_arkit, etapa_medidas, etapa_objetos, evaluar, perfecto
        CFG.update(REGLAS)
        tid = f"arkit-{vid}"; desde_arkit.main(H, tid)
        base = dict(CFG); notas = []; detalle = []
        for c in COMBIS:
            CFG.clear(); CFG.update(base); CFG.update(c); CFG["grupos_extra"] = perfecto.para(H)
            with contextlib.redirect_stdout(io.StringIO()):
                etapa_medidas.ejecutar(Trabajo(tid))
                etapa_objetos.ejecutar(Trabajo(tid)); inf = evaluar.ejecutar(tid, H)
            notas.append(inf.get("nota"))
            detalle.append(dict(faltan=inf.get("faltan"), sobran=inf.get("sobran"), fuera=inf.get("apple_fuera_hab"),
                                mal=[[m["apple"], m["programa"]] for m in inf.get("muebles", []) if not m["tipo_bien"]]))
            print(json.dumps(c), "->", notas[-1], flush=True)
        r["notas"] = notas; r["detalle"] = detalle
    except Exception as e:
        traceback.print_exc(); r["error"] = str(e)
    r["minutos"] = round((time.time() - t0) / 60, 1)
    json.dump(r, open(os.path.join(salida, f"{vid}.json"), "w"))
    print("RESULTADO", json.dumps(r), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
