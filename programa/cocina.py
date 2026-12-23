"""(23 dic) Cocinas (y baños con mueble): encimera corrida sobre los muebles bajos y aparatos de la misma pared, cada aparato por su foto, fregadero
encastrado y franja de azulejo. Se llama desde etapa_detalle.ejecutar; dibuja constructor_blender con modelos_casa.encimera_pro y azulejo_pro."""
import math, numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g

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


def aparatos(t, objs, cams, cajas, cara_frente, B):
    """cada electrodoméstico bajo, por su foto de frente: qué es, y si eran dos juntos, se separan"""
    nuevos = []; sig = max([o["id"] for o in objs] + [-1]) + 1
    for o in list(objs):
        b = o["caja"]
        if o["tipo"] != "electrodomestico" or b["z1"] > 1.4: continue
        fr = cara_frente(b, B); an = b["sx"] if fr[0] == "y" else b["sy"]; al = b["z1"] - b["z0"]; mejor = None
        for d in (0.0, 0.08, 0.16):                                           # la caja a veces sobresale: se prueba el frente algo más adentro
            c = g.cara(b, fr); c = (np.array(c[0]) - np.array(c[5]) * d, *c[1:]); img, cob = g.textura_nitida(cams, *c[:5], normal=c[5], px_m=300)
            if cob < 0.4: continue
            D = [(APARATOS[k], v, u0, u1, v0, v1) for e, v, u0, u1, v0, v1 in cajas(Image.fromarray(img), ("washing machine. dishwasher. oven. microwave. cabinet door.",)) for k in APARATOS if e.startswith(k) and 0.36 < (u1 - u0) * an < 0.95 and v1 - v0 > 0.45]
            sel = []
            for q in sorted(D, key=lambda q: -q[1]):
                if not any(min(q[3], z[3]) - max(q[2], z[2]) > 0.35 * min(q[3] - q[2], z[3] - z[2]) for z in sel): sel.append(q)
            s = sum(q[1] for q in sel)
            if sel and (mejor is None or s > mejor[0] + 0.05): mejor = (s, sel, c, img)
        if not mejor: continue
        _, sel, c, img = mejor; sel.sort(key=lambda q: q[2]); h, w = img.shape[:2]
        for k, q in enumerate(sel):
            n = o if k == 0 else dict(o, id=sig, caja=dict(b), texturas={}); u0, u1 = q[2], q[3]
            if len(sel) == 1 and an < 0.85: u0, u1 = 0.0, 1.0
            n["estilo"] = q[0]; z = img[int((1 - q[5]) * h):int((1 - q[4]) * h) + 1, int(q[2] * w):int(q[3] * w) + 1].reshape(-1, 3); l_ = z.mean(1); n["color"] = [int(x) for x in np.median(z[(l_ > np.percentile(l_, 45))], 0)]; n["_u"] = (u0, u1)
            if k: nuevos.append(n); sig += 1
        for n in [o] + nuevos[len(nuevos) - len(sel) + 1:]:
            u0, u1 = n.pop("_u"); e = (np.array(c[1]) * ((u0 + u1) / 2 - 0.5) * an)[:2]; n["caja"] = dict(b, cx=float(b["cx"] + e[0]), cy=float(b["cy"] + e[1])); n["caja"]["sx" if fr[0] == "y" else "sy"] = float(an * (u1 - u0)); n["frente"] = fr
        t.log(f"{o.get('nombre')}: " + " + ".join(f"{q[0]} ({q[1]:.2f}, {(q[3] - q[2]) * an:.2f} m)" for q in sel))
    objs += nuevos


def encimeras(t, esc, cams):
    med = esc["medidas"]; B = med["caja"]; objs = esc["objetos"]; esc["encimeras"] = []
    if not any(o["tipo"] in ("electrodomestico", "lavabo") for o in objs): return
    def planta(b): c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return np.array([[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y] for x in (-b["sx"] / 2, b["sx"] / 2) for y in (-b["sy"] / 2, b["sy"] / 2)])
    usados = set()
    for w in esc["paredes"]:
        a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"]) - a))); eu = (np.array(w["b"], float) - a) / L; nor = np.array([eu[1], -eu[0]]); I = []
        for o in objs:
            b = o["caja"]
            if id(o) in usados or not (o["tipo"] in ("mueble_bajo", "armario") or o["tipo"] == "electrodomestico" and o.get("estilo") != "nevera") or not 0.74 < b["z1"] < (1.32 if o["tipo"] == "electrodomestico" else 1.15) or b["z0"] > 0.3: continue
            p = planta(b); u, d = (p - a) @ eu, (p - a) @ nor
            if d.min() < 0.75 and 0.40 < d.max() < 1.15 and u.max() - u.min() > 0.25: I.append([float(max(0, u.min())), float(min(L, u.max())), float(d.max()), o])
        I.sort(key=lambda q: q[0]); tr = []
        for q in I:
            if tr and q[0] - max(z[1] for z in tr[-1]) < 0.38: tr[-1].append(q)
            else: tr.append([q])
        for T_ in tr:
            if not (any(q[3]["tipo"] == "electrodomestico" for q in T_) or any(o["tipo"] == "lavabo" and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ nor) < 0.7 and T_[0][0] - 0.3 < (np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ eu < T_[-1][1] + 0.3 for o in objs)): continue
            if sum(q[1] - q[0] for q in T_) < 0.8: continue
            hs = [q[3]["caja"]["z1"] for q in T_ if q[3]["tipo"] != "electrodomestico"] or [0.92]; zt = float(np.clip(np.median(hs), 0.84, 0.97)); pr = float(np.clip(np.median([q[2] for q in T_]), 0.56, 0.80)); u0, u1 = T_[0][0], max(q[1] for q in T_)
            u0 = 0.0 if u0 < 0.35 else u0; u1 = L if L - u1 < 0.35 else u1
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
            im, cob = g.textura_nitida(cams, np.array([*(a + eu * u0 + nor * pr), zt]), np.array([*eu, 0.0]), np.array([*(-nor), 0.0]), u1 - u0, pr, normal=np.array([0, 0, 1.0]), px_m=200, max_cams=10); v = g.ULTIMA_MASCARA; col = [70, 70, 72]
            if cob > 0.2:                                                     # el color que más se repite (encima hay cosas)
                q = im[v]; k = (q // 24).astype(int); k = k[:, 0] * 121 + k[:, 1] * 11 + k[:, 2]; f = np.bincount(k).argmax(); col = [int(x) for x in np.median(q[k == f], 0)]
            e = dict(pared=w["nombre"], u0=u0, u1=u1, prof=pr, z=zt, color=col, huecos=hu); esc["encimeras"].append(e); t.log(f"encimera en {w['nombre']}: {u1 - u0:.2f} m, {len(T_)} muebles debajo, {len(hu)} fregadero(s), color {col}")
            # azulejo: la franja entre la encimera y los muebles altos
            z1 = min([o["caja"]["z0"] for o in objs if o["tipo"] in ("armario", "estanteria", "mueble_bajo") and o["caja"]["z0"] > zt + 0.3 and abs((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a) @ nor) < 0.5] + [zt + 0.52]); z1 = float(np.clip(z1, zt + 0.4, zt + 0.7))
            im, cob = g.textura_nitida(cams, np.array([*(a + eu * u0), zt + 0.02]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), u1 - u0, z1 - zt - 0.02, normal=np.array([*nor, 0.0]), px_m=360, max_cams=12)
            if cob > 0.15:
                r = rejilla(im, g.ULTIMA_MASCARA, 360)
                if r: n_ = f"{w['nombre']}_azulejo{len(esc['encimeras'])}.png"; Image.fromarray(dibujar_azulejo(r)).save(t.ruta("texturas", n_)); e["azulejo"] = dict(r, img=n_, z1=z1); t.log(f"  azulejo de {100 * r['ancho']:.0f} × {100 * r['alto']:.0f} cm, {r}")
    E_ = esc["encimeras"]
    if len(E_) > 1:                                                           # la misma cocina: una sola encimera y un solo azulejo
        col = [int(x) for x in np.average([e["color"] for e in E_], axis=0)]
        for e in E_: e["color"] = list(col)
    az = max((e["azulejo"] for e in E_ if e.get("azulejo")), key=lambda q: q["claridad"], default=None)
    if az:
        for e in E_:
            if not e.get("azulejo"): e["azulejo"] = dict(az, z1=e["z"] + 0.5)
            else: e["azulejo"].update({k: az[k] for k in ("ancho", "alto", "color", "junta", "img")})
