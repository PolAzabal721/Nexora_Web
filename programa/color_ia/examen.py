"""Examen con casas de verdad, que la red no ha visto. 1) Lo blanco (rodapié, carpintería) tiene que salir sin tono, sin decirle que es blanco. 2) La misma cosa mirada con la mitad de las fotos y con la otra mitad tiene que salir igual."""
import sys, glob, json, pickle, numpy as np
from mirada import rasgos, a_color
z, red = pickle.load(open(sys.argv[1], "rb")); FUERA = ("vista", "vidrio", "espejo", "cristal", "foto", "pantalla", "lama")


def casa(p, minimo=8):
    d = np.load(p); n = d["materiales"][d["m"]].astype(str); u = d["usa"]; M = [m for m in np.unique(n) if not any(q in m for q in FUERA)]; fo = np.unique(d["foto"]); X = np.full((len(M), len(fo), 3), np.nan)
    for i, m in enumerate(M):
        for j, f in enumerate(fo):
            q = u & (n == m) & (d["foto"] == f)
            if q.sum() >= minimo: X[i, j] = np.median(d["real"][q], 0)
    o = np.isfinite(X[..., 0]).any(1); return [m for m, k in zip(M, o) if k], X[o], d


def mira(M, X):
    te = M.index("m_techo") if "m_techo" in M else None; E, C = rasgos(X, te); R = np.clip(C, -4, 4) + red.predict(z.transform(E)); T = C.copy()
    if te is not None:
        h = E[:, 15] > 0; T[h, :2] = E[h, 12:14]
    return dict(cruda=C, techo=T, red=R)


if __name__ == "__main__":
    B = {k: [] for k in ("cruda", "techo", "red")}; D = {k: [] for k in B}; V = {k: [] for k in B}
    for p in sorted(glob.glob(sys.argv[2] + "/*/hoy/puntos_0.npz")):
        v = p.split("/")[-3]; e = json.load(open("/".join(p.split("/")[:-2]) + "/escena.json")); M, X, d = casa(p); r = mira(M, X); ro = (e.get("rodapie") or {}).get("color") or [0]; L = []
        for m in ("rodapie", "carpinteria"):
            if m in M and (m != "rodapie" or min(ro) > 200):
                i = M.index(m); [B[k].append(float(np.abs(r[k][i, :2]).mean())) for k in B]; L.append(m + " " + " ".join(f"{k} {B[k][-1]:.2f}" for k in B))
        h = [j for j in range(X.shape[1])]; a, b = X.copy(), X.copy(); a[:, h[::2]] = np.nan; b[:, h[1::2]] = np.nan; o = np.isfinite(a[..., 0]).any(1) & np.isfinite(b[..., 0]).any(1); N = [m for m, k in zip(M, o) if k]
        if o.sum() > 3:
            q, w = mira(N, a[o]), mira(N, b[o])
            for k in B: D[k] += list(np.abs(q[k] - w[k])[:, :2].mean(1)); V[k] += list(q[k][:, :2])
        print(v, len(M), "cosas;", "; ".join(L))
    print("\nlo blanco, cuánto tono le queda (0 = perfecto):", {k: (round(float(np.median(x)), 3), round(float(np.mean(x)), 3)) for k, x in B.items()}, len(B["red"]), "casos")
    print("la misma cosa con unas fotos y con otras:", {k: round(float(np.median(x)), 3) for k, x in D.items()}, "| variedad de tonos que da:", {k: round(float(np.std(np.array(x), 0).mean()), 3) for k, x in V.items()}, len(D["red"]), "cosas")
