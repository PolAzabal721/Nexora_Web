"""(26 dic) Lo que se ve por una puerta abierta. Era una lámina con una foto pegada justo detrás del hueco, cosida de fotos hechas desde sitios distintos: desde cualquier otro sitio el suelo salía estirado y las cosas, dobladas.
Ahora es una habitación de verdad, en caja: su suelo, su pared del fondo donde la midió la nube y sus dos lados, cada uno con lo que se vio de él A TRAVÉS de la puerta. Así, al moverse, el fondo se mueve como tiene que moverse.
Marco: u a lo largo de la pared; d hacia el otro lado (el 0, en la pared); z hacia arriba."""
import math, os
import numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG

HUECO = 0.12                                                                  # el grueso del tabique


def medir(X, N, a, eu, nor, q, H):
    """→ dict(D: a cuánto está el fondo, ua, ub: hasta dónde llega a cada lado, H, lados=(izquierdo visto, derecho visto), n) o None si detrás no se midió casi nada"""
    P = X[:, :2] - a; u, d, z = P @ eu, -(P @ nor), X[:, 2]; m = (d > 0.18) & (d < 7) & (u > q["u0"] - 1.3 * d - 0.05) & (u < q["u1"] + 1.3 * d + 0.05) & (z > -0.1) & (z < H + 0.3)
    if m.sum() < 400: return None
    u, d, z, n = u[m], d[m], z[m], N[m]; nn, ne = np.abs(n[:, :2] @ nor), np.abs(n[:, :2] @ eu); c = (q["u0"] + q["u1"]) / 2; fo = (nn > 0.75) & (z > 0.25) & (d > 0.55); su = (np.abs(n[:, 2]) > 0.8) & (np.abs(z) < 0.12)
    def cima(v, w, paso, lo, hi):                                             # dónde se junta más superficie (los puntos de lejos valen por más: hay menos por palmo)
        b = np.arange(lo, hi + 2 * paso, paso); h, _ = np.histogram(v, bins=b, weights=w); h = ndimage.gaussian_filter1d(h, 0.8); return b, h
    D = None
    if fo.sum() > 80:
        b, h = cima(d[fo], d[fo] ** 2, 0.10, 0.5, 7.0); k = [i for i in range(len(h)) if h[i] > 0.45 * h.max() and h[i] >= max(h[max(0, i - 1)], h[min(len(h) - 1, i + 1)])]; i = max(k) if k else int(h.argmax()); s = fo & (np.abs(d - (b[i] + 0.05)) < 0.16); D = float(np.median(d[s])) if s.sum() > 20 else float(b[i] + 0.05)      # de dos planos parecidos, el de más lejos: lo de delante es un mueble
    if D is None: D = float(np.clip(np.percentile(d[su], 95) + 0.25, 1.0, 5.0)) if su.sum() > 60 else float(np.clip(np.percentile(d, 95), 1.0, 5.0))
    L = []
    for sg, borde in ((-1, q["u0"]), (1, q["u1"])):
        la = (ne > 0.75) & (z > 0.25) & (d > 0.35) & (d < D + 0.1) & ((u - c) * sg > 0.12); r = None
        if la.sum() > 120:
            b, h = cima(u[la], d[la], 0.08, float(u[la].min()) - 0.1, float(u[la].max()) + 0.1); i = int(h.argmax()); s = la & (np.abs(u - (b[i] + 0.04)) < 0.12)
            ca = np.arange(0.35, max(0.56, D), 0.2); ll = np.histogram(d[s], bins=np.append(ca, ca[-1] + 0.2))[0] >= 6
            if s.sum() > 80 and ll.mean() >= 0.55 and np.percentile(d[s], 95) > 0.6 * D: r = float(np.median(u[s]))      # una pared llega hasta el fondo; el canto de la puerta y su hoja abierta, no
        L.append((r, True) if r is not None else (borde + sg * min(1.6, 0.35 + 0.55 * D), False))
    (ua, va), (ub, vb) = L; ua, ub = min(ua, q["u0"] + 0.10), max(ub, q["u1"] - 0.10); te = (np.abs(n[:, 2]) > 0.8) & (z > 1.9); Hd = float(np.clip(np.median(z[te]), 2.0, H + 0.3)) if te.sum() > 60 else float(H); return dict(D=round(D, 3), ua=round(float(ua), 3), ub=round(float(ub), 3), H=round(Hd, 3), lados=(bool(va), bool(vb)), n=int(m.sum()))


def _en_poligono(P, x, y):
    P = np.asarray(P, float); d = np.zeros(np.shape(x), bool)
    for (x0, y0), (x1, y1) in zip(P, np.roll(P, -1, 0)):
        if y0 != y1: d ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return d


def sin_pisar(c, q, a, eu, nor, planta):
    """la habitación de detrás no puede meterse en la de delante (en una casa en ele, el otro lado de una pared es la propia habitación) → la caja recortada, o None si no cabe"""
    if not planta or len(planta) < 3: return c
    c = dict(c)
    def pisa(z): u, d = np.meshgrid(np.linspace(z["ua"] + 0.02, z["ub"] - 0.02, 15), np.linspace(HUECO + 0.08, z["D"] - 0.02, 15)); p = a[None, None] + u[..., None] * eu - d[..., None] * nor; return float(_en_poligono(planta, p[..., 0], p[..., 1]).mean())
    for _ in range(80):
        k = pisa(c)
        if k == 0: return c
        O = [z for z in (dict(c, D=round(c["D"] - 0.10, 3)), dict(c, ua=round(min(q["u0"], c["ua"] + 0.08), 3)), dict(c, ub=round(max(q["u1"], c["ub"] - 0.08), 3))) if z["D"] > 0.55 and z != c]
        if not O: return None
        z = min(O, key=pisa); c = z if pisa(z) < k else next((o for o in O if o["D"] < c["D"]), None)
        if c is None: return None
    return None


def planos(q, c):
    """los trozos de la caja: nombre → (origen, eje a lo ancho, eje a lo alto, ancho, alto) en el marco (u, d, z)"""
    D, ua, ub, H = c["D"], c["ua"], c["ub"], c["H"]; e = HUECO
    return dict(fondo=((ua, D, 0.0), (1, 0, 0), (0, 0, 1), ub - ua, H), suelo=((ua, e, 0.0), (1, 0, 0), (0, 1, 0), ub - ua, D - e), izq=((ua, e, 0.0), (0, 1, 0), (0, 0, 1), D - e, H), der=((ub, e, 0.0), (0, 1, 0), (0, 0, 1), D - e, H), techo=((ua, e, H), (1, 0, 0), (0, 1, 0), ub - ua, D - e))


def por_la_puerta(cam, U, q, a, eu, nor, holgura=0.02):
    """cuáles de los puntos U (u, d, z) de detrás se ven desde esta cámara a través del hueco, sin nada delante → máscara, u y v de la foto"""
    o = np.array([(cam.C[:2] - a) @ eu, -((cam.C[:2] - a) @ nor), cam.C[2]])
    if o[1] > -0.05: return None                                             # está dentro del hueco o al otro lado
    X = np.concatenate([a + U[:, :1] * eu - U[:, 1:2] * nor, U[:, 2:]], 1); x, y, z = cam.proyectar(X); ok = (z > 0.1) & (x >= 1) & (y >= 1) & (x < cam.w - 2) & (y < cam.h - 2)
    if ok.sum() < 20: return None
    for d in (0.0, HUECO):                                                    # la línea pasa por el hueco, a la entrada y a la salida del tabique
        t = (d - o[1]) / np.maximum(1e-6, U[:, 1] - o[1]); pu, pz = o[0] + t * (U[:, 0] - o[0]), o[2] + t * (U[:, 2] - o[2]); ok &= (pu > q["u0"] + holgura) & (pu < q["u1"] - holgura) & (pz < q["z1"] - holgura) & (pz > -0.02)
    Pf = cam.profundidad()
    if Pf is not None and ok.any():                                           # y en esa línea lo primero que hay no está de este lado de la puerta (alguien, un mueble, la hoja)
        i = np.where(ok)[0]; k = Pf[np.clip((y[i] * Pf.shape[0] / cam.h).astype(int), 0, Pf.shape[0] - 1), np.clip((x[i] * Pf.shape[1] / cam.w).astype(int), 0, Pf.shape[1] - 1)]; t0 = np.minimum(0.93, (HUECO + 0.05 - o[1]) / np.maximum(1e-6, U[i, 1] - o[1])); ok[i[(k > 0) & (k < z[i] * t0 - 0.02 / cam.d.get("escala", 1))]] = False      # (el cerco y el canto de la pared están en el hueco: tampoco son de detrás)
    return ok, x, y


def fotografiar(cams, a, eu, nor, q, c, px=210, tope=9):
    """→ {trozo: (imagen, qué parte se vio)}. Las mismas fotos, en el mismo orden, para todos los trozos: así casan en las esquinas"""
    S = planos(q, c); G = {}
    for k, (o, x, y, an, al) in S.items():
        W, H = max(8, int(an * px)), max(8, int(al * px)); uu, vv = np.meshgrid((np.arange(W) + 0.5) / px, (np.arange(H)[::-1] + 0.5) / px); G[k] = ((np.array(o, float)[None] + uu.reshape(-1, 1) * np.array(x, float)[None] + vv.reshape(-1, 1) * np.array(y, float)[None]), W, H)
    M = np.concatenate([p[np.linspace(0, len(p) - 1, 260 if k == "fondo" else 160).astype(int)] for k, (p, _, _) in G.items() if k != "techo"]); V = []
    for cam in cams:
        r = por_la_puerta(cam, M, q, a, eu, nor); cam._prof = None
        if r is None or r[0].mean() < 0.03: continue
        V.append([r[0], cam])
    if not V: return {}
    nit = np.array([g._detalle(cam.imagen()) for _, cam in V]); nit = np.clip(nit / (np.median(nit) + 1e-6), 0.3, 1.8) ** 0.5; hay = np.zeros(len(M)); E = []
    for _, cam in V: cam._img = None
    while len(E) < tope:                                                      # la que más ve de lo que falta; la primera, la que más ve de todo
        s = [n_ * np.maximum(0, r - hay).sum() for (r, _), n_ in zip(V, nit)]; i = int(np.argmax(s))
        if s[i] < 0.012 * len(M): break
        E.append(V[i][1]); hay = np.maximum(hay, V[i][0])
    R = {k: [np.zeros((len(p), 3), np.float32), np.zeros(len(p), np.float32)] for k, (p, _, _) in G.items()}
    for j, cam in enumerate(E):
        im = cam.imagen(); T = {}; com = []
        for k, (p, W, H) in G.items():
            r = por_la_puerta(cam, p, q, a, eu, nor)
            if r is None or not r[0].any(): continue
            ok, x, y = r; col = np.zeros((len(p), 3), np.float32); col[ok] = g.muestrear(im, x[ok], y[ok]) * getattr(cam, "gan", 1.0); T[k] = (ok, col); m = ok & (R[k][1] > 0.5)
            if m.sum() > 60: com.append((np.median(R[k][0][m] / R[k][1][m, None], 0), np.median(col[m], 0), int(m.sum())))
        ga = np.clip(np.average([(p_ + 4) / (c_ + 4) for p_, c_, _ in com], axis=0, weights=[n_ for _, _, n_ in com]), 0.6, 1.6) if com else np.ones(3)      # igualada con lo que ya hay
        for k, (ok, col) in T.items(): W, H = G[k][1:]; bo = np.clip(ndimage.distance_transform_edt(np.pad(ok.reshape(H, W), 1))[1:-1, 1:-1] / 9.0, 0.02, 1).ravel() * ok; w = bo * (1 - np.clip(R[k][1], 0, 1)); R[k][0] += np.minimum(255, col * ga) * w[:, None]; R[k][1] += w
        cam.libre()
    out = {}
    for k, (p, W, H) in G.items(): c_, w = R[k]; v = w > 0.02; out[k] = (np.clip(g.rellenar(np.where(v[:, None], c_ / np.maximum(w[:, None], 1e-6), np.nan).reshape(H, W, 3)), 0, 255).astype(np.uint8), v.reshape(H, W))
    return out


def poner(t, w, q, cams, X, N, H, k=0, planta=None):
    """→ q["detras"] = dict(D, ua, ub, H, img={trozo: archivo}, color={trozo sin ver: color}) si se vio bastante"""
    a = np.array(w["a"], float); eu = np.array(w["b"], float) - a; eu = eu / max(1e-6, float(np.hypot(*eu))); nor = np.array([eu[1], -eu[0]]); c = medir(X, N, a, eu, nor, q, H)
    c = sin_pisar(c, q, a, eu, nor, planta) if c else None
    if c is None: t.log(f"  detrás del paso de {w['nombre']} casi no se midió nada: se queda la foto"); return False
    F = fotografiar(cams, a, eu, nor, q, c); vf = float(F["fondo"][1].mean()) if F else 0.0; vs = float(F["suelo"][1].mean()) if F else 0.0
    if not F or vf < 0.12 or vf + vs < 0.25: t.log(f"  detrás del paso de {w['nombre']}: fondo a {c['D']:.2f} m, pero solo se vio el {vf:.0%} (suelo {vs:.0%}): se queda la foto"); return False
    im, co = {}, {}; base = np.median(F["fondo"][0][F["fondo"][1]], 0)
    for n, (z, v) in F.items():
        if v.mean() > 0.04: im[n] = f"{w['nombre']}_detras{k}_{n}.jpg"; os.makedirs(t.ruta("texturas"), exist_ok=True); Image.fromarray(z).save(t.ruta("texturas", im[n]), quality=91)
        else: co[n] = [int(x) for x in (np.clip(base * 1.12, 0, 250) if n == "techo" else base * 0.92)]
    q["detras"] = dict(D=c["D"], ua=c["ua"], ub=c["ub"], H=c["H"], img=im, color=co); t.log(f"  detrás del paso de {w['nombre']}: habitación de {c['ub'] - c['ua']:.2f} × {c['D']:.2f} m; se vio el " + ", ".join(f"{v.mean():.0%} de {n}" for n, (_, v) in F.items())); return True


def afinar(q, cams, a, eu, nor, L, margen=0.30, paso=0.02):
    """por dónde se pasa de verdad: en cada columna de la pared, cuántas líneas de vista siguen más allá del tabique → (u0, u1, cuánto se vio) o None. El hueco salía corrido un palmo, con el cerco pintado en el fondo"""
    U = np.arange(max(0.0, q["u0"] - margen), min(L, q["u1"] + margen) + 1e-6, paso); Z = np.linspace(0.35, min(1.85, q["z1"] - 0.15), 9); X = np.array([[*(a + eu * u), z] for u in U for z in Z]); si, no = np.zeros(len(X)), np.zeros(len(X))
    for c in cams:
        o = c.C[:2] - a; d = float(o @ nor)
        if d < 0.35 or np.hypot(*(c.C[:2] - (a + eu * (q["u0"] + q["u1"]) / 2))) > 4.5: continue
        x, y, z = c.proyectar(X); ok = (z > 0.2) & (x >= 2) & (y >= 2) & (x < c.w - 3) & (y < c.h - 3) & (d / np.maximum(0.1, np.linalg.norm(X - c.C, axis=1)) > 0.35)
        if ok.sum() < 6: continue
        P = c.profundidad()
        if P is None: continue
        i = np.where(ok)[0]; e = c.d.get("escala", 1.0); k = P[(y[i] * P.shape[0] / c.h).astype(int).clip(0, P.shape[0] - 1), (x[i] * P.shape[1] / c.w).astype(int).clip(0, P.shape[1] - 1)]; r = (k - z[i]) * e; c._prof = None; si[i[(k > 0) & (r > 0.28)]] += 1; no[i[(k > 0) & (np.abs(r) < 0.16)]] += 1
    si, no = si.reshape(len(U), -1), no.reshape(len(U), -1); n = si + no; f = np.where(n.sum(1) >= 6, si.sum(1) / np.maximum(1, n.sum(1)), np.nan)
    if np.isfinite(f).mean() < 0.6: return None
    f = np.interp(np.arange(len(f)), np.flatnonzero(np.isfinite(f)), f[np.isfinite(f)]); f = ndimage.median_filter(f, 3); o = f > 0.5; m = int(np.argmin(np.abs(U - (q["u0"] + q["u1"]) / 2)))
    if not o[m]:
        c_ = np.flatnonzero(o)
        if not len(c_): return None
        m = int(c_[np.argmin(np.abs(c_ - m))])
    i = j = m
    while i > 0 and o[i - 1]: i -= 1
    while j < len(o) - 1 and o[j + 1]: j += 1
    borde = lambda i0, sg: U[i0] + sg * paso / 2                              # (el canto cae entre la última que pasa y la primera que no)
    return round(float(borde(i, -1)), 3), round(float(borde(j, 1)), 3), i > 0 and j < len(o) - 1
