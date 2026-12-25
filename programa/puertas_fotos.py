"""(24 dic) Las puertas, buscadas en las fotos sueltas. En la pared enderezada casi nunca salen enteras (hay algo delante, o la foto que la cubre es otra) y nueve de cada catorce casas se quedaban sin ninguna; en una foto
normal el detector las ve a la primera. Los dos lados y lo alto del recuadro se llevan a la pared que hay detrás, y vale lo que coincide desde dos sitios y tiene medidas de puerta."""
import math, os
import numpy as np
from PIL import Image
import geometria as g
import verificador as ve
from cojines import desgirar
from techos import _rayo

TEXTOS = ("door. doorway.", "glass door. mirror. fireplace.")
MIRAR = {"puerta": ["a closed interior door", "a white wooden door with a handle", "a front door"], "abierta": ["an open door seen from the side", "an open doorway to another room"], "cristalera": ["a glass patio door", "french doors with glass panes"],
         "mueble": ["a wardrobe", "tall kitchen cabinets", "a refrigerator", "a kitchen cabinet door"], "pared": ["a plain wall", "a window", "a curtain", "a mirror", "a shower screen"]}


def en_la_pared(c, k, h, w, caja, paredes, D=None):
    """caja (u0, u1, v0, v1 de 0 a 1, v desde abajo) en la foto derecha → dict(pared, u0, u1, z0, z1, frente, lejos) con la primera pared a la que se mira por ahí, o None"""
    C = np.asarray(c.C, float); y0, y1 = (1 - caja[3]) * h, (1 - caja[2]) * h; xs = (caja[0] * w, caja[1] * w); r = lambda x, y: _rayo(c, desgirar((x, y), c.w, c.h, k)); m = r((xs[0] + xs[1]) / 2, (y0 + y1) / 2); me = None
    for p in paredes:
        a = np.array(p["a"], float); e = np.array(p["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6); n = np.array([e[1], -e[0]]); de = float((C[:2] - a) @ n); q = float(m[:2] @ n)
        if de < 0.15 or q > -0.12: continue
        t = -de / q; u = float((C[:2] + m[:2] * t - a) @ e)
        if -0.05 < u < L + 0.05 and (me is None or t < me[0]): me = (t, p, a, e, n, L, de, -q / max(1e-6, float(np.hypot(*m[:2]))))
    if me is None: return None
    t, p, a, e, n, L, de, fr = me

    def pto(x, y, mas=0.0):                                                   # el punto de la foto, llevado al plano de la pared (o a uno «mas» metros por detrás)
        d = r(x, y); q = float(d[:2] @ n)
        if q > -0.03: return None
        s = -(de + mas) / q; return float((C[:2] + d[:2] * s - a) @ e), float(C[2] + d[2] * s)

    def medida(mas):
        ym = (y0 + y1) / 2; P = [pto(xs[0], ym, mas), pto(xs[1], ym, mas), pto(xs[0], y0, mas), pto(xs[1], y0, mas), pto(xs[0], y1, mas), pto(xs[1], y1, mas)]
        return None if any(q is None for q in P) else (*sorted((P[0][0], P[1][0])), max(P[4][1], P[5][1]), min(P[2][1], P[3][1]))      # el borde de arriba del recuadro toca la esquina más cercana: en la otra sale más alto de lo que es
    M = medida(0.0); lejos = None
    if M is None: return None
    if D is not None:
        z = []
        for fx in (.3, .5, .7):
            for fy in (.3, .5, .7):
                q = desgirar((xs[0] + fx * (xs[1] - xs[0]), y0 + fy * (y1 - y0)), c.w, c.h, k); x, y = int(np.clip(q[0] * D.shape[1] / c.w, 0, D.shape[1] - 1)), int(np.clip(q[1] * D.shape[0] / c.h, 0, D.shape[0] - 1)); d_ = r(xs[0] + fx * (xs[1] - xs[0]), y0 + fy * (y1 - y0)); qn = float(d_[:2] @ n)
                if D[y, x] > 0 and qn < -0.03: z.append((float(D[y, x]) / max(0.2, float((np.asarray(c.R) @ d_)[2])) - (-de / qn)) * -qn)      # cuánto más allá (o más acá) de la pared está lo medido
        lejos = float(np.median(z)) if len(z) > 3 else None
    if lejos is not None and 0.12 < lejos < 0.6: M = medida(lejos) or M          # la puerta de la calle, metida en el grueso del muro
    return dict(pared=p["nombre"], u0=M[0], u1=M[1], z0=M[2], z1=M[3], frente=fr, lejos=lejos, cortada=(caja[0] * w < 3 or caja[1] * w > w - 3), sin_pie=y1 > h - 4, sin_alto=y0 < 4, d=t)


VISTAS = {}                                                                    # lo ya mirado en cada foto: primero se miran para saber a qué escala está la casa y luego para poner las puertas


def ver(cams, I, paredes, detectar):
    """→ lo que cada foto dice que es una puerta, ya en su pared"""
    R = []
    for i in I:
        c = cams[i]; k = ve.giro(c); f = os.path.join(str(c.dir_fotos), c.nombre); im = np.ascontiguousarray(np.rot90(np.asarray(Image.open(f).convert("RGB")), k)); s = os.stat(f); f = (f, s.st_size, s.st_mtime)
        if f not in VISTAS: VISTAS[f] = detectar(Image.fromarray(im), TEXTOS)
        R += anotar(c, i, k, im, VISTAS[f], paredes); c.libre()
    return R


def anotar(c, i, k, im, D, paredes):
    h, w = im.shape[:2]; P = c.profundidad(); R = []
    for et, s, u0, u1, v0, v1 in D:
        if "door" not in et or s < 0.28 or (u1 - u0) * w < 12: continue
        q = en_la_pared(c, k, h, w, (u0, u1, v0, v1), paredes, P)
        if q: R.append(dict(q, voto=float(s), et=et, foto=i, trozo=im[int((1 - v1) * h):int((1 - v0) * h) + 1, int(u0 * w):int(u1 * w) + 1]))
    return R


def juntar(R, H, minimo=2):
    """las que coinciden desde varias fotos y miden como una puerta → [dict(pared, u0, u1, z0, z1, voto, fotos, cristal, trozos)]"""
    med = lambda L, k, W: float(np.interp(0.5, (np.cumsum(np.array(W)[np.argsort(L_)]) - 0.5 * np.array(W)[np.argsort(L_)]) / sum(W), np.sort(L_))) if (L_ := [q[k] for q in L]) else None; out = []
    for n in {q["pared"] for q in R}:
        Q = [dict(q, p=q["voto"] * min(1.0, q["frente"] / 0.5) * min(1.0, 3.5 / max(1.0, q["d"])) * (1.0 if q["sin_pie"] or q["z0"] < 0.45 else 0.6)) for q in R if q["pared"] == n and not q["cortada"] and not q["sin_alto"] and 0.45 < q["u1"] - q["u0"] < 2.7 and 1.7 < q["z1"] < min(2.6, H + 0.1)
             and (q["sin_pie"] or q["z0"] < 1.15) and (q["lejos"] is None or q["lejos"] > (-0.40 if q["z0"] < 0.45 else -0.15))]      # el pie puede taparlo un mueble; la puerta de un armario está por delante de la pared
        while Q:
            iou = lambda a, b: max(0.0, min(a["u1"], b["u1"]) - max(a["u0"], b["u0"])) / max(1e-6, max(a["u1"], b["u1"]) - min(a["u0"], b["u0"])); G = [[q for q in Q if iou(a, q) > 0.55] for a in Q]; L = max(G, key=lambda L: sum(q["p"] for q in L)); fo = {q["foto"] for q in L}; W = [q["p"] for q in L]; b = [q for q in L if not q["sin_pie"]]
            d = dict(pared=n, u0=med(L, "u0", W), u1=med(L, "u1", W), z1=med(L, "z1", W), z0=med(b, "z0", [q["p"] for q in b]) if b else 0.0, voto=max(q["voto"] for q in L), peso=sum(max(q["p"] for q in L if q["foto"] == f) for f in fo), fotos=len(fo), cristal=float(np.average(["glass" in q["et"] for q in L], weights=W)), lejos=float(np.median([q["lejos"] for q in L if q["lejos"] is not None])) if any(q["lejos"] is not None for q in L) else None, trozos=[q["trozo"] for q in sorted(L, key=lambda q: -q["p"])[:4]])
            if len(fo) >= minimo: out.append(d)
            Q = [q for q in Q if not any(q is z for z in L)]
    return sorted(out, key=lambda q: -q["peso"])


def otras_fotos(cams, w, c, menos=(), n=2):
    """dónde más se ve ese trozo de pared entero y de frente, para confirmar lo que solo ha dicho una foto → índices"""
    a = np.array(w["a"], float); e = np.array(w["b"], float) - a; e = e / max(1e-6, float(np.hypot(*e))); nn = np.array([e[1], -e[0]]); us, zs = np.linspace(c["u0"], c["u1"], 5), np.linspace(0.15, c["z1"], 7); G = np.array([[*(a + e * u + nn * 0.03), z] for u in us for z in zs]); m = G.mean(0); V = []
    for i, k in enumerate(cams):
        if any(abs(i - j) <= max(2, len(cams) // 60) for j in menos): continue
        d = np.asarray(k.C, float)[:2] - m[:2]; r = float(np.hypot(*d)); f = float(d @ nn) / max(r, 1e-6)
        if not 0.9 < r < 5.5 or f < 0.35: continue
        u, v, z = k.proyectar(G); den = (z > 0.2) & (u > 3) & (v > 3) & (u < k.w - 3) & (v < k.h - 3)
        if den.mean() < 0.85: continue
        V.append((float(den.mean()) * f * min(1.0, 2.6 / r), i))
    out = []
    for v, i in sorted(V, reverse=True)[:12]:
        if any(abs(i - j) <= max(2, len(cams) // 60) for j in out): continue
        ok = g.visibles(cams[i], G, 0.35, 0.12)[0].mean(); cams[i].libre()
        if ok > 0.45: out.append(i)
        if len(out) >= n: break
    return out


def mide_como_puerta(q):
    """la misma cuenta que hace el detalle para quedarse con una puerta de la pared enderezada"""
    an, al = q["u1"] - q["u0"], q["z1"] - q["z0"]; return 0.5 <= an <= 1.25 and (q["z1"] > 1.75 or bool(q.get("sigue") and q["voto"] > 0.4 and q["z1"] > 1.2)) and al > 1.1 and q.get("lleno", 1) > 0.5


def libre(c, w, det, objs):
    """¿cabe una puerta ahí? No, si ya hay una puerta o una cristalera, o si lo que hay delante es un armario o una nevera (sus puertas también lo son)"""
    a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6); n = np.array([e[1], -e[0]]); an = c["u1"] - c["u0"]; pi = lambda u0, u1: max(0.0, min(c["u1"], u1) - max(c["u0"], u0)) / an
    if c["u0"] < -0.15 or c["u1"] > L + 0.15 or L < 0.6: return "no cabe en la pared"
    for q in det.get("puerta", []):
        if q["voto"] >= 0.28 and pi(q["u0"], q["u1"]) > 0.4 and mide_como_puerta(q): return "ya estaba"      # (24 dic) solo si esa vale: un trozo suelto de la puerta quitaba la buena y luego se descartaba él
    for q in det.get("ventana", []):
        if pi(q["u0"], q["u1"]) > 0.4 and q.get("lleno", 1) > 0.55 and not (q["z0"] > 0.5 and q["u0"] > c["u0"] - 0.1 and q["u1"] < c["u1"] + 0.1): return "hay una ventana"      # (los cristales de una puerta también parecen una ventana)
    for o in objs:
        b = o["caja"]
        if o["tipo"] not in ("armario", "estanteria", "electrodomestico", "mueble_bajo") or b["z1"] < 1.25: continue
        k, s = math.cos(b["yaw"]), math.sin(b["yaw"]); P = np.array([[b["cx"] + k * x - s * y, b["cy"] + s * x + k * y] for x in (-b["sx"] / 2, b["sx"] / 2) for y in (-b["sy"] / 2, b["sy"] / 2)]) - a; d, u = P @ n, P @ e
        if d.min() < 0.6 and pi(u.min(), u.max()) > 0.35: return f"es {o.get('nombre') or o['tipo']}"
    return None


def poner(t, esc, cams, det, objs, detectar, tope=14, notas=None):
    """añade a det[pared]["puerta"] (o "ventana", si es una cristalera) las puertas que se ven en las fotos sueltas y no salían en la pared enderezada → {(pared, u0): trozo de foto}"""
    import de_pie
    B = dict(esc["medidas"]["caja"]); H = float(esc["medidas"]["alto"]); I = de_pie.fotos_del_borde(cams, B, tope=tope, veces=2, alturas=((0.3, 1.0, 0.2), (1.0, 1.0, 0.1), (1.8, 1.0, 0.1))); R = ver(cams, I, esc["paredes"], detectar); W = {w["nombre"]: w for w in esc["paredes"]}; T = {}; J = []
    for c in juntar(R, H, 1):                                                 # lo que solo ha dicho una foto (o dos, flojas) se busca en otras dos donde se vea entero
        if (c["fotos"] < 2 or c["peso"] < 0.9) and c["peso"] > 0.22 and len(J) < 6 and libre(c, W[c["pared"]], det.get(c["pared"], {}), objs) is None: J += [i for i in otras_fotos(cams, W[c["pared"]], c, list(I) + J) if i not in J]
    if J: R += ver(cams, J, esc["paredes"], detectar)
    C = juntar(R, H)
    if notas is None:
        import verificador, plantas
        M = verificador._siglip(); notas = lambda L: plantas._notas(M, [Image.fromarray(np.ascontiguousarray(z)) for z in L if min(z.shape[:2]) >= 24], MIRAR) if any(min(z.shape[:2]) >= 24 for z in L) else None
    for c in C:
        d = det.setdefault(c["pared"], {k: [] for k in ("ventana", "puerta", "cuadro", "espejo", "tele", "chimenea", "cortina")}); an = c["u1"] - c["u0"]; no = libre(c, W[c["pared"]], d, objs); ti = f"puerta en las fotos, {c['pared']} de {c['u0']:.2f} a {c['u1']:.2f} m, alta {c['z1']:.2f} ({c['fotos']} fotos, peso {c['peso']:.2f})"
        if no: t.log(f"{ti}: {no}") if no != "ya estaba" else None; continue
        p = notas(c["trozos"])
        if not p: continue
        si = p["puerta"] + p["cristalera"] + p["abierta"]; k = max(p, key=p.get)
        if si < 0.55 or c["peso"] < 0.55: t.log(f"{ti}: no convence (parece {k}, {p[k]:.2f})"); continue
        if p["cristalera"] > 0.5 and an > 1.1: d["ventana"].append(dict(_k="ventana", u0=c["u0"], u1=c["u1"], z0=0.0, z1=min(c["z1"], H - 0.08), lleno=1.0, voto=max(0.45, c["voto"]), de_fotos=True)); t.log(f"{ti}: cristalera ({p['cristalera']:.2f})"); continue
        m = (c["u0"] + c["u1"]) / 2; an = min(1.2, max(an, 0.72)); d["puerta"].append(dict(_k="puerta", u0=m - an / 2, u1=m + an / 2, z0=0.0, z1=max(c["z1"], 1.95), lleno=1.0, voto=max(0.42, c["voto"]), de_fotos=True, sigue=True, **(dict(abierta=True) if p["abierta"] > 0.6 else {}))); T[c["pared"], round(m, 2)] = c["trozos"][0]; t.log(f"{ti}: puerta ({si:.2f}; {k})")
    return T
