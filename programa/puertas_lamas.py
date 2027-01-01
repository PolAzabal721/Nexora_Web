"""(31 dic) Puertas de lamas en los armarios (43828463): se dibujaban lisas. En la hoja enderezada se ve un ritmo tumbado, cada 2 a 5 cm, y SigLIP dice que son lamas: hacen falta las dos cosas (de 28 hojas con algo de ritmo en 33 casas, solo las 6 que las llevan de verdad las juntan).
Dónde hay ritmo y dónde no dice por dónde van los largueros y los travesaños; y si hay un larguero en medio de una hoja ancha, son dos hojas."""
import numpy as np
from PIL import Image
from scipy import ndimage

QUE = {"lamas": ["a louvered wooden cabinet door with horizontal slats", "a louvre closet door"], "lisa": ["a plain flat cabinet door", "a smooth wardrobe door"], "plafon": ["a cabinet door with a recessed panel", "a shaker style door"],
       "rayas": ["horizontal wood grain on a cabinet door", "a corrugated or ribbed drawer front"], "otro": ["a glass cabinet door with objects inside", "a shelf with books", "a mirror", "a radiator", "window blinds"]}


def _tramos(v, minimo, hueco):
    """los tramos seguidos de True, sin contar los cortes de menos de «hueco» → [(a, b)]"""
    v = ndimage.binary_closing(np.pad(v, hueco), iterations=max(1, hueco // 2))[hueco:-hueco] if hueco > 1 else v
    l, n = ndimage.label(v); return [(s[0].start, s[0].stop) for s in ndimage.find_objects(l) if s[0].stop - s[0].start >= minimo]


def donde(im, px, paso):
    """→ (tramos a lo ancho, tramos a lo alto) donde hay lamas, en partes de la hoja (los de alto, desde abajo)"""
    G = np.asarray(im, np.float32).mean(2); h, w = G.shape; p = max(4, paso * px)
    G = G - ndimage.uniform_filter1d(G, int(2 * p) | 1, axis=0); G = ndimage.uniform_filter1d(G, max(3, int(0.03 * px)), axis=1)      # a lo ancho se promedia: queda lo tumbado
    E = np.sqrt(ndimage.uniform_filter(G * G, (int(2 * p) | 1, max(3, int(0.012 * px))))); u = 0.45 * float(np.percentile(E, 80)); C = E > u
    co = _tramos(C.mean(0) > 0.45, int(0.08 * px), int(0.012 * px)); k = np.zeros(w, bool)
    for a, b in co: k[a:b] = True
    fi = _tramos(C[:, k].mean(1) > 0.5, int(3.5 * paso * px), 1) if k.any() else []      # menos de cuatro lamas es el canto de la hoja, no un paño
    m = int(0.035 * px); co = [(max(a, m), min(b, w - m)) for a, b in co]; fi = [(max(a, m), min(b, h - m)) for a, b in fi]      # siempre queda algo de bastidor
    if len(fi) > 1: fi = [q for q in fi if q[1] - q[0] > 0.30 * max(b - a for a, b in fi)]
    return [(a / w, b / w) for a, b in co], [(1 - b / h, 1 - a / h) for a, b in fi][::-1]


def _las_demas(t, o, an):
    """las hojas del mismo mueble donde no se ha visto bien (de lejos, de lado) son iguales; si una ancha tiene sus dos pomos en medio, son dos → cuántas"""
    L = [p for p in o["paneles"] if p.get("lamas")]; R = [p for p in o["paneles"] if p["tipo"] == "puerta" and not p.get("lamas") and not p.get("cristal")]
    if not R or sum((p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) for p in L) < 0.5 * sum((p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) for p in L + R): return 0
    paso = float(np.median([p["lamas"]["paso"] for p in L])); la = float(np.median([(p["lamas"]["u"][0] + 1 - p["lamas"]["u"][1]) / 2 * (p["u1"] - p["u0"]) * an for p in L])); alto = o["caja"]["z1"] - o["caja"]["z0"]; Q = []; n = 0
    for p in o["paneles"]:
        if not any(p is q for q in R): Q.append(p); continue
        ti = sorted(x for x, _, h, _ in p.get("tiradores") or [] if not h); m = (p["u0"] + p["u1"]) / 2
        T = [dict(p)] if not (len(ti) == 2 and 0.3 < ti[0] and ti[1] < 0.7 and (p["u1"] - p["u0"]) * an > 0.55) else [dict(p, u1=m, bisagra="i", tiradores=[[0.93, p["tiradores"][0][1], False, 0.034]]), dict(p, u0=m, bisagra="d", tiradores=[[0.07, p["tiradores"][0][1], False, 0.034]])]
        for q in T: a, b = min(0.25, la / ((q["u1"] - q["u0"]) * an)), min(0.2, 1.3 * la / ((q["v1"] - q["v0"]) * alto)); q["lamas"] = dict(paso=round(paso, 4), u=[round(a, 3), round(1 - a, 3)], v=[[round(b, 3), round(1 - b, 3)]]); q.pop("cuarteron", None); q.pop("filete", None); Q.append(q); n += 1
    o["paneles"] = Q; t.log(f"{o.get('nombre')}: otras {n} hojas, de lamas como las demás"); return n


def poner(t, objs, leer, notas=None):
    """→ cuántas hojas"""
    import estores
    n = 0
    for o in objs:
        if o["tipo"] not in ("armario", "mueble_bajo") or not o.get("paneles"): continue
        fr = o.get("frente", "y0"); f = (o.get("texturas") or {}).get(fr); im = leer(f) if f else None
        if im is None: continue
        H, W = im.shape[:2]; an = o["caja"]["sx" if fr[0] == "y" else "sy"]; px = W / an; Q, hay = [], 0
        for p in o["paneles"]:
            z = im[int((1 - p["v1"]) * H):int((1 - p["v0"]) * H), int(p["u0"] * W):int(p["u1"] * W)]; r = None
            if p["tipo"] in ("puerta", "cajon", "cristal") and min(z.shape[:2]) >= 0.15 * px:
                y, x = int(z.shape[0] * .12), int(z.shape[1] * .15); r = estores.paso_de_lamas(z[y:-y or None, x:-x or None], px)
            if not r or r[1] < 5.0 or not 0.016 < r[0] < 0.055: Q.append(p); continue
            nt = notas(z) if notas else _notas(z)
            if nt < 0.60: Q.append(p); continue
            co, fi = donde(z, px, r[0]); an_ = (p["u1"] - p["u0"]) * an
            if not co: co = [(0.12, 0.88)]
            if not fi: fi = [(0.08, 0.92)]
            hay += 1; p["tipo"] = "puerta"; p.pop("cristal", None); p.pop("cuarteron", None); p.pop("filete", None)
            if len(co) >= 2 and an_ > 0.55:                                   # un larguero en medio: dos hojas (o más), cada una con su pomo al lado de la otra
                me = [0.0] + [(a[1] + b[0]) / 2 for a, b in zip(co, co[1:])] + [1.0]; tv = (p.get("tiradores") or [[0.5, 0.55]])[0][1]
                for i, c in enumerate(co):
                    a, b = me[i], me[i + 1]; q = dict(p, u0=round(p["u0"] + a * (p["u1"] - p["u0"]), 4), u1=round(p["u0"] + b * (p["u1"] - p["u0"]), 4), bisagra="i" if i % 2 == 0 else "d", tiradores=[[0.93 if i % 2 == 0 else 0.07, tv, False, 0.034]])
                    q["lamas"] = dict(paso=round(r[0], 4), u=[round((c[0] - a) / (b - a), 3), round((c[1] - a) / (b - a), 3)], v=[[round(v, 3) for v in f_] for f_ in fi]); Q.append(q); n += 1
            else: p["lamas"] = dict(paso=round(r[0], 4), u=[round(co[0][0], 3), round(co[-1][1], 3)], v=[[round(v, 3) for v in f_] for f_ in fi]); Q.append(p); n += 1
            t.log(f"{o.get('nombre')}: puerta de lamas ({nt:.2f}), una cada {1000 * r[0]:.0f} mm, {len(co)} × {len(fi)} paños")
        if hay: o["paneles"] = Q; n += _las_demas(t, o, an)
    return n


def _notas(z):
    import plantas, verificador
    return float(plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(z))], QUE)["lamas"])
