# Compara lo que ha medido y reconocido el programa en un vídeo de ARKitScenes con los muebles medidos a mano por Apple.
#   python banco/evaluar.py <id_trabajo> <carpeta_de_la_habitación_del_banco>
# Alinea las dos cosas con la posición del móvil en cada fotograma (trayectoria de ARKit vs cámaras de COLMAP).
import sys, os, json, math, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comun import Trabajo

# tipo de Apple -> tipos nuestros que cuentan como acierto
EQUIV = {"sofa": {"sofa", "sillon"}, "chair": {"silla", "sillon"}, "stool": {"silla"}, "table": {"mesa", "mesita"},
         "bed": {"cama"}, "cabinet": {"mueble_bajo", "armario"}, "build_in_cabinet": {"armario", "mueble_bajo"}, "shelf": {"estanteria", "armario"}, "tv_monitor": {"tele"},
         "refrigerator": {"electrodomestico", "armario"}, "stove": {"electrodomestico", "mueble_bajo"},
         "oven": {"electrodomestico", "mueble_bajo"}, "washer": {"electrodomestico"}, "dishwasher": {"electrodomestico", "mueble_bajo"}}
NO_CUENTA = {"sink", "toilet", "bathtub", "fireplace"}   # no son muebles que el programa tenga que construir (de momento)


def rodrigues(a):
    th = np.linalg.norm(a)
    if th < 1e-9: return np.eye(3)
    k = a / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def leer_traj(ruta):
    T, C = [], []
    for l in open(ruta):
        v = [float(x) for x in l.split()]
        if len(v) != 7: continue
        R = rodrigues(np.array(v[1:4])); t = np.array(v[4:7])
        T.append(v[0]); C.append(-R.T @ t)
    return np.array(T), np.array(C)


def umeyama(A, B):
    """s, R, t con B ≈ s R A + t"""
    ma, mb = A.mean(0), B.mean(0); a, b = A - ma, B - mb
    U, S, Vt = np.linalg.svd(b.T @ a / len(A)); D = np.eye(3)
    if np.linalg.det(U @ Vt) < 0: D[2, 2] = -1
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / ((a ** 2).sum() / len(A)); t = mb - s * R @ ma
    return s, R, t


def alinear(t, traj):
    cams = {c["nombre"]: np.array(c["C"]) for c in t.leer("camaras.json")}
    tiempos = {}
    for f in glob.glob(t.ruta("tiempos_v*.json")): tiempos.update(json.load(open(f)))
    nombres = [n for n in cams if n in tiempos]
    if len(nombres) < 10: raise RuntimeError("pocas cámaras con tiempo")
    TT, CC = leer_traj(traj)
    A = np.array([cams[n] for n in nombres]); tv = np.array([tiempos[n] for n in nombres])
    mejor = None
    for off in np.arange(-1.5, 1.5001, 0.05):
        tq = TT[0] + tv + off
        if tq.max() > TT[-1]: continue
        B = np.stack([np.interp(tq, TT, CC[:, k]) for k in range(3)], 1)
        s, R, tr = umeyama(A, B); res = np.sqrt(((s * (R @ A.T).T + tr - B) ** 2).sum(1)).mean()
        if mejor is None or res < mejor[0]: mejor = (res, off, s, R, tr)
    return mejor


def caja_planta(cen, ejes, lados, s, R, tr):
    """caja de Apple (su mundo) -> nuestro mundo (metros, z arriba): esquinas y de ahí planta + alturas"""
    esq = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                esq.append(cen + ejes.T @ (np.array([sx, sy, sz]) * lados / 2))
    esq = np.array(esq); nuestro = (R.T @ (esq - tr).T).T / s
    return nuestro


def rect(b):
    c, s_ = math.cos(b["yaw"]), math.sin(b["yaw"]); out = []
    for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        out.append((b["cx"] + a * b["sx"] / 2 * c - d * b["sy"] / 2 * s_, b["cy"] + a * b["sx"] / 2 * s_ + d * b["sy"] / 2 * c))
    return np.array(out)


def dentro(P, poly):
    ok = np.ones(len(P), bool)
    for i in range(4):
        a, b = poly[i], poly[(i + 1) % 4]
        ok &= ((b[0] - a[0]) * (P[:, 1] - a[1]) - (b[1] - a[1]) * (P[:, 0] - a[0])) >= 0
    return ok


def iou_planta(pa, pb):
    pts = np.vstack([pa, pb]); lo, hi = pts.min(0), pts.max(0)
    g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], 0.02), np.arange(lo[1], hi[1], 0.02)), -1).reshape(-1, 2)
    # los polígonos pueden venir en cualquier sentido: probar los dos
    da = dentro(g, pa) | dentro(g, pa[::-1]); db = dentro(g, pb) | dentro(g, pb[::-1])
    u = (da | db).sum()
    return (da & db).sum() / u if u else 0.0


def cajas_apple(ann, s, R, tr):
    """muebles medidos por Apple -> [{tipo, caja}] en nuestro mundo (los tipos que no cuentan se quitan)"""
    gt = []
    for d in ann:
        lab = d["label"]
        if lab in NO_CUENTA: continue
        sg = d.get("segments", {}); ob = sg.get("obbAligned") or sg.get("obb") or d
        cen = np.array(ob["centroid"]); lados = np.array(ob["axesLengths"]); ejes = np.array(ob["normalizedAxes"]).reshape(3, 3)
        E = caja_planta(cen, ejes, lados, s, R, tr)
        # planta: rectángulo mínimo de las esquinas en xy (las cajas de Apple son verticales)
        xy = E[:, :2]; m = xy.mean(0); w, V = np.linalg.eigh(np.cov((xy - m).T)); yaw = math.atan2(V[1, 1], V[0, 1])
        c_, s_ = math.cos(yaw), math.sin(yaw); loc = (xy - m) @ np.array([[c_, -s_], [s_, c_]])
        lo, hi = loc.min(0), loc.max(0); cc = m + np.array([[c_, -s_], [s_, c_]]) @ ((lo + hi) / 2)
        gt.append(dict(tipo=lab, caja=dict(cx=cc[0], cy=cc[1], sx=hi[0] - lo[0], sy=hi[1] - lo[1], yaw=yaw, z0=E[:, 2].min(), z1=E[:, 2].max())))
    return gt


NO_PUNTUAN = {"cortina", "alfombra", "lampara_techo", "lampara_pie", "radiador", "planta", "cuadro", "escalera", "puerta", "otro", "inodoro", "lavabo", "banera", "descartar"}


def ejecutar(tid, dir_banco):
    t = Trabajo(tid); vid = os.path.basename(os.path.normpath(dir_banco))
    ann = json.load(open(os.path.join(dir_banco, f"{vid}_3dod_annotation.json")))["data"]
    res, off, s, R, tr = alinear(t, os.path.join(dir_banco, "lowres_wide.traj"))
    gt = cajas_apple(ann, s, R, tr)
    # Muebles de Apple que el vídeo casi no enseña: si en su planta (rejilla de 10 cm) hay puntos de la nube en menos del 25 %
    # de las casillas, el programa no puede medirlos (dormitorio 42898714: la cama apenas sale en el vídeo, solo el borde de los
    # pies, y la casa sacaba 0). No cuentan ni a favor ni en contra; se apuntan aparte en «apple_no_visto».
    no_visto = []
    try:
        Xn = np.load(t.ruta("nube.npz"))["xyz"].astype(np.float64)
        quedan = []
        for g in gt:
            c = g["caja"]; pg = rect(c); lo, hi = pg.min(0), pg.max(0)
            G = np.stack(np.meshgrid(np.arange(lo[0], hi[0], 0.1) + 0.05, np.arange(lo[1], hi[1], 0.1) + 0.05), -1).reshape(-1, 2)
            G = G[dentro(G, pg) | dentro(G, pg[::-1])]
            sel = (Xn[:, 2] > c["z0"] - 0.05) & (Xn[:, 2] < c["z1"] + 0.1) & (Xn[:, 0] > lo[0]) & (Xn[:, 0] < hi[0]) & (Xn[:, 1] > lo[1]) & (Xn[:, 1] < hi[1])
            ocup = set(map(tuple, np.floor(Xn[sel][:, :2] / 0.1).astype(int)))
            cub = np.mean([tuple(np.floor(q / 0.1).astype(int)) in ocup for q in G]) if len(G) else 1.0
            (quedan if cub >= 0.25 else no_visto).append(g)
        if no_visto: gt = quedan
    except Exception as e_:
        print("sin comprobar lo visto:", e_)
    nos = [o for o in (t.leer("objetos.json") or []) if o["tipo"] not in ("descartar",)]
    pares = []
    for i, g in enumerate(gt):
        for j, o in enumerate(nos):
            if o["tipo"] in ("inodoro", "lavabo", "banera"): continue   # Apple no los puntúa aquí: un lavabo encastrado no puede quitarle la pareja a su mueble (igual que en diciembre, cuando no existían)
            # (9 dic 19:05) también tienen que coincidir en ALTURA: si no, el armario colgado de la cocina se emparejaba con el
            # mueble de abajo (están uno encima del otro en planta) y los dos salían mal
            gz, oz = g["caja"], o["caja"]; solape = min(gz["z1"], oz["z1"]) - max(gz["z0"], oz["z0"])
            if solape < 0.3 * min(gz["z1"] - gz["z0"], oz["z1"] - oz["z0"]): continue
            v = iou_planta(rect(g["caja"]), rect(o["caja"]))
            d = math.hypot(g["caja"]["cx"] - o["caja"]["cx"], g["caja"]["cy"] - o["caja"]["cy"])
            if v > 0.1 or d < 0.35: pares.append((v - 0.2 * d, i, j, v))
    pares.sort(reverse=True); usados_g, usados_n, emparejados = set(), set(), []
    for sc, i, j, v in pares:
        if i in usados_g or j in usados_n: continue
        usados_g.add(i); usados_n.add(j); g, o = gt[i], nos[j]
        lg = sorted([g["caja"]["sx"], g["caja"]["sy"]]); ln = sorted([o["caja"]["sx"], o["caja"]["sy"]])
        emparejados.append(dict(apple=g["tipo"], programa=o["tipo"], tipo_bien=o["tipo"] in EQUIV.get(g["tipo"], set()), iou=round(v, 2),
                                err_largo_cm=round(100 * (ln[1] - lg[1])), err_fondo_cm=round(100 * (ln[0] - lg[0])),
                                err_alto_cm=round(100 * ((o["caja"]["z1"] - o["caja"]["z0"]) - (g["caja"]["z1"] - g["caja"]["z0"]))),
                                err_sitio_cm=round(100 * math.hypot(g["caja"]["cx"] - o["caja"]["cx"], g["caja"]["cy"] - o["caja"]["cy"]))))
    # Una fila de muebles de cocina o un armario empotrado: Apple etiqueta cada módulo por separado y el programa la ve
    # como un solo mueble largo. Un módulo de Apple cuenta como encontrado si queda dentro (≥50 %) de un mueble del
    # programa de tipo compatible.
    for i, g in enumerate(gt):
        if i in usados_g or g["tipo"] not in ("cabinet", "build_in_cabinet", "dishwasher", "oven", "stove", "washer", "shelf"): continue
        pg = rect(g["caja"])
        for j, o in enumerate(nos):
            if o["tipo"] not in EQUIV.get(g["tipo"], set()): continue
            pts = np.vstack([pg]); lo, hi = pts.min(0), pts.max(0)
            gg = np.stack(np.meshgrid(np.arange(lo[0], hi[0], 0.02), np.arange(lo[1], hi[1], 0.02)), -1).reshape(-1, 2)
            if not len(gg): continue
            dg = dentro(gg, pg) | dentro(gg, pg[::-1]); po = rect(o["caja"]); do = dentro(gg, po) | dentro(gg, po[::-1])
            if dg.sum() and (dg & do).sum() / dg.sum() >= 0.5:
                usados_g.add(i); usados_n.add(j)
                emparejados.append(dict(apple=g["tipo"], programa=o["tipo"], tipo_bien=True, iou=None, modulo_de_fila=True,
                                        err_largo_cm=0, err_fondo_cm=0, err_alto_cm=round(100 * ((o["caja"]["z1"] - o["caja"]["z0"]) - (g["caja"]["z1"] - g["caja"]["z0"]))),
                                        err_sitio_cm=0))
                break
    faltan = [gt[i]["tipo"] for i in range(len(gt)) if i not in usados_g]
    # cosas reales que Apple no etiqueta (cortinas, alfombras, lámparas, radiadores, plantas…): no cuentan como inventadas
    SIN_ETIQUETA_APPLE = {"cortina", "alfombra", "lampara_techo", "lampara_pie", "radiador", "planta", "cuadro", "escalera", "puerta", "otro", "inodoro", "lavabo", "banera"}   # (los del baño los etiqueta, pero no puntúan: NO_CUENTA)
    sobran = [nos[j]["tipo"] for j in range(len(nos)) if j not in usados_n and nos[j]["tipo"] not in SIN_ETIQUETA_APPLE]
    bien = sum(e["tipo_bien"] for e in emparejados)
    # diagnóstico (no cambia la nota): muebles de Apple cuyo centro queda FUERA de la habitación que ha medido el programa
    # (paredes puestas demasiado dentro o salón abierto a otra zona): sus puntos se tiran antes de buscar muebles
    B = (t.leer("medidas.json") or {}).get("caja") or {}
    fuera_hab = [g["tipo"] for g in gt if B and (g["caja"]["cx"] < B["x0"] - 0.1 or g["caja"]["cx"] > B["x1"] + 0.1
                                                  or g["caja"]["cy"] < B["y0"] - 0.1 or g["caja"]["cy"] > B["y1"] + 0.1)]
    propios = [e for e in emparejados if not e.get("modulo_de_fila")]
    med = lambda k: round(float(np.median([abs(e[k]) for e in propios])), 1) if propios else None
    informe = dict(video=vid, alineado_cm=round(100 * res, 1), desfase_s=round(off, 2),
                   escala_real=round(float(s), 3),   # 1.0 = el programa acertó el tamaño de la habitación (supone techo de 2,50 m)
                   muebles_apple=len(gt), apple_fuera_hab=fuera_hab, apple_no_visto=[g["tipo"] for g in no_visto], habitacion={k: round(float(v), 2) for k, v in B.items()}, encontrados=len(emparejados), tipo_correcto=bien, sobran=sobran, faltan=faltan,
                   error_mediano_cm=dict(largo=med("err_largo_cm"), fondo=med("err_fondo_cm"), alto=med("err_alto_cm"), sitio=med("err_sitio_cm")),
                   nota=round(100 * bien / max(1, len(gt)) * (len(emparejados) / max(1, len(emparejados) + len(sobran))) ** 0.5, 1),
                   muebles=emparejados,
                   # para depurar: las cajas de Apple y las del programa en el mismo sistema (metros, z arriba)
                   cajas_apple=[dict(tipo=g["tipo"], encontrado=i in usados_g, **{k: round(float(v), 3) for k, v in g["caja"].items()}) for i, g in enumerate(gt)],
                   cajas_programa=[dict(id=o.get("id"), tipo=o["tipo"], emparejado=j in usados_n, confianza=round(float(o.get("confianza") or 0), 3), detecciones=int(o.get("detecciones") or 0), n_vistas=int(o.get("n_vistas") or 0), fuentes=o.get("fuentes"), votos=o.get("votos_tipo"), mirada=o.get("mirada"), sin_puntos=bool(o.get("sin_puntos")), **{k: round(float(v), 3) for k, v in o["caja"].items()}) for j, o in enumerate(nos)])
    if not gt:   # (9 dic) Apple no tiene ningún mueble que cuente y se vea (dormitorio 42898728: la cama no sale en el vídeo):
        informe.pop("nota"); informe["sin_nota"] = "ningún mueble de Apple visible"   # la casa no puntúa (ni 0 ni 100)
    t.escribir("banco_informe.json", informe)
    return informe


if __name__ == "__main__":
    r = ejecutar(sys.argv[1], sys.argv[2]); r2 = dict(r); r2.pop("muebles")
    print(json.dumps(r2, ensure_ascii=False))
