"""(24 dic) Las molduras que recorren las paredes a una misma altura: la de media pared (la que evita que las sillas rocen), la de colgar cuadros y la escayola junto al techo. En la foto son
dos rayas finas y seguidas, una clara y otra oscura, a pocos centímetros. Solo valen si la misma altura se repite en un buen trecho de pared."""
import math
import numpy as np
from scipy import ndimage
from comun import CFG


def rayas(im, lib, px, donde=False):
    """→ (qué parte del ancho libre cruza una raya en cada fila, cuántas columnas libres hay en cada fila) o, si se pide, dónde"""
    L = np.asarray(im, np.float32).mean(2); L = ndimage.gaussian_filter1d(L, 0.045 * px, axis=1); L = ndimage.gaussian_filter1d(L, 0.8, axis=0); d = np.zeros_like(L); d[2:-2] = L[4:] - L[:-4]; m = ndimage.binary_erosion(np.pad(lib, ((4, 4), (6, 6))), np.ones((9, 13)))[4:-4, 6:-6]
    f = ndimage.gaussian_filter1d(np.where(m, np.abs(d), 0), 0.12 * px, axis=0) / np.maximum(ndimage.gaussian_filter1d(m.astype(np.float32), 0.12 * px, axis=0), 1e-3); fu = np.where(m, np.abs(d) > np.maximum(2.2, 2.4 * f), False)
    fu = ndimage.maximum_filter1d(fu, 3, axis=0) & m; n = m.sum(1)
    if donde: return fu
    return fu.sum(1) / np.maximum(n, 1), n


def de_pared(im, lib, px, minimo=0.42):
    """→ [dict(z: centro, arriba, alto, largo: metros en los que se ve)] desde el suelo: rayas juntas, o una sola muy seguida"""
    h = im.shape[0]; f, n = rayas(im, lib, px); f = np.where(n > 0.30 * px, f, 0); P = [r for r in range(2, h - 2) if f[r] >= minimo and f[r] == f[max(0, r - 3):r + 4].max()]; Q = []
    for r in P:
        if not Q or r - Q[-1][-1] > 0.075 * px or r - Q[-1][0] > 0.15 * px: Q.append([r])
        else: Q[-1].append(r)
    out = []
    for q in Q:
        al = (q[-1] - q[0]) / px; mx = max(f[i] for i in q)
        if mx < 0.6 and (len(q) < 2 or al < 0.02): continue
        r = (q[0] + q[-1]) / 2; k = lib[q[0]:q[-1] + 1]; c = np.asarray(im)[q[0]:q[-1] + 1][k]; me = int(r); fo = [np.asarray(im)[a:b][lib[a:b]] for a, b in ((max(0, q[0] - int(.09 * px)), max(1, q[0] - int(.04 * px))), (min(h - 1, q[-1] + int(.04 * px)), min(h, q[-1] + int(.09 * px))))]; fo = [f_ for f_ in fo if len(f_) > 30]
        ce = np.asarray(im)[me - 1:me + 2][lib[me - 1:me + 2]]; os_ = bool(fo and len(ce) > 20 and np.median(ce.mean(1)) < 0.58 * min(np.median(f_.mean(1)) for f_ in fo)); c = ce if os_ else c      # (24 dic) una tira oscura (un listón negro entre azulejos) no es una moldura pintada de blanco
        out.append(dict(oscura=os_, fuerza=float(mx), z=(h - r) / px, arriba=(h - q[0]) / px, alto=al if al >= 0.02 else None, largo=float(max(f[i] * n[i] for i in q) / px), color=[int(v) for v in np.percentile(c, 60, axis=0)] if len(c) else None))
    return out


def de_alfeizar(im, lib, px, z, ventanas, cerca=0.40):
    """(25 dic) ¿la raya a esa altura es la repisa de una ventana, que asoma por los lados? Sí, si está a la altura de su borde de abajo y casi toda la raya cae al lado de la ventana"""
    V = [v for v in ventanas if v["z0"] > 0.4 and abs(v["z0"] - z) < 0.06]
    if not V: return False
    r = int(im.shape[0] - z * px); c = np.where(rayas(im, lib, px, True)[max(0, r - 3):r + 4].any(0))[0] / px
    return len(c) > 0 and float(np.mean([any(v["u0"] - cerca < u < v["u1"] + cerca for v in V) for u in c])) > 0.6


def poner(t, esc, PA, H):
    """PA: {pared: (imagen enderezada, dónde está libre, px)} → esc["molduras"] = [dict(z, alto, color, tipo)] y, si se ve su canto, la altura del rodapié"""
    V = {k: de_pared(*v) for k, v in PA.items()}; T = [dict(q, pared=k) for k, L in V.items() for q in L if 0.05 < q["z"] < H - 0.025]; M = []; ro = None
    VE = {w["nombre"]: w.get("ventanas") or [] for w in esc.get("paredes") or []} if CFG.get("raya_de_alfeizar", True) else {}; no = [q for q in T if VE.get(q["pared"]) and de_alfeizar(*PA[q["pared"]], q["z"], VE[q["pared"]])]
    if no: T = [q for q in T if not any(q is x for x in no)]; t.log("rayas que son la repisa de una ventana: " + ", ".join(f"{q['pared']} a {q['z']:.2f} m" for q in no))

    def libre(z):                                                             # cuánta pared se veía a esa altura, tenga o no la raya
        li = 0.0
        for im, lib, px in PA.values():
            r = int(im.shape[0] - z * px)
            if 4 < r < im.shape[0] - 4: li += float(lib[r - 3:r + 4].all(0).sum()) / px
        return li
    while T:
        g_ = max(([q for q in T if abs(q["z"] - c["z"]) < 0.075] for c in T), key=lambda L: sum({q["pared"]: q["largo"] for q in L}.values())); pe = {q["pared"]: q for q in sorted(g_, key=lambda q: q["largo"])}; L = list(pe.values()); w_ = [q["largo"] for q in L]; z = float(np.average([q["z"] for q in L], weights=w_)); la = sum(w_); T = [q for q in T if abs(q["z"] - z) >= 0.12]; li = libre(z)
        cl_ = [q["largo"] for q in L if q.get("fuerza", 0) >= 0.80]; ok = la >= max(1.1, 0.34 * li) and (len(L) >= 2 or la > 1.9) or len(cl_) >= 2 and sum(cl_) >= 0.75 and la >= 0.2 * li and not 1.32 < z < 1.95 or bool(M) and max([q.get("fuerza", 0) for q in L] or [0]) >= (0.70 if z < 0.36 else 0.80) and la >= max(0.45, (0.3 if z < 0.36 else 0.4) * li) and (0.55 < z < 1.25 or z < 0.36); al = [q["alto"] for q in L if q["alto"]]; c = [q["color"] for q in L if q["color"]]
        if li < 0.5 * la: ok = False                                          # (24 dic) una raya donde no se ve pared a los dos lados es el borde de lo que se vio, no una moldura
        if 1.25 < z < 1.85 and not (la >= 0.6 * li and la > 2.5): ok = False      # (24 dic) a esa altura no van molduras: suele ser el borde de un frente de cocina, un cabecero o lo de la habitación de al lado
        t.log(f"raya seguida a {z:.2f} m: {la:.1f} de {li:.1f} m de pared, en {len(L)} pared(es){'' if ok else ' — no llega'}")
        if not ok: continue
        if z < 0.36: ro = ro or dict(alto=round(float(np.average([q["arriba"] for q in L], weights=w_)), 3), largo=la); continue
        if z < 0.45 or any(abs(m["z"] - z) < 0.2 for m in M): continue
        os_ = sum(q["largo"] for q in L if q.get("oscura")) > 0.5 * la; c = [q["color"] for q in L if q["color"] and q.get("oscura")] if os_ else c
        M.append(dict(oscura=os_, z=round(z, 3), alto=round(float(np.clip((np.median(al) if al else 0.045) + 0.01, 0.035, 0.12)), 3), color=[int(v) for v in np.median(c, 0)] if c else None, tipo="media" if z < 1.35 else "alta" if z < H - 0.13 else "techo"))
    esc["molduras"] = sorted(M, key=lambda m: m["z"]); return esc["molduras"], ro
