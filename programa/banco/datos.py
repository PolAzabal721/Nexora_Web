# (24 dic) Todo lo que hace falta para mejorar el reconocimiento sin volver a bajar los vídeos ni a mirar las fotos: cámaras, recuadros del detector en cada foto, nube reducida, cajas candidatas con lo que se
# parecen a cada mueble, los muebles apuntados por Apple y las fotos en pequeño. Sale de las fotos de Apple, así que se guarda CIFRADO (dibujos_publica.pem): solo lo abre quien tiene la otra mitad de la clave.
#   python banco/datos.py <video_id> <fold> <carpeta_salida> <modelo>
import sys, os, io, json, time, math, traceback, subprocess, zipfile, pickle
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI); sys.path[:0] = [PROG, AQUI]


def cifrar(f, salida, vid):
    """f (archivo) → <salida>/<vid>.cifrado y .clave"""
    k = f + ".k"; open(k, "w").write(os.urandom(32).hex()); subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-in", f, "-out", os.path.join(salida, vid + ".cifrado"), "-pass", "file:" + k], check=True)
    subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", os.path.join(AQUI, "dibujos_publica.pem"), "-in", k, "-out", os.path.join(salida, vid + ".clave")], check=True); os.remove(k)


def huellas(sel, r, n=4, margenes=(0.15, 0.45)):
    """cada caja candidata recortada en sus n mejores fotos, con poco y con más alrededor → lo que ve el modelo en cada recorte, (cajas, n, márgenes, 768) en media precisión, y qué foto es"""
    import torch, revisor as rv, verificador as ve
    from PIL import Image
    V, K = r["V"], r["K"]; M = ve._siglip(); I, de = [], []; Q = -np.ones((len(K), n), int)
    for a in range(len(K)):
        q, _, _ = rv.recuadros(V, rv.bx(K[a])); ar = (q[:, 2:] - q[:, :2]).prod(1) / V.wh.prod(1); v = r["VIS"][a] * np.sqrt(np.minimum(ar, 0.45)) * (1 + 0.5 * np.minimum(1, r["me"][a])); E = []
        for f in np.argsort(-v):
            if v[f] <= 0 or len(E) == n: break
            if all(abs(f - e) > 3 for e in E): E.append(int(f))
        for j, f in enumerate(E):
            c = sel[f]; k = ve.giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k); p = ve.girar_caja(tuple(q[f]), c.w, c.h, k); H, W = im.shape[:2]; Q[a, j] = f
            for m_, g_ in enumerate(margenes):
                m = g_ * max(p[2] - p[0], p[3] - p[1]); x = [int(max(0, p[0] - m)), int(max(0, p[1] - m)), int(min(W, p[2] + m)), int(min(H, p[3] + m))]
                if min(x[2] - x[0], x[3] - x[1]) >= 16: I.append(Image.fromarray(im[x[1]:x[3], x[0]:x[2]].copy())); de.append((a, j, m_))
    S = np.zeros((len(K), n, len(margenes), 768), np.float16)
    for i in range(0, len(I), 16):
        with torch.no_grad(): z = M["sm"].vision_model(**{k: x for k, x in M["sp"](images=I[i:i + 16], return_tensors="pt").to(M["sdev"]).items()}).pooler_output
        for (a, j, m_), e in zip(de[i:i + 16], (z / z.norm(dim=-1, keepdim=True)).float().cpu().numpy()): S[a, j, m_] = e
    return S, Q


def empaquetar(t, gt, prog, f, puntos=120000, lado=512, calidad=62):
    """t: el trabajo ya hecho (medidas y muebles); gt, prog: las cajas de Apple y las del programa → el zip f"""
    import geometria as g, revisor as rv, levantar as lv, escala_real
    from comun import CFG
    from PIL import Image
    cams = g.camaras(t); med = t.leer("medidas.json"); todas = cams[::max(1, round(len(cams) / int(CFG.get("revisor_fotos", 180))))]; cj = np.load(t.ruta("nube.npz")); X, C, N = cj["xyz"], cj["rgb"], cj["n"] if "n" in cj.files else None
    rec = rv.recuadros_de(t, todas); objs = [{k: v for k, v in o.items() if k != "idx"} for o in t.leer("objetos_antes.json", None) or t.leer("objetos.json")]; Xs = X[::max(1, len(X) // 150000)].astype(float)
    ex = {}
    esc_, du_, _ = escala_real.estimar(objs, [c.C[2] for c in cams], med["alto"]); print(f"escala × {esc_:.3f} ± {du_:.1%}", flush=True)
    for k_, f_ in (("rec_v", lambda: rv.recuadros_de(t, todas, volteada=True)), ("lev", lambda: lv.levantar(todas, rec, esc_, int(CFG.get("levantar_fotos", 60))))):      # (24 dic) la foto en un espejo, y cada recuadro levantado a su caja 3D (BoxerNet)
        t1 = time.time()
        try: ex[k_] = f_()
        except Exception: traceback.print_exc(); ex[k_] = None
        print(k_, round(time.time() - t1), "s", flush=True)
    CFG.update(revisor_votar=True, revisor_teles=True)
    r = rv.candidatas(rv.Vistas(todas), rec, Xs, med["caja"], objs, lev=(ex.get("lev") or [None])[0]); print("cajas", {q: sum(o["de"] == q for o in r["K"]) for q in "PUVB"}, flush=True); ex["escala"] = (esc_, du_); emb, fot = huellas(todas, r); i = np.random.default_rng(0).permutation(len(X))[:puntos]
    d = dict(V={k: getattr(r["V"], k) for k in rv.Vistas.CAMPOS}, nombres=[c.nombre for c in todas], rec=rec, med=med, X=X[i].astype(np.float32), rgb=C[i].astype(np.uint8), n=None if N is None else (N[i] * 127).round().astype(np.int8), objetos=objs, gt=gt, prog=prog,
             K=[{a: b for a, b in o.items() if a != "obj"} for o in r["K"]], emb=emb, emb_foto=fot, **ex, **{k: r[k] for k in ("gr", "G", "O", "I", "F", "VIS", "me", "ll", "ss", "ff", "Q")})
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("datos.pkl", pickle.dumps(d))
        for n_, c in enumerate(todas):
            D = c.profundidad()                                               # (24 dic) y a qué distancia está cada cosa, en milímetros de verdad según las cámaras
            if D is not None: b = io.BytesIO(); Image.fromarray(np.clip(D * float(c.d.get("escala", 1.0)) * 1000, 0, 65535).astype(np.uint16)).save(b, "PNG"); z.writestr(zipfile.ZipInfo(f"{n_:03d}.png"), b.getvalue(), zipfile.ZIP_STORED)
            c.libre(); im = Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB"); im.thumbnail((lado, lado), Image.LANCZOS); b = io.BytesIO(); im.save(b, "JPEG", quality=calidad); z.writestr(zipfile.ZipInfo(f"{n_:03d}.jpg"), b.getvalue(), zipfile.ZIP_STORED)
    return len(r["K"])


def main(vid, fold, salida, modelo):
    from nube import bajar, URL
    H = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "arkit", vid); os.makedirs(salida, exist_ok=True); t0 = time.time(); inf = dict(video=vid)
    try:
        for f in (f"{vid}_3dod_annotation.json", "lowres_wide.traj"): bajar(f"{URL}/{fold}/{vid}/{f}", os.path.join(H, f))
        for z in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"):
            if not os.path.isdir(os.path.join(H, z)): bajar(f"{URL}/{fold}/{vid}/{z}.zip", os.path.join(H, z + ".zip")); zipfile.ZipFile(os.path.join(H, z + ".zip")).extractall(H); os.remove(os.path.join(H, z + ".zip"))
        from comun import CFG, Trabajo
        import desde_arkit, etapa_medidas, etapa_objetos, evaluar
        CFG.update(recortes=False, modelo_propio=modelo, cache_por_habitacion=True, detector="propio", revisor=False); tid = f"arkit-{vid}"; desde_arkit.main(H, tid); t = Trabajo(tid); inf["bajada"] = round((time.time() - t0) / 60, 1)
        etapa_medidas.ejecutar(t); etapa_objetos.ejecutar(t); i = evaluar.ejecutar(tid, H); inf.update(nota=i.get("nota"), muebles=round((time.time() - t0) / 60, 1)); f = os.path.join(H, vid + ".zip")
        inf["cajas"] = empaquetar(t, i.get("cajas_apple"), i.get("cajas_programa"), f); inf["MB"] = round(os.path.getsize(f) / 1e6, 1); cifrar(f, salida, vid)
    except Exception as e_: traceback.print_exc(); inf["error"] = traceback.format_exc()[-2500:]
    inf["minutos"] = round((time.time() - t0) / 60, 1); json.dump(inf, open(os.path.join(salida, vid + ".json"), "w"), default=str); print("RESULTADO", json.dumps(inf, default=str), flush=True)


if __name__ == "__main__": main(*sys.argv[1:5])
