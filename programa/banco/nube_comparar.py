# Una casa del banco en GitHub (sin gráfica): preparar, medir, detectar UNA vez con cada detector (GroundingDINO y el
# propio) y puntuar varias combinaciones con esas detecciones guardadas. Para comparar el detector propio con el PC apagado.
#   python banco/nube_comparar.py <video_id> <fold> <carpeta_salida> <modelo.pth>
# Deja <salida>/<video_id>.json = {"video": ..., "notas": [nota de cada combinación de reanudar_pc.COMBIS]}
import sys, os, json, time, traceback, io, contextlib
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI)
sys.path.insert(0, PROG); sys.path.insert(0, AQUI)
from nube import bajar, URL
import zipfile


def main(vid, fold, salida, modelo):
    os.makedirs(salida, exist_ok=True); H = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "arkit", vid)
    t0 = time.time(); r = dict(video=vid)
    try:
        for f in (f"{vid}_3dod_annotation.json", "lowres_wide.traj"): bajar(f"{URL}/{fold}/{vid}/{f}", os.path.join(H, f))
        for z in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"):
            if not os.path.isdir(os.path.join(H, z)):
                bajar(f"{URL}/{fold}/{vid}/{z}.zip", os.path.join(H, z + ".zip"))
                zipfile.ZipFile(os.path.join(H, z + ".zip")).extractall(H); os.remove(os.path.join(H, z + ".zip"))
        from comun import CFG, Trabajo
        import desde_arkit, etapa_medidas, etapa_objetos, evaluar
        from reanudar_pc import COMBIS
        if os.environ.get("COMBIS"): COMBIS = json.loads(os.environ["COMBIS"])   # otras combinaciones sin tocar las del PC
        CFG.update(recortes=False, modelo_propio=modelo, cache_por_habitacion=True)
        if os.path.isfile(modelo): CFG["umbral_propio"] = 0.3   # Faster R-CNN; el RT-DETRv2 (carpeta) usa su 0,15, como en el PC
        tid = f"arkit-{vid}"; desde_arkit.main(H, tid)
        base = dict(CFG); notas = []; detalle = []
        for c in COMBIS:
            CFG.clear(); CFG.update(base); CFG.update(c); t1 = time.time()
            with contextlib.redirect_stdout(io.StringIO()):
                etapa_medidas.ejecutar(Trabajo(tid))
                etapa_objetos.ejecutar(Trabajo(tid)); inf = evaluar.ejecutar(tid, H); notas.append(inf.get("nota"))
            detalle.append(dict(faltan=inf.get("faltan"), sobran=inf.get("sobran"), fuera=inf.get("apple_fuera_hab"),
                                mal=[[m["apple"], m["programa"]] for m in inf.get("muebles", []) if not m["tipo_bien"]]))
            detalle[-1].update(cajas_apple=inf.get("cajas_apple"), cajas_programa=inf.get("cajas_programa"), habitacion=inf.get("habitacion"), mirada=None)
            if len(detalle) == len(COMBIS):   # con el último ajuste, la segunda mirada a cada mueble (solo números) para decidir después qué sobra
                try:
                    import verificador; t_ = Trabajo(tid); t2 = time.time()
                    detalle[-1]["mirada"] = verificador.mirar(t_, [o for o in t_.leer("objetos.json") if o["tipo"] not in evaluar.NO_PUNTUAN]); print("segunda mirada", round(time.time() - t2), "s", flush=True)
                except Exception: traceback.print_exc()
            print(json.dumps(c), "->", notas[-1], round(time.time() - t1), "s", flush=True)
        r["notas"] = notas; r["detalle"] = detalle   # qué falta / sobra / sale con otro tipo en cada combinación
    except Exception as e:
        traceback.print_exc(); r["error"] = str(e)
    r["minutos"] = round((time.time() - t0) / 60, 1)
    json.dump(r, open(os.path.join(salida, f"{vid}.json"), "w"), default=lambda x: x.item() if hasattr(x, "item") else str(x))
    print("RESULTADO", vid, r.get("notas"), r["minutos"], flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
