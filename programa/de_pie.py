"""(24 dic) Lo que está de pie en el suelo y el detector de muebles no conoce o pierde: lámparas de pie, plantas grandes, cestas, cajas, papeleras y cuadros apoyados en la pared.
Se busca en unas pocas fotos que enseñen el borde de la habitación (ahí es donde están). El sitio sale de dónde toca el suelo o, si la base la tapa un sofá, de la distancia medida a su parte de arriba;
solo se queda lo que se ha visto en dos fotos o en una muy clara, y no encima de un mueble."""
import math, os
import numpy as np
from PIL import Image
import geometria as g
import verificador as ve
from cojines import desgirar
from techos import dentro, _rayo
from comun import CFG

TEXTOS = ("floor lamp.", "potted plant. trash can. basket.", "vase. storage box. picture frame leaning against the wall.")      # la lámpara, sola: junto a otras cosas apenas la señala
# etiqueta → (tipo, ancho mínimo y máximo, alto mínimo y máximo)
QUE = {"floor lamp": ("lampara", .12, .8, .85, 2.15), "potted plant": ("planta", .12, 1.3, .28, 2.3), "plant": ("planta", .12, 1.3, .28, 2.3), "trash can": ("papelera", .14, .5, .18, .8), "basket": ("cesta", .15, .8, .14, .8), "vase": ("jarron", .10, .5, .28, 1.0),
       "storage box": ("caja", .18, .8, .14, .7), "picture frame": ("marco", .25, 1.3, .30, 1.5)}


def fotos_del_borde(cams, B, tope=14, veces=2, alturas=((0.08, 1.0, 0.35), (0.75, 1.0, 0.25), (1.4, 0.8, 0.0)), menos=()):
    """las que mejor enseñan el borde del suelo, cada trozo desde dos sitios → índices"""
    X = [(x, y) for x in np.arange(B["x0"] + .3, B["x1"], .35) for y in np.arange(B["y0"] + .3, B["y1"], .35) if dentro((x, y), B)]
    bo = lambda p: any(not dentro((p[0] + dx, p[1] + dy), B, 0.0) for dx, dy in ((.75, 0), (-.75, 0), (0, .75), (0, -.75))); G = np.array([[x, y, z] for x, y in X for z, _, _ in alturas]); P = np.array([q[1] if bo(p) else q[2] for p in X for q in alturas])      # a la altura del pecho, por las lámparas de detrás de un sofá
    if not len(G): return []
    V = []
    for c in cams: ok = g.visibles(c, G, 0.12, 0.25)[0]; c.libre(); V.append(ok * np.minimum(1.0, 2.0 / np.maximum(0.8, np.linalg.norm(G - c.C, axis=1))) ** 1.5)      # de lejos se ve, pero no se reconoce
    V = np.array(V); n = np.zeros(len(G)); I = []
    while len(I) < tope:
        ga = (V * np.clip(1 - n / veces, 0, 1) * P).sum(1)
        for i in list(I) + list(menos): ga[max(0, i - len(cams) // 60 - 1):i + len(cams) // 60 + 2] = 0
        k = int(ga.argmax())
        if ga[k] < 0.9: break
        I.append(k); n += V[k]
    return I


def mirar(c, detectar, B, H):
    """→ [dict(tipo, x, y, an, al, voto, color, foto, lado, base: ¿se le ve la base?)]"""
    k = ve.giro(c); im = np.ascontiguousarray(np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k)); h, w = im.shape[:2]; D = c.profundidad(); R = []; ga = np.array(getattr(c, "gan", np.ones(3)), float)
    def lejos(px):                                                            # distancia medida en ese punto de la foto (a lo largo de la mirada)
        if D is None: return None
        q = desgirar(px, c.w, c.h, k); x, y = int(np.clip(q[0] * D.shape[1] / c.w, 0, D.shape[1] - 1)), int(np.clip(q[1] * D.shape[0] / c.h, 0, D.shape[0] - 1)); z = D[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
        return float(np.median(z[z > 0])) / max(0.2, float((np.asarray(c.R) @ _rayo(c, q))[2])) if (z > 0).any() else None
    for et, s, u0, u1, v0, v1 in detectar(Image.fromarray(im), TEXTOS):
        q = next((QUE[x] for x in sorted(QUE, key=len, reverse=True) if x in et), None)
        if q is None or s < 0.30: continue
        a = (u0 * w, (1 - v1) * h, u1 * w, (1 - v0) * h); an, al = a[2] - a[0], a[3] - a[1]; cx = (a[0] + a[2]) / 2
        if min(an, al) < 9 or a[0] < 2 or a[2] > w - 2: continue
        corta = a[3] > h - 3; zc = [z for z in (lejos((cx, a[1] + f * al)) for f in ((.12, .2, .3) if q[0] == "lampara" else (.35, .5, .65, .8))) if z]; p = None; base = False
        if not corta:
            d = _rayo(c, desgirar((cx, a[3] - 0.03 * al), c.w, c.h, k))
            if d[2] < -0.03:
                t = -c.C[2] / d[2]; me = lejos((cx, a[3] - 0.06 * al))
                if t < 7 and any(z and abs(z - t) < 0.18 + 0.10 * t for z in [me] + zc): p = c.C + d * t; base = True
        if p is not None and not dentro(p, B, 0.03): p, base = None, False      # (24 dic) lo que parece su base es lo que la tapa: el suelo de detrás cae al otro lado de la pared
        if p is None and zc: z = min(zc, key=lambda z: abs(z - np.median(zc))); d = _rayo(c, desgirar((cx, a[1] + (.2 if q[0] == "lampara" else .5) * al), c.w, c.h, k)); p = c.C + d * z
        if p is not None and q[0] == "lampara" and not base and not dentro(p, B, 0.03):      # la base tapada y la distancia, a la pared de detrás: se trae hasta delante de ella
            v_ = np.asarray(c.C) - p; k_ = next((k_ for k_ in np.arange(0.02, 0.45, 0.02) if dentro(p + v_ * k_ / max(0.3, float(np.hypot(*v_[:2]))), B, -0.10)), None); p = p + v_ * k_ / max(0.3, float(np.hypot(*v_[:2]))) if k_ else p
        if p is None or not dentro(p, B, 0.03): continue
        r = float(np.hypot(*(p[:2] - c.C[:2]))); dt = _rayo(c, desgirar((cx, a[1] + 0.01 * al), c.w, c.h, k)); alto = float(c.C[2] + dt[2] / max(0.05, math.hypot(dt[0], dt[1])) * r); zz = float((np.asarray(c.R) @ (np.array([p[0], p[1], alto / 2]) - c.C))[2]); ancho = float(an * zz / c.fx)
        if a[1] < 3: alto = max(alto, 0.9)
        if not (q[1] <= ancho <= q[2] and q[3] <= alto <= min(q[4], H)): continue
        z_ = im[int(a[1]):int(a[3]) + 1, int(a[0]):int(a[2]) + 1]; m = z_[int(.04 * al):int((.24 if q[0] == "lampara" else .9) * al) + 1, int(.25 * an):int(.75 * an) + 1].reshape(-1, 3)
        R.append(dict(tipo=q[0], x=float(p[0]), y=float(p[1]), an=ancho, al=alto, voto=float(s), color=[int(v) for v in np.clip(np.median(m, 0) * ga, 0, 255)] if len(m) else [150, 140, 130], foto=np.clip(z_ * ga, 0, 255).astype(np.uint8), lado=min(an, al), base=base, cortada=bool(a[1] < 3), mira=math.atan2(c.C[1] - p[1], c.C[0] - p[0]) + math.pi / 2,
                      maceta=[int(v) for v in np.clip(np.median(z_[int(.8 * al):int(.96 * al) + 1, int(.38 * an):int(.62 * an) + 1].reshape(-1, 3), 0) * ga, 0, 255)] if q[0] == "planta" and base else None))
    c.libre(); return R


def juntar(T):
    """la misma cosa en varias fotos es una"""
    G_ = []
    for q in sorted(T, key=lambda q: -q["voto"] * (1.0 if q["base"] else 0.8)):
        r = next((r for r in G_ if r[0]["tipo"] == q["tipo"] and math.hypot(np.median([x["x"] for x in r]) - q["x"], np.median([x["y"] for x in r]) - q["y"]) < 0.28 + 0.3 * min(r[0]["an"], q["an"]) and all(x["n"] != q["n"] for x in r)), None)
        if r: r.append(q)
        else: G_.append([q])
    out = []
    for r in G_:
        if len(r) < 2 and r[0]["voto"] < (0.55 if r[0]["base"] else 0.7): continue
        b = [x for x in r if x["base"]] or r; f = lambda n, L=b: float(np.median([x[n] for x in L])); va = lambda x: x["voto"] * min(1.0, x.get("lado", 80) / 80) * (0.6 if x.get("cortada") else 1.0) * (1.0 if x["base"] else 0.85); m = max(r, key=va); en = [x for x in r if not x.get("cortada")]      # (25 dic) el alto, de las fotos donde no la corta el borde: una palmera de metro ochenta salía de metro quince
        out.append(dict(m, x=f("x"), y=f("y"), an=f("an", r), al=f("al", en) if en else max(x["al"] for x in r), veces=len(r), voto=max(x["voto"] for x in r), fotos=[x["foto"] for x in sorted(r, key=va, reverse=True) if x.get("foto") is not None][:3], maceta=next((x["maceta"] for x in b if x.get("maceta")), None)))
    return out


def poner(t, esc, cams, detectar):
    """las lámparas de pie que falten, como un mueble más; lo demás, en esc["_de_pie"] (lo recoge cosas.py)"""
    B, H = esc["medidas"]["caja"], float(esc["medidas"]["alto"]); objs = esc["objetos"]; I = fotos_del_borde(cams, B, tope=int(CFG.get("fotos_de_pie", 14))); T = []
    for n, i in enumerate(I): T += [dict(q, n=n) for q in mirar(cams[i], detectar, B, H)]
    I2 = fotos_del_borde(cams, B, tope=int(CFG.get("fotos_lampara_pie", 10)), alturas=((1.15, 1.0, 0.0), (1.5, 1.0, 0.0)), menos=I)      # (24 dic) las lámparas de pie asoman por encima de los muebles: unas fotos más, mirando a su altura
    for n, i in enumerate(I2): T += [dict(q, n=len(I) + n) for q in mirar(cams[i], lambda f, _: detectar(f, TEXTOS[:1]), B, H) if q["tipo"] == "lampara"]
    if CFG.get("plantas_otra_vez", True):                                     # (25 dic) cada planta, otra vez en las dos fotos donde sale entera: de lejos o cortada no se sabe qué planta es ni cuánto mide
        import comprobar
        ya_ = set(I) | set(I2); n_ = len(I) + len(I2)
        for q in [q for q in juntar(T) if q["tipo"] == "planta"][:4]:
            for _, i, _r in comprobar.vistas(cams, dict(cx=q["x"], cy=q["y"], sx=min(0.9, q["an"]), sy=min(0.9, q["an"]), yaw=0.0, z0=0.05, z1=min(H - 0.05, max(1.3, q["al"]) + 0.30)), n=3)[:2]:
                if i not in ya_: ya_.add(i); T += [dict(z, n=n_) for z in mirar(cams[i], lambda f, _: detectar(f, TEXTOS[1:2]), B, H) if z["tipo"] == "planta"]; n_ += 1
    def pisa(q):                                                              # dentro de un mueble que no llega a su altura no está de pie en el suelo: está encima
        for o in objs:
            b = o["caja"]
            if o["tipo"] in ("alfombra", "lampara_techo", "cuadro", "cortina", "puerta", "lampara_pie") or b["z0"] > 0.5: continue
            c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); dx, dy = q["x"] - b["cx"], q["y"] - b["cy"]; u, v = abs(dx * c + dy * s) - b["sx"] / 2, abs(-dx * s + dy * c) - b["sy"] / 2
            if o["tipo"] in ("mesa", "mesita") and q["tipo"] in ("papelera", "cesta", "caja") and q.get("base") and q["al"] < b["z1"] - 0.08 and not o.get("cajonera"): continue      # (25 dic) la papelera de debajo del escritorio: se le ve tocar el suelo y cabe
            if max(u, v) < -0.06: return o
        return None
    esc["_de_pie"] = []; L = 0
    for q in sorted(juntar(T), key=lambda q: -q["voto"] * min(3, q["veces"])):
        ya = "lampara_pie" if q["tipo"] == "lampara" else "planta" if q["tipo"] in ("planta", "jarron") else None
        if ya and any(o["tipo"] == ya and math.hypot(o["caja"]["cx"] - q["x"], o["caja"]["cy"] - q["y"]) < 0.55 + 0.3 * q["an"] for o in objs) or any(z["tipo"] == q["tipo"] and math.hypot(z["x"] - q["x"], z["y"] - q["y"]) < 0.35 + 0.3 * q["an"] for z in esc["_de_pie"]) or pisa(q): continue
        if q["tipo"] == "marco" and not q["base"]: continue                   # (24 dic) un cuadro al que no se le ve tocar el suelo está colgado: uno detrás de un radiador salía apoyado y de metro y medio
        if q["tipo"] == "lampara":
            sig = max([o["id"] for o in objs] + [0]) + 1; r = min(0.45, q["an"]); os.makedirs(t.ruta("recortes"), exist_ok=True); Image.fromarray(np.ascontiguousarray(q["foto"])).save(t.ruta("recortes", "obj%02d.jpg" % sig), quality=93)
            objs.append(dict(id=sig, tipo="lampara_pie", nombre="lámpara de pie", confianza=round(q["voto"], 2), detecciones=q["veces"], puntos=0, desde_fotos=True, base_tapada=not q["base"], color=q["color"], base=0.0, caja=dict(cx=q["x"], cy=q["y"], sx=r, sy=r, yaw=0.0, z0=0.0, z1=min(H - 0.05, q["al"])))); L += 1
        else: esc["_de_pie"].append(q)
        t.log(f"de pie en el suelo: {q['tipo']} de {100 * q['an']:.0f} × {100 * q['al']:.0f} cm, {q['veces']} fotos ({q['voto']:.2f}){'' if q['base'] else ', base tapada'}")
    t.log(f"de pie en el suelo: {L} lámparas y {len(esc['_de_pie'])} cosas ({len(I)} + {len(I2)} fotos, {len(T)} miradas)")
