"""(30 dic, Pol: «el marco no se hace igual») El filete oscuro que llevan por dentro las puertas de muchas cocinas de madera: se dibujaba la puerta lisa o con su moldura del mismo color. En la foto enderezada de cada hoja es una línea fina, más oscura que lo de fuera y lo de dentro, a la misma distancia de los cuatro bordes"""
import numpy as np
from scipy import ndimage


def medir(q):
    """q: la hoja enderezada → dict(margen, ancho, color, contraste) en partes del lado corto, o None. Hacen falta tres lados de cuatro a la misma distancia"""
    a = np.asarray(q, np.float32); h, w = a.shape[:2]; L = min(h, w)
    if L < 40: return None
    lu = ndimage.gaussian_filter(a.mean(2), 0.8); S = []
    for P, C, n in ((np.median(lu[int(h * .3):int(h * .7)], 0), np.median(a[int(h * .3):int(h * .7)], 0), w), (np.median(lu[:, int(w * .3):int(w * .7)], 1), np.median(a[:, int(w * .3):int(w * .7)], 1), h)):
        for d in (1, -1):
            p, c = P[::d], C[::d]; i0, i1 = int(0.06 * L), int(0.36 * L); k = i0 + int(np.argmin(p[i0:i1])); g = max(2, int(0.07 * L)); fu, de = np.median(p[max(0, k - 2 * g):max(1, k - g // 2 - 1)]), np.median(p[k + g // 2 + 2:k + 2 * g]); b = min(fu, de)
            if not p[k] < 0.80 * b: continue
            t = (p[k] + b) / 2; x = y = k
            while x > 0 and p[x - 1] < t: x -= 1
            while y < len(p) - 1 and p[y + 1] < t: y += 1
            if (y - x + 1) / L < 0.11: S.append((x / L, (y - x + 1) / L, c[k], float(p[k] / b)))
    if len(S) < 3: return None
    m = float(np.median([s[0] for s in S])); S = [s for s in S if abs(s[0] - m) < 0.055]
    return dict(margen=round(m, 3), ancho=round(float(np.median([s[1] for s in S])), 3), color=[int(v) for v in np.median([s[2] for s in S], 0)], contraste=round(float(np.median([s[3] for s in S])), 2)) if len(S) >= 3 else None


def poner(t, objs, leer):
    """leer(nombre) → la foto del frente. Si lo lleva la mitad de las puertas que se pueden medir de la cocina (tres o más), lo llevan todas las suyas → cuántas hojas"""
    V, T = [], []
    for o in objs:
        if o["tipo"] not in ("armario", "mueble_bajo") or not o.get("paneles"): continue
        f = (o.get("texturas") or {}).get(o.get("frente", "y0")); im = leer(f) if f else None
        for p in o["paneles"]:
            if p["tipo"] != "puerta" or p.get("cristal"): continue
            r = None
            if im is not None:
                H, W = im.shape[:2]; r = medir(im[int((1 - p["v1"]) * H):max(1, int((1 - p["v0"]) * H)), int(p["u0"] * W):int(p["u1"] * W)])
            (V if r else T).append((o, p, r))
    if len(V) < 3 or len(V) < 0.4 * (len(V) + sum(1 for o, _, _ in T if o.get("texturas"))): return 0
    me = dict(margen=float(np.median([r["margen"] for _, _, r in V])), ancho=float(np.median([r["ancho"] for _, _, r in V])), color=[int(v) for v in np.percentile([r["color"] for _, _, r in V], 25, axis=0)]); K = {id(o) for o, _, _ in V}; Q = []; n = 0      # (la línea es fina y se mezcla con la puerta: vale la más oscura)
    for o, p, r in V + T:
        if id(o) not in K: continue                                           # (31 dic) el mueble donde no se ve en ninguna hoja no lo lleva
        p["filete"] = dict(margen=round((r or me)["margen"], 3), ancho=round(me["ancho"], 3), color=me["color"]); n += 1
        if not any(o is q for q in Q): Q.append(o)
    ma = [o for o in Q if o.get("madera")]
    if ma and len(ma) < len(Q):                                               # las mismas puertas arriba y abajo: la misma madera
        c = list(ma[0].get("color_frente") or ma[0]["color"])
        for o in Q:
            if o.get("madera"): continue
            o.update(madera=True, color_frente=list(c), color_lados=list(c)); t.log(f"  {o.get('nombre')}: de la misma madera que {ma[0].get('nombre')}, {c}")
            for p in o["paneles"]:
                if p["tipo"] in ("puerta", "cajon"): p.update(madera=True, color=list(c))
    t.log(f"puertas con filete oscuro: visto en {len(V)}, puesto en {n}; a {100 * me['margen']:.0f} % del borde, color {me['color']}"); return n
