"""(26 dic) El piecero de la cama: la tabla o los barrotes de los pies. Solo se dibujaba si la clase de la cama salía muy clara, y nunca a su altura ni en su sitio: una cama con el suyo de barrotes se quedaba con la colcha colgando hasta el suelo.
Se busca en la nube, donde acaba la cama (la caja se queda a veces unos centímetros corta): una pieza de lado a lado, estrecha y más alta que la colcha; y se confirma en las fotos."""
import math
import numpy as np
from PIL import Image
import camas
import verificador as ve
from comun import CFG

PIE = {"si": ["a bed with a wooden footboard at the foot end", "the footboard of a bed with vertical slats", "a bed with a high foot end"], "no": ["the foot of a bed covered by a duvet", "a mattress on a bed base without a footboard", "a bedspread hanging over the end of a bed"], "otro": ["a chest at the foot of a bed", "a desk", "a sofa", "a wardrobe"]}
TIPO = {"barrotes": ["a bed footboard with vertical wooden slats", "a slatted footboard"], "madera": ["a bed with a solid wooden footboard", "a wooden panel footboard"], "metal": ["a metal bed footboard with bars", "a wrought iron foot end"], "tapizado": ["a bed with an upholstered fabric footboard", "a padded footboard"]}


def en_la_nube(X, c0, p, q, L, A, zc, antes=0.12, despues=0.34):
    """→ dict(d: dónde está respecto a los pies de la caja, alto, cubre: qué parte del ancho se le ve, grueso) o None. c0, p, q, L, A: camas.ejes; X: puntos de la casa"""
    u, v, z = (X[:, :2] - c0) @ p - L, (X[:, :2] - c0) @ q, X[:, 2]; m = (u > -antes) & (u < despues) & (np.abs(v) < 0.97 * A) & (z > zc + 0.05) & (z < zc + 0.65); s = (u > -L * 0.9) & (u < -0.25) & (np.abs(v) < 0.7 * A) & (np.abs(z - zc) < 0.22)
    if m.sum() < 40: return None
    base = float(np.percentile(z[s], 80)) if s.sum() > 100 else zc; todo = (u > -antes) & (u < despues + 0.25) & (np.abs(v) < 0.97 * A) & (z > zc + 0.05) & (z < zc + 0.9); U, Z = u[todo], z[todo]; u, v, z = u[m], v[m], z[m]; me = None
    for d in np.arange(-antes, despues - 0.05, 0.01):
        k = (u > d) & (u < d + 0.10); col = np.clip(((v / A + 1) / 2 * 10).astype(int), 0, 9); n = np.bincount(col[k], minlength=10); alto = np.array([np.percentile(z[k & (col == i)], 85) if n[i] >= 3 else 0.0 for i in range(10)]); hay = alto > base + 0.045
        if hay.sum() >= 5 and (me is None or (hay.sum(), n[hay].sum()) > me[0]): me = ((int(hay.sum()), int(n[hay].sum())), float(d), float(np.median(alto[hay])), k)
    if me is None: return None
    (c, n), d, al, k = me; fuera = ((U > d + 0.13) | (U < d - 0.03)) & (Z > al - 0.05)      # es una tabla: ni delante ni detrás sigue a esa altura (si no, es un escritorio o el respaldo de un sofá)
    if fuera.sum() > 0.8 * n: return None
    return dict(d=round(float(np.median(u[k])), 3), alto=round(al, 3), cubre=c / 10, sale=round(al - base, 3), n=n)


def fotos(cams, o, c0, p, q, L, A, zc, n=4):
    """las fotos donde se ven bien los pies de la cama, con su recuadro"""
    Q = np.array([[*(c0 + p * (L + 0.05) + q * A * v), z] for v in np.linspace(-1, 1, 7) for z in np.linspace(0.15, zc + 0.30, 5)]); V = []
    for i, k in enumerate(cams):
        x, y, z = k.proyectar(Q); m = (z > 0.25) & (x > 0) & (y > 0) & (x < k.w) & (y < k.h)
        if m.mean() < 0.55: continue
        r = float(np.linalg.norm(k.C[:2] - (c0 + p * L))); a = (x[m].max() - x[m].min()) * (y[m].max() - y[m].min()) / (k.w * k.h); V.append((float(m.mean()) * min(1.0, 3 * a) * min(1.0, 2.5 / max(0.5, r)), i, (float(max(0, x[m].min())), float(max(0, y[m].min())), float(min(k.w, x[m].max())), float(min(k.h, y[m].max())))))
    out = []
    for s, i, b in sorted(V, reverse=True):
        if any(abs(i - j) < max(4, len(cams) // 30) for _, j, _ in out): continue
        out.append((s, i, b))
        if len(out) == n: break
    F = []
    for _, i, b in out:
        k = cams[i]; mx, my = 0.10 * (b[2] - b[0]), 0.12 * (b[3] - b[1]); im = k.imagen(); z = im[int(max(0, b[1] - my)):int(b[3] + my), int(max(0, b[0] - mx)):int(b[2] + mx)]; k.libre()
        if min(z.shape[:2]) > 40: F.append(Image.fromarray(np.ascontiguousarray(np.rot90(z, ve.giro(k)))))
    return F


def poner(t, o, cams, X, C, notas=None):
    """→ o["cama"]["piecero"] = dict(tipo, alto, color, paso) y la cama llega hasta él"""
    d = o["cama"]; c0, p, q, L, A = camas.ejes(o); zc = d.get("alto_colchon", 0.5); r = en_la_nube(X, c0, p, q, L, A, zc)
    if d.get("clase") in ("sofa_cama",) or d.get("costado_n") or d.get("costado_p"): return False
    F = fotos(cams, o, c0, p, q, L, A, zc)
    if not F: return False
    if notas is None:
        import plantas
        notas = lambda D: plantas._notas(ve._siglip(), F, D)
    n = notas(PIE); s = n["si"]; t.log(f"  piecero: en las fotos {s:.2f} (sin él {n['no']:.2f}, otra cosa {n['otro']:.2f}); en la nube " + (f"a {100 * r['d']:+.0f} cm de los pies, hasta {r['alto']:.2f} m, {r['cubre']:.0%} del ancho" if r else "no")); hay = s > 0.62 and s > 1.6 * n["no"] or r is not None and s > 0.30 and s > n["no"]
    if not hay: d.pop("piecero", None); d["con_piecero"] = False; return False
    k = notas(TIPO); ca = (d.get("cabecero") or {}).get("tipo") or d.get("clase"); k = {a: b * (1.5 if a == {"tapizada": "tapizado", "canales": "tapizado", "capitone": "tapizado", "liso": "tapizado"}.get(ca, ca) else 1.0) for a, b in k.items()}; ti = max(k, key=k.get)      # casi siempre va a juego con el cabecero
    co = d.get("color_armazon") or d.get("color_cabecero") or d.get("color_base") or [150, 108, 70]; al = r["alto"] if r else zc + 0.20
    if r:
        u, v, z = (X[:, :2] - c0) @ p - L, (X[:, :2] - c0) @ q, X[:, 2]; m = (np.abs(u - r["d"]) < 0.06) & (np.abs(v) < A) & (z > zc + 0.04) & (z < al + 0.05)
        if m.sum() > 60 and not (d.get("cabecero") or d.get("color_armazon")): co = [int(x) for x in np.median(C[m], 0)]
        if abs(r["d"]) > 0.02:                                                # la caja se quedaba corta (o se pasaba): los pies están donde él
            b = o["caja"]; e = float(np.clip(r["d"], -0.12, 0.30)); eje = "sx" if o["frente"][0] == "x" else "sy"; b[eje] = float(b[eje] + e); b["cx"], b["cy"] = float(b["cx"] + p[0] * e / 2), float(b["cy"] + p[1] * e / 2); t.log(f"  la cama llega hasta su piecero: {2 * L:.2f} → {2 * L + e:.2f} m")
    d["piecero_visto"] = dict(tipo=ti, alto=round(float(np.clip(al, zc + 0.08, zc + 0.60)), 3), color=[int(x) for x in co], paso=(d.get("cabecero") or {}).get("paso")); d["con_piecero"] = True; d.pop("piecero", None); t.log(f"  piecero de {ti} ({min(1.0, k[ti]):.2f}), {d['piecero_visto']['alto']:.2f} m de alto, {d['piecero_visto']['color']}"); return True
