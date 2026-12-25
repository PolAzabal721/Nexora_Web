"""(25 dic) Cuadros, espejos y radiadores que se ven en las fotos y no salían. Se buscan en la foto enderezada de cada pared, cosida de varias, y uno medio tapado o visto de lado se perdía (en 19 casas: 16 cuadros de 46, 7 espejos de 11 y 9 radiadores de 22).
El segundo detector (menudo.py) los señala foto a foto; cada uno se sigue en todas, se lleva a su pared cruzando los bordes de su recuadro con el plano, y lo que ya estaba no se toca."""
import math
import numpy as np
import menudo
import verificador as ve
from cojines import desgirar

FAM = [{"picture frame", "Mirror", "Blackboard/Whiteboard"}]


def marco(w): a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(1e-6, L); return a, e, np.array([e[1], -e[0]]), L


def en_su_pared(cams, G, w, fuera=0.0):
    """el rectángulo de la cosa en la pared: los cuatro bordes de cada recuadro, cruzados con su plano → (u0, u1, z0, z1, fotos, dispersión) o None. fuera: a cuánto de la pared está su cara"""
    a, e, n, L = marco(w); Q, P = [], []
    for q in G["L"]:
        if q["corte"]: continue
        c = cams[q["foto"]]; k = ve.giro(c); d0 = np.linalg.inv(np.asarray(c.R)); h = (c.C[:2] - a) @ n - fuera
        if h < 0.25: continue
        V = []
        for x, y in ((q["a"][0], (q["a"][1] + q["a"][3]) / 2), (q["a"][2], (q["a"][1] + q["a"][3]) / 2), ((q["a"][0] + q["a"][2]) / 2, q["a"][1]), ((q["a"][0] + q["a"][2]) / 2, q["a"][3])):
            p = desgirar((x, y), c.w, c.h, k); d = d0 @ np.array([(p[0] - c.cx) / c.fx, (p[1] - c.cy) / c.fy, 1.0]); s = -(d[:2] @ n)
            if s < 1e-3: V = None; break
            X = c.C + d * h / s; V.append(((X[:2] - a) @ e, X[2]))
        if not V: continue
        m = np.array([(V[0][0] + V[1][0]) / 2, 0]); fr = h / max(0.3, float(np.hypot(h, (c.C[:2] - a) @ e - m[0])))      # 1: de frente
        if fr < 0.35: continue
        Q.append((min(V[0][0], V[1][0]), max(V[0][0], V[1][0]), min(V[2][1], V[3][1]), max(V[2][1], V[3][1]))); P.append(q["valor"] * fr ** 2)
    if len(Q) < 2: return None
    Q, P = np.array(Q), np.array(P); o = np.argsort(-P)[:max(3, (len(P) + 1) // 2)]; m = np.median(Q[o], 0); return (*[float(v) for v in m], len(Q), float(np.median(np.abs(Q[o] - m).max(1))))


def _pisa(a, b): u, z = min(a[1], b[1]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[2], b[2]); return max(0.0, u) * max(0.0, z) / max(1e-6, min((a[1] - a[0]) * (a[3] - a[2]), (b[1] - b[0]) * (b[3] - b[2])))


def _pared_de(esc, X, lejos=0.16):
    """la pared que tiene detrás → (pared, distancia, a lo largo) o None"""
    me = None
    for w in esc["paredes"]:
        a, e, n, L = marco(w); u, d = (X[:2] - a) @ e, (X[:2] - a) @ n
        if -0.05 < u < L + 0.05 and -lejos < d < lejos and (me is None or abs(d) < abs(me[1])): me = (w, float(d), float(u))
    return me


def cuadros(t, esc, cams, D, det):
    """añade a det[pared]["cuadro"] los que faltan → cuántos"""
    import cosas
    H = float(esc["medidas"]["alto"]); S = [s for s in cosas.apoyos(esc) if s["de"] != "suelo"]; n = 0; dicho = []
    for G in menudo.agrupar(cams, D, clases=FAM[0], familias=FAM):
        if G["veces"] < 3 or G["voto"] < 0.45 or G["veces"] / max(G["veces"], G["vistas"], 1) < 0.2: continue
        r = _pared_de(esc, G["X"])
        if r is None: continue
        w, d, u = r; q = en_su_pared(cams, G, w)
        if q is None or q[5] > 0.10 or not (0.10 < q[1] - q[0] < 2.6 and 0.10 < q[3] - q[2] < 2.0) or q[2] < 0.25 or q[3] > H + 0.02: continue
        if any(abs(s["z"] - q[2]) < 0.05 and abs(cosas.local(s, G["X"])[0]) < s["sx"] / 2 and abs(cosas.local(s, G["X"])[1]) < s["sy"] / 2 + 0.03 for s in S) and q[3] - q[2] < 0.45: continue      # está de pie en un mueble, no colgado
        ya = det.setdefault(w["nombre"], {}); c = (q[0], q[1], q[2], q[3]); L = marco(w)[3]
        if any(_pisa(c, (z["u0"], z["u1"], z["z0"], z["z1"])) > (0.30 if k == "cuadro" else 0.5) for k in ("cuadro", "ventana", "puerta", "tele", "chimenea") for z in ya.get(k) or []): continue
        ya.setdefault("cuadro", []).append(dict(_k="cuadro", u0=float(max(0.0, q[0])), u1=float(min(L, q[1])), z0=float(q[2]), z1=float(q[3]), lleno=1.0, voto=float(max(0.5, G["voto"])), visto=int(G["veces"]), que=G["tipo"])); n += 1; dicho.append(f"{'espejo' if G['tipo'] == 'Mirror' else 'cuadro'} de {q[1] - q[0]:.2f} × {q[3] - q[2]:.2f} m en {w['nombre']} ({G['veces']} fotos, {G['voto']:.2f})")
    if n: t.log(f"en las paredes, vistos foto a foto: " + "; ".join(dicho))
    return n


def radiadores(t, esc, cams, D):
    """añade los radiadores que faltan → cuántos"""
    objs = esc["objetos"]; n = 0
    for G in menudo.agrupar(cams, D, clases={"Radiator"}):
        if G["veces"] < 3 or G["voto"] < 0.5 or G["veces"] / max(G["veces"], G["vistas"], 1) < 0.25: continue
        r = _pared_de(esc, G["X"], 0.30)
        if r is None: continue
        w, d, u = r; q = en_su_pared(cams, G, w, fuera=0.09)
        if q is None or q[5] > 0.13 or not (0.28 < q[1] - q[0] < 3.2 and 0.25 < q[3] - q[2] < 2.0) or q[2] > 1.0: continue
        a, e, nor, L = marco(w); u0, u1 = max(0.0, q[0]), min(L, q[1]); z0, z1 = max(0.06, q[2]), q[3]; c = a + e * (u0 + u1) / 2 + nor * 0.06; ya = False
        for o in objs:
            b = o["caja"]; p = np.array([b["cx"], b["cy"]]) - a; la = max(b["sx"], b["sy"]) / 2
            if o["tipo"] == "radiador" and abs(p @ nor) < 0.45 and min(p @ e + la, u1) - max(p @ e - la, u0) > 0.05: ya = True; break
            if o["tipo"] not in ("alfombra", "lampara_techo", "cortina", "cuadro", "silla") and abs(p @ nor) < 0.6 and min(p @ e + la, u1) - max(p @ e - la, u0) > 0.75 * (u1 - u0) and b["z0"] < z0 + 0.1 and b["z1"] > z1 - 0.1: ya = True; break      # lo que hay ahí es un mueble que lo tapa entero
        if ya: continue
        objs.append(dict(id=max([o["id"] for o in objs] + [-1]) + 1, tipo="radiador", nombre="radiador", confianza=round(float(G["voto"]), 2), detecciones=int(G["veces"]), puntos=0, sin_puntos=True, desde_fotos=True, color=[238, 237, 233], texturas={}, caja=dict(cx=float(c[0]), cy=float(c[1]), sx=float(u1 - u0), sy=0.10, yaw=float(math.atan2(e[1], e[0])), z0=float(z0), z1=float(z1)))); n += 1; t.log(f"radiador visto foto a foto: {u1 - u0:.2f} m de largo, de {z0:.2f} a {z1:.2f}, en {w['nombre']} ({G['veces']} fotos, {G['voto']:.2f})")
    return n


def _recortes(cams, G, n=3, mas=0.45):
    """la cosa, recortada y derecha, en las fotos que la ven más grande"""
    import os
    from PIL import Image
    F = []
    for q in sorted([q for q in G["L"] if not q["corte"]], key=lambda q: -(q["a"][2] - q["a"][0]) * (q["a"][3] - q["a"][1]))[:n]:
        c = cams[q["foto"]]; im = np.rot90(np.asarray(Image.open(os.path.join(getattr(c, "dir_crudas", None) or c.dir_fotos, c.nombre)).convert("RGB")), ve.giro(c)); h, w = im.shape[:2]; x0, y0, x1, y1 = q["a"]; m = mas * max(x1 - x0, y1 - y0) + 3
        z = im[int(max(0, y0 - m)):int(min(h, y1 + m)), int(max(0, x0 - m)):int(min(w, x1 + m))]
        if min(z.shape[:2]) > 8: k = max(1.0, 200 / max(z.shape[:2])); i = Image.fromarray(np.ascontiguousarray(z)); F.append(i.resize((int(i.width * k), int(i.height * k)), Image.BICUBIC))
    return F


def enchufes(t, esc, cams, D, tapas=None, notas=None):
    """(25 dic) los enchufes y los interruptores que se ven en las fotos y no se pusieron (se buscaban en 12 fotos) → cuántos. En 23 casas se ven 38 en quince de ellas"""
    n = 0; dicho = []; H = float(esc["medidas"]["alto"]); QUE = {"interruptor": ["a light switch on a wall", "a white rocker light switch"], "enchufe": ["an electrical wall socket", "a power outlet on a wall", "a double plug socket"], "nada": ["a plain painted wall", "a door handle", "a thermostat", "a piece of paper", "a power strip on the floor", "a plug adapter"]}
    for G in menudo.agrupar(cams, D, clases={"Power outlet"}):
        if G["veces"] < 3 or G["voto"] < 0.45: continue
        r = _pared_de(esc, G["X"], 0.14)
        if r is None: continue
        w, d, u = r; q = en_su_pared(cams, G, w); an, al = (q[1] - q[0], q[3] - q[2]) if q else (G["an"], G["al"]); u, z = ((q[0] + q[1]) / 2, (q[2] + q[3]) / 2) if q else (u, float(G["X"][2]))
        if not (0.045 < an < 0.42 and 0.045 < al < 0.20) or not 0.06 < z < min(1.9, H - 0.3): continue
        if any(abs(o["u"] - u) < 0.5 * (o.get("an", 0.1) + an) + 0.04 and abs(o["z"] - z) < 0.5 * (o.get("al", 0.1) + al) + 0.05 for o in w.get("detalles") or []): continue
        if any(a - 0.02 < u < b + 0.02 and c - 0.02 < z < e_ + 0.02 for a, b, c, e_ in (tapas or {}).get(w["nombre"], [])): continue
        if notas is None:
            import plantas
            F = _recortes(cams, G)
            if not F: continue
            p = plantas._notas(ve._siglip(), F, QUE)
        else: p = notas(G)
        k = max(p, key=p.get)
        if k == "nada" or p[k] < 0.45: continue
        w.setdefault("detalles", []).append(dict(que=k, u=round(float(u), 3), z=round(float(z), 3), an=round(float(np.clip(an, 0.075, 0.16 if k == "interruptor" else 0.30)), 3), al=round(float(np.clip(al, 0.075, 0.125)), 3), color=[238, 237, 233], visto=int(G["veces"]))); n += 1; dicho.append(f"{k} en {w['nombre']} a {z:.2f} m ({G['veces']} fotos, {p[k]:.2f})")
    if n: t.log("enchufes e interruptores vistos foto a foto: " + "; ".join(dicho))
    return n
