"""(24 dic, plan de casas) El repaso de una casa dibujada contra las medidas de Apple, sin mirarla a ojo: de cada mueble, ¿está?, ¿mira hacia donde mira?, ¿mide lo que mide de alto y de planta?; y cuántas cosas atraviesan a otra.
La dirección sale del eje 0 de la caja de Apple, que apunta hacia delante del mueble (en 29 sofás, lo alto queda detrás en el 83 %).
    python banco/repaso.py <trabajo> <carpeta de la casa>"""
import json, math, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(AQUI)
for q in (PROG, AQUI):
    if q not in sys.path: sys.path.insert(0, q)
import evaluar as ev

CON_FRENTE = {"sofa", "chair", "cabinet", "bed", "shelf", "refrigerator", "oven", "washer", "dishwasher", "stove", "tv_monitor"}


def frente(o):
    """hacia dónde mira un mueble de la escena (vector en planta), o None si no tiene delante"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); t = o["tipo"]
    if t in ("sofa", "sillon"): r = 1 if o.get("respaldo", 1) > 0 else -1; return np.array([s, -c]) * r
    if t == "silla": return np.array([s, -c])                                 # el respaldo va en +y
    if t in ("mesa", "mesita"): return None
    f = o.get("frente"); return {"y0": np.array([s, -c]), "y1": np.array([-s, c]), "x0": np.array([-c, -s]), "x1": np.array([c, s])}.get(f)


def angulo(a, b): return math.degrees(math.acos(float(np.clip(np.dot(a, b) / max(1e-9, np.linalg.norm(a) * np.linalg.norm(b)), -1, 1))))


def comparar(gt, objs, cosas=()):
    """gt: [dict(tipo, caja, frente)] de Apple; objs: los muebles de la escena → lista de fichas, una por mueble de Apple, y los que sobran"""
    L = [o for o in objs if o["tipo"] not in ev.NO_PUNTUAN]; P = []
    for i, g in enumerate(gt):
        for j, o in enumerate(L):
            if o["tipo"] not in ev.EQUIV.get(g["tipo"], set()): continue
            a, b = g["caja"], o["caja"]; h = min(a["z1"], b["z1"]) - max(a["z0"], b["z0"])
            if h < 0.3 * min(a["z1"] - a["z0"], b["z1"] - b["z0"]): continue
            v = ev.iou_planta(ev.rect(a), ev.rect(b)); d = math.hypot(a["cx"] - b["cx"], a["cy"] - b["cy"])
            if v > 0.1 or d < 0.35: P.append((v - 0.2 * d, i, j, v))
    ug, uo, F = {}, set(), []
    for _, i, j, v in sorted(P, reverse=True):
        if i in ug or j in uo: continue
        ug[i] = (j, v); uo.add(j)
    for i, g in enumerate(gt):
        a = g["caja"]; d = dict(tipo=g["tipo"], apple=[round(float(a[k]), 2) for k in ("sx", "sy", "z0", "z1")])
        if i in ug:
            o = L[ug[i][0]]; b = o["caja"]; k = abs(math.remainder(b["yaw"] - a["yaw"], math.pi)) > math.pi / 4; sx, sy = (b["sy"], b["sx"]) if k else (b["sx"], b["sy"]); d.update(es=o["tipo"], id=o["id"], pisan=round(float(ug[i][1]), 2), mide=[round(float(q), 2) for q in (sx, sy, b["z0"], b["z1"])], alto=round(float(b["z1"] - a["z1"]), 2), bajo=round(float(b["z0"] - a["z0"]), 2), planta=round(math.log(max(0.05, sx) * max(0.05, sy) / max(0.0025, a["sx"] * a["sy"])), 2))
            f = frente(o)
            if f is not None and g.get("frente") is not None and g["tipo"] in CON_FRENTE: d["giro"] = round(angulo(f, g["frente"]))
        F.append(d)
    return F, [dict(tipo=o["tipo"], id=o["id"], mide=[round(float(o["caja"][k]), 2) for k in ("sx", "sy", "z0", "z1")]) for j, o in enumerate(L) if j not in uo]


def resumen(F, sobran, choques):
    c = [f for f in F if "es" in f]; g = [f for f in c if "giro" in f]; n = max(1, len(c)); return dict(apple=len(F), puestos=len(c), sobran=len(sobran), mira_bien=round(100 * sum(f["giro"] <= 45 for f in g) / max(1, len(g))), con_frente=len(g), alto_bien=round(100 * sum(abs(f["alto"]) <= 0.10 for f in c) / n), planta_bien=round(100 * sum(abs(f["planta"]) <= 0.35 for f in c) / n), choques=choques)


def con_frentes(ann, s, R, tr):
    """las cajas de Apple en el mundo del programa, con hacia dónde mira cada una"""
    G = []
    for d in ann:
        L = ev.cajas_apple([d], s, R, tr)
        if not L: continue
        ob = d.get("segments", {}).get("obbAligned") or d.get("segments", {}).get("obb") or d; e = (R.T @ np.array(ob["normalizedAxes"], float).reshape(3, 3)[0])[:2]; G.append(dict(L[0], frente=[float(e[0]), float(e[1])] if np.hypot(*e) > 0.5 else None))
    return G


def ejecutar(t, dir_banco):
    """t: el trabajo ya dibujado (escena.json); dir_banco: la carpeta con las medidas de Apple → dict con el resumen y las fichas"""
    import choques as ch
    vid = os.path.basename(os.path.normpath(dir_banco)); ann = json.load(open(os.path.join(dir_banco, f"{vid}_3dod_annotation.json")))["data"]; _, _, s, R, tr = ev.alinear(t, os.path.join(dir_banco, "lowres_wide.traj")); G = con_frentes(ann, s, R, tr); e = t.leer("escena.json"); X = np.load(t.ruta("nube.npz"))["xyz"].astype(float); V = []
    for g in G:                                                               # lo que el vídeo casi no enseña no cuenta (como en evaluar.py)
        b = g["caja"]; pg = ev.rect(b); lo, hi = pg.min(0), pg.max(0); Q = np.stack(np.meshgrid(np.arange(lo[0], hi[0], 0.1) + 0.05, np.arange(lo[1], hi[1], 0.1) + 0.05), -1).reshape(-1, 2); Q = Q[ev.dentro(Q, pg) | ev.dentro(Q, pg[::-1])]; m = (X[:, 2] > b["z0"] - 0.05) & (X[:, 2] < b["z1"] + 0.1) & (X[:, 0] > lo[0]) & (X[:, 0] < hi[0]) & (X[:, 1] > lo[1]) & (X[:, 1] < hi[1]); oc = set(map(tuple, np.floor(X[m][:, :2] / 0.1).astype(int)))
        if not len(Q) or np.mean([tuple(np.floor(q / 0.1).astype(int)) in oc for q in Q]) >= 0.25: V.append(g)
    F, so = comparar(V, e["objetos"]); C = [o for o in e["objetos"] if o["tipo"] not in ch.NO] + [q for q in e.get("cosas") or [] if q.get("de") == "suelo"]; n = 0
    for i, a in enumerate(C):
        for b in C[i + 1:]: n += not ch._no_cuenta(a, b) and ch.choque(ch.volumenes(a), ch.volumenes(b))[0] > 0.03
    return dict(resumen(F, so, n), fichas=F, de_mas=so)


if __name__ == "__main__":
    from comun import Trabajo
    r = ejecutar(Trabajo(sys.argv[1]), sys.argv[2]); print({k: v for k, v in r.items() if k not in ("fichas", "de_mas")})
    for f in r["fichas"]: print("  ", f["tipo"], "falta" if "es" not in f else f"{f['es']} {f['id']}: se pisan {f['pisan']:.2f}, Apple {f['apple']}, mide {f['mide']}" + (f", girado {f['giro']}°" if f.get("giro", 0) > 45 else "") + (f", alto {f['alto']:+.2f}" if abs(f["alto"]) > 0.1 else ""))
    print("   de más:", r["de_mas"])
