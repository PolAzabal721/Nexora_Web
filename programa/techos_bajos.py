"""(25 dic) Techos a distinta altura: el dintel de un paso abierto, una viga, el falso techo de la cocina o del pasillo, el cajón de una persiana. Todo eso se dibujaba con el techo corrido a la misma altura. En la nube son trozos
planos que miran hacia abajo, por debajo del techo, sin ningún mueble encima ni debajo; y como tapan, dentro de ellos no se ve nunca el techo de verdad. Desde ahí hasta el techo va macizo."""
import math
import numpy as np
from scipy import ndimage

PASO = 0.05


def _rejilla(P, o, forma):
    G = ((P[:, :2] - o) / PASO).astype(int); q = ((G >= 0) & (G < forma)).all(1); A = np.zeros(forma, int); np.add.at(A, (G[q, 0], G[q, 1]), 1); return A


def _sin_muebles(Y, muebles):
    for b in muebles:
        c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = Y[:, :2] - [b["cx"], b["cy"]]; u, v = d @ [c, s], d @ [-s, c]
        Y = Y[~((np.abs(u) < b["sx"] / 2 + 0.08) & (np.abs(v) < b["sy"] / 2 + 0.08) & (Y[:, 2] < b["z1"] + 0.06) & (Y[:, 2] > b["z0"] - 0.08))]
    return Y


def _rectangulo(M):
    """el rectángulo lleno más grande de una mancha: se recorta por el lado que está más vacío hasta que todos están medio llenos"""
    x0, y0, (x1, y1) = 0, 0, M.shape
    while x1 - x0 > 1 and y1 - y0 > 1:
        Z = M[x0:x1, y0:y1]; f = (Z[0].mean(), Z[-1].mean(), Z[:, 0].mean(), Z[:, -1].mean()); k = int(np.argmin(f))
        if f[k] >= 0.45: break
        x0, x1, y0, y1 = x0 + (k == 0), x1 - (k == 1), y0 + (k == 2), y1 - (k == 3)
    return x0, x1, y0, y1


def buscar(X, N, H, rects, muebles=(), muros=(), minimo=1.9):
    """X, N: nube y normales; rects: [(x0, x1, y0, y1)] de la planta; muros: [(xa, ya, xb, yb)] → [dict(x0, x1, y0, y1, z)], de más grande a más pequeño"""
    N = N / np.maximum(1e-6, np.linalg.norm(N, axis=1))[:, None]; X = np.asarray(X, float); de = np.zeros(len(X), bool)
    for x0, x1, y0, y1 in rects: de |= (X[:, 0] > x0 - 0.05) & (X[:, 0] < x1 + 0.05) & (X[:, 1] > y0 - 0.05) & (X[:, 1] < y1 + 0.05)
    ab = de & (N[:, 2] < -0.82); T = X[ab & (np.abs(X[:, 2] - H) < 0.07)]; Y = _sin_muebles(X[ab & (X[:, 2] > minimo) & (X[:, 2] < H - 0.10)], muebles)
    if len(Y) < 150: return []
    o = np.array([min(r[0] for r in rects), min(r[2] for r in rects)]) - 0.2; forma = tuple(int(v) for v in np.ceil((np.array([max(r[1] for r in rects), max(r[3] for r in rects)]) + 0.2 - o) / PASO)); Pl = np.zeros(forma, bool); I = np.arange(forma[0]) * PASO + o[0] + PASO / 2, np.arange(forma[1]) * PASO + o[1] + PASO / 2
    for x0, x1, y0, y1 in rects: Pl |= ((I[0] > x0) & (I[0] < x1))[:, None] & ((I[1] > y0) & (I[1] < y1))[None]
    te = _rejilla(T, o, forma) > 0; C = []
    for z in np.arange(minimo, H - 0.10, 0.03):                               # por capas: un techo es plano
        A = _rejilla(Y[np.abs(Y[:, 2] - z) < 0.045], o, forma); m = ndimage.binary_closing(np.pad(A > 0, 4), np.ones((3, 3)), iterations=2)[4:-4, 4:-4] & Pl & ~te; L, n = ndimage.label(m)
        for i, s in enumerate(ndimage.find_objects(L), 1):
            M = L[s] == i
            if M.sum() * PASO ** 2 < 0.12: continue
            a, b, c, d = _rectangulo(M); x0, x1, y0, y1 = s[0].start + a, s[0].start + b, s[1].start + c, s[1].start + d; an, la = sorted(((x1 - x0) * PASO, (y1 - y0) * PASO)); Z = A[x0:x1, y0:y1]; p = int(Z.sum()); ar = an * la
            if an < 0.12 or la < 0.75 or p < 250 * ar or (Z > 0).mean() < 0.4 or M[a:b, c:d].mean() < 0.6 or te[x0:x1, y0:y1].mean() > 0.12: continue
            q = (Y[:, 0] > o[0] + x0 * PASO) & (Y[:, 0] < o[0] + x1 * PASO) & (Y[:, 1] > o[1] + y0 * PASO) & (Y[:, 1] < o[1] + y1 * PASO) & (np.abs(Y[:, 2] - z) < 0.10); zz = Y[q, 2]; dz = float(np.percentile(zz, 80) - np.percentile(zz, 20))
            if dz > 0.075: continue
            C.append(dict(x0=o[0] + x0 * PASO, x1=o[0] + x1 * PASO, y0=o[1] + y0 * PASO, y1=o[1] + y1 * PASO, z=float(np.median(zz)), puntos=p, area=ar, dz=dz, lleno=float((Z > 0).mean())))
    F = []; pi = lambda a, b: max(0.0, min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])) * max(0.0, min(a["y1"], b["y1"]) - max(a["y0"], b["y0"]))
    for r in sorted(C, key=lambda r: -r["puntos"] * r["lleno"]):
        if any(pi(r, f) > 0.35 * min(r["area"], f["area"]) and (abs(r["z"] - f["z"]) < 0.2 or r["area"] < 1.2 * f["area"]) for f in F): continue
        F.append(r)
    out = []
    for r in F:
        an, la = sorted((r["x1"] - r["x0"], r["y1"] - r["y0"])); lx = r["x1"] - r["x0"] < r["y1"] - r["y0"]; m = (r["x0"] + r["x1"]) / 2 if lx else (r["y0"] + r["y1"]) / 2; co = 0.0
        if an < 0.5:                                                          # el dintel de una puerta ya lo lleva su pared
            for xa, ya, xb, yb in muros:
                if (abs(xa - xb) < 0.02) != lx: continue
                p, a, b = (xa, *sorted((ya, yb))) if lx else (ya, *sorted((xa, xb))); u0, u1 = (r["y0"], r["y1"]) if lx else (r["x0"], r["x1"])
                if abs(p - m) < an / 2 + 0.06: co += max(0.0, min(b, u1) - max(a, u0))
            if co > 0.5 * la and min(abs((xa if lx else ya) - m) for xa, ya, xb, yb in muros if (abs(xa - xb) < 0.02) == lx) < 0.3 * an: continue
        r = _hasta_la_pared(r, Pl, te, o)
        if _toca_pared(r, Pl, o): out.append(r)                                # (25 dic) un trozo en medio del techo, sin tocar ninguna pared, es una lámpara grande (una araña): salía un cajón colgado encima del salón
    return out


def _toca_pared(r, Pl, o, junto=3):
    """¿alguno de sus cuatro lados llega al borde de la habitación?"""
    i = lambda v, k: int(round((v - o[k]) / PASO)); a, b, c, d = i(r["x0"], 0), i(r["x1"], 0), i(r["y0"], 1), i(r["y1"], 1); Q = np.pad(Pl, junto + 1); s = junto + 1; a, b, c, d = a + s, b + s, c + s, d + s
    for z in (Q[max(0, a - junto):a, c:d], Q[b:b + junto, c:d], Q[a:b, max(0, c - junto):c], Q[a:b, d:d + junto]):
        if z.size == 0 or z.mean() < 0.6: return True
    return False


def _hasta_la_pared(r, Pl, te, o, tope=0.45):
    """lo que falta hasta la pared, si por medio no se ha visto el techo de verdad"""
    i = lambda v, k: int(round((v - o[k]) / PASO)); r = dict(r)
    for lado, s, k in (("x0", -1, 0), ("x1", 1, 0), ("y0", -1, 1), ("y1", 1, 1)):
        a, b = (i(r["y0"], 1), i(r["y1"], 1)) if k == 0 else (i(r["x0"], 0), i(r["x1"], 0)); p = i(r[lado], k) - (s < 0); n = 0; bien = False
        while n <= tope / PASO:
            if not 0 <= p < Pl.shape[k]: bien = True; break
            f = Pl[p, a:b] if k == 0 else Pl[a:b, p]; t = te[p, a:b] if k == 0 else te[a:b, p]
            if f.mean() < 0.4: bien = True; break
            if t.mean() > 0.25: break
            p += s; n += 1
        if bien and n: r[lado] = float(r[lado] + s * n * PASO)
    return r


def planta_a_rects(muros):
    """los muros [(xa, ya, xb, yb)] de la planta → rectángulos (x0, x1, y0, y1) que la llenan"""
    xs = sorted({round(float(q), 3) for w in muros for q in (w[0], w[2])}); R = []
    for a, b in zip(xs[:-1], xs[1:]):
        if b - a < 0.02: continue
        m = (a + b) / 2; ys = sorted(float(w[1]) for w in muros if abs(w[1] - w[3]) < 0.02 and min(w[0], w[2]) < m < max(w[0], w[2])); R += [(a, b, ys[i], ys[i + 1]) for i in range(0, len(ys) - 1, 2)]
    return R


def alto_en(esc, x, y):
    """a qué altura está el techo en ese punto"""
    ti = esc.get("techo_inclinado")
    if ti:
        import buhardilla
        z = buhardilla.alto_en(ti, x, y); return float(z) if z is not None else float(esc["medidas"]["alto"])
    return min([float(q["z"]) for q in esc.get("techos_bajos") or [] if q["x0"] <= x <= q["x1"] and q["y0"] <= y <= q["y1"]] + [float(esc["medidas"]["alto"])])


def _pintura(r, X, N, C, H):
    """¿va pintado como el techo o como las paredes de al lado? Se mira el color de lo que mira hacia abajo, que está a la misma luz que el techo, y se compara el tono: entre dos grises, cuál de los dos es"""
    n = N / np.maximum(1e-6, np.linalg.norm(N, axis=1))[:, None]; de = lambda m: (X[:, 0] > r["x0"] - m) & (X[:, 0] < r["x1"] + m) & (X[:, 1] > r["y0"] - m) & (X[:, 1] < r["y1"] + m); a = C[de(0) & (n[:, 2] < -0.85) & (np.abs(X[:, 2] - r["z"]) < 0.05)]
    t = C[de(1.6) & (n[:, 2] < -0.85) & (np.abs(X[:, 2] - H) < 0.06)]; p = C[de(1.2) & (np.abs(n[:, 2]) < 0.3) & (X[:, 2] > r["z"] - 0.7) & (X[:, 2] < r["z"] - 0.05)]
    if min(len(a), len(t), len(p)) < 60: return None
    a, t, p = (np.median(np.asarray(q, float), 0) for q in (a, t, p)); f = lambda u, v: abs(math.log((u.mean() + 6) / (v.mean() + 6))) + 2.0 * float(np.abs(u / max(u.sum(), 1) - v / max(v.sum(), 1)).sum()); return ("techo" if f(a, t) <= f(a, p) else "pared"), f(a, t), f(a, p)


def poner(t, esc, X, N, C):
    """esc["techos_bajos"]: [dict(x0, x1, y0, y1, z, como)]"""
    B, H = esc["medidas"]["caja"], float(esc["medidas"]["alto"]); mu = [(*w["a"], *w["b"]) for w in esc["paredes"]]; R = planta_a_rects(mu) if mu else []
    if not R: R = [(B["x0"], B["x1"], B["y0"], B["y1"])]
    L = buscar(X, N, H, R, [o["caja"] for o in esc["objetos"] if o["tipo"] not in ("lampara_techo", "cortina")], mu); esc["techos_bajos"] = []
    for r in L:
        p = _pintura(r, X, N, C, H); an = min(r["x1"] - r["x0"], r["y1"] - r["y0"]); como = p[0] if p and abs(p[1] - p[2]) > 0.05 else "pared" if an < 0.6 else "techo"
        esc["techos_bajos"].append(dict({k: round(float(r[k]), 3) for k in ("x0", "x1", "y0", "y1", "z")}, como=como)); t.log(f"{'dintel o viga' if an < 0.6 else 'techo más bajo'} a {r['z']:.2f} m (el techo está a {H:.2f}): {r['x1'] - r['x0']:.2f} × {r['y1'] - r['y0']:.2f} m, pintado como {'el techo' if como == 'techo' else 'las paredes'}")
    return esc["techos_bajos"]


def acomodar(t, esc):
    """las lámparas cuelgan de su techo, y ningún mueble se mete en él"""
    H = float(esc["medidas"]["alto"]); n = 0
    for o in esc["objetos"]:
        b = o["caja"]; z = alto_en(esc, b["cx"], b["cy"])
        if z > H - 0.05 and not (esc.get("techo_inclinado") and o["tipo"] == "lampara_techo"): continue
        if o["tipo"] == "lampara_techo":
            if b["z1"] > z + 0.005: al = b["z1"] - b["z0"]; b["z1"] = z; b["z0"] = min(b["z0"], z - min(al, 0.07)); n += 1
        elif b["z1"] > z - 0.01: b["z1"] = max(b["z0"] + 0.1, z - 0.01); n += 1
    if n: t.log(f"techos bajos: {n} lámparas o muebles, a la altura de su techo")
