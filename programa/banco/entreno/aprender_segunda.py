# (26 dic) La segunda vuelta del revisor: aprende a corregir la primera sabiendo cómo de seguras son las demás cajas de la casa (revisor.contexto), y la guarda dentro de programa/revisor_modelo.json.
#   python banco/entreno/aprender_segunda.py <casas.pkl> <primera.pkl> [guardar]
# casas.pkl: {vídeo: datos del revisor, con los del segundo detector al final de «L»}; primera.pkl: {vídeo: seguridad de cada caja, sacada SIN esa casa} (aprender_revisor.cruzado): con la de una casa que ya se ha visto, aprendería a fiarse de más.
import sys, os, json, pickle
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.dirname(os.path.dirname(AQUI)); sys.path[:0] = [AQUI, PROG, os.path.join(PROG, "banco")]
import revisor as rv, aprender_revisor as ar

REGLAS = dict(corte=0.25, repetir=0.95, pisado=0.2); ELEGIR = dict(corte=0.3, repetir=0.8, pisado=0.2)


def datos(R, P): return {v: np.c_[ar.rasgos(r, True, True), rv.contexto(r, P[v], **REGLAS)] for v, r in R.items()}


def aprende(X, y, s):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=150, learning_rate=0.05, max_leaf_nodes=10, min_samples_leaf=25, l2_regularization=2.0, max_features=0.4, random_state=s).fit(X, y)


def por_turnos(R, P, X, grupos=10):
    """la nota en casas que no se usan para aprender: antes y con la media de las dos vueltas"""
    V = list(R); Y = {v: ar.maestros(R[v]) for v in V}; Q = {}; o = np.random.default_rng(1).permutation(len(V))
    for q in range(grupos):
        te = [V[i] for i in o[q::grupos]]; tr = [v for v in V if v not in te]; A = np.concatenate([X[v] for v in tr]); M = [aprende(A, np.concatenate([Y[v][k] for v in tr]), 0) for k in range(3)]
        for v in te: Q[v] = (P[v] + np.mean([m.predict_proba(X[v])[:, 1] for m in M], 0)) / 2
    f = lambda Z, kw: float(np.mean([ar.nota(r["gt"], [r["K"][a] for a in rv.elegir(r, Z[v], **kw)] + r["otros"]) for v, r in R.items()])); return f(P, REGLAS), f(Q, ELEGIR)


if __name__ == "__main__":
    R, P = pickle.load(open(sys.argv[1], "rb")), pickle.load(open(sys.argv[2], "rb")); X = datos(R, P); print(len(R), "casas", next(iter(X.values())).shape[1], "rasgos; antes %.2f, con la segunda vuelta %.2f" % por_turnos(R, P, X), flush=True)
    if len(sys.argv) > 3:
        A = np.concatenate(list(X.values())); Y = [ar.maestros(r) for r in R.values()]; f = os.path.join(PROG, "revisor_modelo.json"); m = json.load(open(f)); m["segunda"] = dict(partes=[ar.a_json([aprende(A, np.concatenate([y[k] for y in Y]), s) for s in range(3)]) for k in range(3)], reglas=REGLAS, elegir=ELEGIR, rasgos=int(A.shape[1]), casas=len(R)); json.dump(m, open(f, "w"), separators=(",", ":")); print("guardada en revisor_modelo.json", os.path.getsize(f) // 1024, "KB")
