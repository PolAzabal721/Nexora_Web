"""(25 dic) El armario de puertas de espejo. La cámara mide lo que se ve DENTRO del espejo como si hubiera otra habitación detrás: el dormitorio salía de 7 metros en vez de 4, con otra mesilla,
otra tele y otra ventana que no existen. Un espejo se nota en la nube: lo que hay detrás de su plano, doblado por él, cae justo encima de lo que hay delante, y con el plano corrido 15 cm ya no."""
import math
import numpy as np
from scipy import ndimage
from comun import CFG

V = 0.05


def _rejilla(X, C):
    lo = X.min(0) - 0.3; n = np.ceil((X.max(0) + 0.3 - lo) / V).astype(int); k = np.ravel_multi_index(np.floor((X - lo) / V).astype(int).T, n); c = np.bincount(k, minlength=n.prod()); G = (c >= 2).reshape(n)
    K = np.stack([np.bincount(k, C[:, j], minlength=n.prod()) / np.maximum(1, c) for j in range(3)], -1).reshape(*n, 3).astype(np.float32); return G, K, lo


def buscar(X, C, H, O=None, ancho=0.7, minimo=0.55, pico=0.27):
    """X, C: la nube y su color; H: alto del techo; O: por dónde pasó la cámara → [dict(eje, d, lado, u0, u1, coincide, pico, voxeles)]: el plano «eje = d» es un espejo entre u0 y u1; lo de verdad está al lado «lado»"""
    m = (X[:, 2] > 0.25) & (X[:, 2] < H - 0.25)
    if m.sum() < 5000: return []
    G, K, lo = _rejilla(X[m], C[m].astype(float)); D = ndimage.binary_dilation(G, np.ones((3, 3, 3), bool)); w = int(round(ancho / V)); S = []
    for a in (0, 1):
        G_, D_ = np.moveaxis(G, a, 0), np.moveaxis(D, a, 0); n, nu = G_.shape[:2]; i = np.arange(n); ks = np.arange(8, 2 * n - 8); ds = lo[a] + (ks + 1) / 2 * V; cu = G_.sum(2).astype(np.int32)      # vóxeles ocupados por columna
        for s in (1, -1):
            T, B = np.zeros((len(ks), nu), np.int32), np.zeros((len(ks), nu), np.int32)
            for q, (k2, d) in enumerate(zip(ks, ds)):
                j = k2 - i; ok = (j >= 0) & (j < n) & ((lo[a] + (i + 0.5) * V - d) * s < -0.20)
                if ok.sum() < 8: continue
                T[q] = cu[i[ok]].sum(0); B[q] = (D_[j[ok]] & G_[i[ok]]).sum((0, 2))
            ct, cb = (np.concatenate([np.zeros((len(ks), 1), np.int64), np.cumsum(z, 1)], 1) for z in (T, B)); t_, b_ = ct[:, w:] - ct[:, :-w], cb[:, w:] - cb[:, :-w]; r = b_ / np.maximum(1, t_)
            R = np.stack([np.roll(r, k, 0) for k in (-10, -8, -7, 7, 8, 10)]).max(0)      # con el plano corrido 17-25 cm: una pared larga, doblada, también cae sobre sí misma, pero siempre
            p = np.where((t_ > 200) & (r > minimo), r - R, 0.0); p[:12] = 0; p[-12:] = 0
            if O is not None:
                iu = np.clip(((O[:, 1 - a] - lo[1 - a]) / V).astype(int), 0, nu - 1)
                for q, d in enumerate(ds):
                    if not (p[q] > pico).any(): continue
                    no = np.bincount(iu[(O[:, a] - d) * s < -0.05], minlength=nu) > 0; cn = np.r_[0, np.cumsum(no)]; p[q][(cn[w:] - cn[:-w]) > 0] = 0      # la cámara pasó por ahí: no hay espejo
            while p.max() > pico:
                q, u = np.unravel_index(int(np.argmax(p)), p.shape); k = p[q] > max(pico * 0.7, 0.45 * p[q, u]); u0 = u1 = u
                while u0 > 0 and k[u0 - 1]: u0 -= 1
                while u1 < len(k) - 1 and k[u1 + 1]: u1 += 1
                j = ks[q] - i; ok = (j >= 0) & (j < n) & ((lo[a] + (i + 0.5) * V - ds[q]) * s < -0.20); M = D_[j[ok]][:, u0:u1 + w] & G_[i[ok]][:, u0:u1 + w]; f = np.abs(lo[a] + (i[ok] + 0.5) * V - ds[q]); h = M.sum((1, 2)); capas = np.sort(np.bincount((f / 0.10).astype(int), h))[::-1] / max(1, h.sum())
                S.append(dict(eje=a, d=float(ds[q]), lado=s, u0=float(lo[1 - a] + u0 * V), u1=float(lo[1 - a] + (u1 + w) * V), coincide=round(float(r[q, u]), 2), pico=round(float(p[q, u]), 2), voxeles=int(t_[q, u]), capas=int((capas > 0.025).sum()), capa=round(float(capas[:2].sum()), 2))); p[max(0, q - 12):q + 13, max(0, u0 - w):u1 + w] = 0
    return sorted(S, key=lambda q: -q["pico"])


QUE = {"espejo": ["a wardrobe with sliding mirror doors", "a large mirror on a wall reflecting the room", "a full length mirror door"], "no": ["a room with furniture", "an open doorway to another room", "a plain painted wall", "a window with curtains", "a sofa in a living room", "a kitchen counter", "a wooden cabinet"]}


def en_el_plano(X, q, H):
    """qué parte del plano, en ese tramo, tiene algo pegado a él (el marco, los carriles, la pared de alrededor). En mitad de una habitación simétrica no hay nada"""
    a = q["eje"]; u, d = X[:, 1 - a], np.abs(X[:, a] - q["d"]); m = (d < 0.07) & (u > q["u0"] - 0.15) & (u < q["u1"] + 0.15) & (X[:, 2] > 0.15) & (X[:, 2] < H - 0.12)
    n = max(1, round((q["u1"] - q["u0"] + 0.30) / 0.10) * round((H - 0.27) / 0.10)); return len(np.unique(np.floor(np.stack([u[m], X[m, 2]], 1) / 0.10).astype(int), axis=0)) / n


def en_fotos(cams, q, H, n=5):
    """→ (probabilidad de espejo, cuántas fotos), mirando los recortes de ese trozo de plano"""
    import os
    from PIL import Image
    import plantas, verificador as ve
    a = q["eje"]; P = np.array([[0, 0, z] for _ in range(9) for z in np.linspace(0.25, min(2.0, H - 0.3), 6)], float); P[:, 1 - a] = np.repeat(np.linspace(q["u0"] + 0.1, q["u1"] - 0.1, 9), 6); P[:, a] = q["d"]; V = []
    for i, c in enumerate(cams):
        d = c.C - P.mean(0); h = d[a] * q["lado"]
        if h < 0.5: continue
        u, v, z = c.proyectar(P); m = (z > 0.2) & (u > 0) & (v > 0) & (u < c.w) & (v < c.h)
        if m.mean() < 0.4: continue
        V.append((float(m.mean()) * (h / float(np.linalg.norm(d))) ** 0.5, i, [int(max(0, u[m].min())), int(max(0, v[m].min())), int(min(c.w, u[m].max())), int(min(c.h, v[m].max()))]))
    F, ya = [], []
    for s, i, b in sorted(V, reverse=True):
        if any(abs(i - j) < max(3, len(cams) // 40) for j in ya) or min(b[2] - b[0], b[3] - b[1]) < 60: continue
        c = cams[i]; im = np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")); F.append(Image.fromarray(np.rot90(im[b[1]:b[3], b[0]:b[2]], ve.giro(c)).copy())); ya.append(i)
        if len(F) == n: break
    if not F: return 0.0, 0
    en_fotos.F = F; return float(plantas._notas(ve._siglip(), F, QUE)["espejo"]), len(F)


def _cruces(cams, X, q, margen=0.15):
    """por qué punto del plano mira cada cámara a cada punto de X: → (u, z, cuáles) de todas las miradas que lo ven, con la cámara delante del plano"""
    import geometria as g
    a, U, Z, I = q["eje"], [], [], []
    for c in cams:
        h = (c.C[a] - q["d"]) * q["lado"]
        if h < 0.10: continue
        ok = g.visibles(c, X, margen=margen, tol=0.05)[0]; c.libre()
        if not ok.any(): continue
        P = X[ok]; s = h / (h + (q["d"] - P[:, a]) * q["lado"]); K = c.C + (P - c.C) * s[:, None]; U.append(K[:, 1 - a]); Z.append(K[:, 2]); I.append(np.flatnonzero(ok))
    return (np.concatenate(U), np.concatenate(Z), np.concatenate(I)) if U else (np.zeros(0), np.zeros(0), np.zeros(0, int))


def _voxeles(X, v): k, i = np.unique(np.floor(X / v).astype(np.int64), axis=0, return_inverse=True); i = i.ravel(); n = np.bincount(i); return np.stack([np.bincount(i, X[:, j]) / n for j in range(3)], 1), i


def tramos(U, pa, paso=0.10, minimo=0.55):
    """U: por dónde cruza el plano cada mirada a lo de detrás; pa: si eso tiene su pareja delante → [(de, a, miradas)] donde casi todo la tiene"""
    n0 = math.floor(U.min() / paso); i = (np.floor(U / paso) - n0).astype(int); to, si = np.bincount(i).astype(float), np.bincount(i, pa).astype(float); to, si = (ndimage.uniform_filter1d(z, 3, mode="constant") for z in (to, si)); b = (si > minimo * to) & (to > 0.02 * to.max()); L, n = ndimage.label(b); T = []
    for k in range(1, n + 1):
        j = np.flatnonzero(L == k)
        if len(j) * paso >= 0.35: T.append(((n0 + j[0]) * paso, (n0 + j[-1] + 1) * paso, float(to[j].sum())))
    return T


def afinar(X, C, q, cams, H):
    """el rectángulo del espejo y su sitio exacto. Lo de detrás que tiene su pareja delante se ve por el espejo: por donde pasan esas miradas, hay espejo"""
    from scipy.spatial import cKDTree
    a, s = q["eje"], q["lado"]; m = (X[:, 2] > 0.12) & (X[:, 2] < H - 0.12); V, _ = _voxeles(X[m], 0.08); de = (V[:, a] - q["d"]) * s; D, T = V[de < -0.25], cKDTree(V[de > 0.05])
    if len(D) < 50: return None
    def reflejo(d): R = D.copy(); R[:, a] = 2 * d - R[:, a]; return T.query(R, distance_upper_bound=0.12)[0]
    ce = (D[:, 1 - a] > q["u0"] - 0.3) & (D[:, 1 - a] < q["u1"] + 0.3); me = max(np.arange(q["d"] - 0.08, q["d"] + 0.081, 0.01), key=lambda d: float(np.clip(0.12 - np.where(np.isfinite(k := reflejo(d)[ce]), k, 0.12), 0, None).sum())); par = np.isfinite(reflejo(me)); q = dict(q, d=float(me))
    if par.sum() < 40: return None
    pl = [(en_el_plano(X, dict(q, d=float(d)), H), -abs(float(d) - q["d"]), float(d)) for d in q["d"] + s * np.arange(-0.10, 1.35, 0.05)]; ya = max((z for z in pl if abs(z[2] - q["d"]) < 0.13), default=(0, 0, 0)); mj = max(pl)
    if ya[0] < 0.30 and mj[0] > max(0.40, 1.4 * ya[0]):                       # la cámara no mide bien dentro de un espejo (ve la habitación encogida o estirada): el espejo está donde hay pared
        t_ = np.abs(X[:, a] - mj[2]) < 0.10; t_ &= (X[:, 1 - a] > q["u0"] - 0.4) & (X[:, 1 - a] < q["u1"] + 0.4) & (X[:, 2] > 0.2) & (X[:, 2] < H - 0.15); h, e = np.histogram(X[t_, a], bins=20); q["d"] = float((e[np.argmax(h)] + e[np.argmax(h) + 1]) / 2); q["corrido"] = round(abs(q["d"] - float(me)), 2)
    U, Z, I = _cruces(cams, D, q); pa = par[I] if len(I) else np.zeros(0, bool)
    if pa.sum() < 200: return None
    tr = tramos(U, pa) if CFG.get("espejo_por_tramos", True) else []
    U, Z = U[pa], Z[pa]
    if tr:                                                                    # (29 dic) en el sitio del espejo, casi todo lo de detrás tiene su pareja delante. Un armario de dos puertas de espejo se comía la pared de al lado, cuatro metros: con ella se iba la pared y la habitación salía 57 cm más estrecha
        tr = max(tr, key=lambda r: (en_el_plano(X, dict(q, u0=r[0], u1=r[1]), H) + 0.02) * r[2] ** 0.5); k = (U > tr[0]) & (U < tr[1]); q = dict(q, tramo=(round(tr[0], 2), round(tr[1], 2)))
        if k.sum() < 200: return None
        U, Z = U[k], Z[k]
    k = (Z > -0.02) & (Z < H + 0.02); U, Z = U[k], Z[k]; n0 = math.floor(U.min() / 0.05); hu = np.bincount((np.floor(U / 0.05) - n0).astype(int)).astype(float); hu = ndimage.uniform_filter1d(hu, 3); b = hu > 0.12 * np.percentile(hu[hu > 0], 80); L, n = ndimage.label(b); i = int(np.argmax(ndimage.sum(hu, L, range(1, n + 1)))) + 1; j = np.flatnonzero(L == i); u0, u1 = (n0 + j[0]) * 0.05, (n0 + j[-1] + 1) * 0.05
    e = (U > u0) & (U < u1); z0, z1 = np.percentile(Z[e], 1.0), np.percentile(Z[e], 99.0); return dict(q, u0=float(u0), u1=float(u1), z0=float(z0), z1=float(z1), miradas=int(e.sum()))


def es_grande(an, al):
    """(26 dic) una puerta de armario o un espejo de pie, no uno de encima de la chimenea: en un salón, un «espejo» de 40 × 56 cm en mitad de la habitación se llevó la sexta parte de la nube, con la tele, su mueble y una mesita (48458202: 59,6). Los dos de verdad vistos hasta ahora, 3,95 × 1,78 y 1,90 × 1,57"""
    return an >= 0.4 and al >= 0.85 and an * al >= 0.6


def quitar(t, X, C, H, cams):
    """→ (qué puntos son de verdad, los espejos). Lo que está detrás de un espejo y se mira a través de él no existe"""
    vale = np.ones(len(X), bool); E = []
    for q in buscar(X, C, H, np.array([c.C for c in cams])):
        if q["capas"] < 7 or q["capa"] > 0.65 or q["pico"] < 0.27: continue
        if any(z["eje"] == q["eje"] and abs(z["d"] - q["d"]) < 0.3 and min(z["u1"], q["u1"]) - max(z["u0"], q["u0"]) > 0 for z in E): continue
        p, n = en_fotos(cams, q, H)
        if n < 2 or p < 0.80: continue
        r = afinar(X[vale], C[vale], q, cams, H)
        if r is None or not es_grande(r["u1"] - r["u0"], r["z1"] - r["z0"]):
            if r: t.log(f"espejo en el plano {'xy'[r['eje']]} = {r['d']:.2f}: se queda en {r['u1'] - r['u0']:.2f} × {r['z1'] - r['z0']:.2f} m, no es de cuerpo entero: no se quita nada")
            continue
        if r["u1"] - r["u0"] < 0.7 * (q["u1"] - q["u0"]):                    # se ha quedado en un trozo: que se vea espejo también ahí
            p, n = en_fotos(cams, r, H)
            if n < 2 or p < 0.80: t.log(f"espejo en el plano {'xy'[r['eje']]} = {r['d']:.2f}, de {r['u0']:.2f} a {r['u1']:.2f}: en las fotos no lo parece ({p:.2f}): no se quita nada"); continue
        a = r["eje"]; de = (X[:, a] - r["d"]) * r["lado"]; k = np.flatnonzero(vale & (de < -0.12)); V, i = _voxeles(X[k], 0.12); U, Z, I = _cruces(cams, V, r); m = (U > r["u0"] - 0.08) & (U < r["u1"] + 0.08) & (Z > r["z0"] - 0.10) & (Z < r["z1"] + 0.10); si, to = np.bincount(I, m, minlength=len(V)), np.bincount(I, minlength=len(V))
        f = np.where(to > 0, si / np.maximum(1, to), 0.0); fuera = f[i] > 0.5; vale[k[fuera]] = False; r["foto"] = round(p, 2); r["quitados"] = int(fuera.sum()); E.append({c_: (round(v_, 3) if isinstance(v_, float) else v_) for c_, v_ in r.items()})
        t.log(f"espejo de {r['u1'] - r['u0']:.2f} × {r['z1'] - r['z0']:.2f} m en el plano {'xy'[a]} = {r['d']:.2f} (de {r['u0']:.2f} a {r['u1']:.2f}; {p:.2f} en {n} fotos): lo que se ve dentro no existe, fuera {fuera.sum()} puntos de {len(X)}")
    return vale, E


def dentro(E, b, cams=None):
    """¿esa caja está dentro de un espejo? Su centro, detrás del plano y a la vista solo por él. El propio armario, que tiene la cara en el plano, no"""
    for q in E or []:
        a, s = q["eje"], q["lado"]; c = np.array([b["cx"], b["cy"], (b["z0"] + b["z1"]) / 2]); de = (c[a] - q["d"]) * s
        if de > -0.12: continue
        cs, sn = abs(math.cos(b["yaw"])), abs(math.sin(b["yaw"])); h = (b["sx"] * cs + b["sy"] * sn) / 2 if a == 0 else (b["sx"] * sn + b["sy"] * cs) / 2
        if de + h > -0.14 and h < 0.5 and b["z1"] - b["z0"] > 1.2: continue                      # el armario: su cara es el espejo
        if cams is None:
            if q["u0"] - 1.5 < c[1 - a] < q["u1"] + 1.5: return True
            continue
        U, Z, I = _cruces(cams, c[None], q, margen=0.35)
        if len(U) and np.mean((U > q["u0"] - 0.1) & (U < q["u1"] + 0.1) & (Z > q["z0"] - 0.15) & (Z < q["z1"] + 0.15)) > 0.5: return True
    return False
