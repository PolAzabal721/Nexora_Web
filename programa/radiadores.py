"""(24 dic) Los radiadores: dónde empiezan y acaban de verdad, mirando su recuadro en las fotos (la nube los junta con lo que tienen al lado), y de qué clase son: de panel, de columnas o toallero."""
import math, os, numpy as np
from PIL import Image
import geometria as g
import muretes
import verificador as ve
from cojines import desgirar
from techos import _rayo

CLASE = {"panel": ["a flat white panel radiator", "a compact radiator with fine vertical grooves"], "columnas": ["an old cast iron column radiator", "a tubular column radiator"], "aluminio": ["an aluminium sectional radiator"], "toallero": ["a towel rail radiator in a bathroom"]}


def medir(o, cams, pared, detectar, fotos=6, tapan=None):
    """→ (u0, u1, z0, z1, nº de fotos) en metros de su pared, o None. pared: (a, eu, nor, L)"""
    a, eu, nor, L = pared; b = o["caja"]; c0 = np.array([b["cx"], b["cy"]]); d, u = float((c0 - a) @ nor), float((c0 - a) @ eu); r = max(b["sx"], b["sy"]) / 2; G = np.array([[*(a + eu * (u + f * r) + nor * max(d, 0.05)), z] for f in np.linspace(-0.95, 0.95, 9) for z in (b["z0"] + 0.1, (b["z0"] + b["z1"]) / 2, b["z1"] - 0.05)]); C = []
    for i, c in enumerate(cams):
        if (c.C[:2] - a) @ nor < 0.4: continue
        ok, x, y, _ = g.visibles(c, G, 0.12, 0.25); c._prof = None; di = float(np.linalg.norm(c.C - G.mean(0))); fr = abs(float((c.C[:2] - c0) @ nor)) / max(0.2, float(np.hypot(*(c.C[:2] - c0))))
        if ok.mean() > 0.3 and di > 0.7: C.append((ok.mean() * min(1.0, 2.2 / di) * (0.4 + 0.6 * fr), i))
    S = []
    for p, i in sorted(C, reverse=True):
        if all(abs(i - j) > max(4, len(cams) // 40) for j in S): S.append(i)
        if len(S) == fotos: break
    A, B, Z0, Z1 = [], [], [], []
    for i in S:
        c = cams[i]; k = ve.giro(c); im = np.ascontiguousarray(np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k)); h, w = im.shape[:2]

        def en_pared(x, y):
            v = _rayo(c, desgirar((x, y), c.w, c.h, k)); den = float(v[:2] @ nor)
            if den > -0.05: return None
            t = float((a + nor * max(d, 0.05) - c.C[:2]) @ nor) / den; p = c.C + v * t; return float((p[:2] - a) @ eu), float(p[2])
        for et, s, u0, u1, v0, v1 in detectar(Image.fromarray(im), ("radiator.",)):
            if s < 0.38 or "radiator" not in et: continue
            x0, x1, y0, y1 = u0 * w, u1 * w, (1 - v1) * h, (1 - v0) * h; q = [en_pared(x0, (y0 + y1) / 2), en_pared(x1, (y0 + y1) / 2), en_pared((x0 + x1) / 2, y0), en_pared((x0 + x1) / 2, y1)]
            if any(e is None for e in q): continue
            l_, r_ = sorted((q[0][0], q[1][0]))
            if min(r_, u + r) - max(l_, u - r) < 0.15 or r_ - l_ > 3.2 or not -0.2 < q[3][1] < 0.7 or q[2][1] > 1.9: continue
            if x0 > 4: A.append((l_, s))
            if x1 < w - 4: B.append((r_, s))
            if y1 < h - 4: Z0.append(q[3][1])
            if y0 > 4: Z1.append(q[2][1])
        c.libre()
    if not A or not B: return None
    u0, u1 = float(np.percentile([x for x, _ in A], 30)), float(np.percentile([x for x, _ in B], 70))       # lo que lo tapa solo puede acortarlo

    def a_la_vista(x0, x1):                                                   # ¿se ve ese trozo de pared en alguna foto? Si lo tapa un sofá, el radiador puede seguir por detrás
        if x1 - x0 < 0.06: return True
        q = np.array([[*(a + eu * x + nor * max(d, 0.05)), z] for x in np.linspace(x0, x1, 7) for z in np.linspace(b["z0"] + 0.12, b["z1"] - 0.05, 4)]); m = 0.0
        for i in S:
            k_ = g.visibles(cams[i], q, 0.12, 0.25)[0]; cams[i]._prof = None
            if tapan: k_ = k_ & ~g.cortado(cams[i].C, q, tapan)
            m = max(m, float(k_.mean()))
        return m > 0.55
    if u0 > u - r + 0.06 and not a_la_vista(u - r, u0 - 0.05): u0 = u - r
    if u1 < u + r - 0.06 and not a_la_vista(u1 + 0.05, u + r): u1 = u + r
    return (max(0.0, u0), min(L, u1), float(np.median(Z0)) if Z0 else b["z0"], float(np.median(Z1)) if Z1 else b["z1"], len(S)) if u1 - u0 > 0.3 else None


def poner(t, esc, cams, X, detectar):
    for o in esc["objetos"]:
        if o["tipo"] != "radiador": continue
        b = o["caja"]; c = np.array([b["cx"], b["cy"]]); al = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]) if b["sx"] >= b["sy"] else np.array([-math.sin(b["yaw"]), math.cos(b["yaw"])]); me = None
        for w in esc["paredes"]:
            a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"], float) - a))); eu = (np.array(w["b"], float) - a) / max(L, 1e-6); nor = np.array([eu[1], -eu[0]]); d, u = float((c - a) @ nor), float((c - a) @ eu)
            if -0.15 < d - muretes.delante(w, u) < 0.35 and -0.1 < u < L + 0.1 and abs(al @ eu) > 0.95 and (me is None or abs(d) < abs(me[0])): me = (d, (a, eu, nor, L)); ALTO_ = next((q["alto"] for q in w.get("muretes") or [] if q["u0"] < u < q["u1"]), None)
        if me:
            r = medir(o, cams, me[1], detectar, tapan=g.estorban(esc["objetos"], menos=(o,)))
            if r:
                a, eu, nor, L = me[1]; an, viejo = r[1] - r[0], 2 * max(b["sx"], b["sy"]) / 2; z0, z1 = float(np.clip(r[2], 0.03, 0.45)), float(np.clip(r[3], 0.3, 2.0))
                if (an < 0.82 * viejo or an > 1.18 * viejo) and z1 - z0 > 0.2:
                    p = a + eu * (r[0] + r[1]) / 2 + nor * max(me[0], 0.05); b["cx"], b["cy"] = float(p[0]), float(p[1]); b["sx" if b["sx"] >= b["sy"] else "sy"] = float(an); b["z0"], b["z1"] = z0, z1; t.log(f"{o.get('nombre')}: {viejo:.2f} → {an:.2f} m de largo, de {z0:.2f} a {z1:.2f} m de alto ({r[4]} fotos)")
            if ALTO_ and b["z1"] > ALTO_ - 0.05: k_ = b["z1"] - (ALTO_ - 0.06); b["z1"] = float(b["z1"] - k_); b["z0"] = float(max(0.08, b["z0"] - k_))      # debajo de la repisa
        try:
            import plantas
            F = [f[0] for f in ve.recortes(cams, o, X, n=3)]
            if F:
                q = plantas._notas(ve._siglip(), F, CLASE); k = max(q, key=q.get)
                if q[k] > 0.45: o["clase"] = k
                t.log(f"{o.get('nombre')}: de {k} ({q[k]:.2f})")
        except Exception as e_: t.log(f"clase de radiador: {e_}")
