# (24 dic) Aprende a elegir los muebles buenos (revisor.py) con las casas de Apple, que traen sus muebles apuntados, y guarda lo aprendido en programa/revisor_modelo.json (árboles pequeños, solo números).
#   python banco/entreno/aprender_revisor.py <carpeta con <video>.pkl> [guardar]
# Cada <video>.pkl es el revisor_datos.pkl de esa casa con sus cajas de Apple («gt») y lo demás que salió en el programa («otros», «prog»). La nota que se enseña es siempre la de casas que NO se han usado para aprender.
import sys, os, json, math, pickle
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(os.path.dirname(AQUI)); sys.path[:0] = [PROG, os.path.join(PROG, "banco")]
import revisor as rv, evaluar as ev, levantar as lv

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


def rasgos(r, mirada, lev=False): return np.concatenate([r["F"]] + ([r["L"]] if lev else []) + ([r["S"]] if mirada and r.get("S") is not None else []), 1)


def quedarse(r, i):
    """la misma casa, solo con las candidatas i"""
    i = np.asarray(i); q = dict(r, K=[r["K"][a] for a in i], gr=[r["gr"][a] for a in i], O=r["O"][np.ix_(i, i)]); q.update({k: r[k][i] for k in ("G", "F", "VIS", "S", "L", "Y") if r.get(k) is not None})
    if r.get("I") is not None: q["I"] = r["I"][np.ix_(i, i)]
    return q


def aprende(X, y, semilla=0, n=150):
    """(24 dic) con 174 casas, árboles por histogramas: 72,6 → 73,2 en casas que no se usan para aprender"""
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=n, learning_rate=0.05, max_leaf_nodes=10, min_samples_leaf=25, l2_regularization=2.0, max_features=0.4, random_state=semilla).fit(X, y)


def a_json(ms):
    """varios modelos juntos (media de sus sumas) → una lista de árboles"""
    A = []; base = float(np.mean([m._baseline_prediction.ravel()[0] for m in ms]))
    for m in ms:
        for it in m._predictors: q = it[0].nodes; h = q["is_leaf"].astype(bool); A.append(dict(f=[-1 if z else int(v) for v, z in zip(q["feature_idx"], h)], t=[0.0 if z else float(v) for v, z in zip(q["num_threshold"], h)], i=[0 if z else int(v) for v, z in zip(q["left"], h)], d=[0 if z else int(v) for v, z in zip(q["right"], h)], v=[round(float(v) / len(ms), 5) if z else 0.0 for v, z in zip(q["value"], h)]))
    return dict(base=base, paso=1.0, arboles=A)


def maestros(r):
    """tres preguntas y se hace la media: ¿es un mueble de los apuntados?, ¿está bien puesto (se pisan más de un cuarto)? y ¿muy bien puesto (más de la mitad)? Así, de dos cajas del mismo mueble gana la mejor colocada.
    (24 dic) la tercera, con las cajas levantadas entre las candidatas: 74,7 → 75,2 en 30 casas por turnos"""
    M = np.zeros(len(r["K"]))
    for a, o in enumerate(r["K"]): M[a] = max([_iou(q, o) for q in r["gt"] if o["tipo"] in ev.EQUIV.get(q["tipo"], set()) and min(q["z1"], o["z1"]) - max(q["z0"], o["z0"]) >= 0.3 * min(q["z1"] - q["z0"], o["z1"] - o["z0"])] + [0.0])
    return [np.asarray(r["Y"]).astype(int), (M > 0.25).astype(int)] + ([(M > 0.5).astype(int)] if r.get("L") is not None else [])


def cruzado(R, mirada, grupos=10, vueltas=2, lev=False):
    VV = list(R); P = {v: 0.0 for v in VV}; Y = {v: maestros(R[v]) for v in VV}; n = min(len(y) for y in Y.values())
    for e in range(vueltas):
        o = np.random.default_rng(1 + e).permutation(len(VV))
        for q in range(grupos):
            te = [VV[i] for i in o[q::grupos]]; s = set(te); tr = [v for v in VV if v not in s]; X = np.concatenate([rasgos(R[v], mirada, lev) for v in tr])
            for k in range(n):
                m = aprende(X, np.concatenate([Y[v][k] for v in tr]), e)
                for v in te: P[v] = P[v] + m.predict_proba(rasgos(R[v], mirada, lev))[:, 1] / vueltas / n
    return P


def medir(R, P, **kw): return {v: nota(r["gt"], [r["K"][a] for a in rv.elegir(r, P[v], **kw)] + r["otros"]) for v, r in R.items()}


def leer(car):
    R = {}
    for f in sorted(os.listdir(car)):
        r = pickle.load(open(os.path.join(car, f), "rb"))
        if r.get("gt") and len(r["K"]):
            if r["F"].shape[1] == len(rv.NOMBRES): r["F"] = np.c_[r["F"], rv.relacion(r["K"], r["gr"], r["G"], r["O"])]      # (24 dic) las recogidas antes no traían cómo queda cada caja frente a las demás: 72,8 → 73,2
            r["Y"] = etiquetas(r); r["antes"] = nota(r["gt"], r["prog"]); R[f[:-4]] = r
    return R


if __name__ == "__main__":
    R = leer(sys.argv[1]); print(len(R), "casas,", sum(len(r["K"]) for r in R.values()), "cajas"); hay = all(r.get("S") is not None for r in R.values()); sal = {}
    val = set(c["video_id"] for f in ("lista_val2.json", "lista_val3.json") for c in json.load(open(os.path.join(PROG, "banco", f))))
    TO, lev = R, all(r.get("L") is not None for r in R.values())              # (24 dic) con las cajas levantadas (BoxerNet); y otro sin ellas, por si no se puede bajar ese modelo
    for le, mir in [(l, m) for l in ((False, True) if lev else (False,)) for m in ((False, True) if hay else (False,))]:
        R = TO if le or not lev else {v: quedarse(r, [a for a, o in enumerate(r["K"]) if o["de"] != "B"]) for v, r in TO.items()}; P = cruzado(R, mir, lev=le); CO, PI = (0.25, 0.3, 0.35, 0.4, 0.45), (0.1, 0.15, 0.2, 0.25, 0.3); T = {(c, l, p): float(np.mean(list(medir(R, P, corte=c, repetir=l, pisado=p).values()))) for c in CO for l in (0.8, 0.95) for p in PI}
        def suave(k):                                                         # (25 dic) la media con sus vecinos: el pico de una rejilla es suerte
            i, j = CO.index(k[0]), PI.index(k[2]); return np.mean([T[k]] * 2 + [T[CO[a], k[1], PI[b]] for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < len(CO) and 0 <= b < len(PI)])
        k_ = max(T, key=suave); mejor = (T[k_], *k_); print("  mejores:", [(q, round(T[q], 2)) for q in sorted(T, key=T.get, reverse=True)[:4]], "se queda", k_, round(T[k_], 2))
        # se guarda el centro de la zona buena, no el pico: con pocas casas el pico es suerte
        kw = dict(corte=mejor[1], repetir=mejor[2], pisado=mejor[3]); N = medir(R, P, **kw)
        for nom, q in (("casas que no vio el detector", True), ("casas con las que aprendió el detector", False)):
            L = [(N[v], R[v]["antes"]) for v in R if (v in val) == q]
            if L: a = np.array(L); print(f"{'con' if le else 'sin'} levantadas, {'con' if mir else 'sin'} mirada | {nom}: {a[:, 1].mean():.1f} → {a[:, 0].mean():.1f}  (suben {(a[:, 0] > a[:, 1] + .5).sum()}, bajan {(a[:, 0] < a[:, 1] - .5).sum()} de {len(a)})  {kw}")
        X = np.concatenate([rasgos(r, mir, le) for r in R.values()]); Y = [maestros(r) for r in R.values()]; partes = [a_json([aprende(X, np.concatenate([y[k] for y in Y]), s) for s in range(3)]) for k in range(min(map(len, Y)))]; d = dict(partes=partes, casas=len(R), fotos=int(np.median([r["VIS"].shape[1] for r in R.values()])), elegir=kw, mirada=mir, levantadas=le, rasgos=rv.NOMBRES + rv.RELACION + (lv.RASGOS if le else []) + (rv.MIRADA if mir else [])); sal[le, mir] = d
    for l in (False, True):
        if (l, True) in sal: sal[l, True]["sin_mirada"] = sal[l, False]
    m = sal[max(sal)]
    if lev: m["sin_levantar"] = sal[False, hay]; m["levantar_fotos"] = int(np.median([len({q["f"] for q in r["lev"]}) if r.get("lev") else 60 for r in TO.values()]))
    m["teles"] = any("tv" in r["gr"] for r in TO.values())                    # (25 dic) las teles, elegidas como un mueble más
    if len(sys.argv) > 2: json.dump(m, open(os.path.join(PROG, "revisor_modelo.json"), "w"), separators=(",", ":")); print("guardado revisor_modelo.json", os.path.getsize(os.path.join(PROG, "revisor_modelo.json")) // 1024, "KB")
