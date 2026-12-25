# (25 dic) El revisor, contando también con el segundo detector (segundo.py). Lo aprendido antes se queda dentro, para cuando no se pueda usar.
#   python aprender_ojos.py <carpeta de candidatas> <carpeta de datos de banco/datos.py> <carpeta de banco/ojos.py> [guardar]
import sys, os, json, pickle, time
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(os.path.dirname(AQUI)); sys.path[:0] = [PROG, os.path.dirname(AQUI), AQUI]
import numpy as np
from PIL import Image
import aprender_revisor as ar, revisor as rv, levantar as lv, segundo


def vistas(f):
    d = pickle.load(open(f, "rb")); V = object.__new__(rv.Vistas)
    for k, x in d["V"].items(): setattr(V, k, x)
    return V


def distancias(car):
    def f(i):
        r = os.path.join(car, f"{i:03d}.png")
        if not os.path.exists(r): return None
        D = np.asarray(Image.open(r)).astype(np.float32); return D / 1000 if D.max() > 50 else D
    return f


def main(cand, dat, ojos, guardar=False):
    R = {v: r for v, r in ar.leer(cand).items() if r.get("L") is not None and r.get("S") is not None}; t0 = time.time()
    for v, r in R.items(): r["L"] = np.c_[r["L"], segundo.rasgos(vistas(os.path.join(dat, v, "datos.pkl")), r["K"], r["gr"], {int(k): q for k, q in json.load(open(os.path.join(ojos, v + ".json"))).items()}, distancias(os.path.join(dat, v)))]
    print(len(R), "casas", round(time.time() - t0), "s", flush=True); P = ar.cruzado(R, True, lev=True); CO, PI = (0.2, 0.25, 0.3, 0.35, 0.4), (0.1, 0.15, 0.2, 0.25, 0.3); T = {(c, l, p): float(np.mean(list(ar.medir(R, P, corte=c, repetir=l, pisado=p).values()))) for c in CO for l in (0.8, 0.95) for p in PI}
    def suave(k): i, j = CO.index(k[0]), PI.index(k[2]); return np.mean([T[k]] * 2 + [T[CO[a], k[1], PI[b]] for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < len(CO) and 0 <= b < len(PI)])      # el centro de la zona buena, no el pico
    k = max(T, key=suave); kw = dict(corte=k[0], repetir=k[1], pisado=k[2]); print("mejores", [(q, round(T[q], 2)) for q in sorted(T, key=T.get, reverse=True)[:4]], "se queda", k, round(T[k], 2)); val = {c["video_id"] for f in ("lista_val2.json", "lista_val3.json") for c in json.load(open(os.path.join(PROG, "banco", f)))}; N = ar.medir(R, P, **kw)
    for nom, q in (("que no vio el primer detector", True), ("con las que aprendió", False)): L = [N[v] for v in R if (v in val) == q]; print("casas", nom, len(L), round(float(np.mean(L)), 2)) if L else None
    if not guardar: return
    X = np.concatenate([ar.rasgos(r, True, True) for r in R.values()]); Y = [ar.maestros(r) for r in R.values()]; f = os.path.join(PROG, "revisor_modelo.json"); an = json.load(open(f)); an = an.get("sin_ojos", an)
    m = dict(partes=[ar.a_json([ar.aprende(X, np.concatenate([y[i] for y in Y]), s) for s in range(3)]) for i in range(min(map(len, Y)))], casas=len(R), fotos=an["fotos"], elegir=kw, mirada=True, levantadas=True, ojos=True, rasgos=rv.NOMBRES + rv.RELACION + lv.RASGOS + segundo.RASGOS + rv.MIRADA, levantar_fotos=an["levantar_fotos"], teles=an["teles"], sin_ojos=an)
    json.dump(m, open(f, "w"), separators=(",", ":")); print("guardado", os.path.getsize(f) // 1024, "KB")


if __name__ == "__main__": main(*sys.argv[1:4], guardar=len(sys.argv) > 4)
