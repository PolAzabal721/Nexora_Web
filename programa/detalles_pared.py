"""(24 dic) Lo pequeño que hay en las paredes y que da vida a una habitación: apliques, interruptores, enchufes, termostato, reloj y rejillas. Se buscan en las fotos que enseñan las paredes de frente,
se llevan a su pared y solo valen si se ven en dos fotos o clarísimos en una."""
import math, os
import numpy as np
from PIL import Image
import verificador as ve
from cojines import desgirar
from techos import _rayo
from comun import CFG

TEXTO = "wall lamp. light switch. electrical outlet. thermostat. wall clock. air vent. radiator."
QUE = {"aplique": ["a wall lamp mounted on a wall", "a wall sconce light"], "interruptor": ["a light switch on a wall"], "enchufe": ["an electrical wall socket", "a power outlet on a wall"], "termostato": ["a thermostat on a wall", "an intercom panel on a wall"],
       "reloj": ["a round wall clock"], "rejilla": ["an air vent grille on a wall"], "radiador": ["a radiator on a wall", "a flat white panel radiator"], "nada": ["a plain painted wall", "a stain or shadow on a wall", "a door handle", "a picture frame corner", "a curtain", "a piece of furniture", "a towel", "the edge of a window"]}
LUZ = {"cilindro": ["an up and down cylinder wall light"], "pantalla": ["a wall lamp with a fabric lampshade"], "globo": ["a wall lamp with a round glass globe"], "brazo": ["a wall lamp with a swing arm"], "candelabro": ["a brass candle style wall sconce with two arms", "an antique wall light with candle bulbs"], "placa": ["a flat rectangular modern wall light"]}
MEDIDA = {"interruptor": (0.05, 0.24, 0.05, 0.17, 0.75, 1.75), "enchufe": (0.05, 0.40, 0.05, 0.17, 0.08, 1.5), "termostato": (0.06, 0.28, 0.06, 0.30, 0.9, 1.95), "aplique": (0.05, 0.60, 0.07, 0.75, 1.25, 2.6), "reloj": (0.15, 0.70, 0.15, 0.70, 1.2, 2.6), "rejilla": (0.09, 0.60, 0.08, 0.45, 0.0, 3.2), "radiador": (0.38, 2.7, 0.25, 1.2, 0.15, 1.1)}      # ancho, alto y altura a la que puede estar (m)


def _marco(w): a, b = np.array(w["a"], float), np.array(w["b"], float); L = float(np.hypot(*(b - a))); e = (b - a) / max(L, 1e-6); return a, e, np.array([e[1], -e[0]]), L


def fotos_de_paredes(cams, paredes, H, tope=12, veces=2):
    """las fotos que enseñan más pared de frente y de cerca, hasta verla casi toda dos veces → [índices]"""
    P, N = [], []
    for w in paredes:
        a, e, n, L = _marco(w)
        for u in np.arange(0.2, L, 0.4):
            for z in (0.4, 1.1, 1.8): P.append([*(a + e * u), min(z, H - 0.2)]); N.append(n)
    if not P: return []
    P, N = np.array(P), np.array(N); V = np.zeros((len(cams), len(P)), np.float32)
    for i, c in enumerate(cams):
        d = np.asarray(c.C, float)[:2] - P[:, :2]; r = np.hypot(*d.T); fr = (d * N).sum(1) / np.maximum(r, 1e-6); u, v, z = c.proyectar(P); V[i] = np.where((z > 0.6) & (r < 4.2) & (fr > 0.55) & (u > 0.06 * c.w) & (u < 0.94 * c.w) & (v > 0.06 * c.h) & (v < 0.94 * c.h), fr / np.maximum(1.0, 0.6 * r), 0)
    I, cu = [], np.zeros(len(P))
    while len(I) < tope:
        g_ = (V * np.maximum(0, veces - cu)).sum(1); g_[I] = 0
        for i in I: g_[max(0, i - 3):i + 4] *= 0.3
        i = int(g_.argmax())
        if g_[i] < 1.2: break
        I.append(i); cu += V[i] > 0.25
    return I


def mirar(c, paredes, H, detectar):
    """lo que se ve en una foto, llevado a su pared → [dict(que, pared, u, z, an, al, voto, foto)]"""
    k = ve.giro(c); im = np.ascontiguousarray(np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k)); h, w = im.shape[:2]; D = c.profundidad(); R = []
    for et, s, u0, u1, v0, v1 in detectar(Image.fromarray(im), (TEXTO,)):
        x0, x1, y0, y1 = u0 * w, u1 * w, (1 - v1) * h, (1 - v0) * h; an, al = x1 - x0, y1 - y0
        ra = "radiator" in str(et)
        if s < (0.34 if ra else 0.27) or min(an, al) < 7 or an > (0.95 if ra else 0.4) * w or al > (0.75 if ra else 0.5) * h or y0 < 3 or y1 > h - 3 or (x0 < 3 and x1 > w - 3 if ra else x0 < 3 or x1 > w - 3): continue      # de un radiador, que es largo, casi siempre se ve solo un trozo
        q = desgirar(((x0 + x1) / 2, (y0 + y1) / 2), c.w, c.h, k); d = _rayo(c, q); C = np.asarray(c.C, float); me = None
        for p in paredes:
            a, e, n, L = _marco(p); den = float(d[:2] @ n)
            if den > -0.25: continue                                          # de espaldas o demasiado de lado
            t_ = float((a - C[:2]) @ n) / den
            if t_ < 0.4 or me and t_ > me[0]: continue
            g_ = C + d * t_; u = float((g_[:2] - a) @ e); fo = 0.0
            for m_ in p.get("muretes") or []:                                 # el murete de debajo de la ventana está más adelante que la pared
                t2 = float((a + n * m_["fondo"] - C[:2]) @ n) / den; g2 = C + d * t2; u2 = float((g2[:2] - a) @ e)
                if t2 > 0.3 and m_["u0"] < u2 < m_["u1"] and 0.0 < g2[2] < m_["alto"]: t_, g_, u, fo = t2, g2, u2, m_["fondo"]
            if 0 < u < L and 0.02 < g_[2] < H - 0.02: me = (t_, p, u, float(g_[2]), -den, fo)
        if me is None or me[0] > 5: continue
        if D is not None:                                                     # si lo medido está bastante más cerca, no está en la pared
            x, y = int(np.clip(q[0] * D.shape[1] / c.w, 0, D.shape[1] - 1)), int(np.clip(q[1] * D.shape[0] / c.h, 0, D.shape[0] - 1)); z_ = D[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
            if (z_ > 0).any() and float(np.median(z_[z_ > 0])) / max(0.2, float((np.asarray(c.R) @ d)[2])) < 0.80 * me[0] - 0.12: continue
        m = 0.45 * max(an, al) + 4; z = im[int(max(0, y0 - m)):int(min(h, y1 + m)), int(max(0, x0 - m)):int(min(w, x1 + m))]; zz = me[0] * float((np.asarray(c.R) @ d)[2]); R.append(dict(pared=me[1]["nombre"], u=me[2], z=me[3], an=float(an * zz / c.fx / max(0.5, me[4])), al=float(al * zz / c.fy), voto=float(s), foto=z, dentro=im[int(y0):int(y1) + 1, int(x0):int(x1) + 1], lado=min(an, al), radiador=ra, delante=me[5], luce=_luce(im, x0, x1, y0, y1)))
    c.libre(); return R


def _luce(im, x0, x1, y0, y1):
    """¿está encendido? la pared justo encima o debajo sale bastante más clara que a los lados"""
    l = np.asarray(im).astype(np.float32).mean(2); h, w = l.shape; an, al = x1 - x0, max(8.0, y1 - y0); r = 0.0; R = lambda a, b, c, d: l[int(max(0, c)):int(max(0, min(h, d))), int(max(0, a)):int(max(0, min(w, b)))]
    for c, d in ((y0 - 0.9 * al, y0 - 0.1 * al), (y1 + 0.1 * al, y1 + 0.9 * al)):
        A, B = R(x0, x1, c, d), [R(x0 - 3.0 * an, x0 - 1.5 * an, c, d), R(x1 + 1.5 * an, x1 + 3.0 * an, c, d)]; b = [float(np.median(q)) for q in B if q.size > 20]
        if A.size > 20 and b: r = max(r, float(np.median(A)) / max(20.0, float(np.mean(b))))
    return bool(r > 1.18)


def color_de_pantalla(foto):
    """(25 dic) de qué color es la pantalla del aplique: lo del centro de la foto que se aparta de la pared de alrededor. Dos apliques marrones salían crema, porque a lo oscuro no se le hacía caso → (color, cuánta luz respecto a la pared) o None"""
    a = np.asarray(foto).astype(np.float32); h, w = a.shape[:2]
    if min(h, w) < 20: return None
    b = max(2, int(0.07 * min(h, w))); an = np.concatenate([a[:b].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)]); p = np.median(an, 0); z = a[int(0.24 * h):int(0.62 * h), int(0.30 * w):int(0.70 * w)].reshape(-1, 3); m = np.abs(z - p).max(1) > 24
    if m.mean() < 0.22: return None
    c = np.median(z[m], 0); return [int(v) for v in c], float(c.mean() / max(20.0, p.mean()))


def juntar(T, radio=0.28):
    """la misma cosa en varias fotos → [grupo]; T ya con su «que»"""
    G = []
    for q in sorted(T, key=lambda q: -q["voto"] * q["mirada"]):
        g_ = next((g_ for g_ in G if g_[0]["pared"] == q["pared"] and g_[0]["que"] == q["que"] and math.hypot(g_[0]["u"] - q["u"], g_[0]["z"] - q["z"]) < radio), None)
        if g_ is None: G.append([q])
        elif all(z["n"] != q["n"] for z in g_): g_.append(q)
    return G


def radiador(t, esc, G):
    """(24 dic) un radiador que se ve en las fotos y no salió con los muebles (blanco sobre pared blanca, la nube no lo separa): se pone en su pared; sus extremos los afina luego radiadores.py. → el objeto o None"""
    q = G[0]; w = next(w for w in esc["paredes"] if w["nombre"] == q["pared"]); a, e, n, L = _marco(w); f = lambda k: float(np.median([z[k] for z in G])); z, al = f("z"), f("al"); a0, a1 = max(0.0, min(q_["u"] - q_["an"] / 2 for q_ in G)), min(L, max(q_["u"] + q_["an"] / 2 for q_ in G)); a1 = min(a1, a0 + 2.6); u, an = (a0 + a1) / 2, a1 - a0      # de punta a punta, juntando los trozos de cada foto
    if len(G) < 2 and not (q["mirada"] > 0.85 and q["voto"] > 0.5 or q["mirada"] > 0.94 and q["voto"] > 0.34): return None      # (buscando siete cosas a la vez el detector da votos más bajos; la mirada de cerca es la que decide)
    for o in esc["objetos"]:                                                  # ya estaba, o es parte de otro mueble pegado a esa pared
        c = np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a
        if o["tipo"] == "radiador" and abs(c @ n) < 0.5 and abs(c @ e - u) < 0.5 * (an + max(o["caja"]["sx"], o["caja"]["sy"])): return None
        if o["tipo"] in ("armario", "mueble_bajo", "estanteria", "electrodomestico") and abs(c @ n) < 0.6 and abs(c @ e - u) < 0.4 * max(o["caja"]["sx"], o["caja"]["sy"]) and o["caja"]["z0"] < 0.5: return None
    c = a + e * float(np.clip(u, an / 2, L - an / 2)) + n * (0.055 + f("delante")); o = dict(id=max([o["id"] for o in esc["objetos"]] + [-1]) + 1, tipo="radiador", nombre="radiador", confianza=round(q["voto"], 2), detecciones=len(G), puntos=0, sin_puntos=True, desde_fotos=True, color=[238, 237, 233], texturas={}, caja=dict(cx=float(c[0]), cy=float(c[1]), sx=float(an), sy=0.10, yaw=float(math.atan2(e[1], e[0])), z0=float(max(0.06, z - al / 2)), z1=float(z + al / 2)))
    esc["objetos"].append(o); t.log(f"radiador visto en las fotos en {w['nombre']}: {an:.2f} × {al:.2f} m, a {o['caja']['z0']:.2f} m del suelo ({len(G)} fotos; {q['voto']:.2f}; {q['mirada']:.2f})"); return o


def apliques_encendidos(im, vista, px, tapas=()):
    """(24 dic) los apliques que alumbran hacia arriba y hacia abajo se ven en la pared enderezada como dos manchas de luz, una encima de otra, con el aplique oscuro en medio → [dict(u, z, an, al, color)].
    El detector solo daba uno de cuatro (son pequeños y la luz los tapa), y sus haces son lo que más se nota de esas paredes"""
    from scipy import ndimage
    h, w = im.shape[:2]; Y = im.astype(np.float32) @ np.array([.3, .59, .11], np.float32); m = (Y > 243) & vista.astype(bool); m = ndimage.binary_opening(ndimage.binary_closing(m, iterations=max(1, int(0.01 * px))), iterations=1); L, n = ndimage.label(m); B = []
    for k, s in enumerate(ndimage.find_objects(L)):
        ar = float((L[s] == k + 1).sum()) / px ** 2; y0, y1, x0, x1 = s[0].start, s[0].stop, s[1].start, s[1].stop; an, al = (x1 - x0) / px, (y1 - y0) / px; u = (x0 + x1) / 2 / px; z = (h - (y0 + y1) / 2) / px
        if 0.0008 < ar < 0.14 and 0.03 < an < 0.55 and 0.03 < al < 0.55 and not any(a - 0.03 < u < b + 0.03 and c - 0.03 < z < d + 0.03 for a, b, c, d in tapas): B.append(dict(u=u, ar=ar, y0=y0, y1=y1, x0=x0, x1=x1, an=an))
    out = []
    for a in B:                                                               # a: la de arriba; b: la de abajo
        for b in B:
            g_ = (b["y0"] - a["y1"]) / px
            if a is b or not 0.03 < g_ < 0.45 or abs(a["u"] - b["u"]) > 0.08 or not 0.12 < a["ar"] / b["ar"] < 8: continue
            u = (a["u"] + b["u"]) / 2; c = im[a["y1"]:b["y0"], max(0, int((u - 0.03) * px)):int((u + 0.03) * px) + 1].reshape(-1, 3); z = (h - (a["y1"] + b["y0"]) / 2) / px
            if len(c) < 6 or np.median(c.mean(1)) > 200 or not 1.1 < z < 2.6: continue
            l_ = Y[max(0, a["y0"] - int(0.5 * px)):min(h, b["y1"] + int(0.5 * px)), max(0, int((u - 0.9) * px)):int((u + 0.9) * px)]; v_ = vista[max(0, a["y0"] - int(0.5 * px)):min(h, b["y1"] + int(0.5 * px)), max(0, int((u - 0.9) * px)):int((u + 0.9) * px)].astype(bool)
            if v_.sum() < 50 or np.median(l_[v_]) > 225: continue              # en una pared quemada entera no se distingue nada
            def luz(du, dz):
                x_, y_ = int((u + du) * px), int(h - (z + dz) * px); r = max(2, int(0.04 * px)); s_ = (slice(max(0, y_ - r), max(0, y_ + r)), slice(max(0, x_ - r), max(0, x_ + r))); q_ = Y[s_][vista[s_].astype(bool)] if Y[s_].size else Y[s_]; return float(np.median(q_)) if q_.size > 8 else None
            T_ = [q_ for q_ in (luz(0, 0.42), luz(0, 0.36)) if q_ is not None]; A_ = [q_ for q_ in (luz(0, -0.42), luz(0, -0.36)) if q_ is not None]; S_ = [q_ for q_ in (luz(-0.36, 0), luz(0.36, 0)) if q_ is not None]
            if not T_ or not A_ or not S_ or min(np.mean(T_), np.mean(A_)) - np.mean(S_) < 12: continue      # el abanico: encima y debajo hay más luz que a los lados. En un cristal, no
            out.append(dict(u=round(float(u), 3), z=round(float(z), 3), an=0.09, al=round(float(np.clip(g_ + 0.02, 0.09, 0.30)), 3), color=[int(q) for q in np.median(c, 0)], fuerza=a["ar"] + b["ar"]))
    q = []
    for d in sorted(out, key=lambda d: -d["fuerza"]):
        if not any(abs(d["u"] - e["u"]) < 0.3 for e in q): q.append(d)
    return q


def poner(t, esc, cams, tapas, detectar, ims=None):
    """w["detalles"] = [dict(que, u, z, an, al, color, clase, img)]; tapas: {pared: rectángulos de muebles, ventanas y cuadros}"""
    import plantas, verificador
    H = float(esc["medidas"]["alto"]); I = fotos_de_paredes(cams, esc["paredes"], H, int(CFG.get("fotos_detalles", 12))); T = []; M = verificador._siglip(); TX = []
    for n, i in enumerate(I):
        for q in mirar(cams[i], esc["paredes"], H, detectar):
            if not q["radiador"] and any(a - 0.02 < q["u"] < b + 0.02 and c - 0.02 < q["z"] < d + 0.02 for a, b, c, d in tapas.get(q["pared"], [])): continue
            Z = Image.fromarray(np.ascontiguousarray(q["foto"])); k = max(1.0, 200 / max(Z.size)); d = plantas._notas(M, [Z.resize((int(Z.width * k), int(Z.height * k)), Image.BICUBIC)], QUE); e = max(d, key=d.get); a0, a1, b0, b1, l0, l1 = MEDIDA.get(e, (9, 9, 9, 9, 9, 9))
            if (e == "radiador") != q["radiador"]: continue
            if e != "nada" and d[e] > 0.40 and a0 < q["an"] < a1 and b0 < q["al"] < b1 and l0 < q["z"] < l1: T.append(dict(q, que=e, mirada=float(d[e]), n=n))
    RA = [q for q in T if q["que"] == "radiador"]; T = [q for q in T if q["que"] != "radiador"]
    for G in juntar(RA, 0.75): radiador(t, esc, G)
    for G in juntar(T):
        q = G[0]
        if len(G) < 2 and not (q["mirada"] > 0.85 and q["voto"] > (0.36 if q["que"] in ("aplique", "reloj", "rejilla") else 0.30)): continue
        me = max(G, key=lambda z: z["lado"]); f = lambda k: float(np.median([z[k] for z in G])); o = dict(que=q["que"], u=round(f("u"), 3), z=round(f("z"), 3), an=round(f("an"), 3), al=round(f("al"), 3), color=[int(x) for x in np.median(me["dentro"].reshape(-1, 3), 0)], **(dict(delante=round(f("delante"), 3)) if f("delante") > 0.02 else {})); w = next(w for w in esc["paredes"] if w["nombre"] == q["pared"])
        if q["que"] == "aplique": d = plantas._notas(M, [Image.fromarray(np.ascontiguousarray(z["foto"])) for z in G], LUZ); o["clase"] = max(d, key=d.get); o.update(dict(an=0.09, al=0.18) if o["clase"] == "cilindro" else {}); o["encendido"] = sum(z["luce"] for z in G) * 2 >= len(G)
        if q["que"] == "aplique" and o["clase"] == "pantalla" and CFG.get("aplique_oscuro", True):
            K = [k for k in (color_de_pantalla(z["foto"]) for z in G) if k]
            if K and np.median([k[1] for k in K]) < 0.62: o["color"] = [int(v) for v in np.median([k[0] for k in K], 0)]; o["oscura"] = True; o["encendido"] = False      # más oscura que su pared: es de tela oscura y está apagada
        if q["que"] == "reloj": o["img"] = f"{w['nombre']}_reloj{len(w.get('detalles') or [])}.jpg"; Image.fromarray(np.ascontiguousarray(me["dentro"])).resize((256, 256), Image.LANCZOS).save(t.ruta("texturas", o["img"]), quality=93)
        w.setdefault("detalles", []).append(o); TX.append(f"{q['que']}{' ' + o['clase'] if 'clase' in o else ''} en {w['nombre']} a {o['z']:.2f} m ({len(G)} fotos; {q['voto']:.2f}; {q['mirada']:.2f})")
    for w in esc["paredes"]:                                                  # (24 dic) los que alumbran arriba y abajo, por sus dos manchas de luz
        if not ims or w["nombre"] not in ims or not CFG.get("apliques_encendidos", True): continue
        im, vi, px = ims[w["nombre"]][:3]
        for d in apliques_encendidos(im, vi, px, [(q["u0"], q["u1"], q["z0"], q["z1"]) for q in w.get("ventanas") or []]):
            d.pop("fuerza"); ya = next((q for q in w.get("detalles") or [] if q["que"] == "aplique" and abs(q["u"] - d["u"]) < 0.3), None)
            if ya: ya.update(u=d["u"], z=d["z"], clase="cilindro", an=0.09, al=d["al"], encendido=True, haz="doble")
            else: w.setdefault("detalles", []).append(dict(d, que="aplique", clase="cilindro", encendido=True, haz="doble"))
            TX.append(f"aplique de luz arriba y abajo en {w['nombre']}, a {d['u']:.2f} m y {d['z']:.2f} de alto")
    for w in esc["paredes"]:                                                  # apliques e interruptores iguales, a la misma altura
        for k in ("aplique", "interruptor", "enchufe"):
            L = [d for x in esc["paredes"] for d in x.get("detalles") or [] if d["que"] == k]
            if len(L) > 1:
                z = float(np.median([d["z"] for d in L]))
                for d in L: d["z"] = round(z, 3) if abs(d["z"] - z) < 0.14 else d["z"]
                if k == "aplique": c = max((d["clase"] for d in L), key=[d["clase"] for d in L].count); [d.update(clase=c, an=round(float(np.median([x["an"] for x in L])), 3), al=round(float(np.median([x["al"] for x in L])), 3)) for d in L]
        break
    t.log(f"en las paredes: {len(TX)} cosas pequeñas ({len(I)} fotos)" + (": " + ", ".join(TX) if TX else ""))
