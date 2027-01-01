"""(23 dic) Cocinas (y baños con mueble): encimera corrida sobre los muebles bajos y aparatos de la misma pared, cada aparato por su foto, fregadero
encastrado y franja de azulejo. Se llama desde etapa_detalle.ejecutar; dibuja constructor_blender con modelos_casa.encimera_pro y azulejo_pro."""
import math, numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG

APARATOS = {"washing machine": "lavadora", "dishwasher": "lavavajillas", "oven": "horno", "refrigerator": "nevera", "microwave": "horno"}


def _rayas(im, vista, px):
    """cuánto parece cada píxel una junta (raya fina más clara o más oscura que lo de sus dos lados), en vertical y en horizontal, y su perfil a lo largo de la franja"""
    a = im.astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32); k = max(2, int(0.008 * px)); R, P = [], []
    for eje in (1, 0):
        b, c = np.roll(a, k, eje), np.roll(a, -k, eje); s = np.where(np.sign(a - b) == np.sign(a - c), np.sign(a - b) * np.minimum(np.abs(a - b), np.abs(a - c)), 0.0); m = vista & np.roll(vista, k, eje) & np.roll(vista, -k, eje); s = np.where(m, np.clip(s, -40, 40), 0.0); R.append(s); n = m.sum(1 - eje); P.append((np.where(n > 0.12 * m.shape[1 - eje], s.sum(1 - eje) / np.maximum(n, 1), 0.0), n > 0.12 * m.shape[1 - eje]))
    return R, P


def _peine(perfiles, px, dmin, dmax, arm=4):
    """el paso de las juntas de todas las franjas a la vez, por sus armónicos: una fila de rayas finas cada d tiene fuerza en 1/d, 2/d, 3/d… Vale el paso más largo que los tiene todos → (paso en metros, claridad 0-1, signo) o None"""
    mejor = None; D = np.exp(np.linspace(math.log(dmin * px), math.log(dmax * px), 900)); fr = (np.arange(1, arm + 1)[None] / D[:, None]).ravel()
    for sg in (1, -1):
        S = np.zeros(len(D)); T = 0.0
        for p, v in perfiles:
            q = np.clip(p * sg, 0, None); q = np.where(v, q - ndimage.median_filter(q, int(0.05 * px) | 1), 0.0); q = np.clip(q, 0, None)
            if v.sum() < 0.2 * px or q.max() < 1.5: continue
            q = np.minimum(q, np.percentile(q[v], 99)); q = np.where(q > 0.18 * q.max(), q, 0.0); x = np.where(q > 0)[0]
            if len(x) < 3: continue
            A = np.abs(np.exp(-2j * np.pi * fr[:, None] * x[None]) @ q[x]) / q[x].sum(); ve = np.where(v)[0]; B = np.abs(np.exp(-2j * np.pi * fr[:, None] * ve[None]) @ np.ones(len(ve))) / len(ve); h = np.clip(A - B, 0, 1).reshape(-1, arm); h = h.mean(1) * np.clip((np.ptp(x) / D - 0.6) / 0.8, 0, 1); w = float(np.sqrt(v.sum())); S += w * h; T += w   # (B: lo que saldría solo por el tamaño de la franja)
        if not T: continue
        S /= T; m_ = S.max(); i = max(i for i in range(1, len(S) - 1) if S[i] >= 0.72 * m_ and S[i] >= S[i - 1] and S[i] >= S[i + 1]) if m_ > 0.2 and any(S[i] >= 0.72 * m_ and S[i] >= S[i - 1] and S[i] >= S[i + 1] for i in range(1, len(S) - 1)) else None
        if i is not None and (mejor is None or S[i] > mejor[1]): mejor = (float(D[i] / px), float(S[i]), sg, D / px, S)
    return mejor


def rejilla(im, vista, px, dmin=0.06, dmax=0.42): return rejillas([(im, vista)], px, dmin, dmax)


def rejillas(F, px, dmin=0.06, dmax=0.42):
    """azulejo liso con juntas, con todas las franjas de la cocina a la vez → dict(ancho, alto, color, junta, claridad) o None. El color sale solo de las piezas que se ven con sus juntas (no de lo que hay delante)"""
    F = [(im, v, *_rayas(im, v, px)) for im, v in F if v.mean() > 0.12]
    if not F: return None
    e = [_peine([f[3][k] for f in F], px, dmin, dmax) for k in (0, 1)]
    if e[0] is None and e[1] is None: return None
    an, al = (e[0] or e[1]), (e[1] or e[0])
    if max(an[1], al[1]) < 0.3 or max(an[0], al[0]) / min(an[0], al[0]) > 4: return None
    if e[0] and e[1]:                                                         # la franja es baja y se ven pocas filas: si una medida sencilla (cuadrado, 1 × 2, 1 × 3) encaja casi igual de bien, es esa
        for k in (1.0, 0.5, 2.0, 1 / 3, 3.0):
            d = an[0] * k; q = np.abs(np.log(al[3] / d)) < 0.06
            if q.any() and al[4][q].max() > 0.72 * al[1]: al = (d, al[1], al[2]); break
    sg = an[2] if an[1] >= al[1] else al[2]; C, J, K = [], [], []
    for im, v, R, P in F:
        h, w = v.shape; pos = []
        for k, (d, n) in enumerate(((an[0] * px, w), (al[0] * px, h))):         # dónde caen las juntas en esta franja
            q = np.clip(P[k][0] * sg, 0, None); q = ndimage.maximum_filter1d(q, 3); f = max(np.arange(0, d, 1.0), key=lambda f: q[np.round(np.arange(f, n, d)).astype(int).clip(0, n - 1)].mean()); pos.append(np.arange(f, n, d))
        ju = np.clip(R[0] * sg, 0, None), np.clip(R[1] * sg, 0, None); u_ = [np.percentile(j_[v], 97) if v.any() else 0 for j_ in ju]
        for x in np.round(pos[0]).astype(int): z_ = ju[0][:, max(0, x - 2):x + 3]; K += list(z_.max(1)[v[:, min(x, w - 1)]]) if z_.size else []      # cuánto se nota la junta de verdad, allí donde toca
        for y in np.round(pos[1]).astype(int): z_ = ju[1][max(0, y - 2):y + 3]; K += list(z_.max(0)[v[min(y, h - 1)]]) if z_.size else []
        for a in range(len(pos[0]) - 1):
            for b in range(len(pos[1]) - 1):
                x0, x1, y0, y1 = pos[0][a], pos[0][a + 1], pos[1][b], pos[1][b + 1]; g_ = int(0.18 * (x1 - x0)), int(0.18 * (y1 - y0)); z = (slice(int(y0) + g_[1], int(y1) - g_[1]), slice(int(x0) + g_[0], int(x1) - g_[0]))
                if v[z].mean() < 0.9: continue
                lado = [ju[0][int(y0) + 3:int(y1) - 3, max(0, int(round(x)) - 2):int(round(x)) + 3].max(1).mean() > 0.35 * u_[0] for x in (x0, x1)] + [ju[1][max(0, int(round(y)) - 2):int(round(y)) + 3, int(x0) + 3:int(x1) - 3].max(0).mean() > 0.35 * u_[1] for y in (y0, y1)]
                if sum(lado) < 3: continue
                c = im[z].reshape(-1, 3).astype(float)
                if np.percentile(np.abs(c - np.median(c, 0)).mean(1), 80) > 22: continue
                C.append(np.median(c, 0)); q = im[int(y0) + 3:int(y1) - 3, max(0, int(round(x0)) - 2):int(round(x0)) + 3].astype(float)
                if lado[0] and q.size: l_ = q.mean(2) * sg; J.append(np.median(q[np.arange(len(q)), l_.argmax(1)], 0))
    if len(C) >= 3:
        C = np.array(C); l_ = C.mean(1); c = np.median(C[(l_ >= np.percentile(l_, 35)) & (l_ <= np.percentile(l_, 90))], 0) if len(C) > 5 else np.median(C, 0); ju = np.median(J, 0) if len(J) > 2 else c + sg * 70
    else:
        v = np.concatenate([f[0][f[1]] for f in F]).astype(float); l_ = v.mean(1); c = np.median(v, 0); ju = c + sg * float(np.clip(np.percentile(K, 60) if K else 25, 8, 0.35 * max(60.0, c.mean())))      # (24 dic) se cogía lo más oscuro de la franja, que era el grifo o la tostadora: juntas negras en un azulejo blanco
    return dict(ancho=round(an[0], 3), alto=round(al[0], 3), color=[int(x) for x in c], junta=[int(np.clip(x, 0, 250)) for x in ju], claridad=round(max(an[1], al[1]), 2), piezas=len(C))


def dibujar_azulejo(r, n=512):
    """una pieza con su junta (casa por los cuatro lados)"""
    k = n / max(r["ancho"], r["alto"]); w, h = max(16, int(r["ancho"] * k)), max(16, int(r["alto"] * k)); T = np.zeros((h, w, 3), np.float32) + r["color"]; e = max(1, int(0.0016 * k)); T[:e] = T[-e:] = r["junta"]; T[:, :e] = T[:, -e:] = r["junta"]
    d = np.minimum(np.minimum(np.arange(h)[:, None], np.arange(h)[::-1][:, None]), np.minimum(np.arange(w)[None], np.arange(w)[::-1][None])); b = (d >= e) & (d < 3 * e); T[b] *= 1.05; return np.clip(T, 0, 255).astype(np.uint8)


OPCIONES = {"lavadora": "a front loading washing machine with a round glass door", "lavavajillas": "a dishwasher with a flat front", "horno": "a built-in oven with a glass door", "cocina": "a freestanding cooker with an oven and burners on top",
            "nevera": "a refrigerator", "mueble": "a kitchen cabinet door"}


def sin_brillos(z, k=0.6):
    """aplana la luz de una foto (el reflejo de la lámpara, el lado en sombra) sin tocar el dibujo"""
    a = np.asarray(z).astype(np.float32); l_ = a.mean(2); b = ndimage.gaussian_filter(l_, 0.16 * max(l_.shape), mode="nearest"); f = (np.median(b) / np.maximum(b, 12)) ** k; f = np.clip(f, 0.55, 1.7); a = a * f[..., None]
    return np.clip(a * float(np.clip(200 / max(1.0, np.percentile(a.mean(2), 97)), 1.0, 1.6)), 0, 255).astype(np.uint8)   # debajo de una encimera la foto sale oscura: el brillo de verdad del aparato


def foto_de_aparato(img, vista, q, W, H):
    """recorte del frente de un aparato (u0, u1, v0, v1 en fracciones) → foto lista para poner, o None si no se ve entero y nítido"""
    h, w = img.shape[:2]; r0, r1, c0, c1 = int((1 - q[3]) * h), int((1 - q[2]) * h) + 1, int(q[0] * w), int(q[1] * w) + 1; z, m = img[r0:r1, c0:c1], vista[r0:r1, c0:c1]
    if min(z.shape[:2]) < 60 or m.mean() < 0.93: return None
    a = z.astype(np.float32).mean(2); nit = float(np.abs(a - ndimage.gaussian_filter(a, 1.5)).mean() / max(20.0, a.mean())); return sin_brillos(z) if nit > 0.012 else None


def frente_unico(cams, c, q, cajas):
    """el frente del aparato en una sola foto, recortado por donde el detector dice que acaba. c: cara enderezada (origen, ejes, ancho, alto, normal); q: (tipo, voto, u0, u1, v0, v1)"""
    an, al = (q[3] - q[2]) * c[3], (q[5] - q[4]) * c[4]; m = 0.10; o = np.array(c[0]) + np.array(c[1]) * (q[2] * c[3] - m) + np.array(c[2]) * max(0.0, q[4] * c[4] - m); W, H = an + 2 * m, al + 2 * m
    im, fr = g.foto_frontal(cams, o, np.array(c[1]), np.array(c[2]), W, H, np.array(c[5]), px_m=420, minimo=0.9)
    if im is None: return None
    D = [d for d in cajas(Image.fromarray(im), ("washing machine. dishwasher. oven.",)) if 0.7 * an < (d[3] - d[2]) * W < 1.3 * an and 0.7 * al < (d[5] - d[4]) * H < 1.3 * al]
    if not D: return None
    d = max(D, key=lambda d: d[1]); h, w = im.shape[:2]; z = im[int((1 - d[5]) * h):int((1 - d[4]) * h), int(d[2] * w):int(d[3] * w)]
    if min(z.shape[:2]) < 60: return None
    a = z.astype(np.float32).mean(2); nit = float(np.abs(a - ndimage.gaussian_filter(a, 1.5)).mean() / max(20.0, a.mean())); return sin_brillos(z) if nit > 0.010 else None


def que_aparato(foto):
    """qué aparato es, por su frente recortado → (nombre, seguridad) o (None, 0) si no hay modelo"""
    try:
        import verificador
        return verificador.elegir([[Image.fromarray(foto)]], OPCIONES)
    except Exception: return None, 0.0


def hasta_el_suelo(t, objs, H=2.5):
    """(26 dic) de una cocina exenta (los fuegos y el horno, en una pieza) a veces solo se mide lo de arriba: salía una losa de un palmo en el aire. Un aparato a la altura de la encimera, sin mueble ni otro aparato debajo, llega al suelo → cuántos"""
    n = 0
    for o in objs:
        b = o["caja"]
        if o["tipo"] != "electrodomestico" or o.get("estilo") == "campana" or not (0.25 < b["z0"] < 0.80 and 0.74 < b["z1"] < 1.02 and min(b["sx"], b["sy"]) > 0.40 and max(b["sx"], b["sy"]) < 1.15): continue
        c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); P = np.array([[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y] for x in np.linspace(-0.4, 0.4, 6) * b["sx"] for y in np.linspace(-0.4, 0.4, 6) * b["sy"]]); debajo = np.zeros(len(P), bool)
        for q in objs:
            k = q["caja"]
            if q is o or q["tipo"] not in ("armario", "mueble_bajo", "mesa", "mesita", "electrodomestico", "estanteria") or k["z0"] > 0.3 or k["z1"] < 0.4: continue
            d = P - [k["cx"], k["cy"]]; u, v = d @ [math.cos(k["yaw"]), math.sin(k["yaw"])], d @ [-math.sin(k["yaw"]), math.cos(k["yaw"])]; debajo |= (np.abs(u) < k["sx"] / 2) & (np.abs(v) < k["sy"] / 2)
        if debajo.mean() > 0.35: continue
        t.log(f"{o.get('nombre')}: a la altura de la encimera y sin mueble debajo: llega al suelo ({b['z0']:.2f} → 0)"); b["z0"] = 0.0; n += 1
    return n


def aparatos(t, objs, cams, cajas, cara_frente, B):
    """cada electrodoméstico bajo, por su foto de frente: qué es, y si eran dos juntos, se separan"""
    nuevos = []; sig = max([o["id"] for o in objs] + [-1]) + 1
    if CFG.get("aparato_hasta_el_suelo", True): hasta_el_suelo(t, objs)
    for o in list(objs):
        b = o["caja"]
        if o["tipo"] != "electrodomestico" or b["z1"] > 1.4: continue
        al = b["z1"] - b["z0"]; mejor = None; f0 = cara_frente(b, B); ve = {}
        for k in ("y0", "y1", "x0", "x1"): ve[k] = g.textura_nitida(cams, *g.cara(b, k)[:5], normal=g.cara(b, k)[5], px_m=60)[1]
        fr = f0 if ve[f0] > 0.4 else max(ve, key=ve.get)                      # (24 dic) en un rincón la cara «contraria a la pared» puede ser la que toca al vecino: entonces, la que se ve
        an = b["sx"] if fr[0] == "y" else b["sy"]
        for d in (0.0, 0.08, 0.16):                                           # la caja a veces sobresale: se prueba el frente algo más adentro
            c = g.cara(b, fr); c = (np.array(c[0]) - np.array(c[5]) * d, *c[1:]); img, cob = g.textura_nitida(cams, *c[:5], normal=c[5], px_m=400, margen=0.11); vis_ = g.ULTIMA_MASCARA   # (margen: los tiradores sobresalen y no son un estorbo)
            if cob < 0.4: continue
            D = [(APARATOS[k], v, u0, u1, v0, v1) for e, v, u0, u1, v0, v1 in cajas(Image.fromarray(img), ("washing machine. dishwasher. oven. microwave. cabinet door.",)) for k in APARATOS if e.startswith(k) and 0.36 < (u1 - u0) * an < 0.95 and v1 - v0 > 0.45]
            sel = []
            for q in sorted(D, key=lambda q: -q[1]):
                if not any(min(q[3], z[3]) - max(q[2], z[2]) > 0.35 * min(q[3] - q[2], z[3] - z[2]) for z in sel): sel.append(q)
            s = sum(q[1] for q in sel)
            if sel and (mejor is None or s > mejor[0] + 0.12): mejor = (s, sel, c, img, vis_)
        if not mejor: continue
        _, sel, c, img, vis_ = mejor; sel.sort(key=lambda q: q[2]); h, w = img.shape[:2]
        for k, q in enumerate(sel):
            n = o if k == 0 else dict(o, id=sig, caja=dict(b), texturas={}); u0, u1 = q[2], q[3]
            if len(sel) == 1 and an < 0.85: u0, u1 = 0.0, 1.0
            fo_ = frente_unico(cams, c, q, cajas); fo_ = fo_ if fo_ is not None else foto_de_aparato(img, vis_, q[2:6], an, al); es_, p_ = que_aparato(fo_ if fo_ is not None else img[max(0, int((1 - q[5]) * h)):int((1 - q[4]) * h) + 1, int(q[2] * w):int(q[3] * w) + 1])
            if es_ in ("lavadora", "lavavajillas", "horno", "cocina") and p_ > 0.9 and es_ != q[0]: t.log(f"  de cerca es {es_} ({p_:.2f}), no {q[0]}"); q = (es_, *q[1:])
            if fo_ is not None and CFG.get("aparato_con_foto", True): n["_foto"] = fo_
            n["estilo"] = q[0]; z = img[int((1 - q[5]) * h):int((1 - q[4]) * h) + 1, int(q[2] * w):int(q[3] * w) + 1].reshape(-1, 3); l_ = z.mean(1); n["color"] = [int(x) for x in np.median(z[(l_ > np.percentile(l_, 45))], 0)]; n["_u"] = (u0, u1)
            if k: nuevos.append(n); sig += 1
        for n in [o] + nuevos[len(nuevos) - len(sel) + 1:]:
            u0, u1 = n.pop("_u"); fo_ = n.pop("_foto", None)
            if fo_ is not None: n["foto_aparato"] = f"obj{n['id']}_aparato.jpg"; Image.fromarray(fo_).save(t.ruta("texturas", n["foto_aparato"]), quality=94)
            e = (np.array(c[1]) * ((u0 + u1) / 2 - 0.5) * an)[:2]; n["caja"] = dict(b, cx=float(b["cx"] + e[0]), cy=float(b["cy"] + e[1])); n["caja"]["sx" if fr[0] == "y" else "sy"] = float(an * (u1 - u0)); n["frente"] = fr
        t.log(f"{o.get('nombre')}: " + " + ".join(f"{q[0]} ({q[1]:.2f}, {(q[3] - q[2]) * an:.2f} m)" for q in sel))
    objs += nuevos


def rincones(objs, X, N, hueco=0.8, visto=0.2):
    """(24 dic) una cocina en L sigue por la esquina, pero el detector ve dos muebles sueltos, uno en cada pared, y un hueco entre ellos. Si en ese hueco hay encimera (puntos
    horizontales a su altura), se devuelve su caja: cuenta para la planta (la esquina es de esta habitación) y para dibujar el tramo que falta"""
    U = []
    for o in objs:
        b = o["caja"]
        if o["tipo"] not in ("mueble_bajo", "armario", "electrodomestico") or b["z0"] > 0.3 or not 0.74 < b["z1"] < 1.32: continue
        c, s = abs(math.cos(b["yaw"])), abs(math.sin(b["yaw"])); hx, hy = (b["sx"] * c + b["sy"] * s) / 2, (b["sx"] * s + b["sy"] * c) / 2
        if min(c, s) < 0.2: U.append((b["cx"] - hx, b["cx"] + hx, b["cy"] - hy, b["cy"] + hy, b["z1"], o))
    if len(U) < 2 or not any(q[5]["tipo"] == "electrodomestico" for q in U): return []
    al = [q[4] for q in U if q[5]["tipo"] != "electrodomestico"] or [0.92]; zt = float(np.median(al)); k = (np.abs(X[:, 2] - zt) < 0.05) & (np.abs(N[:, 2]) > 0.7); P = X[k][:, :2]; R = []
    for i, A in enumerate(U):
        for B in U[i + 1:]:
            gx = max(A[0], B[0]) - min(A[1], B[1]); gy = max(A[2], B[2]) - min(A[3], B[3])
            if not (-0.3 < gx < hueco and -0.3 < gy < hueco) or min(gx, gy) < -0.12 and max(gx, gy) < 0.1: continue   # en diagonal: ni pegados en la misma pared ni enfrente
            mejor = None
            for C, D in ((A, B), (B, A)):                                     # la esquina: el fondo de uno con el fondo del otro
                x0, x1 = (C[0], D[0]) if C[0] < D[0] else (D[1], C[1]); y0, y1 = (C[3], D[3]) if D[3] > C[3] else (D[2], C[2])
                if not (0.25 < x1 - x0 < 1.45 and 0.25 < y1 - y0 < 1.45): continue
                q = P[(P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 1] > y0) & (P[:, 1] < y1)]; n_ = len(np.unique(((q - [x0, y0]) / 0.06).astype(int), axis=0)) if len(q) else 0; f = n_ / max(1.0, (x1 - x0) * (y1 - y0) / 0.0036)
                if f > visto and (mejor is None or f > mejor[0]): mejor = (f, x0, x1, y0, y1)
            if mejor and not any(o_[0] - 0.05 < (mejor[1] + mejor[2]) / 2 < o_[1] + 0.05 and o_[2] - 0.05 < (mejor[3] + mejor[4]) / 2 < o_[3] + 0.05 for o_ in U):
                f, x0, x1, y0, y1 = mejor; R.append(dict(cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, sx=x1 - x0, sy=y1 - y0, yaw=0.0, z0=0.0, z1=zt, visto=round(f, 2)))
    R.sort(key=lambda q: -q["visto"]); S = []
    for q in R:
        if not any(abs(q["cx"] - z["cx"]) < 0.5 and abs(q["cy"] - z["cy"]) < 0.5 for z in S): S.append(q)
    return S


SITIO = {"cocina": ["a kitchen counter with base cabinets under a worktop", "kitchen base units in a fitted kitchen", "a kitchen sink in a worktop"], "mueble": ["a sideboard in a living room", "a chest of drawers in a bedroom", "a freestanding cabinet"], "escritorio": ["a desk"],
         "bano": ["a bathroom vanity unit with a washbasin"], "estante": ["a bookcase", "a tv stand"], "otro": ["a sofa", "a table with chairs", "a plain wall", "a radiator", "a wardrobe"]}


ENCIMA = {"fregadero": ["a stainless steel kitchen sink with a drainer seen from above", "a kitchen sink with a tap"], "placa": ["a cooktop hob seen from above", "gas burners with grates on a cooktop", "a black glass ceramic hob"],
          "nada": ["a plain kitchen worktop", "kitchen objects on a worktop", "a folded towel", "a chopping board", "a microwave oven"]}


def que_hay(z):
    """un trozo de encimera visto desde arriba: ¿fregadero, placa u otra cosa? → {clase: probabilidad}"""
    import plantas, verificador
    return plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(z))], ENCIMA)


SENOS = {"dos": ["a double bowl kitchen sink", "a kitchen sink with two basins side by side"], "uno": ["a single bowl kitchen sink", "a kitchen sink with one basin and a drainer"]}


def fregadero_en(im, v, cams, a, eu, nor, u0, u1, pr, zt, cajas, notas=None, fotos=None):
    """(26 dic) el fregadero de este tramo de encimera, o None. Uno de dos senos, algo borroso desde arriba, se quedaba en 0,44 y la cocina salía sin él: se busca con varias palabras y, si desde arriba no se ve claro, se pregunta también en las fotos sueltas"""
    h_, w_ = im.shape[:2]; G = []
    for x in ("kitchen sink. stainless steel sink.", "double bowl sink.", "sink with drainer."):
        for q in cajas(Image.fromarray(im), (x,)):
            a0, a1, b0, b1 = u0 + q[2] * (u1 - u0), u0 + q[3] * (u1 - u0), pr * (1 - q[5]), pr * (1 - q[4])
            if q[1] < 0.24 or not (0.34 < a1 - a0 < 1.25 and 0.26 < b1 - b0 < 0.62): continue
            ig = next((g_ for g_ in G if (max(0, min(a1, g_["a1"]) - max(a0, g_["a0"])) * max(0, min(b1, g_["b1"]) - max(b0, g_["b0"]))) > 0.72 * max((a1 - a0) * (b1 - b0), (g_["a1"] - g_["a0"]) * (g_["b1"] - g_["b0"]))), None)
            if ig: ig["veces"].add(x); ig["voto"] = max(ig["voto"], q[1])
            else: G.append(dict(a0=a0, a1=a1, b0=b0, b1=b1, voto=float(q[1]), veces={x}, r=(slice(max(0, int((1 - q[5]) * h_)), int((1 - q[4]) * h_)), slice(max(0, int(q[2] * w_)), int(q[3] * w_)))))
    if notas is None:
        import plantas, verificador
        M = verificador._siglip(); notas = lambda F, D: plantas._notas(M, F, D)
    if fotos is None:
        import comprobar
        def fotos(q): c = a + eu * (q["a0"] + q["a1"]) / 2 + nor * (q["b0"] + q["b1"]) / 2; return comprobar.fotos(cams, dict(cx=float(c[0]), cy=float(c[1]), sx=q["a1"] - q["a0"], sy=q["b1"] - q["b0"], yaw=float(math.atan2(eu[1], eu[0])), z0=zt - 0.02, z1=zt + 0.03), 0.10, 4)
    for q in sorted(G, key=lambda q: -(q["voto"] + 0.08 * (len(q["veces"]) - 1))):
        r = q["r"]
        if q["voto"] + 0.05 * (len(q["veces"]) - 1) < 0.3 or v[r].mean() < 0.6: continue
        z = Image.fromarray(np.ascontiguousarray(im[r])); n = notas([z], ENCIMA)["fregadero"]; F = [] if n >= 0.62 else fotos(q); f = notas(F, ENCIMA)["fregadero"] if F else 0.0; q["nota"], q["fotos"] = float(n), float(f)
        if not (n >= 0.5 or F and f > 0.5 and n > 0.25): continue
        an = q["a1"] - q["a0"]; q["dos"] = bool(an > 0.62 and notas([z] + F, SENOS)["dos"] > 0.55); q["lado"] = escurridor(im[r]) if an > 0.70 and not q["dos"] else 0; return q
    return None


FRENTE = {"azulejo": ["a kitchen wall with ceramic tiles and grout lines", "a tiled kitchen splashback", "small square kitchen tiles"], "liso": ["a plain painted wall behind a kitchen counter", "a smooth glass splashback", "a plain laminate splashback panel"]}


APARATO = {"horno": ["a built-in oven under a kitchen worktop with a hob on top", "a freestanding cooker with an oven"], "lavadora": ["a washing machine with a round door", "a tumble dryer"], "lavavajillas": ["a dishwasher"], "mueble": ["a kitchen cabinet", "kitchen drawers"]}
TAPA = {"madera": ["a solid wood kitchen worktop", "an oak butcher block countertop"], "liso": ["a plain grey laminate kitchen worktop", "a plain white quartz countertop", "a plain beige worktop"], "piedra": ["a speckled granite kitchen worktop", "a dark stone countertop", "a marble countertop with veins"]}


def que_aparato_es(o, cams, X):
    """horno, lavadora o lavavajillas, por sus fotos (o None si no se ve claro)"""
    import plantas, verificador
    F = [f[0] for f in verificador.recortes(cams, o, X, n=3)]
    if not F: return None
    d = plantas._notas(verificador._siglip(), F, APARATO); k = max(d, key=d.get); return k if d[k] > 0.5 and k != "mueble" else None


def buscar_placa(t, esc, cams, X, objs):
    """(24 dic) una cocina siempre tiene fuegos: si no salieron en la encimera enderezada (casi no se vio desde arriba), se busca en las fotos cada trozo de encimera y se ponen donde más se parecen a una placa. Lo que hay debajo, si es un aparato, es el horno"""
    import plantas, verificador
    P = {w["nombre"]: w for w in esc["paredes"]}; E = esc.get("encimeras") or []; me = None
    if not E or any(e.get("placas") for e in E): return None
    for e in E:
        w = P[e["pared"]]; a, b = np.array(w["a"], float), np.array(w["b"], float); eu = (b - a) / max(1e-6, float(np.hypot(*(b - a)))); n = np.array([eu[1], -eu[0]]); L = e["u1"] - e["u0"]
        if L < 0.55: continue
        U = np.linspace(e["u0"] + 0.30, e["u1"] - 0.30, max(1, int(round((L - 0.6) / 0.2)) + 1)); N = []
        for u in U:
            c = a + eu * u + n * e["prof"] / 2; F = [] if any(u + 0.2 > h_[0] and u - 0.2 < h_[1] for h_ in e.get("huecos") or []) else [f[0] for f in verificador.recortes(cams, dict(caja=dict(cx=float(c[0]), cy=float(c[1]), sx=0.62, sy=float(e["prof"]), yaw=float(math.atan2(eu[1], eu[0])), z0=e["z"] - 0.02, z1=e["z"] + 0.08)), X, n=4)]
            N.append(float(plantas._por_foto(verificador._siglip(), F, ENCIMA)[:, list(ENCIMA).index("placa")].max()) if F else 0.0)      # basta con que se vea bien en una
        N = np.array(N); k = int(N.argmax()); q = np.abs(U - U[k]) < 0.35; u = float((U[q] * N[q] ** 4).sum() / max(1e-9, (N[q] ** 4).sum()))
        if me is None or N[k] > me[0]: me = (float(N[k]), e, u, a, eu, n)
    if me is None or me[0] < 0.6: t.log(f"  sin placa a la vista ({0 if me is None else me[0]:.2f})"); return None
    p_, e, u, a, eu, n = me; ap = None
    for o in objs:                                                            # el horno, justo debajo
        if o["tipo"] != "electrodomestico" or not o.get("bajo_encimera"): continue
        d = np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a
        if abs(d @ eu - u) < 0.42 and -0.1 < d @ n < 1.0 and o.get("estilo") not in ("lavadora", "lavavajillas", "nevera"): ap = o; u = float(d @ eu)
    if ap is not None: ap["estilo"] = "horno"
    u = float(np.clip(u, e["u0"] + 0.31, e["u1"] - 0.31)); e["placas"] = [dict(u0=u - 0.29, u1=u + 0.29, d0=e["prof"] / 2 - 0.25, d1=e["prof"] / 2 + 0.25)]; t.log(f"  placa vista en las fotos en {e['pared']}, a {u:.2f} m ({p_:.2f})" + (", con el horno debajo" if ap is not None else "")); return e


def de_que_es_la_encimera(E, paredes, cams, X):
    """(24 dic) madera, lisa o de piedra, mirando las fotos: con luz de bombilla una lisa gris sale parda y se dibujaba de roble → {clase: probabilidad} o None"""
    import plantas, verificador
    P = {w["nombre"]: w for w in paredes}; F = []
    for e in sorted(E, key=lambda e: e["u0"] - e["u1"])[:3]:
        w = P[e["pared"]]; a, b = np.array(w["a"], float), np.array(w["b"], float); eu = (b - a) / max(1e-6, float(np.hypot(*(b - a)))); n = np.array([eu[1], -eu[0]]); c = a + eu * (e["u0"] + e["u1"]) / 2 + n * e["prof"] / 2
        F += [f[0] for f in verificador.recortes(cams, dict(caja=dict(cx=float(c[0]), cy=float(c[1]), sx=float(e["u1"] - e["u0"]), sy=float(e["prof"]), yaw=float(math.atan2(eu[1], eu[0])), z0=e["z"] - 0.05, z1=e["z"] + 0.03)), X, n=3)]
    return plantas._notas(verificador._siglip(), F[:8], TAPA) if F else None


TONO_TAPA = {"negra": ["a shiny black granite kitchen worktop", "a polished black stone countertop"], "gris": ["a grey stone kitchen worktop", "a grey laminate kitchen worktop"], "blanca": ["a white kitchen worktop", "a white quartz countertop"], "beige": ["a beige speckled kitchen worktop", "a cream marble countertop"],
             "madera": ["a wooden kitchen worktop", "a butcher block countertop"], "color": ["a green kitchen worktop", "a blue kitchen worktop"]}


def hasta_el_fregadero(objs, a, eu, nor, L, u0, u1, pr, zt):
    """(31 dic) en una casa sin baño a la vista, el «lavabo» que queda justo pasada la punta de la encimera es su fregadero: el mueble de debajo no se había visto y salía un lavabo de porcelana en el aire (47204591) → [dict(u0, u1, mueble)] (uno por cada punta que se alarga)"""
    S = []
    for o in objs:
        if o["tipo"] != "lavabo" or o.get("encastrado"): continue
        p = np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a; u, d = float(p @ eu), float(p @ nor); an = float(np.clip(max(o["caja"]["sx"], o["caja"]["sy"]), 0.42, 0.62))
        if not 0.12 < d < 0.75 or abs(o["caja"]["z1"] - zt) > 0.14: continue
        if u1 - 0.12 < u < u1 + 0.60: n0, n1 = u0, min(L, u + an / 2 + 0.10)
        elif u0 - 0.60 < u < u0 + 0.12: n0, n1 = max(0.0, u - an / 2 - 0.10), u1
        else: continue
        n1 = L if n1 > u1 and L - n1 < 0.22 else n1; n0 = 0.0 if n0 < u0 and n0 < 0.22 else n0; h0, h1 = (u1, n1) if n1 > u1 else (n0, u0)
        if h1 - h0 < 0.05: continue
        o["estilo"] = "fregadero"; c = a + eu * (h0 + h1) / 2 + nor * (pr - 0.02) / 2; oc = any(q["tipo"] in ("mueble_bajo", "armario", "electrodomestico") and q["caja"]["z0"] < 0.4 and h0 + 0.05 < (np.array([q["caja"]["cx"], q["caja"]["cy"]]) - a) @ eu < h1 - 0.05 and abs((np.array([q["caja"]["cx"], q["caja"]["cy"]]) - a) @ nor) < 0.7 for q in objs)
        m = None if oc or h1 - h0 < 0.22 else dict(tipo="mueble_bajo", nombre="mueble del fregadero", confianza=0.5, detecciones=1, puntos=0, sin_puntos=True, texturas={}, caja=dict(cx=float(c[0]), cy=float(c[1]), sx=float(h1 - h0), sy=float(pr - 0.02), yaw=float(math.atan2(eu[1], eu[0])), z0=0.0, z1=zt - 0.038), frente="y0", bajo_encimera=True)
        S.append(dict(u0=float(n0), u1=float(n1), mueble=m)); u0, u1 = n0, n1
    return S


def las_de_madera(N, M):
    """(31 dic) N: [(de qué es, tono)] de cada encimera mirada sola; M: su color medido → cuáles son de madera. La cocina puede tener dos distintas: la mirada de conjunto las hacía grises a todas. Vista en 11 cocinas: las dos de madera dan 0,54 y 0,65 (tono 0,43 y 0,40); unas tablas de cortar sobre piedra, 0,47. Las demás del mismo tinte que una de madera también lo son (un mismo tablero que da la vuelta)"""
    ti = lambda c: np.asarray(c, float) / max(1.0, float(np.sum(c))); K = [i for i, (q, s) in enumerate(N) if q and s and M[i] and q["madera"] >= 0.5 and s["madera"] >= 0.38 and M[i][0] >= M[i][1] >= M[i][2] and M[i][0] - M[i][2] > 0.15 * M[i][0]]
    return K + [i for i, (q, s) in enumerate(N) if i not in K and q and s and M[i] and q["madera"] >= 0.1 and s["madera"] >= 0.2 and any(np.abs(ti(M[i]) - ti(M[k])).max() < 0.05 for k in K)]


def encimeras_de_madera(t, esc, cams, X):
    """al final, cuando ya se han decidido las demás cosas de la encimera"""
    E = esc.get("encimeras") or []; W = {w["nombre"]: w for w in esc["paredes"]}
    if not E or any(e.get("negra") or e.get("que") == "madera" for e in E): return 0
    N = [(de_que_es_la_encimera([e], esc["paredes"], cams, X), tono_de_tapa(cams, X, [caja_de_encimera(e, W[e["pared"]])])) if e.get("medido") else (None, None) for e in E]; K = las_de_madera(N, [e.get("medido") for e in E])
    for i in K: E[i].update(que="madera", color=list(E[i]["medido"])); E[i].pop("material", None); t.log(f"  encimera de {E[i]['pared']}: mirada sola es de madera ({N[i][0]['madera']:.2f}, tono {N[i][1]['madera']:.2f}), color {E[i]['color']}")
    return len(K)


def un_hueco(t, E, W, objs):
    """(30 dic) el fregadero del rincón contaba para las dos encimeras: cada una le abría su hueco y el seno solo caía en uno. Se queda la que lo tiene de verdad, y la otra acaba donde empieza ella → cuántas se han recortado"""
    n = 0
    def ejes(e):
        a, b = np.array(W[e["pared"]]["a"], float), np.array(W[e["pared"]]["b"], float); eu = (b - a) / max(1e-6, float(np.hypot(*(b - a)))); return a, eu, np.array([eu[1], -eu[0]])
    for o in objs:
        if o["tipo"] != "lavabo" or not o.get("encastrado"): continue
        vi = o.pop("_visto", None); p = np.array([o["caja"]["cx"], o["caja"]["cy"]]); C = []
        for e in E:
            a, eu, no = ejes(e)
            for h in e["huecos"]: c = a + eu * (h[0] + h[1]) / 2 + no * (h[2] + h[3]) / 2; C.append((float(np.hypot(*(c - p))), 0.5 * abs(abs(math.cos(o["caja"]["yaw"]) * eu[0] + math.sin(o["caja"]["yaw"]) * eu[1]) - 1), e, h))
        C = [c for c in C if c[0] < 0.75]
        if len(C) < 2: continue
        if vi:                                                                # es de la encimera donde menos hubo que moverlo desde donde se vio
            def lejos(c): a, eu, no = ejes(c[2]); h = c[3]; return float(np.hypot(*(a + eu * (h[0] + h[1]) / 2 + no * (h[2] + h[3]) / 2 - np.array(vi))))
            C.sort(key=lejos); a, eu, no = ejes(C[0][2]); h = C[0][3]; c = a + eu * (h[0] + h[1]) / 2 + no * (h[2] + h[3]) / 2; o["caja"].update(cx=float(c[0]), cy=float(c[1]), sx=float(h[1] - h[0]), sy=float(h[3] - h[2]), yaw=float(math.atan2(eu[1], eu[0])))
        else: C.sort(key=lambda c: c[0] + c[1])
        su = C[0][2]; a, eu, no = ejes(su); R = [a + eu * u + no * d for u in (su["u0"], su["u1"]) for d in (0.0, su["prof"])]
        for _, _, e, h in C[1:]:
            if e is su or np.hypot(*(np.array(W[e["pared"]]["a"], float) - np.array(W[su["pared"]]["b"], float))) > 0.05 and np.hypot(*(np.array(W[e["pared"]]["b"], float) - np.array(W[su["pared"]]["a"], float))) > 0.05: continue
            a2, e2, _ = ejes(e); U = [float((r - a2) @ e2) for r in R]; lo, hi = min(U), max(U); e["huecos"].remove(h); n += 1
            if lo <= e["u0"] + 0.1 < hi < e["u1"] - 0.15: e["u0"] = hi
            elif hi >= e["u1"] - 0.1 > lo > e["u0"] + 0.15: e["u1"] = lo
            t.log(f"  el fregadero del rincón es de {su['pared']}: la encimera de {e['pared']} no lleva hueco y va de {e['u0']:.2f} a {e['u1']:.2f} m")
    return n


def es_la_encimera(E, W, o):
    """(30 dic) un «armario» de 5 cm de alto encima de una encimera es la propia encimera: salía como una tabla suelta de madera"""
    b = o["caja"]
    if o["tipo"] not in ("armario", "mueble_bajo", "estanteria", "mesita") or b["z1"] - b["z0"] > 0.10: return False
    for e in E:
        a, c = np.array(W[e["pared"]]["a"], float), np.array(W[e["pared"]]["b"], float); eu = (c - a) / max(1e-6, float(np.hypot(*(c - a)))); q = np.array([b["cx"], b["cy"]]) - a; u, d = float(q @ eu), float(q @ np.array([eu[1], -eu[0]]))
        if e["u0"] - 0.05 < u < e["u1"] + 0.05 and 0 < d < e["prof"] + 0.05 and abs(b["z0"] - e["z"]) < 0.08: return True
    return False


SENO = {"acero": ["a stainless steel kitchen sink", "a brushed metal sink bowl"], "crema": ["a beige composite granite kitchen sink", "a cream colored resin kitchen sink"], "blanca": ["a white ceramic kitchen sink", "a white porcelain sink"], "negra": ["a black composite kitchen sink", "a dark grey granite sink"]}


def su_mueble(objs):
    """(31 dic) a cada fregadero metido en la encimera, el mueble que tiene debajo: al dibujar se le abre el hueco. Sin eso, la tabla de un estante abierto le cruzaba el seno (47333040) → cuántos"""
    n = 0
    for o in objs:
        if o["tipo"] != "lavabo" or not o.get("encastrado"): continue
        p = np.array([o["caja"]["cx"], o["caja"]["cy"]]); q = None
        for z in objs:
            b = z["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = p - [b["cx"], b["cy"]]
            if z["tipo"] in ("armario", "mueble_bajo", "estanteria") and b["z0"] < 0.4 and abs(b["z1"] - o["caja"]["z1"]) < 0.15 and abs(d @ [c, s]) < b["sx"] / 2 and abs(d @ [-s, c]) < b["sy"] / 2: q = z; break
        o["mueble"] = q["id"] if q else None; n += q is not None
    return n


def fregaderos(t, esc, cams, X, notas=None):
    """(30 dic) el seno cabe entre los costados de su mueble (salían atravesándolo), es de lo que se ve (siempre salía de acero) y la repisa de la ventana de encima no lo pisa. En ocho fregaderos: el crema 0,96, el negro 0,66, los de acero 0,62 o más"""
    W = {w["nombre"]: w for w in esc["paredes"]}; n = 0
    for o in esc["objetos"]:
        if o["tipo"] != "lavabo" or not o.get("encastrado"): continue
        b = o["caja"]; p = np.array([b["cx"], b["cy"]])
        for e in esc.get("encimeras") or []:
            a, c = np.array(W[e["pared"]]["a"], float), np.array(W[e["pared"]]["b"], float); eu = (c - a) / max(1e-6, float(np.hypot(*(c - a)))); no = np.array([eu[1], -eu[0]]); u, d = float((p - a) @ eu), float((p - a) @ no)
            h = next((h for h in e["huecos"] if abs((h[0] + h[1]) / 2 - u) < 0.05 and abs((h[2] + h[3]) / 2 - d) < 0.08), None)
            if h is None: continue
            M = []                                                            # el mueble de debajo: el que lo tiene en medio
            for q in esc["objetos"]:
                if not q.get("bajo_encimera") or q["tipo"] not in ("armario", "mueble_bajo"): continue
                m = q["caja"]; v = np.array([m["cx"], m["cy"]]) - a; cu, cd = float(v @ eu), float(v @ no); an = abs(math.cos(m["yaw"]) * eu[0] + math.sin(m["yaw"]) * eu[1]) > 0.9
                if an and abs(cd - d) < 0.2 and cu - m["sx"] / 2 < u < cu + m["sx"] / 2: M.append((cu - m["sx"] / 2, cu + m["sx"] / 2))
            if len(M) == 1 and M[0][1] - M[0][0] > 0.44:
                g0, g1 = M[0][0] + 0.03, M[0][1] - 0.03; an = min(h[1] - h[0], g1 - g0); m_ = float(np.clip(u, g0 + an / 2, g1 - an / 2))
                if abs(m_ - u) < 0.12 and (an < h[1] - h[0] - 0.004 or abs(m_ - u) > 0.004): h[0], h[1] = m_ - an / 2, m_ + an / 2; c_ = a + eu * m_ + no * d; b.update(cx=float(c_[0]), cy=float(c_[1]), sx=float(an)); u = m_; t.log(f"  fregadero: cabe en su mueble con {an:.2f} m de ancho")
            for v in W[e["pared"]].get("ventanas") or []:
                if v["u0"] < h[1] and v["u1"] > h[0] and v["z0"] < e["z"] + 0.12:
                    if v["z0"] < e["z"] + 0.01: v["z0"] = round(e["z"] + 0.012, 3)
                    if (v.get("repisa") or 0) > h[2] - 0.02: v["repisa"] = round(max(0.015, h[2] - 0.03), 3); t.log(f"  la repisa de la ventana, hasta {v['repisa']:.2f} m: no pisa el fregadero")
        if o.get("estilo") != "fregadero" and notas is None and not (esc.get("encimeras") and any(q.get("bajo_encimera") for q in esc["objetos"])): continue
        q = notas
        if q is None:
            import plantas, verificador
            F = [f[0] for f in verificador.recortes(cams, o, X, n=4)]; q = plantas._notas(verificador._siglip(), F, SENO) if F else None
        if q:
            k = max(q, key=q.get)
            if q[k] >= 0.60 and k != "acero": o["seno"] = k; n += 1; t.log(f"  fregadero de color {k} ({q[k]:.2f})")
    return n


CREMA = {"crema": ["a cream colored kitchen cabinet", "ivory yellowish kitchen cabinets"], "blanca": ["a white kitchen cabinet", "pure white kitchen cabinets"], "gris": ["a grey kitchen cabinet", "grey painted kitchen cabinets"], "madera": ["a wooden kitchen cabinet", "oak kitchen cabinets"], "negra": ["a black kitchen cabinet", "dark navy kitchen cabinets"],
         "color": ["a blue kitchen cabinet", "a green kitchen cabinet", "a red kitchen cabinet"]}


def de_color_crema(t, objs, cams, X, notas=None):
    """(30 dic) una cocina crema se tomaba por una gris con luz de bombilla, y el ajuste de colores la dejaba gris. En doce cocinas, la crema da 0,62 y la siguiente (de madera clara) 0,56 → a cuántos muebles se les respeta su tono"""
    O = [o for o in objs if o["tipo"] in ("armario", "mueble_bajo") and (o.get("bajo_encimera") or o.get("de_cocina")) and "caja" in o]
    if len(O) < 2: return 0
    if notas is None:
        import plantas, verificador
        F = [f[0] for o in O[:6] for f in verificador.recortes(cams, o, X, n=2)]; notas = plantas._notas(verificador._siglip(), F, CREMA) if len(F) >= 4 else None
    if not notas or notas["crema"] < 0.48 or notas.get("madera", 0) > 0.15 or notas["crema"] < 1.6 * max([v for k, v in notas.items() if k != "crema"] or [0]): return 0      # (la misma cocina da 0,62 o 0,53 según qué muebles se vean; la de madera clara, 0,56, pero con 0,26 de madera)
    n = 0
    for o in objs:
        c = o.get("color_frente"); v = o.get("_sin_lavar")
        if o["tipo"] in ("armario", "mueble_bajo") and v and c and not o.get("madera") and v["color_frente"][0] >= v["color_frente"][1] >= v["color_frente"][2] and max(v["color_frente"]) - min(v["color_frente"]) > 0.12 * max(v["color_frente"]):      # (31 dic) a un lacado claro se le quita lo tostado, que suele ser la bombilla; si las fotos dicen que es crema, era suyo (47333040 salía gris o crema según lo seguro que estuviera del lacado)
            o.update({k: list(v[k]) for k in ("color_frente", "color", "color_lados") if o.get(k)}); c = o["color_frente"]
            for p, q in zip(o.get("paneles") or [], v["paneles"] if len(v["paneles"]) == len(o.get("paneles") or []) else []):
                if q and p.get("color"): p["color"] = list(q)
        if o["tipo"] in ("armario", "mueble_bajo") and c and not o.get("madera") and max(c) - min(c) > 0.12 * max(c) and c[0] >= c[1] >= c[2]: o["crema"] = True; n += 1
    t.log(f"cocina de color crema ({notas['crema']:.2f}): {n} muebles con su tono"); return n


def es_negra(nota, color, medidos):
    """medidos: el color de cada tramo. (30 dic) un tramo quemado por el sol (251, 234, 215) mandaba más que las fotos (negra 0,82) y que otros dos tramos casi negros: la encimera negra de 47669959 salía de granito gris"""
    return nota > 0.55 and max(color) < 175 or nota > 0.75 and sum(max(c) < 60 for c in medidos) >= 1


def tapa_de_madera(que, tono, c):
    """(30 dic) una de laminado con veta de madera se tomaba por una lisa y salía gris. De 19 cocinas, es la única con las dos cosas: 0,31 de madera (la siguiente, 0,21) y la madera como el tono que más se ve, 0,41 (0,22); y su color es el de la madera"""
    r, g_, b = c[:3]; return que["madera"] >= 0.25 and tono["madera"] >= 0.33 and tono["madera"] == max(tono.values()) and r >= g_ >= b and r - b > 0.2 * r


def tono_de_tapa(cams, X, cajas, n=4):
    """(25 dic) de qué tono es lo de arriba de esos muebles, mirando las fotos enteras: el granito negro pulido refleja los muebles y las bombillas, y medido punto a punto salía verdoso, gris o marrón. cajas: [caja] → {tono: probabilidad} o None"""
    import plantas, verificador
    F = []
    for b in cajas[:3]: F += [f[0] for f in verificador.recortes(cams, dict(caja=dict(b, z0=b["z1"] - 0.05, z1=b["z1"] + 0.03)), X, n=n)]
    return plantas._notas(verificador._siglip(), F[:9], TONO_TAPA) if F else None


def caja_de_encimera(e, w):
    a, b = np.array(w["a"], float), np.array(w["b"], float); eu = (b - a) / max(1e-6, float(np.hypot(*(b - a)))); n = np.array([eu[1], -eu[0]]); c = a + eu * (e["u0"] + e["u1"]) / 2 + n * e["prof"] / 2; return dict(cx=float(c[0]), cy=float(c[1]), sx=float(e["u1"] - e["u0"]), sy=float(e["prof"]), yaw=float(math.atan2(eu[1], eu[0])), z0=e["z"] - 0.05, z1=float(e["z"]))


def color_de_negra(L):
    """el color de una piedra negra pulida: lo que menos refleja de lo que se ve (los reflejos solo suman luz), casi sin tono. L: [(n, 3)] puntos vistos"""
    q = np.concatenate(L).astype(float) if L else np.zeros((0, 3))
    if len(q) < 200: return [30, 29, 30]
    l = q.mean(1); c = np.median(q[l <= np.percentile(l, 18)], 0); m = float(np.clip(c.mean(), 20, 46)); c = m + 0.35 * (c - c.mean()); return [int(v) for v in np.clip(c, 12, 60)]


PANEL = {"panel": ["a kitchen worktop with a coloured glass splashback behind it", "a kitchen wall covered with a granite slab splashback up to the cabinets"], "pintura": ["a painted wall above a kitchen worktop", "a plain painted kitchen wall with a low upstand along the worktop"], "azulejo": ["a tiled wall above a kitchen worktop", "ceramic wall tiles in a kitchen"]}


def hay_panel(E_, paredes, cams, X):
    """(26 dic) lo liso que hay entre la encimera y los armarios casi siempre es la pared pintada, a la sombra: salía un panel negro (el color del copete) o azul (la luz de la ventana) de medio metro. En ocho cocinas sin azulejo, ningún panel: 0,41 como mucho → probabilidad de que lo haya, o None"""
    import plantas, verificador
    P = {w["nombre"]: w for w in paredes}; F = []
    for e in sorted(E_, key=lambda e: e["u0"] - e["u1"])[:3]:
        w = P.get(e["pared"])
        if not w: continue
        a, b = np.array(w["a"], float), np.array(w["b"], float); eu = (b - a) / math.dist(a, b); c = a + eu * (e["u0"] + e["u1"]) / 2; F += [f[0] for f in verificador.recortes(cams, dict(caja=dict(cx=float(c[0]), cy=float(c[1]), sx=float(min(1.6, e["u1"] - e["u0"])), sy=0.03, yaw=float(math.atan2(eu[1], eu[0])), z0=e["z"] + 0.02, z1=e["z"] + 0.5)), X, n=3, sin_puntos=True)]
    return float(plantas._notas(verificador._siglip(), F, PANEL)["panel"]) if F else None


def copete(im, v, tapa, px=360, z0=0.02):
    """(26 dic) la tira de encimera que sube por la pared: de abajo arriba, hasta dónde sigue el color de la tapa. im: la franja enderezada, con la encimera abajo (empieza a z0 de ella) → (alto en metros, color) o None"""
    h, w = im.shape[:2]; F = []
    for k in range(min(34, int(h / px / 0.01))):                              # lo que más se repite en cada centímetro: las cosas de encima no cuentan
        r = slice(max(0, h - int((k + 1) * 0.01 * px)), h - int(k * 0.01 * px)); p = im[r][v[r]].astype(float)
        if len(p) < 0.12 * w * (r.stop - r.start): F.append(None); continue
        c = np.round(p / 16).astype(int); u, n = np.unique(c, axis=0, return_counts=True); F.append(np.median(p[np.abs(c - u[n.argmax()]).max(1) <= 1], 0))
    B = [f for f in F[1:4] if f is not None]
    if not B: return None
    c0 = np.median(B, 0); t = np.array(tapa[:3], float)
    if np.abs(c0 - t).max() > 62 and not (c0.max() < 62 and t.max() < 100): return None      # lo de abajo no es como la tapa
    for k in range(3, len(F) - 7):
        S = [f for f in F[k:k + 8] if f is not None]
        if len(S) >= 5 and all(np.abs(f - c0).max() > 42 for f in S):
            A = [np.abs(f - c0).max() < 40 for f in F[1:k] if f is not None]; return (round(z0 + k * 0.01, 3), [int(x) for x in c0]) if np.mean(A) >= 0.7 else None
    return None


LADRILLO = {"ladrillo": ["a kitchen wall with red bricks above the countertop", "brick wallpaper behind a kitchen worktop"], "azulejo": ["ceramic tiles above a kitchen countertop"], "liso": ["a plain painted wall above a kitchen countertop", "a plain glass or stone splashback"]}


COLOR_COCINA = {k: [f"a kitchen with {k} cabinets", f"a {k} kitchen cabinet door"] for k in ("white", "cream", "grey", "black", "light wood", "dark brown wood", "turquoise blue", "dark blue", "green", "red", "yellow")}
VIVOS = {"turquoise blue": [128, 186, 190], "green": [128, 164, 122], "dark blue": [52, 78, 122]}


def cocina_de_color(t, esc, cams, X, notas=None):
    """(29 dic) una cocina turquesa salía blanca: con la luz de la ventana el tono se lava y al igualar los frentes se perdía del todo. En once cocinas, la turquesa junta 0,6 entre azules y verdes; las demás no los nombran entre las cuatro primeras.
    Los rojos y los amarillos no cuentan: eso lo hace la bombilla → True si la pinta"""
    import plantas, verificador
    O = [o for o in esc["objetos"] if o["tipo"] in ("armario", "mueble_bajo") and (o.get("bajo_encimera") or o.get("isla") or o.get("de_cocina") or o["caja"]["z0"] > 0.9)]
    if not esc.get("encimeras") or len(O) < 3: return False
    F = [q[0] for o in O[:8] for q in verificador.recortes(cams, o, X, n=2)] if notas is None else []
    r = np.asarray((notas or (lambda I, D: plantas._por_foto(verificador._siglip(), I, D)))(F, COLOR_COCINA)).mean(0) if F or notas else None
    if r is None: return False
    n = dict(zip(COLOR_COCINA, r)); s = sum(n[k] for k in VIVOS); k = max(VIVOS, key=n.get)
    if s < 0.50 or n[k] < 0.35: return False
    R = [p for o in O for p in o.get("paneles") or [] if p.get("color") and p["tipo"] in ("puerta", "cajon")]; L = [np.mean(p["color"]) for p in R] or [np.mean(VIVOS[k])]; v = np.array(VIVOS[k], float); c = [int(x) for x in np.clip(v * float(np.clip(np.median(L) / v.mean(), 0.75, 1.15)), 0, 240)]
    for o in O:
        o["color_frente"] = list(c); o["madera"] = False; o["color"] = list(c)
        for p in o.get("paneles") or []:
            if p.get("color") and p["tipo"] in ("puerta", "cajon"): p["color"] = list(c); p["madera"] = False
    t.log(f"cocina de color: {k} ({n[k]:.2f}; entre azules y verdes, {s:.2f}): {c}"); return True


def encima_de(a, b, n=7):
    """qué parte de la planta de la caja a cae dentro de la de b"""
    ca, sa, cb, sb = math.cos(a["yaw"]), math.sin(a["yaw"]), math.cos(b["yaw"]), math.sin(b["yaw"]); d = 0
    for i in range(n):
        for j in range(n):
            u, v = ((i + 0.5) / n - 0.5) * a["sx"], ((j + 0.5) / n - 0.5) * a["sy"]; x, y = a["cx"] + ca * u - sa * v - b["cx"], a["cy"] + sa * u + ca * v - b["cy"]; d += abs(x * cb + y * sb) < b["sx"] / 2 + 0.03 and abs(-x * sb + y * cb) < b["sy"] / 2 + 0.03
    return d / n / n


def nevera_partida(t, objs, est):
    """(29 dic) una nevera medida en dos trozos, uno encima de otro, salía como un lavavajillas con un horno flotando encima. Si el de arriba (o el de abajo) se reconoce como nevera y ocupan el mismo sitio, es una sola → cuántas"""
    n = 0; E = [o for o in objs if o["tipo"] == "electrodomestico"]
    for a in E:
        for b in E:
            A, B = a["caja"], b["caja"]
            if a is b or not any(a is o for o in objs) or not any(b is o for o in objs) or A["z0"] > 0.2 or not 1.1 < B["z1"] < 2.2 or not A["z1"] - 0.15 < B["z0"] < A["z1"] + 0.45: continue
            if max((est.get(o["id"]) or {}).get("nevera", 0) for o in (a, b)) < 0.5 or min(encima_de(A, B), encima_de(B, A)) < 0.55: continue
            B["z0"] = 0.0; est[b["id"]] = dict(nevera=1.0); b["estilo"] = "nevera"; objs[:] = [o for o in objs if o is not a]; n += 1; t.log(f"{b.get('nombre')} y {a.get('nombre')}: son la misma nevera, medida en dos trozos: de 0 a {B['z1']:.2f} m")
    return n


def armario_partido(t, objs):
    """(29 dic) en un dormitorio no hay armarios colgados con otro peor visto justo debajo: es uno, del suelo a arriba, medido en dos trozos → cuántos"""
    n = 0; E = [o for o in objs if o["tipo"] in ("armario", "mueble_bajo")]
    for b in E:
        for a in E:
            A, B = a["caja"], b["caja"]; se = a.get("seguridad")
            if a is b or not any(a is o for o in objs) or not any(b is o for o in objs) or se is None or se > 0.5 or A["z0"] > 0.2 or not A["z1"] - 0.15 < B["z0"] < A["z1"] + 0.45 or B["z1"] < 1.6: continue
            if math.hypot(A["cx"] - B["cx"], A["cy"] - B["cy"]) > 0.45 or encima_de(B, A) < 0.3: continue
            B["z0"] = 0.0; b["tipo"] = "armario"; objs[:] = [o for o in objs if o is not a]; n += 1; t.log(f"{b.get('nombre')} y {a.get('nombre')}: son el mismo armario, medido en dos trozos: de 0 a {B['z1']:.2f} m")
    return n


def frente_de_ladrillo(E_, paredes, cams, X):
    """(29 dic) el frente de ladrillo visto (o de papel que lo imita) salía como una pared pálida con manchas. En trece cocinas, la que lo tiene da 0,71 y las demás, 0,39 como mucho → (probabilidad, color del ladrillo)"""
    import plantas, verificador as ve
    W = {w["nombre"]: w for w in paredes}; F = []
    for e in E_:
        w = W.get(e["pared"])
        if not w: continue
        a = np.array(w["a"], float); v = np.array(w["b"], float) - a; v /= max(1e-6, float(np.hypot(*v))); p = a + v * (e["u0"] + e["u1"]) / 2 + 0.03 * np.array([v[1], -v[0]])
        try: F += [q[0] for q in ve.recortes(cams, dict(tipo="otro", nombre="frente", caja=dict(cx=float(p[0]), cy=float(p[1]), sx=float(e["u1"] - e["u0"]), sy=0.05, yaw=float(np.arctan2(v[1], v[0])), z0=e["z"], z1=e["z"] + 0.5), vistas=[]), X, n=3)]
        except Exception: pass
    return (plantas._notas(ve._siglip(), F[:8], LADRILLO)["ladrillo"], color_de_ladrillo(F[:8])) if F else (0.0, None)


def pintar_azulejo(az):
    """la imagen del frente: ladrillos o azulejos, según lo que sea"""
    if not az.get("ladrillo"): return dibujar_azulejo(az)
    import chimeneas
    return chimeneas.dibujar_ladrillo(az["color"], tuple(az["junta"]))[0]


def color_de_ladrillo(F):
    """el de lo rojizo que más se ve: ni las juntas ni los cacharros"""
    P = np.concatenate([np.asarray(f.convert("RGB")).reshape(-1, 3)[::7] for f in F]).astype(float); m = (P[:, 0] > 1.25 * P[:, 1]) & (P[:, 1] >= 0.8 * P[:, 2]) & (P[:, 0] > 70) & (P[:, 0] < 250); m2 = m & (P[:, 0] > 1.6 * P[:, 1]); m = m2 if m2.sum() > max(300, 0.3 * m.sum()) else m; return [int(x) for x in np.median(P[m], 0)] if m.sum() > 300 else [160, 88, 66]


def frente_de_cocina(F, px=360, ancho=0.9):
    """lo que hay entre la encimera y los muebles altos, ¿azulejo o liso? F: [(imagen enderezada, dónde se ve)] → {clase: probabilidad} o None"""
    import plantas, verificador
    T = []
    for im, v in F:
        n = int(ancho * px)
        for x in range(0, max(1, im.shape[1] - n // 2), n):
            q = slice(0, im.shape[0]), slice(x, min(im.shape[1], x + n))
            if v[q].mean() > 0.6 and im[q].shape[1] > 0.4 * px: T.append((float(v[q].mean()), len(T), im[q]))
    if not T: return None
    T = [z for _, _, z in sorted(T, key=lambda z: -z[0])[:6]]; return plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(z)) for z in T], FRENTE)


def escurridor(z):
    """de qué lado del fregadero queda el escurridor (−1 izquierda, 1 derecha) y qué parte ocupa el seno: el seno es hondo y sale más oscuro"""
    l = np.asarray(z).astype(np.float32).mean(2); l = l[int(0.2 * l.shape[0]):int(0.8 * l.shape[0])].mean(0); n = len(l); k = n // 2; return -1 if l[:k].mean() > l[k:].mean() else 1


def de_cocina(o, cams, X, _g={}):
    """(24 dic) probabilidad de que un mueble bajo sea de una cocina, mirando sus fotos con lo que tiene alrededor (en las 6 casas de prueba: los de cocina ≥ 0,73; los demás ≤ 0,12)"""
    k = (id(o), round(o["caja"]["cx"], 2), round(o["caja"]["cy"], 2))
    if k not in _g:
        import plantas, verificador
        F = [f[j] for f in verificador.recortes(cams, o, X, n=3) for j in (0, 1)]; _g[k] = plantas._notas(verificador._siglip(), F, SITIO)["cocina"] if F else 0.0
    return _g[k]


def sin_quemar(im, v):
    """(25 dic) lo que en la foto está quemado (la ventana reflejada en la encimera) no tiene color: fuera, con su borde. Si está quemada entera, se queda lo poco que no"""
    from scipy import ndimage
    q = ndimage.binary_dilation(im.min(-1) >= 243, iterations=6) & v
    return v if q.sum() < 0.02 * v.sum() or v.sum() - q.sum() < 400 else v & ~q


def es_suya(o, w, paredes, B, frente=None):
    """(25 dic) el mueble de un rincón toca dos paredes: es de la que tiene a la espalda, no de la primera que se mira (el del fregadero de un lavadero salía con las puertas de lado, contra la lavadora). frente: hacia dónde mira, si ya se sabe"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); P = np.array([[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y] for x in (-b["sx"] / 2, b["sx"] / 2) for y in (-b["sy"] / 2, b["sy"] / 2)])
    if frente is None:
        import etapa_detalle
        frente = etapa_detalle.cara_frente(b, B, rumbos=o.get("rumbos"), tipo=o["tipo"])
    n = {"y0": (0, -1), "y1": (0, 1), "x0": (-1, 0), "x1": (1, 0)}[frente]; f = np.array([c * n[0] - s * n[1], s * n[0] + c * n[1]])
    def cae(q): a = np.array(q["a"], float); e = np.array(q["b"], float) - a; l = float(np.hypot(*e)); e = e / l; m = np.array([e[1], -e[0]]); u, d = (P - a) @ e, (P - a) @ m; return d.min() < 0.75 and 0.40 < d.max() < 1.15 and min(l, u.max()) - max(0.0, u.min()) > 0.25, float(m @ f)
    return cae(w)[1] > 0.5 or not any(k and x > 0.7 for k, x in (cae(q) for q in paredes))


def columna_de_hornos(t, objs, cams):
    """(26 dic) los hornos a la altura de los ojos van metidos en un mueble del suelo al armario de arriba: salían como dos cajas blancas posadas encima de la encimera, que les pasaba por debajo. El armario de encima (hondo, no uno de colgar) baja hasta el suelo,
    los hornos se quedan en su frente, a la misma altura si están uno al lado del otro, y el mueble bajo, y con él la encimera, acaba donde empieza la columna → cuántas"""
    n = 0; HO = [o for o in objs if o["tipo"] == "electrodomestico" and o.get("estilo") in (None, "horno", "cocina", "microondas") and o["caja"]["z0"] > 0.40 and 1.05 < o["caja"]["z1"] < 2.0 and 0.32 < o["caja"]["z1"] - o["caja"]["z0"] < 1.25 and 0.42 < max(o["caja"]["sx"], o["caja"]["sy"]) < 0.95]
    for c in list(objs):
        b = c["caja"]
        if not HO or c["tipo"] not in ("armario", "mueble_bajo", "estanteria") or not 1.1 < b["z0"] < 1.9 or b["z1"] < 1.75 or min(b["sx"], b["sy"]) < 0.45: continue
        ca, sa = math.cos(b["yaw"]), math.sin(b["yaw"]); e, f = np.array([ca, sa]), np.array([-sa, ca]); p0 = np.array([b["cx"], b["cy"]])
        def en(q):                                                            # de dónde a dónde va esa caja a lo largo y a lo hondo del armario
            y = q["yaw"]; P = np.array([[q["cx"] + math.cos(y) * i - math.sin(y) * j, q["cy"] + math.sin(y) * i + math.cos(y) * j] for i in (-q["sx"] / 2, q["sx"] / 2) for j in (-q["sy"] / 2, q["sy"] / 2)]) - p0; return (P @ e).min(), (P @ e).max(), (P @ f).min(), (P @ f).max()
        ex, ey = b["sx"] / 2, b["sy"] / 2; H = []
        for o in HO:
            u0, u1, v0, v1 = en(o["caja"])
            if min(u1, ex) - max(u0, -ex) > 0.5 * (u1 - u0) and min(v1, ey) - max(v0, -ey) > 0.5 * (v1 - v0) and o["caja"]["z0"] < b["z0"]: H.append((u0, u1, o))
        if not H: continue
        H.sort(key=lambda q: q[0] + q[1]); a0, a1 = max(-ex - 0.25, min(-ex, H[0][0])), min(ex + 0.25, max(ex, H[-1][1])); juntos = all(min(q[1], r[1]) - max(q[0], r[0]) < 0.3 * min(q[1] - q[0], r[1] - r[0]) for i, q in enumerate(H) for r in H[i + 1:]); sg = 1.0 if np.median([(np.asarray(k.C)[:2] - p0) @ f for k in cams]) > 0 else -1.0
        z1 = [min(o["caja"]["z1"], b["z0"] + 0.03) for *_, o in H]; z0 = [max(0.42, o["caja"]["z0"]) for *_, o in H]
        if juntos: z0, z1 = [min(z0)] * len(H), [max(z1)] * len(H)
        if min(y - x for x, y in zip(z0, z1)) < 0.30: continue
        L = a1 - a0; hu = []
        for k, (u0, u1, o) in enumerate(H):
            if juntos and abs(L / len(H) - 0.62) < 0.12: u0, u1 = a0 + L * k / len(H), a0 + L * (k + 1) / len(H)      # cada uno, en su hueco
            m = float(np.clip((u0 + u1) / 2, a0 + 0.29, a1 - 0.29)); an = min(0.60, u1 - u0, L); q = p0 + e * m + f * sg * (ey + 0.012 - 0.275); o["caja"].update(cx=float(q[0]), cy=float(q[1]), sx=float(max(0.5, an)), sy=0.55, yaw=b["yaw"], z0=float(z0[k]), z1=float(z1[k])); o["estilo"] = "horno"; o["empotrado"] = True; hu.append([round(m - a0 - an / 2, 3), round(m - a0 + an / 2, 3), round(float(z0[k]), 3), round(float(z1[k]), 3)])
        for d in list(objs):                                                  # lo de abajo, hasta la columna
            q = d["caja"]
            if d is c or d["tipo"] not in ("armario", "mueble_bajo") or q["z1"] > 1.15 or q["z0"] > 0.35 or abs(math.sin(q["yaw"] - b["yaw"])) > 0.2: continue
            u0, u1, v0, v1 = en(q)
            if min(u1, a1) - max(u0, a0) < 0.08 or min(v1, ey) - max(v0, -ey) < 0.25: continue
            r = max(((u0, a0), (a1, u1)), key=lambda x: x[1] - x[0])
            if r[1] - r[0] < 0.25: objs[:] = [x for x in objs if x is not d]; t.log(f"{d.get('nombre')}: es el pie de la columna de hornos"); continue
            x = p0 + e * (r[0] + r[1]) / 2 + f * (v0 + v1) / 2; al = abs(math.cos(q["yaw"] - b["yaw"])) > 0.7; q.update(cx=float(x[0]), cy=float(x[1]), **{"sx" if al else "sy": float(r[1] - r[0])}); t.log(f"{d.get('nombre')}: acaba donde empieza la columna de hornos ({r[1] - r[0]:.2f} m)")
        q = p0 + e * (a0 + a1) / 2; b.update(cx=float(q[0]), cy=float(q[1]), sx=float(L), z0=0.0); c["hornos"] = hu; c["tipo"] = "armario"; n += 1; t.log(f"columna de hornos: {c.get('nombre')}, de {L:.2f} m y del suelo a {b['z1']:.2f}, con {len(H)} horno(s) de {min(z0):.2f} a {max(z1):.2f} m")
    return n


def limpiar_columnas(objs):
    """el frente de la columna: puertas por debajo de los hornos y por encima, nada detrás de ellos"""
    for o in objs:
        if not o.get("hornos"): continue
        H = o["caja"]["z1"] - o["caja"]["z0"]; a, b = min(q[2] for q in o["hornos"]) / H, max(q[3] for q in o["hornos"]) / H; P = []; n = max(1, round(o["caja"]["sx"] / 0.62)); base = next((dict(p) for p in o.get("paneles") or [] if p.get("tipo") in ("puerta", "cajon")), dict(tipo="puerta", color=list(o.get("color_frente") or o["color"]), visto=0.5, veta=0.0, madera=bool(o.get("madera"))))
        for p in o.get("paneles") or []:
            for v0, v1 in ((p["v0"], min(p["v1"], a - 0.004)), (max(p["v0"], b + 0.004), p["v1"])):
                if v1 - v0 > 0.10 and p.get("tipo") in ("puerta", "cajon"): P.append(dict(p, v0=v0, v1=v1, tiradores=[q for q in p.get("tiradores") or [] if v0 < p["v0"] + q[1] * (p["v1"] - p["v0"]) < v1 and (v0, v1) == (p["v0"], p["v1"])]))
        for v0, v1 in ((0.05, a - 0.004), (b + 0.004, 1.0)):                  # la parte en la que no se vio ninguna puerta
            if v1 - v0 > 0.08 and sum((p["u1"] - p["u0"]) * max(0.0, min(p["v1"], v1) - max(p["v0"], v0)) for p in P) < 0.4 * (v1 - v0): P = [p for p in P if not v0 < (p["v0"] + p["v1"]) / 2 < v1] + [dict({k: v for k, v in base.items() if k not in ("tiradores", "cristal")}, u0=k / n, u1=(k + 1) / n, v0=v0, v1=v1, tipo="puerta") for k in range(n)]
        o["paneles"] = P


def es_bano(objs):
    """(1 ene) hay inodoro o bañera y nada de cocinar ni de guardar comida: el lavabo con su mueble y la lavadora de al lado salían como una encimera de cocina corrida, con su fregadero"""
    return any(o["tipo"] in ("inodoro", "banera") for o in objs) and not any(o["tipo"] == "electrodomestico" and (o.get("estilo") in ("horno", "cocina", "nevera") or o.get("campana") or o.get("estilo") != "caldera" and o["caja"]["z1"] > 1.4) for o in objs)


def encimeras(t, esc, cams, cajas=None):
    med = esc["medidas"]; B = med["caja"]; objs = esc["objetos"]; esc["encimeras"] = []
    if CFG.get("bano_sin_encimera", True) and es_bano(objs): esc.pop("_rincones", None); t.log("es un baño: ni encimera ni fregadero, cada lavabo en su mueble"); return
    SIN_AP = not any(o["tipo"] in ("electrodomestico", "lavabo") for o in objs)      # (29 dic) una cocina panelada, con los dos hornos sin reconocer: salían un aparador y un armario sueltos. Sin aparatos vale si hay muebles colgados encima y de cerca son de cocina
    if SIN_AP and not (CFG.get("cocina_sin_aparatos", True) and any(o["tipo"] in ("armario", "mueble_bajo") and o["caja"]["z0"] > 1.1 for o in objs)): return
    if CFG.get("columna_de_hornos", True):
        try: columna_de_hornos(t, objs, cams)
        except Exception as e_: t.log(f"columna de hornos: {type(e_).__name__} {e_}")
    def planta(b): c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return np.array([[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y] for x in (-b["sx"] / 2, b["sx"] / 2) for y in (-b["sy"] / 2, b["sy"] / 2)])
    usados = set(); COC = any(o["tipo"] == "electrodomestico" and (o.get("estilo") in ("horno", "cocina", "lavavajillas", "nevera", "lavadora") or o["caja"]["z1"] > 1.4) for o in objs) or any(o["tipo"] == "lavabo" and o.get("estilo") == "fregadero" for o in objs)
    TOPE, AZU = [], []                                                       # píxeles de todas las encimeras y de todas las franjas de azulejo: es la misma cocina, el color sale de todas juntas
    RI, TOM = esc.pop("_rincones", None) or [], []; nuevos = []
    def cocinero(o):
        """¿es de cocina?"""
        if X_ is None or not CFG.get("de_cocina", True): return 0.0
        try: return de_cocina(o, cams, X_)
        except Exception as e_: t.log(f"¿de cocina?: {e_}"); return 0.0
    try: z_ = np.load(t.ruta("nube.npz")); X_, N_ = z_["xyz"], z_["n"]
    except Exception: X_ = None

    def frente_real(a, eu, nor, u0, u1):
        """a cuánto de la pared está el plano de las puertas de ese tramo, por los puntos (o None)"""
        if X_ is None: return None
        p = X_[:, :2] - a; d, u = p @ nor, p @ eu; m = (d > 0.40) & (d < 0.80) & (u > u0 + 0.05) & (u < u1 - 0.05) & (X_[:, 2] > 0.15) & (X_[:, 2] < 0.80) & (np.abs(N_[:, :2] @ nor) > 0.8)
        if m.sum() < 400: return None
        H, E = np.histogram(d[m], bins=np.arange(0.40, 0.811, 0.01)); H = np.convolve(H, [1, 1, 1], "same"); i = int(np.argmax(H)); return float(np.median(d[m][np.abs(d[m] - E[i] - 0.005) < 0.015])) if H[i] > 0.3 * m.sum() else None
    for w in esc["paredes"]:
        a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"]) - a))); eu = (np.array(w["b"], float) - a) / L; nor = np.array([eu[1], -eu[0]]); I = []
        for o in objs:
            b = o["caja"]
            if CFG.get("cocina_su_pared", True) and not es_suya(o, w, esc["paredes"], B): continue
            if id(o) in usados or not (o["tipo"] in ("mueble_bajo", "armario") or o["tipo"] == "electrodomestico" and o.get("estilo") != "nevera") or not 0.62 < b["z1"] < (1.32 if o["tipo"] == "electrodomestico" else 1.15) or b["z0"] > 0.3: continue
            p = planta(b); u, d = (p - a) @ eu, (p - a) @ nor
            if d.min() < 0.75 and 0.40 < d.max() < 1.15 and u.max() - u.min() > 0.25 and (b["z1"] > 0.74 or cocinero(o) > 0.6): I.append([float(max(0, u.min())), float(min(L, u.max())), float(d.max()), o])
        I.sort(key=lambda q: q[0]); tr = []; fin = [0.0, L]
        for k_, q in enumerate(RI):                                           # (24 dic) el rincón de una cocina en L: el primer tramo llega a la esquina; el otro se para en su frente
            p = planta(q); u, d = (p - a) @ eu, (p - a) @ nor
            if not I or d.min() > 0.45 or d.max() < 0.3: continue
            lado = 0 if u.min() < 0.45 and u.max() < L - 0.3 else (1 if u.max() > L - 0.45 and u.min() > 0.3 else None)
            if lado is None: continue
            borde = I[0][0] if lado == 0 else L - max(z[1] for z in I); fondo = 0.6
            if borde > (u.max() if lado == 0 else L - u.min()) + 0.35: continue   # en esta pared no hay muebles que lleguen al rincón
            if k_ in TOM: fin[lado] = fondo if lado == 0 else L - fondo; borde -= fondo
            else: TOM.append(k_); borde -= fondo
            if 0.18 <= borde <= 0.95:                                         # cabe otro mueble entre la esquina y el primero que se vio
                u_ = (fondo, fondo + borde) if lado == 0 else (L - fondo - borde, L - fondo); o = dict(tipo="mueble_bajo", id=max(z["id"] for z in objs) + 1, nombre="mueble del rincón", confianza=0.5, detecciones=1, puntos=0, sin_puntos=True, color=list(next((z[3]["color"] for z in I if z[3]["tipo"] != "electrodomestico"), I[0][3]["color"])), texturas={}, caja=dict(cx=0.0, cy=0.0, sx=borde, sy=0.6, yaw=0.0, z0=0.0, z1=q["z1"])); objs.append(o); nuevos.append(o)
                I.insert(0 if lado == 0 else len(I), [float(u_[0]), float(u_[1]), 0.6, o]); t.log(f"mueble del rincón en {w['nombre']}: {borde:.2f} m")
            elif borde > 0.02: (I[0].__setitem__(0, fondo) if lado == 0 else max(I, key=lambda z: z[1]).__setitem__(1, L - fondo))   # solo un remate: el mueble de al lado llega hasta el rincón
            fin.append((lado, k_))
        for q in I:
            if tr and q[0] - max(z[1] for z in tr[-1]) < 0.38: tr[-1].append(q)
            else: tr.append([q])
        for T_ in tr:
            con_ap = any(q[3]["tipo"] == "electrodomestico" for q in T_) or any(o["tipo"] == "lavabo" and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ nor) < 0.7 and T_[0][0] - 0.3 < (np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ eu < T_[-1][1] + 0.3 for o in objs)
            colg = any(o["tipo"] in ("armario", "mueble_bajo", "estanteria") and o["caja"]["z0"] > 1.1 and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ nor) < 0.6 and T_[0][0] - 0.3 < (np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ eu < T_[-1][1] + 0.3 for o in objs)
            es_coc = False
            if not con_ap and not (COC and colg and all(0.80 < q[3]["caja"]["z1"] < 1.02 for q in T_)):   # (24 dic) el tramo sin aparatos, con armarios colgados encima, también es cocina
                v_ = [cocinero(q[3]) for q in T_ if not any(q[3] is n_ for n_ in nuevos)]; es_coc = bool(v_) and float(np.mean(v_)) > 0.6; t.log(f"{w['nombre']}: ¿{', '.join(str(q[3].get('nombre')) for q in T_)} de cocina? {float(np.mean(v_)) if v_ else 0:.2f}")
                if SIN_AP and not (colg and es_coc and float(np.mean(v_)) > 0.7): es_coc = False
                if not es_coc: continue
            pila = CFG.get("pila_sola", True) and any(o["tipo"] == "electrodomestico" and o.get("estilo") in ("horno", "cocina", "lavavajillas", "nevera") for o in objs) and not any(o["tipo"] in ("inodoro", "banera") for o in objs) and any(o["tipo"] == "lavabo" and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ nor) < 0.7 and T_[0][0] < (np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ eu < T_[-1][1] for o in objs)      # (30 dic) el fregadero en su propio mueble de 79 cm: salía un lavabo de porcelana encima de un armario
            if sum(q[1] - q[0] for q in T_) < (0.5 if es_coc or pila else 0.8): continue
            hs = [q[3]["caja"]["z1"] for q in T_ if q[3]["tipo"] != "electrodomestico"] or [0.92]; zt = float(np.clip(np.median(hs), 0.84, 0.97)); u0, u1 = T_[0][0], max(q[1] for q in T_); fr_ = frente_real(a, eu, nor, u0, u1); pr = float(np.clip(fr_ + 0.02 if fr_ else np.median([q[2] for q in T_]), 0.52, 0.80))   # (24 dic) la encimera sobresale 2 cm de las puertas
            esq = {q_[0] for q_ in fin[2:]}; u0 = fin[0] if u0 < (fin[0] + 0.05 if fin[0] else (0.65 if 0 in esq else 0.35)) else u0; u1 = fin[1] if L - u1 < (L - fin[1] + 0.05 if fin[1] < L else (0.65 if 1 in esq else 0.35)) else u1
            for o in objs:                                                    # (24 dic) contra una columna (nevera, horno en alto) la encimera acaba justo en su costado
                if o["caja"]["z1"] < 1.5 or o["caja"]["z0"] > 0.3 or o["tipo"] not in ("armario", "electrodomestico", "estanteria"): continue
                E_u = (planta(o["caja"]) - a) @ eu; E_d = (planta(o["caja"]) - a) @ nor
                if E_d.min() > 0.4 or E_d.max() < 0.2: continue
                if -0.30 < T_[0][0] - E_u.max() < 0.35 or -0.30 < E_u.min() - T_[-1][1] < 0.35: o["de_cocina"] = True      # es la columna de la cocina: lleva sus mismas puertas
                if -0.30 < T_[0][0] - E_u.max() < 0.35: u0 = T_[0][0] = float(max(0.0, E_u.max()))
                elif u0 < E_u.max() and E_u.max() < T_[0][0]: u0 = T_[0][0]
                if -0.30 < E_u.min() - T_[-1][1] < 0.35: u1 = T_[-1][1] = float(min(L, E_u.min()))
                elif u1 > E_u.min() and E_u.min() > T_[-1][1]: u1 = T_[-1][1]
            for q in T_:                                                      # (24 dic) la encimera tapa todos los muebles de verdad del tramo: uno que caía en el rincón se quedaba sin tapa, abierto por arriba
                if not any(q[3] is n_ for n_ in nuevos) and min(q[1], u1) - max(q[0], u0) < 0.6 * (q[1] - q[0]): u0, u1 = min(u0, q[0]), max(u1, q[1])
            for q in T_:                                                      # qué aparato es (de él depende la placa de encima)
                if q[3]["tipo"] == "electrodomestico" and not q[3].get("estilo") and X_ is not None and CFG.get("de_cocina", True):
                    try: k_ = que_aparato_es(q[3], cams, X_)
                    except Exception as e_: k_ = None; t.log(f"aparato: {e_}")
                    if k_: q[3]["estilo"] = k_; t.log(f"{q[3].get('nombre')}: es {k_}")
            for q, z in zip(T_, T_[1:]):                                      # vecinos: sin pisarse
                if q[1] > z[0]: q[1] = z[0] = (q[1] + z[0]) / 2
                elif z[0] - q[1] < 0.12: q[1] = z[0] = (q[1] + z[0]) / 2 if "electrodomestico" not in (q[3]["tipo"], z[3]["tipo"]) else (z[0] if q[3]["tipo"] != "electrodomestico" else q[1])
            for q in T_:
                o = q[3]; b = o["caja"]; c = a + eu * (q[0] + q[1]) / 2 + nor * (pr - 0.02) / 2; o["caja"] = dict(cx=float(c[0]), cy=float(c[1]), sx=float(max(0.2, q[1] - q[0])), sy=float(pr - 0.02), yaw=float(math.atan2(eu[1], eu[0])), z0=0.0, z1=zt - 0.038); o["frente"] = "y0"; usados.add(id(o)); o["bajo_encimera"] = True; o["frente_medido"] = bool(fr_)   # (−y propio = hacia la habitación)
            if CFG.get("hasta_el_fregadero", True) and not any(o["tipo"] in ("inodoro", "banera") for o in objs):
                for r_ in hasta_el_fregadero(objs, a, eu, nor, L, u0, u1, pr, zt):
                    u0, u1 = r_["u0"], r_["u1"]; m_ = r_["mueble"]; t.log(f"{w['nombre']}: la encimera sigue hasta el fregadero, de {u0:.2f} a {u1:.2f} m" + (", con su mueble debajo" if m_ else ""))
                    if m_: m_.update(id=max(z["id"] for z in objs) + 1, color=list(next((z["color"] for z in objs if z["tipo"] in ("armario", "mueble_bajo") and z.get("color")), [225, 222, 215]))); objs.append(m_); usados.add(id(m_))
            hu = []
            for o in objs:
                if o["tipo"] != "lavabo": continue
                p = np.array([o["caja"]["cx"], o["caja"]["cy"]]); u, d = (p - a) @ eu, (p - a) @ nor
                if u0 < u < u1 and -0.1 < d < 0.8:
                    o.setdefault("_visto", [float(p[0]), float(p[1])])        # dónde lo vio la cámara, antes de encajarlo en una encimera
                    W = float(np.clip(max(o["caja"]["sx"], o["caja"]["sy"]), 0.42, 0.62)); F = 0.42; u = float(np.clip(u, u0 + W / 2 + 0.05, u1 - W / 2 - 0.05)); hu.append([u - W / 2, u + W / 2, pr / 2 - F / 2, pr / 2 + F / 2]); c = a + eu * u + nor * pr / 2
                    o["caja"] = dict(cx=float(c[0]), cy=float(c[1]), sx=W, sy=F, yaw=float(math.atan2(eu[1], eu[0])), z0=zt - 0.18, z1=zt); o["frente"] = "y0"; o["encastrado"] = True; o["estilo"] = "fregadero" if any(q[3]["tipo"] == "electrodomestico" and q[3].get("estilo") in ("horno", "cocina", "lavavajillas") for q in I) or any(x.get("estilo") in ("horno", "cocina", "lavavajillas") for x in objs) else o.get("estilo")
            im, cob = g.textura_nitida(cams, np.array([*(a + eu * u0 + nor * pr), zt]), np.array([*eu, 0.0]), np.array([*(-nor), 0.0]), u1 - u0, pr, normal=np.array([0, 0, 1.0]), px_m=400, max_cams=10); v = g.ULTIMA_MASCARA; col = [70, 70, 72]
            if cob > 0.2:                                                     # el color que más se repite (encima hay cosas)
                q = im[v]; k = (q // 24).astype(int); k = k[:, 0] * 121 + k[:, 1] * 11 + k[:, 2]; f = np.bincount(k).argmax(); col = [int(x) for x in np.median(q[k == f], 0)]
            pls = []
            if cajas and cob > 0.25 and not hu and CFG.get("fregadero_visto", True):      # (24 dic) el fregadero, visto desde arriba (el detector casi nunca lo da)
                q = fregadero_en(im, v, cams, a, eu, nor, u0, u1, pr, zt, cajas)
                if q:
                    a0, a1, b0, b1, lad, dos = (q[k] for k in ("a0", "a1", "b0", "b1", "lado", "dos")); se = min(0.86, a1 - a0) if dos else min(0.48, 0.55 * (a1 - a0)) if lad else min(0.60, a1 - a0); F = 0.40; W = max(0.36, se); m_ = (a0 + a1) / 2 if not lad else (a0 + W / 2 + 0.03 if lad > 0 else a1 - W / 2 - 0.03); m_ = float(np.clip(m_, u0 + W / 2 + 0.04, max(u0 + W / 2 + 0.04, u1 - W / 2 - 0.04))); c = a + eu * m_ + nor * pr / 2
                    o = dict(tipo="lavabo", id=max(z["id"] for z in objs) + 1, nombre="fregadero", confianza=round(q["voto"], 2), detecciones=1, puntos=0, sin_puntos=True, desde_fotos=True, color=[200, 200, 200], texturas={}, estilo="fregadero", encastrado=True, frente="y0", caja=dict(cx=float(c[0]), cy=float(c[1]), sx=float(W), sy=F, yaw=float(math.atan2(eu[1], eu[0])), z0=zt - 0.18, z1=zt))
                    if lad: o["escurridor"] = [int(lad), round(float(max(0.25, a1 - a0 - W - 0.05)), 2)]
                    if dos: o["senos"] = 2
                    objs.append(o); hu.append([m_ - W / 2, m_ + W / 2, pr / 2 - F / 2, pr / 2 + F / 2]); t.log(f"  fregadero en {w['nombre']}: {a1 - a0:.2f} × {b1 - b0:.2f} m ({q['voto']:.2f}; desde arriba {q['nota']:.2f}, en las fotos {q['fotos']:.2f})" + (", de dos senos" if dos else ", con escurridor" if lad else ""))
            if cajas and cob > 0.25:                                          # (24 dic) la placa: su foto real, en su sitio
                for q in sorted(cajas(Image.fromarray(im), ("cooktop. gas stove top. induction hob.",)), key=lambda q: -q[1]):
                    pu, pd = ((u0 + q[2] * (u1 - u0), u0 + q[3] * (u1 - u0)), (pr * (1 - q[5]), pr * (1 - q[4])))
                    if q[1] < 0.3 or not (0.42 < pu[1] - pu[0] < 1.0 and 0.34 < pd[1] - pd[0] < 0.62) or any(min(pu[1], z["u1"]) > max(pu[0], z["u0"]) for z in pls) or any(min(pu[1], z[1]) - max(pu[0], z[0]) > 0.1 for z in hu): continue
                    h_, w_ = im.shape[:2]; r_ = slice(max(0, int((1 - q[5]) * h_)), int((1 - q[4]) * h_)), slice(max(0, int(q[2] * w_)), int(q[3] * w_))
                    if v[r_].mean() < 0.9: continue
                    if CFG.get("fregadero_visto", True) and que_hay(im[r_])["placa"] < 0.4: continue      # un fregadero de acero con su escurridor también parece una placa
                    n_ = f"{w['nombre']}_placa{len(pls)}.jpg"; Image.fromarray(sin_brillos(im[r_])).save(t.ruta("texturas", n_), quality=94); pls.append(dict(u0=float(pu[0]), u1=float(pu[1]), d0=float(pd[0]), d1=float(pd[1]), img=n_)); t.log(f"  placa en {w['nombre']}: {pu[1] - pu[0]:.2f} × {pd[1] - pd[0]:.2f} m ({q[1]:.2f})")
            if not pls:                                                       # no se ve la placa, pero debajo hay un horno: va encima de él
                for q in T_:
                    if q[3].get("estilo") in ("horno", "cocina") and not any(min(q[1], z[1]) - max(q[0], z[0]) > 0.1 for z in hu): m_ = (q[0] + q[1]) / 2; pls.append(dict(u0=m_ - 0.29, u1=m_ + 0.29, d0=pr / 2 - 0.25, d1=pr / 2 + 0.25))
            e = dict(pared=w["nombre"], u0=u0, u1=u1, prof=pr, z=zt, color=col, huecos=hu, placas=pls); esc["encimeras"].append(e)
            if cob > 0.2:
                import materiales as ma
                v = v.copy(); h_, w_ = v.shape                                # sin la placa ni el fregadero
                for z_ in [(q["u0"], q["u1"], q["d0"], q["d1"]) for q in pls] + [tuple(q) for q in hu]: v[max(0, int(z_[2] * 400) - 12):int(z_[3] * 400) + 12, max(0, int((z_[0] - u0) * 400) - 12):max(0, int((z_[1] - u0) * 400) + 12)] = False
                if CFG.get("encimera_sin_quemar", True): v = sin_quemar(im, v)
                e["_tr"] = ma.mejores_trozos(im, v, 400, lados=(0.35, 0.25, 0.18), n=6)[0]; q = im[v]; TOPE.append(q[:: max(1, len(q) // 20000)]); e["_vale"] = float(v.mean())
            t.log(f"encimera en {w['nombre']}: {u1 - u0:.2f} m, {len(T_)} muebles debajo, {len(hu)} fregadero(s), color {col}")
            # azulejo: la franja entre la encimera y los muebles altos
            z1 = min([o["caja"]["z0"] for o in objs if o["tipo"] in ("armario", "estanteria", "mueble_bajo") and o["caja"]["z0"] > zt + 0.3 and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ nor) < 0.5] + [zt + 0.52]); z1 = float(np.clip(z1, zt + 0.4, zt + 0.7))
            im, cob = g.textura_nitida(cams, np.array([*(a + eu * u0), zt + 0.02]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), u1 - u0, z1 - zt - 0.02, normal=np.array([*nor, 0.0]), px_m=360, max_cams=12)
            e["_z1"] = z1
            if cob > 0.12: AZU.append((im, g.ULTIMA_MASCARA.copy())); e["_tira"] = len(AZU) - 1
    if CFG.get("fregadero_de_rincon", True): un_hueco(t, esc["encimeras"], {w["nombre"]: w for w in esc["paredes"]}, objs)
    if CFG.get("es_la_encimera", True):
        for o in [o for o in objs if "caja" in o and es_la_encimera(esc["encimeras"], {w["nombre"]: w for w in esc["paredes"]}, o)]: objs[:] = [q for q in objs if q is not o]; t.log(f"  {o.get('nombre')}: de {100 * (o['caja']['z1'] - o['caja']['z0']):.0f} cm de alto, es la propia encimera: fuera")
    if CFG.get("placa_con_cazuelas", True):                                   # (29 dic) la placa con sus cazuelas, dada por otro aparato: salía una caja de cristal encima de la cocina
        for o in [o for o in objs if o["tipo"] == "electrodomestico" and o.get("estilo") in ("horno", "cocina", None) and not o.get("bajo_encimera") and o["caja"]["z0"] > 0.6 and o["caja"]["z1"] < 1.6]:      # (hasta 1,60: con el salpicadero o la tetera, 44 cm de alto)
            d_ = next((q for q in objs if q is not o and q["tipo"] == "electrodomestico" and q.get("bajo_encimera") and abs(q["caja"]["z1"] - o["caja"]["z0"]) < 0.3 and encima_de(o["caja"], q["caja"]) > 0.5 and (o["caja"]["z1"] < 1.3 or q.get("estilo") in ("horno", "cocina"))), None)
            if d_: objs[:] = [q for q in objs if q is not o]; t.log(f"{o.get('nombre')}: es la placa de {d_.get('nombre')} con lo que tiene encima: fuera")
    sobra = [o for o in nuevos if not o.get("bajo_encimera")]                 # los del rincón que se quedaron sin encimera no existen
    if sobra: objs[:] = [o for o in objs if not any(o is n_ for n_ in sobra)]
    E_ = esc["encimeras"]
    def moda(L):
        """el color que más se repite entre todos los trozos (lo demás son cosas puestas encima, sombras y reflejos)"""
        q = np.concatenate(L).astype(float); k = np.round(q / 14).astype(int); u, c = np.unique(k, axis=0, return_counts=True); m = (np.abs(k - u[c.argmax()]).max(1) <= 1); return [int(x) for x in np.median(q[m], 0)]
    MED_ = []
    TR = []; me_ = max([e.get("_vale", 0) for e in E_] or [0])
    if TOPE and any(e.get("_vale", 0) < 0.25 * me_ for e in E_):              # (25 dic) la de debajo de la ventana, quemada casi entera, no dice nada: una de granito marrón salía blanca
        k_ = [e.get("_vale", 0) >= 0.25 * me_ for e in E_ if "_vale" in e]; TOPE = [q for q, s_ in zip(TOPE, k_) if s_]; [e.pop("_tr", None) for e in E_ if e.get("_vale", 1) < 0.25 * me_]
    for e in E_: TR += e.pop("_tr", []); e.pop("_vale", None)
    if TOPE:
        col = moda(TOPE)
        if TR:                                                               # mejor, el color de los trozos limpios que más se parecen entre sí
            M_ = np.array([np.median(z.reshape(-1, 3), 0) for z in TR]); V_ = (np.abs(M_[:, None] - M_[None]).max(2) < 30).sum(1); col = [int(x) for x in np.median(M_[np.abs(M_ - M_[V_.argmax()]).max(1) < 30], 0)]
        if CFG.get("encimera_catalogo", True) and TR:                         # (24 dic) jaspeada, de piedra, de mármol… la muestra del catálogo que más se parece
            try:
                import catalogo, materiales as ma
                TR = [z for z in TR if np.abs(np.median(z.reshape(-1, 3), 0) - col).max() < 45] or TR; gr = float(np.median([ma.grano(z, 400)[0] for z in TR])); c_ = catalogo.elegir(TR[:8], 400, ("piedra", "vinilo", "marmol", "terrazo", "cemento"))
                p_ = catalogo.primero(c_) if c_ and gr > 3.0 else None
                if p_: [e.update(material=dict(p_[1], id=p_[0])) for e in E_]; t.log(f"  encimera de {p_[0]} ({dict(c_).get(p_[0], 0):.2f}; grano {gr:.1f}), color {col}")
            except Exception as e__: t.log(f"  encimera: {e__}")
        MED_ = [list(e["color"]) for e in E_]
        for e in E_: e["medido"] = list(e["color"])
        for e in E_: e["color"] = list(col)
    if E_ and X_ is not None and CFG.get("placa_en_fotos", True):
        try: buscar_placa(t, esc, cams, X_, objs)
        except Exception as e__: t.log(f"  buscando la placa: {e__}")
    if E_ and X_ is not None and CFG.get("encimera_mirada", True):
        try: tq = de_que_es_la_encimera(E_, esc["paredes"], cams, X_)
        except Exception as e__: tq = None; t.log(f"  de qué es la encimera: {e__}")
        if tq:
            k_ = max(tq, key=tq.get); t.log(f"  encimera {k_} ({', '.join(f'{a} {b:.2f}' for a, b in tq.items())})")
            for e in E_: e["que"] = k_ if tq[k_] > 0.45 else None
            if k_ == "liso" and tq[k_] > 0.6: [e.pop("material", None) for e in E_]      # sin vetas ni manchas
    if E_ and X_ is not None and CFG.get("encimera_negra", True):             # (25 dic) la de granito negro
        try:
            W_ = {w["nombre"]: w for w in esc["paredes"]}; to_ = tono_de_tapa(cams, X_, [caja_de_encimera(e, W_[e["pared"]]) for e in sorted(E_, key=lambda e: e["u0"] - e["u1"])])
            if to_:
                t.log("  tono de la encimera: " + ", ".join(f"{a} {b:.2f}" for a, b in sorted(to_.items(), key=lambda q: -q[1])[:3]))
                if CFG.get("encimera_laminada", True) and tq and tapa_de_madera(tq, to_, E_[0]["color"]): [(e.update(que="madera"), e.pop("material", None)) for e in E_]; t.log(f"  encimera de laminado con veta de madera, color {E_[0]['color']}")
                if es_negra(to_["negra"], E_[0]["color"], MED_): c_ = color_de_negra(TOPE); [(e.update(color=list(c_), negra=True, que="piedra"), e.pop("material", None)) for e in E_]; t.log(f"  encimera negra y pulida: {c_}")
        except Exception as e__: t.log(f"  tono de la encimera: {type(e__).__name__} {e__}")
    az = rejillas(AZU, 360) if AZU else None                                  # (24 dic) el mismo azulejo en todas las paredes: se mide con todas a la vez
    for e in E_: e["_z1"] = e.pop("_z1", e["z"] + 0.5)
    fd_ = frente_de_cocina(AZU) if AZU and CFG.get("frente_mirado", True) else None
    if fd_:
        t.log(f"  frente de la cocina: azulejo {fd_['azulejo']:.2f}, liso {fd_['liso']:.2f}")
        if az and fd_["azulejo"] < 0.35: az = None                            # (24 dic) un panel liso con la sombra de los enchufes daba «juntas»
        pa_ = None
        if fd_["liso"] > 0.65 and not az and CFG.get("panel_mirado", True) and X_ is not None:
            try: pa_ = hay_panel(E_, esc["paredes"], cams, X_)
            except Exception as e__: t.log(f"  panel de la cocina: {type(e__).__name__} {e__}")
            if pa_ is not None: t.log(f"  ¿un panel detrás de la encimera? {pa_:.2f}" + ("" if pa_ > 0.5 else ": no, es la pared pintada"))
        if fd_["liso"] > 0.65 and not az and (pa_ is None or pa_ > 0.5): c_ = moda([im[v][:: max(1, int(v.sum()) // 20000)] for im, v in AZU if v.sum() > 500]); [e.update(frente_liso=dict(color=list(c_), z1=e["_z1"])) for e in E_]; t.log(f"  frente liso: {c_}")
    if E_ and X_ is not None and not (az and fd_ and fd_["azulejo"] > 0.5) and CFG.get("frente_de_ladrillo", True):
        try:
            p_, c_ = frente_de_ladrillo(E_, esc["paredes"], cams, X_)
            if p_ > 0.58:
                import chimeneas
                az = None; L_, an_, al_ = chimeneas.dibujar_ladrillo(c_); Image.fromarray(L_).save(t.ruta("texturas", "ladrillo_cocina.png")); Image.fromarray(chimeneas.dibujar_ladrillo.relieve).save(t.ruta("texturas", "ladrillo_cocina_relieve.png")); t.log(f"  frente de ladrillo ({p_:.2f}), {c_}")
                for e in E_: e.pop("frente_liso", None); e["azulejo"] = dict(ancho=an_, alto=al_, color=c_, junta=[176, 168, 156], img="ladrillo_cocina.png", relieve="ladrillo_cocina_relieve.png", z1=e["_z1"], ladrillo=True)
        except Exception as e__: t.log(f"  frente de ladrillo: {type(e__).__name__} {e__}")
    if az:
        if abs(sum(az["junta"]) - sum(az["color"])) < 60: az["junta"] = [int(min(235, v + 0.75 * (205 - v))) for v in az["color"]]
        az["img"] = "azulejo_cocina.png"; Image.fromarray(dibujar_azulejo(az)).save(t.ruta("texturas", az["img"])); t.log(f"  azulejo de la cocina: {100 * az['ancho']:.0f} × {100 * az['alto']:.0f} cm, {az['color']}, junta {az['junta']} (claridad {az['claridad']}, {az['piezas']} piezas vistas enteras)")
        for e in E_: e["azulejo"] = dict(az, z1=e["_z1"])
    if CFG.get("copete", True) and AZU:                                       # (26 dic) el copete de la encimera, en toda la cocina igual
        C_ = [(q, e["u1"] - e["u0"]) for e in E_ if "_tira" in e for q in [copete(*AZU[e["_tira"]], TOPE_)] if q] if (TOPE_ := (E_[0].get("color") if E_ else None)) else []
        if C_ and sum(l_ for _, l_ in C_) > 0.35 * sum(e["u1"] - e["u0"] for e in E_ if "_tira" in e):
            hc = float(np.median([q[0] for q, _ in C_]))
            if 0.045 <= hc <= 0.26: [e.update(copete=round(hc, 3)) for e in E_]; t.log(f"  copete de {100 * hc:.0f} cm ({len(C_)} de {sum('_tira' in e for e in E_)} encimeras: {', '.join(f'{100 * q[0]:.0f}' for q, _ in C_)} cm)")
    for e in E_: e.pop("_tira", None)
    for e in E_: e.pop("_z1", None)
    seguidas(E_, esc["paredes"])


def seguidas(E_, paredes, holgura=0.14):
    """(24 dic) la misma cocina en dos paredes que hacen esquina: la encimera va a la misma altura y el panel (o el azulejo) sigue hasta el rincón. La encimera de una pared empieza donde acaba el fondo de la otra, y el panel
    se cortaba también ahí: quedaba medio metro de pared desnuda en la esquina. Pone pu0 y pu1 (de dónde a dónde va el panel)"""
    if len(E_) > 1 and max(e["z"] for e in E_) - min(e["z"] for e in E_) < 0.1:
        z = float(np.median([e["z"] for e in E_]))
        for e in E_:
            for k in ("frente_liso", "azulejo"):
                if e.get(k): e[k]["z1"] = float(e[k]["z1"] + z - e["z"])
            e["z"] = z
        T = [e[k]["z1"] for e in E_ for k in ("frente_liso",) if e.get(k)]
        if T and max(T) - min(T) < 0.12: [e["frente_liso"].update(z1=float(np.median(T))) for e in E_ if e.get("frente_liso")]
    W = {w["nombre"]: w for w in paredes}; largo = lambda w: math.dist(w["a"], w["b"])
    for e in E_:
        w = W.get(e["pared"])
        if not w: continue
        for q in E_:
            v = W.get(q["pared"])
            if q is e or not v: continue
            if math.dist(v["b"], w["a"]) < 0.03 and q["u1"] > largo(v) - 0.06 and abs(e["u0"] - q["prof"]) < holgura: e["pu0"] = 0.0
            if math.dist(v["a"], w["b"]) < 0.03 and q["u0"] < 0.06 and abs(largo(w) - e["u1"] - q["prof"]) < holgura: e["pu1"] = float(largo(w))
    return E_


def islas(t, esc, cams, X, N, tapa, C=None):
    """(24 dic) la isla, la barra o la península: un mueble suelto a la altura de la encimera y con su mismo tablero. Como no está pegado a una pared se dibujaba como un aparador de roble.
    tapa(cams, o) da el color de lo de arriba. Pone o["isla"] = {color, material} de la encimera y ajusta su altura (la cafetera de encima la subía)"""
    E = esc.get("encimeras") or []
    if not E or X is None: return
    sin_ver = CFG.get("encimera_sin_ver", True) and not any(e.get("medido") for e in E)      # (31 dic) la encimera no se vio de cerca: su gris (70, 70, 72) es el de relleno, y comparada con él la isla «no era de la cocina»
    zt = float(np.median([e["z"] for e in E])); cz = np.median([e["color"][:3] for e in E], 0).astype(float); f = lambda c: np.asarray(c, float) / max(1.0, float(np.sum(c)))
    ra = lambda b: 0.5 * min(b["sx"], b["sy"]) + 0.5 * max(b["sx"], b["sy"])
    CO = [o for o in esc["objetos"] if o["tipo"] in ("armario", "mueble_bajo", "electrodomestico") and (o.get("bajo_encimera") or "encimera" in (o.get("fuentes") or []))]

    def junto(o):
        """¿toca la cocina? El mueble de la tele, a cuatro metros, también mide 82 cm"""
        return any(q is not o and math.hypot(q["caja"]["cx"] - o["caja"]["cx"], q["caja"]["cy"] - o["caja"]["cy"]) < 0.5 * (ra(q["caja"]) + ra(o["caja"])) + 0.35 for q in CO)
    for o in esc["objetos"]:
        b = o["caja"]
        if o["tipo"] not in ("armario", "mueble_bajo") or o.get("bajo_encimera") or o.get("encastrado") or b["z0"] > 0.45 or not 0.76 < b["z1"] < 1.35 or min(b["sx"], b["sy"]) < 0.30: continue
        c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; m = (np.abs(d @ [c, s]) < b["sx"] / 2 - 0.04) & (np.abs(d @ [-s, c]) < b["sy"] / 2 - 0.04) & (np.abs(N[:, 2]) > 0.85) & (X[:, 2] > 0.70) & (X[:, 2] < 1.15); z = X[m, 2]
        if len(z) < 60: continue
        h, k = np.histogram(z, bins=np.arange(0.70, 1.16, 0.01)); h = np.convolve(h, [1, 1, 1], "same"); z_ = float(k[int(h.argmax())] + 0.005)
        if h.max() < 0.25 * len(z) or abs(z_ - zt) > 0.10: continue           # (24 dic) una isla puede ir unos centímetros más baja que la cocina: con 6 cm de margen, una de 6,5 se dibujaba como un aparador de madera
        q = tapa(cams, dict(o, caja=dict(b, z1=z_)))
        if q is None and C is not None:                                       # (24 dic) desde arriba apenas se ve (la isla de detrás de la mesa): el color de sus puntos
            k_ = m & (np.abs(X[:, 2] - z_) < 0.03); q = [int(v) for v in np.median(np.asarray(C)[k_].astype(float), 0)] if k_.sum() > (80 if junto(o) else 300) else None      # (30 dic) con 300 puntos y 2 cm, la península de 43649794 se quedaba con la tapa blanca
        if q is None and "encimera" in (o.get("fuentes") or []): q = [int(v) for v in cz]      # se puso justo porque la encimera seguía por ahí
        if q is None: t.log(f"{o.get('nombre')}: a la altura de la encimera ({z_:.2f} m), pero no se le ve la tapa"); continue
        r = (sum(q) + 30) / (cz.sum() + 30); igual = np.abs(f(q) - f(cz)).max() < 0.05 and 0.5 < r < 2.0 or max(max(q), cz.max()) < 90
        if not igual and any(e.get("negra") for e in E):                      # pulida y negra, refleja la madera de los muebles: se mira la foto entera
            to_ = tono_de_tapa(cams, X, [dict(b, z1=z_)])
            if to_: igual = to_["negra"] > 0.45 and to_["negra"] > to_["madera"]; t.log(f"  {o.get('nombre')}: de arriba parece {max(to_, key=to_.get)} (negra {to_['negra']:.2f}, madera {to_['madera']:.2f})")
        pila_ = any(z["tipo"] == "lavabo" and abs((z["caja"]["cx"] - b["cx"]) * c + (z["caja"]["cy"] - b["cy"]) * s) < b["sx"] / 2 + 0.05 and abs(-(z["caja"]["cx"] - b["cx"]) * s + (z["caja"]["cy"] - b["cy"]) * c) < b["sy"] / 2 + 0.05 for z in esc["objetos"]) and not any(z["tipo"] in ("inodoro", "banera") for z in esc["objetos"])      # con un fregadero encima, es de la cocina aunque la separe un pasillo
        if sin_ver and not igual and (junto(o) or pila_):
            igual = True; cz = np.asarray(q, float); t.log(f"  la encimera no se vio de cerca: su color, el de la isla, {[int(v) for v in q]}")
            for e in E: e["color"] = [int(v) for v in q]
        t.log(f"{o.get('nombre')}: a la altura de la encimera ({z_:.2f} m), tablero {[int(v) for v in q]}" + (": es de la cocina (isla o barra)" if igual else f"; no es como la encimera {[int(v) for v in cz]}"))
        if igual: o["isla"] = dict(color=[int(v) for v in cz], material=next((e["material"] for e in E if e.get("material")), None), que=E[0].get("que"), negra=any(e.get("negra") for e in E)); b["z1"] = z_; o.pop("color_tapa", None)


def fregadero_de_isla(t, objs):
    """(31 dic) el fregadero de una isla o península salía como un lavabo de porcelana puesto encima (48458329, 42446444). Se mete en su tablero; y si cae entre dos muebles de la isla, falta el del medio y se pone → cuántos"""
    if any(o["tipo"] in ("inodoro", "banera") for o in objs): return 0
    n = 0; I = [o for o in objs if o.get("isla")]
    def dentro(q, p): b = q["caja"]; d = np.array(p) - [b["cx"], b["cy"]]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return abs(d @ [c, s]) - b["sx"] / 2, abs(d @ [-s, c]) - b["sy"] / 2
    for o in [o for o in objs if o["tipo"] == "lavabo" and not o.get("encastrado")]:
        p = [o["caja"]["cx"], o["caja"]["cy"]]; q = next((q for q in I if max(dentro(q, p)) < 0.08 and abs(o["caja"]["z1"] - q["caja"]["z1"]) < 0.16), None)
        if q is None:                                                         # ¿en el hueco entre dos?
            for a in I:
                for b in I:
                    A, B = a["caja"], b["caja"]
                    if a is b or abs(math.sin(A["yaw"] - B["yaw"])) > 0.1 or q is not None: continue
                    d = np.array([B["cx"] - A["cx"], B["cy"] - A["cy"]]); L = float(np.hypot(*d)); e = d / max(L, 1e-6); k = abs(e @ [math.cos(A["yaw"]), math.sin(A["yaw"])]) > 0.7; la, lb = (A["sx"], B["sx"]) if k else (A["sy"], B["sy"]); h = L - (la + lb) / 2; u = float((np.array(p) - [A["cx"], A["cy"]]) @ e); v = abs(float((np.array(p) - [A["cx"], A["cy"]]) @ [-e[1], e[0]]))
                    if not 0.25 < h < 0.95 or not la / 2 - 0.1 < u < L - lb / 2 + 0.1 or v > 0.3: continue
                    m = np.array([A["cx"], A["cy"]]) + e * (la / 2 + h / 2); q = dict(tipo="mueble_bajo", nombre="mueble del fregadero", id=max(z["id"] for z in objs) + 1, confianza=0.5, detecciones=1, puntos=0, sin_puntos=True, texturas={}, frente=a.get("frente", "y0"), isla=dict(a["isla"]), color=list(a["color"]), caja=dict(A, cx=float(m[0]), cy=float(m[1]), **({"sx": h} if k else {"sy": h}))); objs.append(q)
        if q is None: continue
        b = q["caja"]; an, fo = max(b["sx"], b["sy"]), min(b["sx"], b["sy"]); yaw = b["yaw"] + (0.0 if b["sx"] >= b["sy"] else math.pi / 2); c, s = math.cos(yaw), math.sin(yaw); d = np.array(p) - [b["cx"], b["cy"]]; W = float(np.clip(max(o["caja"]["sx"], o["caja"]["sy"]), 0.40, min(0.60, max(0.40, an - 0.10)))); F = float(min(0.40, fo - 0.16))
        if F < 0.26: continue
        u, v = float(np.clip(d @ [c, s], -(an - W) / 2 + 0.05, (an - W) / 2 - 0.05)) if an - W > 0.1 else 0.0, float(np.clip(d @ [-s, c], -(fo - F) / 2 + 0.06, (fo - F) / 2 - 0.09)) if fo - F > 0.15 else 0.0
        o["caja"] = dict(cx=float(b["cx"] + c * u - s * v), cy=float(b["cy"] + s * u + c * v), sx=W, sy=F, yaw=float(yaw), z0=float(b["z1"] - 0.18), z1=float(b["z1"])); o.update(frente="y0", encastrado=True, estilo="fregadero", mueble=q["id"], nombre="fregadero"); n += 1; t.log(f"  el fregadero va en la isla ({q.get('nombre')}), de {W:.2f} × {F:.2f} m")
    return n


TIRADOR = {"sin": ["modern handleless kitchen cabinets", "kitchen cabinet doors without any handles"], "barra": ["kitchen cabinets with metal bar handles", "kitchen drawers with long steel handles"], "pomo": ["kitchen cabinets with round knobs"], "arco": ["kitchen cabinets with bow handles", "kitchen cabinets with cup handles"]}
ACABADO = {"brillo": ["high gloss kitchen cabinets", "glossy lacquered kitchen cabinet doors reflecting light"], "mate": ["matte painted kitchen cabinets", "shaker style kitchen cabinets painted in a plain color"], "madera": ["wooden kitchen cabinets with visible wood grain", "oak kitchen cabinets"]}


def decidir_estilo(ac, ti, vistos, hojas):
    """ac, ti: lo que dicen las fotos del acabado y de los tiradores; vistos: tiradores encontrados en las hojas → (acabado o None, ¿sin tiradores?)"""
    k = max(ac, key=ac.get); k = k if ac[k] > 0.55 else None; q = vistos / max(1, hojas); return k, bool(ti["sin"] > 0.45 and q < (0.5 if k == "brillo" else 0.35) or ti["sin"] > 0.70 and q < 0.6)      # con brillo, muchos «tiradores» son reflejos de las lámparas


LARGO_TIRADOR = {"arco": (0.11, 0.09, 0.17), "barra": (0.16, 0.12, 0.45), "pomo": (0.035, 0.03, 0.04)}


def mismo_tirador(O, ti):
    """(24 dic) todas las puertas de una cocina llevan el mismo tirador: el que más se ha visto, contando también lo que dicen las fotos del conjunto (ti). Un arco de 10 cm visto de lejos parecía un pomo → la forma, o None si no está claro"""
    n = {}
    for o in O:
        if o.get("tirador"): n[o["tirador"]] = n.get(o["tirador"], 0) + int(o.get("_tir_vistos", 0))
    tot = sum(n.values()); s_ = sum(ti.get(k, 0) for k in LARGO_TIRADOR) or 1.0
    if tot < 3: return None
    P = {k: 0.6 * n.get(k, 0) / tot + 0.4 * ti.get(k, 0) / s_ for k in LARGO_TIRADOR}; k = max(P, key=P.get)
    if P[k] < 0.45 or n.get(k, 0) < 2: return None
    tip, lo, hi = LARGO_TIRADOR[k]; L = [q[3] for o in O if o.get("tirador") == k for p in o.get("paneles") or [] for q in p.get("tiradores") or [] if lo * 0.8 <= q[3] <= hi]; la = float(np.clip(np.median(L), lo, hi)) if len(L) > 2 else tip
    for o in O:
        if o.get("sin_tirador"): continue
        otro = o.get("tirador") not in (None, k); o["tirador"] = k
        for p in o.get("paneles") or []:
            if p.get("tiradores"): p["tiradores"] = [list(q) for q in p["tiradores"]]      # recién medidos vienen en tuplas, que no se pueden cambiar
            for q in p.get("tiradores") or []:
                if k == "pomo" or otro or not 0.7 * la < q[3] < 1.6 * la: q[3] = round(la, 3)
                if otro and k != "pomo" and p["tipo"] in ("puerta", "cajon"): q[2] = p["tipo"] == "cajon"      # el arco va tumbado en los cajones y de pie en las puertas
    return k


def estilo(t, esc, cams, X, fotos=14):
    """(24 dic) cómo es la cocina en conjunto: lacada con brillo, pintada o de madera, y si las puertas llevan tirador. Hoja a hoja se equivocaba: el canto de una puerta sin tirador parecía una barra y un lacado marrón, nogal"""
    import plantas, verificador
    O = [o for o in esc["objetos"] if o["tipo"] in ("mueble_bajo", "armario") and (o.get("bajo_encimera") or o.get("isla") or o.get("de_cocina") or esc.get("encimeras") and o["caja"]["z0"] > 0.9)]; B = [o for o in O if o["caja"]["z0"] < 0.5]
    if len(B) < 2 and len(O) >= 2 and CFG.get("estilo_por_los_altos", True): B = O      # (31 dic) un lavadero: debajo solo hay lavadoras, y los armarios blancos y brillantes de encima, sin que nadie preguntara, salían de madera
    if len(B) < 2: return
    F = []
    for o in sorted(B, key=lambda o: -o["caja"]["sx"] * o["caja"]["z1"])[:5]: F += [f[k] for f in verificador.recortes(cams, o, X, n=2) for k in (0, 1)]
    if len(F) < 2: return
    M = verificador._siglip(); ac, ti = plantas._notas(M, F[:fotos], ACABADO), plantas._notas(M, F[:fotos], TIRADOR); H = [p for o in O for p in o.get("paneles") or [] if p["tipo"] in ("puerta", "cajon")]; vi = sum(int(o.get("_tir_vistos", 0)) for o in O); a, sin = decidir_estilo(ac, ti, vi, len(H)); orden = lambda d: ", ".join(f"{k} {v:.2f}" for k, v in sorted(d.items(), key=lambda z: -z[1])[:3])
    t.log(f"cocina: {a or 'acabado dudoso'} ({orden(ac)}), {'sin tiradores' if sin else 'con tiradores'} ({orden(ti)}; {vi} vistos en {len(H)} hojas)")
    for o in O:
        if a in ("brillo", "mate"):
            o["acabado"] = a; o["madera"] = False
            for p in o.get("paneles") or []:
                if p["tipo"] != "hueco": p["madera"] = False
        elif a == "madera" and ac["madera"] > 0.7: o["madera"] = True; [p.update(madera=True) for p in o.get("paneles") or [] if p["tipo"] in ("puerta", "cajon")]
        if sin:
            o["sin_tirador"] = True; o.pop("tirador", None)
            for p in o.get("paneles") or []: p.pop("tiradores", None); p["tirador"] = False
    if not sin and CFG.get("mismo_tirador", True):
        k_ = mismo_tirador(O, ti)
        if k_: t.log(f"cocina: tirador en {k_} en todas las puertas")
    if a: esc["cocina_acabado"] = a
