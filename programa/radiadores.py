"""(24 dic) Los radiadores: dónde empiezan y acaban de verdad, mirando su recuadro en las fotos (la nube los junta con lo que tienen al lado), y de qué clase son: de panel, de columnas o toallero."""
import math, os, numpy as np
from PIL import Image
import geometria as g
import muretes
from comun import CFG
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


def ejes(b):
    """→ (centro, a lo largo, a lo hondo, largo, hondo) de la caja, en planta"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); e, f = np.array([c, s]), np.array([-s, c]); L, A = (e, f) if b["sx"] >= b["sy"] else (f, e); return np.array([b["cx"], b["cy"]]), L, A, max(b["sx"], b["sy"]), min(b["sx"], b["sy"])


def _a_la_pared(p, L, w):
    """a cuántos metros de p queda la pared w, si va en la misma dirección que L y pasa por detrás; None si no es la suya"""
    a = np.array(w["a"], float); e = np.array(w["b"], float) - a; la = float(np.hypot(*e))
    if la < 0.3: return None
    e = e / la; d = float((p - a) @ np.array([e[1], -e[0]])); return d if abs(float(e @ L)) > 0.95 and -0.06 < d < 0.6 and -0.1 < float((p - a) @ e) < la + 0.1 else None


def repetidos(t, objs, X, paredes=()):
    """(25 dic) El mueble bajo que es el propio radiador: un acumulador (una caja lisa de casi dos palmos de hondo) salía dos veces, como radiador y como mueble con sus puertas. Mide lo mismo de alto, cae encima de él y en su plano de delante no hay nada: lo que hay está más atrás
    → cuántos quita. Al radiador le deja lo hondo que es de verdad"""
    X = np.asarray(X, float); n = 0
    for r in [o for o in objs if o["tipo"] == "radiador"]:
        p, L, A, la, fo = ejes(r["caja"])
        for m in [o for o in objs if o["tipo"] in ("mueble_bajo", "armario", "mesita")]:
            q = m["caja"]
            if abs(q["z1"] - r["caja"]["z1"]) > 0.09 or q["z0"] > r["caja"]["z0"] + 0.2: continue
            c, s = math.cos(q["yaw"]), math.sin(q["yaw"]); K = np.array([[q["cx"] + a * q["sx"] / 2 * c - b * q["sy"] / 2 * s, q["cy"] + a * q["sx"] / 2 * s + b * q["sy"] / 2 * c] for a in (-1, 1) for b in (-1, 1)]) - p; u, w = K @ L, K @ A
            if min(u.max(), la / 2) - max(u.min(), -la / 2) < 0.8 * (u.max() - u.min()): continue
            ld = 1 if w.max() > -w.min() else -1; w = w * ld; f = float(w.max())
            if w.min() > fo / 2 + 0.05 or f < fo / 2 + 0.10: continue
            D = X[:, :2] - p; uu, ww = D @ L, D @ A * ld; k = (uu > u.min() + 0.03) & (uu < u.max() - 0.03) & (X[:, 2] > max(q["z0"], 0.05) + 0.05) & (X[:, 2] < q["z1"] - 0.05) & (ww > -0.12) & (ww < f + 0.06); h = np.histogram(ww[k], bins=np.arange(-0.12, f + 0.0601, 0.03))[0]; de = int(h[-4:].max()); i = int(h[:-4].argmax()) if len(h) > 5 else 0      # (los cuatro últimos: del plano de delante, dos dedos a cada lado)
            if len(h) <= 5 or h[i] < 150 or de > 0.3 * h[i]: continue
            fr = -0.12 + 0.03 * (i + 0.5); objs.remove(m); n += 1; de_ = [_a_la_pared(p, L, w_) for w_ in paredes]; de_ = [v for v in de_ if v is not None]; hondo = float(np.clip(fr + (min(de_, key=abs) if de_ else fo / 2), 0.06, 0.32)); r["hondo"] = round(hondo, 3); t.log(f"{m.get('nombre')}: es el propio {r.get('nombre')} (delante, a {100 * f:.0f} cm, {de} puntos; a {100 * fr:.0f} cm, {h[i]}): fuera; el radiador tiene {100 * hondo:.0f} cm de hondo")
    return n


def rayas(im, v, px):
    """las rayas de pie del frente enderezado: los canales de un panel, los elementos de uno de aluminio → (cuánto se marcan, en tanto por ciento; cada cuánto, en metros (0: no se repiten); cuánto se repiten) o None si no se ve bastante"""
    from scipy import ndimage
    h, R = v.shape[0], []
    for a, b in ((0.25, 0.45), (0.40, 0.60), (0.55, 0.75)):
        q, m = im[int(a * h):int(b * h)].astype(np.float32).mean(2), v[int(a * h):int(b * h)]; ok = m.mean(0) > 0.8; i = np.where(ok)[0]
        if len(i) < 0.25 * px: continue
        i = max(np.split(i, np.where(np.diff(i) > 3)[0] + 1), key=len)
        if len(i) < 0.25 * px: continue
        s = np.log(np.maximum((np.where(m, q, 0).sum(0) / np.maximum(m.sum(0), 1))[i[0]:i[-1] + 1], 5)); d = ndimage.gaussian_filter1d(s, 0.0015 * px) - ndimage.gaussian_filter1d(s, 0.03 * px); am = 100 * float(np.percentile(d, 92) - np.percentile(d, 8)); d = d - np.median(d); u = 2.2 * 1.48 * float(np.median(np.abs(d))) + 1e-4; d = np.clip(d, -u, u); d = d - d.mean(); n = len(d); K = min(n // 2, int(0.21 * px))
        A = np.array([0.0] + [float((d[:n - k] * d[k:]).sum() / max(1e-9, math.sqrt((d[:n - k] ** 2).sum() * (d[k:] ** 2).sum()))) for k in range(1, K)]); k0 = int(0.022 * px); C = [k for k in range(k0, min(K - 1, int(0.13 * px))) if A[k] >= A[k - 1] and A[k] >= A[k + 1] and A[k] > 0.12]
        S = {k: float(np.mean([A[max(1, j * k - 2):j * k + 3].max() for j in (1, 2, 3) if j * k + 3 < K])) for k in C}; m_ = max(S.values(), default=0.0); k = next((k for k in C if S[k] > 0.72 * m_), 0); R.append((am, k / px, S.get(k, 0.0)))
    if not R: return None
    am = float(np.median([r[0] for r in R])); B = sorted((r for r in R if r[1]), key=lambda r: -r[2]); return am, (B[0][1] if len(B) >= max(1, len(R) - 1) else 0.0), (B[0][2] if B else 0.0)


def frente_visto(o, cams, tapan, cen, px=400):
    """el frente del radiador enderezado, de la foto que mejor lo ve → (foto, lo que se ve). cen: el centro de la sala"""
    b = o["caja"]; p, L, A, la, fo = ejes(b); A = A if A @ (np.asarray(cen, float) - p) > 0 else -A; q = p + A * fo / 2; L = np.array([-A[1], A[0]]); im, _ = g.textura_nitida(cams, np.array([*(q - L * la / 2), b["z0"]]), np.array([*L, 0.0]), np.array([0, 0, 1.0]), la, b["z1"] - b["z0"], normal=np.array([*A, 0.0]), px_m=px, max_cams=1, tapan=tapan); return im, g.ULTIMA_MASCARA.copy()


def clase_por_rayas(k, r):
    """k: lo que dice el que reconoce fotos; r: rayas(...) → (clase, cada cuánto van los canales o None). Los de panel y los de aluminio los confunde siempre; las rayas, no"""
    if k == "toallero" or r is None: return k, None
    am, pa, cu = r
    if am < 3.2 and k != "columnas": return "liso", None
    if 0.070 <= pa <= 0.092 and am > 14 and cu > 0.35: return "aluminio", round(pa, 4)
    if 0.024 <= pa < 0.066 and cu > 0.3 and k != "columnas": return "panel", round(pa, 4)
    return k, None


def delante_de_su_pared(o, paredes):
    """(26 dic) medido unos centímetros por detrás del plano de su pared, el radiador quedaba dentro del muro y no se veía (tres de treinta y cuatro) → cuánto se ha movido"""
    c, L, A, an, ho = ejes(o["caja"]); me = None
    for w in paredes:
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; la = float(np.hypot(*e))
        if la < 0.3: continue
        e = e / la; n = np.array([e[1], -e[0]]); d, u = float((c - a) @ n), float((c - a) @ e)
        if abs(float(e @ L)) > 0.95 and -0.25 < d < 0.3 and -0.1 < u < la + 0.1 and (me is None or abs(d) < abs(me[0])): me = (d, n)
    if me is None or me[0] >= ho / 2: return 0.0
    k = ho / 2 + 0.008 - me[0]; o["caja"]["cx"], o["caja"]["cy"] = float(c[0] + me[1][0] * k), float(c[1] + me[1][1] * k); return k


COLOR = {"blanco": ["a white radiator", "a cream painted radiator on a wall"], "madera": ["a wooden radiator cover", "wooden furniture"], "color": ["a black radiator", "a grey metal radiator", "a brightly coloured radiator"], "otro": ["a wall", "a curtain", "a bed"]}


def pintura(c, notas):
    """(28 dic) un radiador blanco debajo de una ventana, a contraluz y con bombillas, salía de color madera: cuatro de veintinueve. Si se ve que es blanco, lo es; el dorado de verdad (0,43) se queda como está"""
    return [238, 237, 233] if notas["blanco"] > 0.47 and notas["blanco"] > 1.5 * notas["color"] else c


TOALLERO = {"cromado": ["a shiny chrome towel radiator", "a polished metal heated towel rail"], "blanco": ["a white towel radiator", "a white heated towel rail"], "negro": ["a black towel radiator", "a dark grey towel radiator"]}


def toallero(t, o, n, proporcion=0.85):
    """(30 dic) de qué es, y no más ancho que alto: en un baño pequeño se junta con lo que refleja"""
    b = o["caja"]; k = max(n, key=n.get); e = "sx" if b["sx"] >= b["sy"] else "sy"; al = b["z1"] - b["z0"]; v = b[e]
    if n[k] > 0.55 and k != "blanco": o["color"] = {"cromado": [186, 188, 192], "negro": [36, 36, 38]}[k]
    if v > al: b[e] = float(max(0.40, min(v, proporcion * al)))
    t.log(f"{o.get('nombre')}: toallero {k} ({n[k]:.2f})" + (f", {v:.2f} → {b[e]:.2f} m de ancho" if b[e] != v else ""))


def poner(t, esc, cams, X, detectar):
    for o in esc["objetos"]:
        if o["tipo"] != "radiador": continue
        if CFG.get("radiador_delante", True):
            k_ = delante_de_su_pared(o, esc["paredes"])
            if k_ > 0.03: t.log(f"{o.get('nombre')}: estaba metido en la pared, {100 * k_:.0f} cm hacia fuera")
        b = o["caja"]; c = np.array([b["cx"], b["cy"]]); al = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]) if b["sx"] >= b["sy"] else np.array([-math.sin(b["yaw"]), math.cos(b["yaw"])]); me = None
        for w in esc["paredes"]:
            a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"], float) - a))); eu = (np.array(w["b"], float) - a) / max(L, 1e-6); nor = np.array([eu[1], -eu[0]]); d, u = float((c - a) @ nor), float((c - a) @ eu)
            if -0.15 < d - muretes.delante(w, u) < 0.35 and -0.1 < u < L + 0.1 and abs(al @ eu) > 0.95 and (me is None or abs(d) < abs(me[0])): me = (d, (a, eu, nor, L)); ALTO_ = next((q["alto"] for q in w.get("muretes") or [] if q["u0"] < u < q["u1"]), None)
        if me:
            r = medir(o, cams, me[1], detectar, tapan=g.estorban(esc["objetos"], menos=(o,)))
            if r:
                a, eu, nor, L = me[1]; an, viejo = r[1] - r[0], 2 * max(b["sx"], b["sy"]) / 2; z0, z1 = float(np.clip(r[2], 0.03, 0.45 if r[2] < 0.58 else 1.3)), float(np.clip(r[3], 0.3, 2.1))      # (30 dic) un toallero va colgado, a media pared
                if (an < 0.82 * viejo or an > 1.18 * viejo) and z1 - z0 > 0.2:
                    p = a + eu * (r[0] + r[1]) / 2 + nor * max(me[0], 0.05); b["cx"], b["cy"] = float(p[0]), float(p[1]); b["sx" if b["sx"] >= b["sy"] else "sy"] = float(an); b["z0"], b["z1"] = z0, z1; t.log(f"{o.get('nombre')}: {viejo:.2f} → {an:.2f} m de largo, de {z0:.2f} a {z1:.2f} m de alto ({r[4]} fotos)")
            if ALTO_ and b["z1"] > ALTO_ - 0.05: k_ = b["z1"] - (ALTO_ - 0.06); b["z1"] = float(b["z1"] - k_); b["z0"] = float(max(0.08, b["z0"] - k_))      # debajo de la repisa
        try:
            import plantas
            F = [f[0] for f in ve.recortes(cams, o, X, n=3)]
            if F:
                if CFG.get("radiador_blanco", True) and min(o["color"]) < 225:
                    v_ = o["color"]; o["color"] = pintura(v_, plantas._notas(ve._siglip(), F, COLOR))
                    if o["color"] != v_: t.log(f"{o.get('nombre')}: es blanco, no {v_}")
                q = plantas._notas(ve._siglip(), F, CLASE); k = max(q, key=q.get)
                inf = ""
                if CFG.get("rayas_radiador", True):
                    m_ = esc["medidas"]["caja"]; r_ = rayas(*frente_visto(o, cams, g.estorban(esc["objetos"], menos=(o,)), ((m_["x0"] + m_["x1"]) / 2, (m_["y0"] + m_["y1"]) / 2)), 400); k2, pa_ = clase_por_rayas(k, r_); inf = "; de cerca no se ve" if r_ is None else f"; rayas {r_[0]:.0f} %" + (f" cada {1000 * r_[1]:.0f} mm ({r_[2]:.2f})" if r_[1] else "")
                    if k2 != k or pa_: k = k2; q[k] = 1.0
                    if pa_: o["paso"] = pa_
                if o.get("hondo", 0) > 0.13 and k in ("panel", "liso"): k = "liso"; q[k] = 1.0
                if q[k] > 0.45: o["clase"] = k
                if o.get("clase") == "toallero" and CFG.get("toallero_cromado", True): toallero(t, o, plantas._notas(ve._siglip(), F, TOALLERO))
                t.log(f"{o.get('nombre')}: de {k} ({q[k]:.2f}){inf}")
        except Exception as e_: t.log(f"clase de radiador: {e_}")
