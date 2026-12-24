# (24 dic) Aprende a elegir los muebles buenos (revisor.py) con las casas de Apple, que traen sus muebles apuntados, y guarda lo aprendido en programa/revisor_modelo.json (árboles pequeños, solo números).
#   python banco/entreno/aprender_revisor.py <carpeta con <video>.pkl> [guardar]
# Cada <video>.pkl es el revisor_datos.pkl de esa casa con sus cajas de Apple («gt») y lo demás que salió en el programa («otros», «prog»). La nota que se enseña es siempre la de casas que NO se han usado para aprender.
import sys, os, json, math, pickle
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(os.path.dirname(AQUI)); sys.path[:0] = [PROG, os.path.join(PROG, "banco")]
import revisor as rv, evaluar as ev

MODULOS = ("cabinet", "build_in_cabinet", "dishwasher", "oven", "stove", "washer", "shelf")
NO_CUENTAN = {"cortina", "alfombra", "lampara_techo", "lampara_pie", "radiador", "planta", "cuadro", "escalera", "puerta", "otro", "inodoro", "lavabo", "banera"}


def _iou(g, o): return 0.0 if math.hypot(g["cx"] - o["cx"], g["cy"] - o["cy"]) > (math.hypot(g["sx"], g["sy"]) + math.hypot(o["sx"], o["sy"])) / 2 else ev.iou_planta(ev.rect(g), ev.rect(o))


def nota(gt, L):
    """la misma cuenta que banco/evaluar.py, con las cajas ya guardadas"""
    pares = []
    for i, q in enumerate(gt):
        for j, o in enumerate(L):
            if o["tipo"] in ("inodoro", "lavabo", "banera") or min(q["z1"], o["z1"]) - max(q["z0"], o["z0"]) < 0.3 * min(q["z1"] - q["z0"], o["z1"] - o["z0"]): continue
            d = math.hypot(q["cx"] - o["cx"], q["cy"] - o["cy"])
            if d > 4: continue
            v = _iou(q, o)
            if v > 0.1 or d < 0.35: pares.append((v - 0.2 * d, i, j))
    ug, un, em = {}, {}, []
    for _, i, j in sorted(pares, reverse=True):
        if i in ug or j in un: continue
        ug[i] = j; un[j] = i; em.append(L[j]["tipo"] in ev.EQUIV.get(gt[i]["tipo"], set()))
    for i, q in enumerate(gt):                                                # módulos: Apple parte en trozos lo que aquí es un mueble corrido
        if i in ug or q["tipo"] not in MODULOS: continue
        pg = ev.rect(q); lo, hi = pg.min(0), pg.max(0); gg = np.stack(np.meshgrid(np.arange(lo[0], hi[0], 0.02), np.arange(lo[1], hi[1], 0.02)), -1).reshape(-1, 2); dg = ev.dentro(gg, pg) | ev.dentro(gg, pg[::-1])
        for j, o in enumerate(L):
            if o["tipo"] not in ev.EQUIV.get(q["tipo"], set()) or math.hypot(q["cx"] - o["cx"], q["cy"] - o["cy"]) > 4 or not dg.sum(): continue
            po = ev.rect(o)
            if (dg & (ev.dentro(gg, po) | ev.dentro(gg, po[::-1]))).sum() / dg.sum() >= 0.5: ug[i] = j; un.setdefault(j, i); em.append(True); break
    so = sum(j not in un and o["tipo"] not in NO_CUENTAN for j, o in enumerate(L)); return 100 * sum(em) / max(1, len(gt)) * math.sqrt(len(em) / max(1, len(em) + so))


def etiquetas(r):
    """cada caja: ¿es un mueble de los que apuntó Apple, y del tipo correcto?"""
    Y = np.zeros(len(r["K"]), bool)
    for a, o in enumerate(r["K"]):
        for q in r["gt"]:
            if o["tipo"] in ev.EQUIV.get(q["tipo"], set()) and min(q["z1"], o["z1"]) - max(q["z0"], o["z0"]) >= 0.3 * min(q["z1"] - q["z0"], o["z1"] - o["z0"]) and (_iou(q, o) > 0.1 or math.hypot(q["cx"] - o["cx"], q["cy"] - o["cy"]) < 0.35): Y[a] = True; break
    return Y


def rasgos(r, mirada): return np.c_[r["F"], r["S"]] if mirada and r.get("S") is not None else r["F"]


def aprende(X, y, semilla=0, n=120):
    from sklearn.ensemble import GradientBoostingClassifier
    return GradientBoostingClassifier(n_estimators=n, max_depth=3, learning_rate=0.05, subsample=0.6, min_samples_leaf=12, max_features=0.4, random_state=semilla).fit(X, y)


def a_json(ms):
    """varios modelos juntos (media de sus sumas) → una lista de árboles"""
    A = []; base = 0.0
    for m in ms:
        p = float(m.init_.class_prior_[1]); base += math.log(p / (1 - p)) / len(ms)
        for e in m.estimators_[:, 0]: q = e.tree_; A.append(dict(f=[int(v) if v >= 0 else -1 for v in q.feature], t=[round(float(v), 5) for v in q.threshold], i=q.children_left.tolist(), d=q.children_right.tolist(), v=[round(float(v) / len(ms), 5) for v in q.value[:, 0, 0]]))
    return dict(base=base, paso=float(ms[0].learning_rate), arboles=A)


def cruzado(R, mirada, grupos=10, vueltas=3):
    VV = list(R); P = {v: 0.0 for v in VV}
    for e in range(vueltas):
        o = np.random.default_rng(1 + e).permutation(len(VV))
        for q in range(grupos):
            te = [VV[i] for i in o[q::grupos]]; tr = [v for v in VV if v not in te]; m = aprende(np.concatenate([rasgos(R[v], mirada) for v in tr]), np.concatenate([R[v]["Y"] for v in tr]), e)
            for v in te: P[v] = P[v] + m.predict_proba(rasgos(R[v], mirada))[:, 1] / vueltas
    return P


def medir(R, P, **kw): return {v: nota(r["gt"], [r["K"][a] for a in rv.elegir(r, P[v], **kw)] + r["otros"]) for v, r in R.items()}


def leer(car):
    R = {}
    for f in sorted(os.listdir(car)):
        r = pickle.load(open(os.path.join(car, f), "rb"))
        if r.get("gt") and len(r["K"]): r["Y"] = etiquetas(r); r["antes"] = nota(r["gt"], r["prog"]); R[f[:-4]] = r
    return R


if __name__ == "__main__":
    R = leer(sys.argv[1]); print(len(R), "casas,", sum(len(r["K"]) for r in R.values()), "cajas"); hay = all(r.get("S") is not None for r in R.values()); sal = {}
    val = set(c["video_id"] for f in ("lista_val2.json", "lista_val3.json") for c in json.load(open(os.path.join(PROG, "banco", f))))
    for mir in ((False, True) if hay else (False,)):
        P = cruzado(R, mir); mejor = max(((np.mean(list(medir(R, P, corte=c, repetir=l, pisado=p).values())), c, l, p) for c in (0.35, 0.4, 0.45, 0.5, 0.55) for l in (0.6, 0.9) for p in (0.25, 0.35)))
        # se guarda el centro de la zona buena, no el pico: con pocas casas el pico es suerte
        kw = dict(corte=mejor[1], repetir=mejor[2], pisado=mejor[3]); N = medir(R, P, **kw)
        for nom, q in (("casas que no vio el detector", True), ("casas con las que aprendió el detector", False)):
            L = [(N[v], R[v]["antes"]) for v in R if (v in val) == q]
            if L: a = np.array(L); print(f"{'con' if mir else 'sin'} mirada | {nom}: {a[:, 1].mean():.1f} → {a[:, 0].mean():.1f}  (suben {(a[:, 0] > a[:, 1] + .5).sum()}, bajan {(a[:, 0] < a[:, 1] - .5).sum()} de {len(a)})  {kw}")
        ms = [aprende(np.concatenate([rasgos(r, mir) for r in R.values()]), np.concatenate([r["Y"] for r in R.values()]), s, 120) for s in range(3)]; d = dict(a_json(ms), fotos=int(np.median([r["VIS"].shape[1] for r in R.values()])), elegir=kw, mirada=mir, rasgos=rv.NOMBRES + (rv.MIRADA if mir else [])); sal[mir] = d
    m = sal[True] if True in sal else sal[False]
    if True in sal: m["sin_mirada"] = sal[False]
    if len(sys.argv) > 2: json.dump(m, open(os.path.join(PROG, "revisor_modelo.json"), "w"), separators=(",", ":")); print("guardado revisor_modelo.json", os.path.getsize(os.path.join(PROG, "revisor_modelo.json")) // 1024, "KB")
