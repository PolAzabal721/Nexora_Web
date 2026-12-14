# Prueba filtros sobre los muebles YA guardados de una ronda, sin volver a detectar (segundos en vez de horas).
# Uso (desde programa/banco): python3 analisis/sim.py resultados_mesas_4.json
# Ojo: es una aproximación (no rehace las reglas anteriores al filtro). Lo que salga bien hay que confirmarlo en una ronda.
import json, math, sys
import numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "..")
from evaluar import EQUIV, rect, dentro, iou_planta
SIN = {"cortina", "alfombra", "lampara_techo", "lampara_pie", "radiador", "planta", "cuadro", "escalera", "puerta", "otro"}
MOD = ("cabinet", "build_in_cabinet", "dishwasher", "oven", "stove", "washer", "shelf")

def rejilla(pg):
    lo, hi = pg.min(0), pg.max(0)
    return np.stack(np.meshgrid(np.arange(lo[0], hi[0], 0.02), np.arange(lo[1], hi[1], 0.02)), -1).reshape(-1, 2)

def nota(gt, nos):
    if not gt: return None
    pares = []
    for i, g in enumerate(gt):
        for j, o in enumerate(nos):
            if min(g["z1"], o["z1"]) - max(g["z0"], o["z0"]) < 0.3 * min(g["z1"] - g["z0"], o["z1"] - o["z0"]): continue
            v = iou_planta(rect(g), rect(o)); d = math.hypot(g["cx"] - o["cx"], g["cy"] - o["cy"])
            if v > 0.1 or d < 0.35: pares.append((v - 0.2 * d, i, j))
    pares.sort(reverse=True); ug, un, bien, n = set(), set(), 0, 0
    for _, i, j in pares:
        if i in ug or j in un: continue
        ug.add(i); un.add(j); n += 1; bien += nos[j]["tipo"] in EQUIV.get(gt[i]["tipo"], set())
    for i, g in enumerate(gt):
        if i in ug or g["tipo"] not in MOD: continue
        pg = rect(g)
        for j, o in enumerate(nos):
            if o["tipo"] not in EQUIV.get(g["tipo"], set()): continue
            G = rejilla(pg); po = rect(o)
            if not len(G): continue
            dg = dentro(G, pg) | dentro(G, pg[::-1]); do = dentro(G, po) | dentro(G, po[::-1])
            if dg.sum() and (dg & do).sum() / dg.sum() >= 0.5: ug.add(i); un.add(j); n += 1; bien += 1; break
    sobran = sum(1 for j, o in enumerate(nos) if j not in un and o["tipo"] not in SIN)
    return 100 * bien / len(gt) * (n / max(1, n + sobran)) ** 0.5

def cubre(a, b):
    """parte de la planta de a que queda dentro de b"""
    pa, pb = rect(a), rect(b); G = rejilla(pa)
    if not len(G): return 0.0
    da = dentro(G, pa) | dentro(G, pa[::-1]); db = dentro(G, pb) | dentro(G, pb[::-1])
    return (da & db).sum() / max(1, da.sum())

FILTROS = {
    "armario fino (<15 cm) fuera": lambda o, t: o["tipo"] == "armario" and min(o["sx"], o["sy"]) < 0.15,
    "armario fino (<20 cm) fuera": lambda o, t: o["tipo"] == "armario" and min(o["sx"], o["sy"]) < 0.20,
    "armario fino (<25 cm) fuera": lambda o, t: o["tipo"] == "armario" and min(o["sx"], o["sy"]) < 0.25,
    "armario bajo (<90 cm de alto) fuera": lambda o, t: o["tipo"] == "armario" and o["z1"] - o["z0"] < 0.9,
    "silla >70% dentro de mesa fuera": lambda o, t: o["tipo"] == "silla" and any(x["tipo"] == "mesa" and cubre(o, x) > 0.7 for x in t),
    "silla >90% dentro de mesa fuera": lambda o, t: o["tipo"] == "silla" and any(x["tipo"] == "mesa" and cubre(o, x) > 0.9 for x in t),
    "silla enorme (>0,9 m) fuera": lambda o, t: o["tipo"] == "silla" and max(o["sx"], o["sy"]) > 0.9,
    "mueble_bajo fino (<20 cm) fuera": lambda o, t: o["tipo"] == "mueble_bajo" and min(o["sx"], o["sy"]) < 0.20,
}

if __name__ == "__main__":
    C = json.load(open(sys.argv[1]))["casas"]; ids = [x["video_id"] for x in json.load(open("lista.json"))]
    casas = {v: h for v, h in C.items() if h.get("notas") and None not in h["notas"]}
    def medir(f):
        return {v: nota(h["detalle"][0]["cajas_apple"], [o for i, o in enumerate(h["detalle"][0]["cajas_programa"])
                        if not (f and f(o, h["detalle"][0]["cajas_programa"]))]) for v, h in casas.items()}
    base = medir(None)
    dif = [abs(base[v] - casas[v]["notas"][0]) for v in casas]
    print("base simulada %.2f (guardada %.2f), mayor diferencia en una casa %.1f" % (np.mean(list(base.values())), np.mean([h["notas"][0] for h in casas.values()]), max(dif)))
    g1 = [v for v in ids[:16] if v in casas]; g2 = [v for v in ids[16:] if v in casas]
    for nombre, f in FILTROS.items():
        r = medir(f)
        print("%-38s todas %.2f  g1 %.2f (%.2f)  g2 %.2f (%.2f)  suben %d bajan %d" % (nombre, np.mean(list(r.values())),
              np.mean([r[v] for v in g1]), np.mean([base[v] for v in g1]), np.mean([r[v] for v in g2]), np.mean([base[v] for v in g2]),
              sum(r[v] > base[v] + 0.05 for v in casas), sum(r[v] < base[v] - 0.05 for v in casas)))
