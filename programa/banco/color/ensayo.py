"""(31 dic) Ensayo de COLOR en una casa: el programa entero una vez y, sobre esa misma escena, varias maneras de poner los colores (variantes.json). Así se comparan de verdad: mismos muebles, mismas fotos.
En el registro solo salen números. Las fotos de Apple y los dibujos van cifrados (banco/color/publica.pem).
  python banco/color/ensayo.py <video_id> <fold> <carpeta_salida> <modelo> <blender>"""
import sys, os, json, time, traceback, shutil, subprocess, zipfile
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); BANCO = os.path.dirname(AQUI); PROG = os.path.dirname(BANCO); sys.path[:0] = [PROG, BANCO, AQUI]
TOPE = float(os.environ.get("ENSAYO_TOPE_MIN", 300)) * 60


def las_mismas(vid, cams, I):
    """(31 dic) las fotos con las que se pone la nota se elegían según los muebles encontrados, y de un ensayo a otro cambiaban: 47333040 bajaba 10 puntos y en las fotos repetidas eran 4. Con fotos.json, siempre las mismas"""
    f = os.path.join(AQUI, "fotos.json"); N = (json.load(open(f)) if os.path.exists(f) else {}).get(str(vid)) or []; D = {os.path.splitext(os.path.basename(c.nombre))[0]: k for k, c in enumerate(cams)}; J = [D[n] for n in N if n in D]
    return J if len(J) >= 5 else I


def parchear(e, nombre, crudo):
    """cambios en los colores de la escena antes de dibujar"""
    import parches
    return getattr(parches, nombre)(e, crudo)


def main(vid, fold, salida, modelo, blender):
    from nube import bajar, URL
    from PIL import Image
    R = os.environ.get("RUNNER_TEMP", "/tmp"); H = os.path.join(R, "arkit", vid); D = os.path.join(R, "ensayo", vid); os.makedirs(salida, exist_ok=True); shutil.rmtree(D, ignore_errors=True); os.makedirs(D); t0 = time.time(); inf = dict(video=vid, variantes={}); hito = lambda n: print(vid, n, round(time.time() - t0), "s", flush=True)
    try:
        for f in (f"{vid}_3dod_annotation.json", "lowres_wide.traj"): bajar(f"{URL}/{fold}/{vid}/{f}", os.path.join(H, f))
        for z in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"):
            if not os.path.isdir(os.path.join(H, z)): bajar(f"{URL}/{fold}/{vid}/{z}.zip", os.path.join(H, z + ".zip")); zipfile.ZipFile(os.path.join(H, z + ".zip")).extractall(H); os.remove(os.path.join(H, z + ".zip"))
        from comun import CFG, Trabajo
        import desde_arkit, etapa_medidas, etapa_objetos, etapa_escena, escala_real, geometria as g, parecido, dibujar, pared_blanco
        CFG.update(modelo_propio=modelo, cache_por_habitacion=True, revisor=True, blender=blender); tid = f"arkit-{vid}"; hito("bajada"); HV = H
        if os.environ.get("SOLO_VIDEO"):                                      # (2 ene) sin láser ni posiciones de Apple: todo del vídeo
            sys.path.insert(0, os.path.join(BANCO, "solo_video")); import preparar
            HV = preparar.preparar(H, os.path.join(R, "solo", vid), grandes_url=f"{URL}/{fold}/{vid}/wide.zip"); hito("solo video"); inf["solo_video"] = json.load(open(os.path.join(R, "solo", vid, "solo_video.json")))
        desde_arkit.main(HV, tid); t = Trabajo(tid)
        etapa_medidas.ejecutar(t); etapa_objetos.ejecutar(t); hito("muebles")
        try:
            import evaluar
            i_ = evaluar.ejecutar(tid, H); inf["nota"] = i_.get("nota"); print("RESULTADO MUEBLES", vid, i_.get("nota"), "faltan", i_.get("faltan"), "sobran", i_.get("sobran"), flush=True)
        except Exception: traceback.print_exc()
        escala_real.corregir(t); etapa_escena.ejecutar(t); hito("escena")
        for l in open(t.ruta("proceso.log"), errors="replace"):
            if "COLOR " in l or "blanco de la casa" in l or "luz de la" in l or "PASO ROTO" in l: print(l.rstrip()[:400], flush=True)
        e = t.leer("escena.json"); cams = g.camaras(t); G, I = dibujar.vistas(e, cams, 7); I = las_mismas(vid, cams, I); crudo = json.load(open(t.ruta("color_crudo.json"))) if os.path.exists(t.ruta("color_crudo.json")) else {}; inf["crudo"] = crudo; P = {}
        for w in e["paredes"]:                                                # cada pared, contra lo blanco que tiene al lado en la misma foto
            try: P[w["nombre"]] = dict(puesto=w.get("color_liso"), crudo=(crudo.get("paredes") or {}).get(w["nombre"]), blanco=pared_blanco.medir(e, cams, w), rodapie=pared_blanco.con_el_rodapie(e, cams, w), papel=bool(w.get("papel")))
            except Exception as x: P[w["nombre"]] = dict(error=str(x))
            print("PARED", w["nombre"], json.dumps(P[w["nombre"]], default=str), flush=True)
        inf["paredes"] = P; hito("paredes medidas")
        T = os.path.join(D, "escena"); os.makedirs(T); shutil.copytree(t.ruta("texturas"), os.path.join(T, "texturas")); shutil.copy(t.ruta("camaras.json"), T); [os.symlink(os.path.abspath(t.ruta(f)), os.path.join(T, f)) for f in ("fotos", "fotos_luz") if os.path.isdir(t.ruta(f))]
        C = json.load(open(t.ruta("camaras.json"))); F = [next(c for c in C if c["nombre"] == cams[k].nombre) for k in I]; A = [Image.open(os.path.join(t.ruta("fotos"), c["nombre"])).convert("RGB") for c in F]; [a.save(os.path.join(D, "foto_" + os.path.splitext(os.path.basename(c["nombre"]))[0] + ".jpg"), quality=88) for a, c in zip(A, F)]; shutil.copy(t.ruta("escena.json"), D); shutil.copy(t.ruta("proceso.log"), D)
        for v in json.load(open(os.path.join(AQUI, "variantes.json"), encoding="utf8")):
            if os.environ.get("ENSAYO_VARIANTES") and v["nombre"] not in os.environ["ENSAYO_VARIANTES"].split(","): continue
            n = v["nombre"]
            if time.time() - t0 > TOPE: print("sin tiempo para", n); continue
            try:
                e_ = json.loads(json.dumps(e)); e_["render"].update(v.get("render") or {}); e_ = parchear(e_, v["parche"], crudo) if v.get("parche") else e_; json.dump(e_, open(os.path.join(T, "escena.json"), "w")); S = os.path.join(D, n); os.makedirs(S)
                for f in ("calibrado.json", "escena.blend"): os.path.exists(os.path.join(T, f)) and os.remove(os.path.join(T, f))
                am = dict(os.environ, **{k: str(x) for k, x in (v.get("env") or {}).items()}, **(dict(CAL_PUNTOS=os.path.join(S, "puntos")) if v.get("puntos") else {}))
                r = subprocess.run([blender, "-b", "-P", os.path.join(PROG, "constructor_blender.py"), "--", T, "solo_escena"], capture_output=True, text=True, env=am)
                if not os.path.exists(os.path.join(T, "escena.blend")): print("Blender se ha cerrado solo en", n, r.returncode, "→ otra vez", flush=True); r = subprocess.run(r.args, capture_output=True, text=True, env=am)      # (31 dic) 44358222, a los 15 s y sin error escrito
                open(os.path.join(S, "blender.log"), "w").write(r.stdout[-30000:] + r.stderr[-8000:]); [print("   ", l.strip()[:300]) for l in r.stdout.splitlines() if "vuelta" in l or "tono de la luz" in l or "por el tono" in l or "sin calibrar" in l]
                json.dump(dict(salida=S, generales=G[:1] if v.get("puntos") else [], fotos=F, muestras=24), open(os.path.join(S, "plan.json"), "w")); r = subprocess.run([blender, "-b", os.path.join(T, "escena.blend"), "-P", os.path.join(BANCO, "dibujar_blender.py"), "--", os.path.join(S, "plan.json")], capture_output=True, text=True)
                for _ in range(2):                                            # (1 ene) 45662816: el que se cerraba era este, el que dibuja las vistas
                    if not [q for q in F if not os.path.exists(os.path.join(S, "dibujo_" + os.path.basename(q["nombre"])))]: break
                    print("faltan vistas de", n, r.returncode, (r.stderr or "")[-300:].replace("\n", " "), "→ otra vez", flush=True); r = subprocess.run(r.args, capture_output=True, text=True)
                K, N, Y = [], [], []
                for a, c in zip(A, F):
                    z = os.path.join(S, "dibujo_" + os.path.basename(c["nombre"]))
                    if os.path.exists(z): b = Image.open(z).convert("RGB"); K.append(round(parecido.nota_color(a, b)[0], 1)); N.append(round(parecido.nota(a, b)[0], 1)); Y.append(round(parecido.nota_vista(a, b)[0], 1))
                os.path.exists(os.path.join(T, "calibrado.json")) and shutil.copy(os.path.join(T, "calibrado.json"), S); inf["variantes"][n] = dict(color=round(float(np.mean(K)), 1), vista=round(float(np.mean(Y)), 1), fotos=K, parecido=round(float(np.mean(N)), 1)); print("NOTA", vid, n, inf["variantes"][n], flush=True)
            except Exception: traceback.print_exc()
            hito(n)
    except Exception: traceback.print_exc(); inf["error"] = traceback.format_exc()[-3000:]
    json.dump(inf, open(os.path.join(D, "informe.json"), "w"), ensure_ascii=False, indent=1, default=str); shutil.rmtree(os.path.join(D, "escena"), ignore_errors=True); f = os.path.join(R, vid + ".zip")
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        for r_, _, F_ in os.walk(D):
            for n in sorted(F_): z.write(os.path.join(r_, n), os.path.relpath(os.path.join(r_, n), D))
    k = os.path.join(R, vid + ".k"); open(k, "w").write(os.urandom(32).hex()); subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-in", f, "-out", os.path.join(salida, vid + ".cifrado"), "-pass", "file:" + k], check=True); subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", os.path.join(AQUI, "publica.pem"), "-in", k, "-out", os.path.join(salida, vid + ".clave")], check=True)
    print("RESULTADO", vid, {n: q["color"] for n, q in inf["variantes"].items()}, "vista", {n: q.get("vista") for n, q in inf["variantes"].items()}, "con error" if inf.get("error") or any(not q["fotos"] for q in inf["variantes"].values()) else "bien", flush=True)


if __name__ == "__main__": main(*sys.argv[1:6])
