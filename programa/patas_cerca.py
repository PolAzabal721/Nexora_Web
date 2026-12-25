"""(25 dic) El color de las patas, mirando justo en la pata. A SigLIP se le enseña el trozo entero de la mesa y contesta lo que ve alrededor: con seis sillas blancas, «patas blancas»; y los puntos de una pata de 4 cm cogen el color de lo de detrás.
Aquí se busca en la nube dónde está cada pata, se mira en qué fotos se ve de verdad (la distancia medida ahí es la de la pata, no la del suelo de detrás) y se leen sus píxeles; y en las mismas fotos, los del tablero, para comparar con la misma luz."""
import math
import numpy as np
import geometria as g


def donde(o, X, lado=0.24):
    """el sitio de cada pata en la nube → [(x, y)]"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; lx, ly = d @ [c, s], d @ [-s, c]; ex, ey = b["sx"] / 2, b["sy"] / 2; la = min(lado, 0.42 * b["sx"], 0.42 * b["sy"]); z = (X[:, 2] > 0.06) & (X[:, 2] < b["z1"] - 0.13); out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            m = z & (sx * lx > ex - la) & (sx * lx < ex + 0.03) & (sy * ly > ey - la) & (sy * ly < ey + 0.03)
            if m.sum() < 14: continue
            P = np.c_[lx[m], ly[m], X[m, 2]]; H, a, e = np.histogram2d(P[:, 0], P[:, 1], bins=(max(2, int(la / 0.03)),) * 2); i, j = np.unravel_index(int(H.argmax()), H.shape); q = np.array([(a[i] + a[i + 1]) / 2, (e[j] + e[j + 1]) / 2]); k = np.hypot(P[:, 0] - q[0], P[:, 1] - q[1]) < 0.05
            if k.sum() < 10 or np.ptp(P[k, 2]) < 0.35 * (b["z1"] - 0.19): continue      # una pata sube; lo que está solo a una altura es otra cosa
            q = np.median(P[k, :2], 0); out.append((float(b["cx"] + c * q[0] - s * q[1]), float(b["cy"] + s * q[0] + c * q[1])))
    return out


def mirar(o, X, cams, tope=40):
    """→ dict(pata=[r, g, b], tabla=[r, g, b] (en las mismas fotos), fotos, razon) o None"""
    P = donde(o, X); b = o["caja"]
    if not P: return None
    Z = np.linspace(0.10, b["z1"] - 0.15, 14); L = [np.array([[x, y, z] for z in Z]) for x, y in P]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); T = np.array([[b["cx"] + c * u - s * v, b["cy"] + s * u + c * v, b["z1"]] for u in np.linspace(-.4, .4, 9) * b["sx"] for v in np.linspace(-.4, .4, 5) * b["sy"]]); R = []
    for cam in cams[:: max(1, len(cams) // 90)]:
        if math.hypot(cam.C[0] - b["cx"], cam.C[1] - b["cy"]) > 4.0: continue
        D = cam.profundidad(); im = None; ga = np.array(getattr(cam, "gan", np.ones(3)), float)
        if D is None: continue
        def leer(Q, holgura, fuera=0.0):
            nonlocal im
            u, v, z = cam.proyectar(Q); ok = (z > 0.3) & (u > 2) & (v > 2) & (u < cam.w - 3) & (v < cam.h - 3)
            if ok.sum() < 5: return None
            d = D[np.clip((v[ok] * D.shape[0] / cam.h).astype(int), 0, D.shape[0] - 1), np.clip((u[ok] * D.shape[1] / cam.w).astype(int), 0, D.shape[1] - 1)]; k = (d > 0) & (np.abs(d - z[ok] + fuera) < holgura)
            if k.sum() < max(4, 0.45 * len(Q)): return None
            im = cam.imagen() if im is None else im; return np.array([np.median(im[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2].reshape(-1, 3), 0) for x, y in zip(u[ok][k], v[ok][k])]) * ga
        t = leer(T, 0.05); pp = [q for q in (leer(q, 0.055, 0.02) for q in L) if q is not None]
        if pp: R.append((np.median(np.concatenate(pp), 0), np.median(t, 0) if t is not None else None, sum(len(q) for q in pp)))
        cam.libre()
        if len(R) >= tope: break
    if len(R) < 3: return None
    p = np.median([r[0] for r in R], 0); Q = [(r[0].mean() + 6) / (r[1].mean() + 6) for r in R if r[1] is not None]; tb = [r[1] for r in R if r[1] is not None]
    return dict(pata=[int(v) for v in p], tabla=[int(v) for v in np.median(tb, 0)] if tb else None, fotos=len(R), razon=round(float(np.median(Q)), 2) if Q else None)
