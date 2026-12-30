"""(30 dic) Una cuna mide 1,20 × 0,60. El detector la llama cama, y como «una cama de un metro veinte no existe» se alargaba a 1,95: salía otra cama atravesando la grande (47333838)."""
import math
import numpy as np

QUE = {"cuna": ["a baby crib with white bars", "a wooden baby cot with bars and a small mattress"], "cama": ["a double bed with a duvet", "a single bed"], "sofa": ["a sofa", "an armchair"], "mueble": ["a table", "a chest of drawers", "a cardboard box"], "pared": ["a plain wall", "a curtain"]}
DE = {"blanca": ["a baby crib with white painted bars"], "madera": ["a baby crib made of natural light wood"], "oscura": ["a baby crib made of dark brown wood"], "gris": ["a baby crib with gray painted bars"]}
TONO = {"blanca": [238, 236, 231], "madera": [206, 170, 124], "oscura": [96, 62, 40], "gris": [150, 150, 148]}


SABANA = {"blanca": (["a baby crib with a white sheet on the mattress"], None), "azul": (["a baby crib with a blue sheet on the mattress"], [150, 178, 222]), "rosa": (["a baby crib with a pink sheet on the mattress"], [232, 180, 192]), "gris": (["a baby crib with a gray sheet on the mattress"], [176, 176, 178]), "amarilla": (["a baby crib with a yellow sheet on the mattress"], [236, 218, 150]), "verde": (["a baby crib with a green sheet on the mattress"], [172, 206, 168]), "beige": (["a baby crib with a beige sheet on the mattress"], [226, 210, 184])}


def mide_como_cuna(b):
    a, l = sorted((b["sx"], b["sy"])); return 0.45 <= a <= 0.88 and 0.95 <= l <= 1.55


def _fotos(cams, o, X, C):
    import plantas, verificador
    F = [f[0].convert("RGB") for f in verificador.recortes(cams, o, X, n=5)]; return plantas._notas(verificador._siglip(), F, C) if F else None


def _dentro(b, X, m=0.0): c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; return d @ [c, s] / (b["sx"] / 2 + m), d @ [-s, c] / (b["sy"] / 2 + m)


def marcar(t, objs, cams, X, notas=None):
    """las camas que miden como una cuna, si las fotos dicen que lo son → cuántas"""
    n = 0; notas = notas or (lambda o, C: _fotos(cams, o, X, C))
    for o in objs:
        if o["tipo"] != "cama" or o.get("cuna") or not mide_como_cuna(o["caja"]): continue
        q = notas(o, QUE)
        if not q or q["cuna"] < 0.6: continue
        k = notas(o, DE) or {"blanca": 1.0}; k = max(k, key=k.get); sa = notas(o, {x: v[0] for x, v in SABANA.items()}) or {}; o["cuna"] = dict(de=k); o["nombre"] = "cuna"; n += 1
        if sa and max(sa.values()) > 0.45: o["cuna"]["sabana"] = max(sa, key=sa.get)      # de noche, con la bombilla, una azul se mide gris
        t.log(f"cama de {o['caja']['sx']:.2f} × {o['caja']['sy']:.2f} m: es una cuna ({q['cuna']:.2f}), {k}")
    return n


def detalle(t, o, X, N, C):
    """la altura del colchón y de la barandilla, y el color de la sábana, de la nube"""
    b = o["caja"]; u, v = _dentro(b, X); den = (np.abs(u) < 0.85) & (np.abs(v) < 0.80) & (X[:, 2] > 0.18) & (X[:, 2] < 0.75) & (N[:, 2] > 0.85); zc = 0.45; co = [225, 226, 228]
    if den.sum() > 80:
        z = X[den, 2]; h, e = np.histogram(z, np.arange(0.18, 0.76, 0.02)); h = np.convolve(h, [1, 1, 1], "same"); i = int(h.argmax()); zc = float(np.clip(e[i] + 0.01, 0.22, 0.62)); m = den & (np.abs(X[:, 2] - zc) < 0.05); co = [int(x) for x in np.median(C[m].astype(float), 0)] if m.sum() > 40 else co
    if SABANA.get(o["cuna"].get("sabana"), (0, None))[1]: co = [int(np.clip(x, 0, 245)) for x in SABANA[o["cuna"]["sabana"]][1]]
    u, v = _dentro(b, X, 0.05); bo = (np.maximum(np.abs(u), np.abs(v)) > 0.80) & (np.maximum(np.abs(u), np.abs(v)) < 1.0) & (X[:, 2] > zc + 0.1) & (X[:, 2] < 1.15); al = float(np.clip(np.percentile(X[bo, 2], 93), max(0.78, zc + 0.25), min(1.0, max(0.86, b["z1"] + 0.14)))) if bo.sum() > 150 else 0.86      # (la nube del armario de al lado la subía a un metro)
    b["z0"] = 0.0; b["z1"] = al; o["cuna"].update(alto=round(al, 3)); o["cama"] = dict(clase="cuna", alto_colchon=round(zc, 3), color_colcha=co, color_armazon=list(TONO[o["cuna"]["de"]]), almohadas=[], con_cabecero=False); o["frente"] = "y0" if b["sy"] >= b["sx"] else "x0"; o["texturas"] = {}
    t.log(f"{o.get('nombre')}: colchón a {zc:.2f} m, barandilla a {al:.2f}, sábana {co}")
