"""(29 dic) Las ventanas, foto a foto. Se buscaban en la foto enderezada de la pared, y la de un mirador (curva, a contraluz, con plantas delante) sale tan emborronada que se quedaba sin su ventanal. Aquí el detector las señala en las fotos sueltas, cada recuadro se lleva
a su pared y las fotos votan palmo a palmo, como con las alfombras."""
import math
import numpy as np
from scipy import ndimage

PASO = 0.10


def _planos(paredes):
    S = []
    for w in paredes: a = np.array(w["a"], float); d = np.array(w["b"], float) - a; L = float(np.hypot(*d)); d = d / max(L, 1e-6); S.append((w["nombre"], a, d, np.array([d[1], -d[0]]), L))
    return S


def elegir(cams, S, H, n=16):
    """las fotos que mejor enseñan, de frente y sin salirse, la franja de las ventanas de alguna pared"""
    V = np.zeros((len(cams), len(S)))
    for j, (_, a, d, no, L) in enumerate(S):
        if L < 0.45: continue
        G = np.array([[*(a + d * u), z] for u in np.linspace(0.08, 0.92, 7) * L for z in np.linspace(0.8, min(2.1, H - 0.2), 4)])
        for i, c in enumerate(cams):
            h = float((c.C[:2] - a) @ no)
            if h < 0.5: continue
            u, v, z = c.proyectar(G); ok = (z > 0.3) & (u > 0) & (v > 0) & (u < c.w) & (v < c.h); V[i, j] = ok.mean() * min(1.0, h / 1.2) * float(np.clip(np.mean(h / np.maximum(0.3, np.linalg.norm(G[:, :2] - c.C[:2], axis=1))), 0, 1))
    I, ya = [], np.zeros(len(S))
    for _ in range(n):
        g = np.maximum(0, V - 0.12).dot(1.0 / (1 + ya) ** 1.5)
        for i in I: g[max(0, i - 3):i + 4] = 0
        k = int(g.argmax())
        if g[k] <= 0: break
        I.append(k); ya += V[k] > 0.3
    return I


def buscar(t, cams, paredes, H, detectar, n=16, minimo=0.33):
    """detectar(imagen) → [(x0, y0, x1, y1, seguridad)] en píxeles. → {pared: [dict(u0, u1, z0, z1, fotos, voto)]}"""
    from PIL import Image
    import verificador as ve
    S = _planos(paredes); I = elegir(cams, S, H, n); Z = {}
    for nm, a, d, no, L in S: Z[nm] = [np.zeros((int(H / PASO) + 1, int(L / PASO) + 1)) for _ in range(2)]
    for i in I:
        c = cams[i]; k = ve.giro(c); im = np.ascontiguousarray(np.rot90(c.imagen(), k)); c._img = None; h_, w_ = im.shape[:2]; K = [b for b in detectar(Image.fromarray(im)) if b[4] >= minimo]; Pf = c.profundidad(); c._prof = None; fr = [abs(b[2] - b[0]) * abs(b[3] - b[1]) / (w_ * h_) for b in K]; K = [b for b, f in zip(K, fr) if f > 0.006]
        m = np.zeros((h_, w_), np.float32)
        for b in K: m[max(0, int(b[1])):int(b[3]) + 1, max(0, int(b[0])):int(b[2]) + 1] = 1
        m = np.rot90(m, -k)
        for j, (nm, a, d, no, L) in enumerate(S):
            if float((c.C[:2] - a) @ no) < 0.35: continue
            u, z = np.meshgrid((np.arange(Z[nm][0].shape[1]) + 0.5) * PASO, (np.arange(Z[nm][0].shape[0]) + 0.5) * PASO); X = np.c_[a + u.reshape(-1, 1) * d, z.ravel()]; x, y, zz = c.proyectar(X); ok = (zz > 0.3) & (x > 2) & (y > 2) & (x < c.w - 3) & (y < c.h - 3) & (u.ravel() < L) & (z.ravel() < H)
            if ok.sum() < 6: continue
            o = np.where(ok)[0]
            for q, (nm2, a2, d2, no2, L2) in enumerate(S):                    # la tapa otra pared
                if q == j: continue
                r = X[o, :2] - c.C[:2]; den = r @ no2; t_ = np.where(np.abs(den) > 1e-6, ((a2 - c.C[:2]) @ no2) / np.where(np.abs(den) > 1e-6, den, 1), 9); p = (c.C[:2] + r * t_[:, None] - a2) @ d2; ok[o[(t_ > 0.02) & (t_ < 0.97) & (p > 0) & (p < L2)]] = False; o = np.where(ok)[0]
            if Pf is not None and len(o): e = Pf[(y[o] * Pf.shape[0] / c.h).astype(int), (x[o] * Pf.shape[1] / c.w).astype(int)]; ok[o[(e > 0) & (e < zz[o] - 0.35 / c.d.get("escala", 1.0))]] = False; o = np.where(ok)[0]      # un mueble delante
            if len(o) < 6: continue
            pe = float((c.C[:2] - a) @ no) / np.maximum(0.3, np.linalg.norm(X[o] - c.C, axis=1)); s = pe > 0.25; o, pe = o[s], pe[s]; Z[nm][1].ravel()[o] += pe; Z[nm][0].ravel()[o] += pe * m[y[o].astype(int), x[o].astype(int)]
    out = {}
    for nm, a, d, no, L in S:
        si, to = Z[nm]; r = np.where(to > 0.7, si / np.maximum(to, 1e-6), 0.0); b = ndimage.binary_opening(np.pad(r > 0.5, 1), np.ones((3, 3)))[1:-1, 1:-1]; l, k = ndimage.label(b)
        for q in range(1, k + 1):
            zz, uu = np.nonzero(l == q); u0, u1, z0, z1 = np.percentile(uu, 3) * PASO, min(L, (np.percentile(uu, 97) + 1) * PASO), np.percentile(zz, 3) * PASO, (np.percentile(zz, 97) + 1) * PASO; ll = (l == q).sum() * PASO ** 2 / max(0.01, (u1 - u0) * (z1 - z0))
            if u1 - u0 >= 0.35 and z1 - z0 >= 0.45 and ll > 0.6: out.setdefault(nm, []).append(dict(u0=round(float(u0), 2), u1=round(float(u1), 2), z0=round(float(z0), 2), z1=round(float(z1), 2), fotos=round(float(np.median(to[l == q])), 1), voto=round(float(r[l == q].mean()), 2), lleno=round(float(ll), 2)))
    return out


def juntar(t, w, ven, puertas, vistas, cams, cuadros=()):
    """las que ya hay en esa pared con las vistas foto a foto: una nueva solo si es ancha, la dicen casi todas las fotos, no es una puerta y preguntando por ella también es una ventana; y una que se quedó en un trozo, entera"""
    pi = lambda a, b, m=0.0: min(a["u1"], b["u1"] + m) - max(a["u0"], b["u0"] - m); ven = list(ven)
    for q in vistas:
        an, al = q["u1"] - q["u0"], q["z1"] - q["z0"]
        if an < 0.6 or al < 0.6 or q["fotos"] < 1.4 or q["voto"] < 0.7 or q["lleno"] < 0.7 or q["z1"] < 1.5: continue
        if any(pi(q, p, 0.10) > 0.25 * min(an, p["u1"] - p["u0"]) for p in puertas): continue
        T = [v for v in ven if pi(q, v) > 0]
        if T:
            if len(T) == 1 and pi(q, T[0]) > 0.7 * (T[0]["u1"] - T[0]["u0"]) and an > 1.6 * (T[0]["u1"] - T[0]["u0"]): v = T[0]; t.log(f"{w['nombre']}: ventana de {v['u1'] - v['u0']:.2f} m, pero en las fotos sueltas se ve entera: {an:.2f} × {al:.2f} m"); v.update(u0=q["u0"], u1=q["u1"], z0=min(v["z0"], q["z0"]), z1=max(v["z1"], q["z1"]), vista=True)
            continue
        import comprobar
        p = comprobar.que_ventana(cams, w, dict(q)); k = max(p, key=p.get) if p else None
        if not p or k != "ventana" or p["ventana"] < 0.55: t.log(f"{w['nombre']}: ¿ventana de {an:.2f} × {al:.2f} m vista en las fotos? {'no se ve bien' if not p else f'{k} {p[k]:.2f}'}: no se pone"); continue
        ven.append(dict(u0=q["u0"], u1=q["u1"], z0=q["z0"], z1=q["z1"], voto=float(min(0.95, q["voto"])), lleno=q["lleno"], visto=True, vista=True)); t.log(f"{w['nombre']}: ventana de {an:.2f} × {al:.2f} m vista en las fotos sueltas ({q['fotos']:.1f} fotos, {q['voto']:.2f}; ventana {p['ventana']:.2f})")
    return ven
