# (24 dic) Una casa del banco, entera: muebles, escena y dibujo, para mirar qué falla en casas que el programa no ha visto. Las fotos de Apple y lo que sale de ellas NO se publican:
# el resultado se guarda cifrado (dibujos_publica.pem) y solo lo abre quien tiene la otra mitad de la clave.
#   python banco/dibujar.py <video_id> <fold> <carpeta_salida> <modelo> <blender>
import sys, os, json, time, math, traceback, shutil, subprocess, zipfile
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI); sys.path[:0] = [PROG, AQUI]


def vistas(e, cams, n=5):
    """dos vistas generales desde donde más muebles se ven, y n fotos variadas que enseñen muebles distintos"""
    import techos, techos_bajos
    B = e["medidas"]["caja"]; O = [o for o in e["objetos"] if o["tipo"] not in ("lampara_techo", "alfombra", "cuadro")]
    def fuera(p, b, m): c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = np.array(p) - [b["cx"], b["cy"]]; return abs(d @ [c, s]) > b["sx"] / 2 + m or abs(d @ [-s, c]) > b["sy"] / 2 + m
    P = [(x, y) for x in np.arange(B["x0"] + .3, B["x1"], .25) for y in np.arange(B["y0"] + .3, B["y1"], .25) if all(techos.dentro((x + dx, y + dy), B, 0.0) for dx in (-.25, 0, .25) for dy in (-.25, 0, .25)) and all(fuera((x, y), o["caja"], .15) or o["caja"]["z1"] < .5 for o in O)] or [((B["x0"] + B["x1"]) / 2, (B["y0"] + B["y1"]) / 2)]
    alto = lambda x, y: float(techos_bajos.alto_en(e, x, y)); P = [p for p in P if alto(*p) > 1.85] or [max(P, key=lambda p: alto(*p))]      # (25 dic) en una buhardilla, donde se cabe de pie: la cámara salía por encima del techo
    def mira(p, a):
        s = 0.0
        for o in O:
            b = o["caja"]; d = np.array([b["cx"], b["cy"]]) - p; r = float(np.hypot(*d)); da = abs(math.remainder(math.atan2(d[1], d[0]) - a, 2 * math.pi))
            if r > .7 and da < math.radians(44): s += min(1.5, b["sx"] + b["sy"]) * (b["z1"] - b["z0"] + .4) * (1 if da < math.radians(32) else .5) * min(1, r / 1.6)
        return s
    V = sorted(((mira(np.array(p), a), p, a) for p in P for a in np.arange(0, 2 * math.pi, math.pi / 8)), key=lambda q: -q[0]); _, p1, a1 = V[0]
    _, p2, a2 = max(((s + 1.2 * (1 - math.cos(math.remainder(a - a1, 2 * math.pi))) + .3 * math.hypot(p[0] - p1[0], p[1] - p1[1]), p, a) for s, p, a in V if abs(math.remainder(a - a1, 2 * math.pi)) > math.radians(80)), key=lambda q: q[0])
    G = [dict(desde=[float(p[0]), float(p[1]), min(1.6, alto(*p) - 0.2)], hacia=[float(p[0] + 2.4 * math.cos(a)), float(p[1] + 2.4 * math.sin(a)), 0.75], lente=16) for p, a in ((p1, a1), (p2, a2))]
    C = np.array([[o["caja"]["cx"], o["caja"]["cy"], (o["caja"]["z0"] + o["caja"]["z1"]) / 2] for o in O]) if O else np.zeros((1, 3)); M = []
    # (24 dic) solo fotos hechas desde dentro de lo dibujado: desde el pasillo solo se veía la espalda de la puerta, y con eso no se puede comparar nada
    den = np.array([techos.dentro(c.C, B, 0.12) and 0.25 < float(c.C[2]) < alto(float(c.C[0]), float(c.C[1])) - 0.08 for c in cams])      # (31 dic) ni con la cámara por encima del techo: es una foto mal colocada, y salía el cielo
    for c in cams: u, v, z = c.proyectar(C); M.append((z > .6) & (z < 6) & (u > .08 * c.w) & (u < .92 * c.w) & (v > .08 * c.h) & (v < .92 * c.h))
    M = np.array(M); nz = np.zeros(len(C)); I = []
    while len(I) < n:
        ga = (M / (1 + nz) ** 1.5).sum(1).astype(float); ga[~den] = ga[~den] * 0.02 if den.sum() >= n else ga[~den]
        for i in I: ga[max(0, i - len(cams) // 16):i + len(cams) // 16 + 1] = -1
        k = int(ga.argmax())
        if ga[k] < 0: break
        I.append(k); nz += M[k]
    return G, sorted(I)


def las_de_siempre(vid, cams, R=None):
    """(31 dic) en una casa que ya se midió, las mismas fotos: la elección dependía de los muebles encontrados y cambiaba de una ronda a otra, y con ella la nota (47333040, dos de cinco) → [cuáles] o None"""
    if R is None:
        try: R = json.load(open(os.path.join(AQUI, "fotos_fijas.json"), encoding="utf8"))["casas"]
        except Exception: return None
    N = {c.nombre: i for i, c in enumerate(cams)}; I = [N[n] for n in R.get(str(vid), []) if n in N]; return sorted(I) if len(I) >= 3 else None


def main(vid, fold, salida, modelo, blender):
    from nube import bajar, URL
    H = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "arkit", vid); os.makedirs(salida, exist_ok=True); D = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "dibujo", vid); shutil.rmtree(D, ignore_errors=True); os.makedirs(D); t0 = time.time(); inf = dict(video=vid); hitos = lambda n: (inf.setdefault("tiempos", []).append([n, round(time.time() - t0)]), print(vid, n, round(time.time() - t0), "s", flush=True))
    try:
        for f in (f"{vid}_3dod_annotation.json", "lowres_wide.traj"): bajar(f"{URL}/{fold}/{vid}/{f}", os.path.join(H, f))
        for z in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"):
            if not os.path.isdir(os.path.join(H, z)): bajar(f"{URL}/{fold}/{vid}/{z}.zip", os.path.join(H, z + ".zip")); zipfile.ZipFile(os.path.join(H, z + ".zip")).extractall(H); os.remove(os.path.join(H, z + ".zip"))
        from comun import CFG, Trabajo
        import desde_arkit, etapa_medidas, etapa_objetos, etapa_escena, escala_real, evaluar, geometria as g
        CFG.update(modelo_propio=modelo, cache_por_habitacion=True, revisor=True, blender=blender, **({"gdino_lado": int(os.environ["GDINO_LADO"])} if os.environ.get("GDINO_LADO") else {})); tid = f"arkit-{vid}"; hitos("bajada"); desde_arkit.main(H, tid); t = Trabajo(tid)
        etapa_medidas.ejecutar(t); etapa_objetos.ejecutar(t); hitos("muebles"); i = evaluar.ejecutar(tid, H); inf.update(nota=i.get("nota"), faltan=i.get("faltan"), sobran=i.get("sobran")); escala_real.corregir(t); [shutil.copy(t.ruta(f), os.path.join(D, f.replace("objetos.json", "objetos_det.json"))) for f in ("objetos.json", "estorbos.json", "medidas.json", "objetos_idx.npz", "nube.npz", "candidatos.json") if os.path.exists(t.ruta(f))]; os.path.isdir(t.ruta("recortes")) and shutil.copytree(t.ruta("recortes"), os.path.join(D, "recortes")); etapa_escena.ejecutar(t); hitos("escena")
        try:                                                                  # (24 dic) contra las medidas de Apple: ¿está?, ¿mira hacia donde mira?, ¿mide lo que mide?, ¿atraviesa algo?
            import repaso
            inf["repaso"] = repaso.ejecutar(t, H); print("REPASO", {k: v for k, v in inf["repaso"].items() if k not in ("fichas", "de_mas")}, flush=True)
        except Exception: traceback.print_exc()
        e = t.leer("escena.json"); cams = g.camaras(t); G, I = vistas(e, cams); I = las_de_siempre(vid, cams) or I; T = os.path.join(D, "escena"); os.makedirs(T); shutil.copy(t.ruta("escena.json"), T); shutil.copytree(t.ruta("texturas"), os.path.join(T, "texturas")); shutil.copy(t.ruta("camaras.json"), T); [os.symlink(os.path.abspath(t.ruta(f)), os.path.join(T, f)) for f in ("fotos", "fotos_luz") if os.path.isdir(t.ruta(f))]
        r = subprocess.run([blender, "-b", "-P", os.path.join(PROG, "constructor_blender.py"), "--", T, "solo_escena"], capture_output=True, text=True); open(os.path.join(D, "blender.log"), "w").write(r.stdout[-20000:] + r.stderr[-8000:]); hitos("escena 3D")
        C = json.load(open(t.ruta("camaras.json"))); F = [next(c for c in C if c["nombre"] == cams[k].nombre) for k in I]; json.dump(dict(salida=D, generales=G, fotos=F, muestras=24), open(os.path.join(D, "plan.json"), "w")); r = subprocess.run([blender, "-b", os.path.join(T, "escena.blend"), "-P", os.path.join(AQUI, "dibujar_blender.py"), "--", os.path.join(D, "plan.json")], capture_output=True, text=True); open(os.path.join(D, "blender.log"), "a").write(r.stdout[-6000:] + r.stderr[-6000:]); hitos("dibujos")
        try: inf["rotos"] = [l.strip()[9:230] for l in open(t.ruta("proceso.log"), errors="replace") if "PASO ROTO" in l or "Traceback" in l]      # (29 dic) que un fallo tragado no pase por casa floja
        except Exception: traceback.print_exc()
        try:                                                                  # (29 dic) ¿está cada cosa donde la vio la cámara? (en_su_sitio.py)
            import sitio
            c_, p_, n_ = sitio.rayos(cams); np.savez(os.path.join(D, "rayos.npz"), C=c_, P=p_, N=n_); subprocess.run([blender, "-b", os.path.join(T, "escena.blend"), "-P", os.path.join(AQUI, "en_su_sitio.py"), "--", os.path.join(D, "rayos.npz"), os.path.join(D, "sitio.json")], capture_output=True, text=True, timeout=1500); q_ = json.load(open(os.path.join(D, "sitio.json"))); inf["en_su_sitio"] = {k: q_[k] for k in ("bien", "tapado", "falta")}; os.remove(os.path.join(D, "rayos.npz")); hitos("en su sitio")
        except Exception: traceback.print_exc()
        from PIL import Image
        A = [Image.open(os.path.join(t.ruta("fotos"), c["nombre"])).convert("RGB") for c in F]; Z = [os.path.join(D, "dibujo_" + os.path.basename(c["nombre"])) for c in F]; h = 420 if A and A[0].height > A[0].width else 300; W = [int(a.width * h / a.height) for a in A]; S = Image.new("RGB", (sum(W) + 6 * len(W), 2 * h + 6), "white"); x = 0
        for a, z, w in zip(A, Z, W):
            S.paste(a.resize((w, h)), (x, 0)); os.path.exists(z) and S.paste(Image.open(z).convert("RGB").resize((w, h)), (x, h + 6)); x += w + 6
        S.save(os.path.join(D, "hoja.jpg"), quality=88)
        try:                                                                  # (24 dic) la nota del dibujo: cuánto se parece a la foto, trozo a trozo, y dónde no
            import parecido
            N = []; Q = []; K = []
            for a, z in zip(A, Z):
                if not os.path.exists(z): continue
                b = Image.open(z).convert("RGB"); n_, M_ = parecido.nota(a, b); N.append(round(n_, 1)); Q.append(parecido.pintar(a, b, M_)); K.append(round(parecido.nota_color(a, b)[0], 1))
            inf["parecido"] = round(float(np.mean(N)), 1); inf["parecido_fotos"] = N; inf["color"] = round(float(np.mean(K)), 1); inf["color_fotos"] = K; X = Image.new("RGB", (max(q.width for q in Q), sum(q.height + 6 for q in Q)), "white"); y = 0
            for q in Q: X.paste(q, (0, y)); y += q.height + 6
            X.save(os.path.join(D, "donde.jpg"), quality=85)
        except Exception: traceback.print_exc()
        for f in ("proceso.log", "objetos.json", "escena.json", "objetos_medio.json"): os.path.exists(t.ruta(f)) and shutil.copy(t.ruta(f), D)
    except Exception as e_:
        traceback.print_exc(); inf["error"] = traceback.format_exc()[-3000:]
        try: [shutil.copy(t.ruta(f), D) for f in ("proceso.log", "escena.json") if os.path.exists(t.ruta(f))]      # (26 dic) y si se cae, hasta dónde llegó
        except Exception: pass
    inf["minutos"] = round((time.time() - t0) / 60, 1); json.dump(inf, open(os.path.join(D, "informe.json"), "w"), ensure_ascii=False, indent=1, default=str); shutil.rmtree(os.path.join(D, "escena"), ignore_errors=True)
    f = os.path.join(D, "..", vid + ".zip"); zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED).close()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        for r_, _, F_ in os.walk(D):
            for n in sorted(F_): z.write(os.path.join(r_, n), os.path.relpath(os.path.join(r_, n), D))
    k = os.path.join(D, "..", vid + ".k"); open(k, "w").write(os.urandom(32).hex()); subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-in", f, "-out", os.path.join(salida, vid + ".cifrado"), "-pass", "file:" + k], check=True); subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", os.path.join(AQUI, "dibujos_publica.pem"), "-in", k, "-out", os.path.join(salida, vid + ".clave")], check=True)
    print("RESULTADO", vid, inf.get("nota"), inf["minutos"], "min", "con error" if inf.get("error") else "bien", flush=True)


if __name__ == "__main__": main(*sys.argv[1:6])
