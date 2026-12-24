"""(23 dic) Cocinas (y baños con mueble): encimera corrida sobre los muebles bajos y aparatos de la misma pared, cada aparato por su foto, fregadero
encastrado y franja de azulejo. Se llama desde etapa_detalle.ejecutar; dibuja constructor_blender con modelos_casa.encimera_pro y azulejo_pro."""
import math, numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG

APARATOS = {"washing machine": "lavadora", "dishwasher": "lavavajillas", "oven": "horno", "refrigerator": "nevera", "microwave": "horno"}


def rejilla(im, vista, px, dmin=0.06, dmax=0.42):
    """azulejo liso con juntas: el periodo de las rayas finas en cada dirección → dict(ancho, alto, color, junta, claridad) o None"""
    a = im.astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32); m = vista; k = max(2, int(0.008 * px)); per = []; mk = []
    if m.mean() < 0.15: return None
    for eje in (1, 0):
        r = np.abs(a - 0.5 * (np.roll(a, k, eje) + np.roll(a, -k, eje))) - 0.5 * np.abs(np.roll(a, k, eje) - np.roll(a, -k, eje)); s = np.where(m, a - 0.5 * (np.roll(a, k, eje) + np.roll(a, -k, eje)), np.nan); s[:, :k] = s[:, -k:] = np.nan
        with np.errstate(all="ignore"):
            import warnings
            with warnings.catch_warnings(): warnings.simplefilter("ignore"); p = np.nanpercentile(s, 60, axis=1 - eje)
        n = m.sum(1 - eje); p = np.where(np.isfinite(p) & (n > 0.25 * m.shape[1 - eje]), p, 0.0); p = p - ndimage.median_filter(p, int(0.05 * px) | 1); mk.append(p)
        sg = 1 if np.percentile(p, 99) >= -np.percentile(p, 1) else -1; q = np.clip(p * sg, 0, None)   # junta más clara o más oscura que el azulejo
        if q.max() < 2.0: return None
        q = ndimage.gaussian_filter1d(np.minimum(q, np.percentile(q, 99.5)), max(1, 0.004 * px)); q = q - q.mean(); c = np.correlate(q, q, "full")[len(q) - 1:]; c = c / max(1e-6, c[0]) * len(q) / np.maximum(1, len(q) - np.arange(len(q))); i0, i1 = int(dmin * px), min(int(dmax * px), int(0.75 * len(q)))
        pk = [i for i in range(i0, i1 - 1) if c[i] >= c[i - 1] and c[i] >= c[i + 1] and c[i] > 0.28]
        if not pk: per.append(None); continue
        top = max(c[i] for i in pk); per.append((next(i for i in pk if c[i] > 0.8 * top) / px, float(top), sg))
    if per[0] is None and per[1] is None: return None
    ref = per[0] or per[1]; an, al = (per[0] or per[1])[0], (per[1] or per[0])[0]
    if max(an, al) / min(an, al) > 4: return None
    if ref[1] < 0.5: return None
    v = im[m].astype(float); l_ = v.mean(1); base = np.median(v, 0); ju = np.median(v[l_ > np.percentile(l_, 93) - 1e-3], 0) if ref[2] > 0 else np.median(v[l_ < np.percentile(l_, 7) + 1e-3], 0)
    return dict(ancho=round(an, 3), alto=round(al, 3), color=[int(x) for x in base], junta=[int(x) for x in ju], claridad=round(ref[1], 2))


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


def aparatos(t, objs, cams, cajas, cara_frente, B):
    """cada electrodoméstico bajo, por su foto de frente: qué es, y si eran dos juntos, se separan"""
    nuevos = []; sig = max([o["id"] for o in objs] + [-1]) + 1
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


def encimeras(t, esc, cams, cajas=None):
    med = esc["medidas"]; B = med["caja"]; objs = esc["objetos"]; esc["encimeras"] = []
    if not any(o["tipo"] in ("electrodomestico", "lavabo") for o in objs): return
    def planta(b): c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return np.array([[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y] for x in (-b["sx"] / 2, b["sx"] / 2) for y in (-b["sy"] / 2, b["sy"] / 2)])
    usados = set(); COC = any(o["tipo"] == "electrodomestico" and (o.get("estilo") in ("horno", "cocina", "lavavajillas", "nevera", "lavadora") or o["caja"]["z1"] > 1.4) for o in objs) or any(o["tipo"] == "lavabo" and o.get("estilo") == "fregadero" for o in objs)
    TOPE, AZU = [], []                                                       # píxeles de todas las encimeras y de todas las franjas de azulejo: es la misma cocina, el color sale de todas juntas
    RI, TOM = esc.pop("_rincones", None) or [], []
    for w in esc["paredes"]:
        a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"]) - a))); eu = (np.array(w["b"], float) - a) / L; nor = np.array([eu[1], -eu[0]]); I = []
        for o in objs:
            b = o["caja"]
            if id(o) in usados or not (o["tipo"] in ("mueble_bajo", "armario") or o["tipo"] == "electrodomestico" and o.get("estilo") != "nevera") or not 0.74 < b["z1"] < (1.32 if o["tipo"] == "electrodomestico" else 1.15) or b["z0"] > 0.3: continue
            p = planta(b); u, d = (p - a) @ eu, (p - a) @ nor
            if d.min() < 0.75 and 0.40 < d.max() < 1.15 and u.max() - u.min() > 0.25: I.append([float(max(0, u.min())), float(min(L, u.max())), float(d.max()), o])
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
                u_ = (fondo, fondo + borde) if lado == 0 else (L - fondo - borde, L - fondo); o = dict(tipo="mueble_bajo", id=max(z["id"] for z in objs) + 1, nombre="mueble del rincón", confianza=0.5, detecciones=1, puntos=0, sin_puntos=True, color=list(next((z[3]["color"] for z in I if z[3]["tipo"] != "electrodomestico"), I[0][3]["color"])), texturas={}, caja=dict(cx=0.0, cy=0.0, sx=borde, sy=0.6, yaw=0.0, z0=0.0, z1=q["z1"])); objs.append(o)
                I.insert(0 if lado == 0 else len(I), [float(u_[0]), float(u_[1]), 0.6, o]); t.log(f"mueble del rincón en {w['nombre']}: {borde:.2f} m")
            elif borde > 0.02: (I[0].__setitem__(0, fondo) if lado == 0 else max(I, key=lambda z: z[1]).__setitem__(1, L - fondo))   # solo un remate: el mueble de al lado llega hasta el rincón
            fin.append((lado, k_))
        for q in I:
            if tr and q[0] - max(z[1] for z in tr[-1]) < 0.38: tr[-1].append(q)
            else: tr.append([q])
        for T_ in tr:
            con_ap = any(q[3]["tipo"] == "electrodomestico" for q in T_) or any(o["tipo"] == "lavabo" and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ nor) < 0.7 and T_[0][0] - 0.3 < (np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ eu < T_[-1][1] + 0.3 for o in objs)
            colg = any(o["tipo"] in ("armario", "mueble_bajo", "estanteria") and o["caja"]["z0"] > 1.1 and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ nor) < 0.6 and T_[0][0] - 0.3 < (np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ eu < T_[-1][1] + 0.3 for o in objs)
            if not con_ap and not (COC and colg and all(0.80 < q[3]["caja"]["z1"] < 1.02 for q in T_)): continue   # (24 dic) el tramo sin aparatos, con armarios colgados encima, también es cocina
            if sum(q[1] - q[0] for q in T_) < 0.8: continue
            hs = [q[3]["caja"]["z1"] for q in T_ if q[3]["tipo"] != "electrodomestico"] or [0.92]; zt = float(np.clip(np.median(hs), 0.84, 0.97)); pr = float(np.clip(np.median([q[2] for q in T_]), 0.56, 0.80)); u0, u1 = T_[0][0], max(q[1] for q in T_)
            esq = {q_[0] for q_ in fin[2:]}; u0 = fin[0] if u0 < (fin[0] + 0.05 if fin[0] else (0.65 if 0 in esq else 0.35)) else u0; u1 = fin[1] if L - u1 < (L - fin[1] + 0.05 if fin[1] < L else (0.65 if 1 in esq else 0.35)) else u1
            for q, z in zip(T_, T_[1:]):                                      # vecinos: sin pisarse
                if q[1] > z[0]: q[1] = z[0] = (q[1] + z[0]) / 2
                elif z[0] - q[1] < 0.12: q[1] = z[0] = (q[1] + z[0]) / 2 if "electrodomestico" not in (q[3]["tipo"], z[3]["tipo"]) else (z[0] if q[3]["tipo"] != "electrodomestico" else q[1])
            fr_ = None
            for q in T_:
                o = q[3]; b = o["caja"]; c = a + eu * (q[0] + q[1]) / 2 + nor * (pr - 0.02) / 2; o["caja"] = dict(cx=float(c[0]), cy=float(c[1]), sx=float(max(0.2, q[1] - q[0])), sy=float(pr - 0.02), yaw=float(math.atan2(eu[1], eu[0])), z0=0.0, z1=zt - 0.038); o["frente"] = "y0"; usados.add(id(o)); o["bajo_encimera"] = True   # (−y propio = hacia la habitación)
            hu = []
            for o in objs:
                if o["tipo"] != "lavabo": continue
                p = np.array([o["caja"]["cx"], o["caja"]["cy"]]); u, d = (p - a) @ eu, (p - a) @ nor
                if u0 < u < u1 and -0.1 < d < 0.8:
                    W = float(np.clip(max(o["caja"]["sx"], o["caja"]["sy"]), 0.42, 0.62)); F = 0.42; u = float(np.clip(u, u0 + W / 2 + 0.05, u1 - W / 2 - 0.05)); hu.append([u - W / 2, u + W / 2, pr / 2 - F / 2, pr / 2 + F / 2]); c = a + eu * u + nor * pr / 2
                    o["caja"] = dict(cx=float(c[0]), cy=float(c[1]), sx=W, sy=F, yaw=float(math.atan2(eu[1], eu[0])), z0=zt - 0.18, z1=zt); o["frente"] = "y0"; o["encastrado"] = True; o["estilo"] = "fregadero" if any(q[3]["tipo"] == "electrodomestico" and q[3].get("estilo") in ("horno", "cocina", "lavavajillas") for q in I) or any(x.get("estilo") in ("horno", "cocina", "lavavajillas") for x in objs) else o.get("estilo")
            im, cob = g.textura_nitida(cams, np.array([*(a + eu * u0 + nor * pr), zt]), np.array([*eu, 0.0]), np.array([*(-nor), 0.0]), u1 - u0, pr, normal=np.array([0, 0, 1.0]), px_m=400, max_cams=10); v = g.ULTIMA_MASCARA; col = [70, 70, 72]
            if cob > 0.2:                                                     # el color que más se repite (encima hay cosas)
                q = im[v]; k = (q // 24).astype(int); k = k[:, 0] * 121 + k[:, 1] * 11 + k[:, 2]; f = np.bincount(k).argmax(); col = [int(x) for x in np.median(q[k == f], 0)]
            pls = []
            if cajas and cob > 0.25:                                          # (24 dic) la placa: su foto real, en su sitio
                for q in sorted(cajas(Image.fromarray(im), ("cooktop. gas stove top. induction hob.",)), key=lambda q: -q[1]):
                    pu, pd = ((u0 + q[2] * (u1 - u0), u0 + q[3] * (u1 - u0)), (pr * (1 - q[5]), pr * (1 - q[4])))
                    if q[1] < 0.3 or not (0.42 < pu[1] - pu[0] < 1.0 and 0.34 < pd[1] - pd[0] < 0.62) or any(min(pu[1], z["u1"]) > max(pu[0], z["u0"]) for z in pls) or any(min(pu[1], z[1]) - max(pu[0], z[0]) > 0.1 for z in hu): continue
                    h_, w_ = im.shape[:2]; r_ = slice(max(0, int((1 - q[5]) * h_)), int((1 - q[4]) * h_)), slice(max(0, int(q[2] * w_)), int(q[3] * w_))
                    if v[r_].mean() < 0.9: continue
                    n_ = f"{w['nombre']}_placa{len(pls)}.jpg"; Image.fromarray(sin_brillos(im[r_])).save(t.ruta("texturas", n_), quality=94); pls.append(dict(u0=float(pu[0]), u1=float(pu[1]), d0=float(pd[0]), d1=float(pd[1]), img=n_)); t.log(f"  placa en {w['nombre']}: {pu[1] - pu[0]:.2f} × {pd[1] - pd[0]:.2f} m ({q[1]:.2f})")
            if not pls:                                                       # no se ve la placa, pero debajo hay un horno: va encima de él
                for q in T_:
                    if q[3].get("estilo") in ("horno", "cocina") and not any(min(q[1], z[1]) - max(q[0], z[0]) > 0.1 for z in hu): m_ = (q[0] + q[1]) / 2; pls.append(dict(u0=m_ - 0.29, u1=m_ + 0.29, d0=pr / 2 - 0.25, d1=pr / 2 + 0.25))
            e = dict(pared=w["nombre"], u0=u0, u1=u1, prof=pr, z=zt, color=col, huecos=hu, placas=pls); esc["encimeras"].append(e)
            if cob > 0.2:
                import materiales as ma
                v = v.copy(); h_, w_ = v.shape                                # sin la placa ni el fregadero
                for z_ in [(q["u0"], q["u1"], q["d0"], q["d1"]) for q in pls] + [tuple(q) for q in hu]: v[max(0, int(z_[2] * 400) - 12):int(z_[3] * 400) + 12, max(0, int((z_[0] - u0) * 400) - 12):max(0, int((z_[1] - u0) * 400) + 12)] = False
                e["_tr"] = ma.mejores_trozos(im, v, 400, lados=(0.35, 0.25, 0.18), n=6)[0]; q = im[v]; TOPE.append(q[:: max(1, len(q) // 20000)])
            t.log(f"encimera en {w['nombre']}: {u1 - u0:.2f} m, {len(T_)} muebles debajo, {len(hu)} fregadero(s), color {col}")
            # azulejo: la franja entre la encimera y los muebles altos
            z1 = min([o["caja"]["z0"] for o in objs if o["tipo"] in ("armario", "estanteria", "mueble_bajo") and o["caja"]["z0"] > zt + 0.3 and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ nor) < 0.5] + [zt + 0.52]); z1 = float(np.clip(z1, zt + 0.4, zt + 0.7))
            im, cob = g.textura_nitida(cams, np.array([*(a + eu * u0), zt + 0.02]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), u1 - u0, z1 - zt - 0.02, normal=np.array([*nor, 0.0]), px_m=360, max_cams=12)
            if cob > 0.15:
                h_ = im.shape[0] // 2; q = im[:h_][g.ULTIMA_MASCARA[:h_]]; q = q if len(q) > 3000 else im[g.ULTIMA_MASCARA]; AZU.append(q[:: max(1, len(q) // 20000)]); r = rejilla(im, g.ULTIMA_MASCARA, 360)   # el color, de la mitad de arriba: abajo están la tostadora, la cafetera…
                if r: n_ = f"{w['nombre']}_azulejo{len(esc['encimeras'])}.png"; Image.fromarray(dibujar_azulejo(r)).save(t.ruta("texturas", n_)); e["azulejo"] = dict(r, img=n_, z1=z1); t.log(f"  azulejo de {100 * r['ancho']:.0f} × {100 * r['alto']:.0f} cm, {r}")
    E_ = esc["encimeras"]
    def moda(L):
        """el color que más se repite entre todos los trozos (lo demás son cosas puestas encima, sombras y reflejos)"""
        q = np.concatenate(L).astype(float); k = np.round(q / 14).astype(int); u, c = np.unique(k, axis=0, return_counts=True); m = (np.abs(k - u[c.argmax()]).max(1) <= 1); return [int(x) for x in np.median(q[m], 0)]
    TR = []
    for e in E_: TR += e.pop("_tr", [])
    if TOPE:
        col = moda(TOPE)
        if TR:                                                               # mejor, el color de los trozos limpios que más se parecen entre sí
            M_ = np.array([np.median(z.reshape(-1, 3), 0) for z in TR]); V_ = (np.abs(M_[:, None] - M_[None]).max(2) < 30).sum(1); col = [int(x) for x in np.median(M_[np.abs(M_ - M_[V_.argmax()]).max(1) < 30], 0)]
        if CFG.get("encimera_catalogo", True) and TR:                         # (24 dic) jaspeada, de piedra, de mármol… la muestra del catálogo que más se parece
            try:
                import catalogo, materiales as ma
                TR = [z for z in TR if np.abs(np.median(z.reshape(-1, 3), 0) - col).max() < 45] or TR; gr = float(np.median([ma.grano(z, 400)[0] for z in TR])); c_ = catalogo.elegir(TR[:8], 400, ("piedra", "vinilo", "marmol", "terrazo", "cemento"))
                if c_ and gr > 3.0: k_ = c_[0][0]; m_ = catalogo.material(k_); [e.update(material=dict(m_, id=k_)) for e in E_]; t.log(f"  encimera de {k_} ({c_[0][1]:.2f}; grano {gr:.1f}), color {col}")
            except Exception as e__: t.log(f"  encimera: {e__}")
        for e in E_: e["color"] = list(col)
    az = max((e["azulejo"] for e in E_ if e.get("azulejo")), key=lambda q: q["claridad"], default=None)
    if az:
        c = moda(AZU); az = dict(az, color=c)
        if sum(az["junta"]) - sum(c) < 60: az["junta"] = [int(min(235, v + 0.75 * (205 - v))) for v in c]
        Image.fromarray(dibujar_azulejo(az)).save(t.ruta("texturas", az["img"])); t.log(f"  azulejo de toda la cocina: {az['color']}, junta {az['junta']}")
        for e in E_:
            if not e.get("azulejo"): e["azulejo"] = dict(az, z1=e["z"] + 0.5)
            else: e["azulejo"].update({k: az[k] for k in ("ancho", "alto", "color", "junta", "img")})
