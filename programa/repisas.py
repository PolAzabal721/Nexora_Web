"""(25 dic) Lo que hay en la repisa de las ventanas y en la de la chimenea. En las casas las macetas están en la ventana, y en el dibujo salían planas, pegadas en la foto de la ventana.
Ahora son un sitio más donde puede haber cosas (cosas.py): la repisa se hace tan honda como piden las que hay encima y, de la foto de la ventana, se borran, que si no salían dos veces."""
import math, os
import numpy as np
from PIL import Image
from comun import CFG


def marco(w):
    a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / L; return a, e, np.array([e[1], -e[0]]), L      # el origen, a lo largo y hacia la habitación


def apoyos(esc):
    """→ las repisas, como los demás apoyos de cosas.py: dict(cx, cy, sx, sy, yaw, z, de, repisa=(clase, pared, cuál))"""
    S = []
    for w in esc["paredes"]:
        a, e, n, L = marco(w); y = math.atan2(e[1], e[0])
        for k, v in enumerate(w.get("ventanas") or []):
            if not 0.35 < v["z0"] < 1.6 or any(q["u0"] - 0.05 < (v["u0"] + v["u1"]) / 2 < q["u1"] + 0.05 and abs(q["alto"] - v["z0"]) < 0.2 for q in w.get("muretes") or []): continue
            c = a + e * (v["u0"] + v["u1"]) / 2 + n * -0.01; S.append(dict(cx=float(c[0]), cy=float(c[1]), sx=float(v["u1"] - v["u0"]) + 0.04, sy=0.48, yaw=y, z=float(v["z0"]), de=f"ventana_{w['nombre']}_{k}", repisa=("ventana", w["nombre"], k)))
        for k, q in enumerate(w.get("muretes") or []): f = float(q["fondo"]) + 0.10; c = a + e * (q["u0"] + q["u1"]) / 2 + n * (f / 2 - 0.07); S.append(dict(cx=float(c[0]), cy=float(c[1]), sx=float(q["u1"] - q["u0"]), sy=f, yaw=y, z=float(q["alto"]) + 0.004, de=f"murete_{w['nombre']}_{k}", repisa=("murete", w["nombre"], k)))
        for k, q in enumerate(w.get("chimeneas") or []):
            v = q.get("viga")
            lo = q.get("losa")
            if lo and CFG.get("cosas_en_la_losa", True): c = a + e * (q["u0"] + q["u1"]) / 2 + n * float(lo["fondo"]) / 2; S.append(dict(cx=float(c[0]), cy=float(c[1]), sx=float(q["u1"] - q["u0"]) + 0.08, sy=float(lo["fondo"]) + 0.04, yaw=y, z=float(lo["alto"]), de=f"losa_{w['nombre']}_{k}", repisa=("losa", w["nombre"], k)))      # (26 dic) el jarrón, el farol y las pinzas de delante del hogar: en el suelo, tan pequeños, no se creían
            if q.get("hueco") and not v: continue
            mu = q.get("mueble"); u0, u1, z, f = (v["u0"], v["u1"], v["z1"], 0.115) if q.get("hueco") else (mu["u0"] - 0.05, mu["u1"] + 0.05, mu["z1"], mu["saca"]) if mu else (q["u0"] - 0.06, q["u1"] + 0.06, q["z1"], 0.24); c = a + e * (u0 + u1) / 2 + n * f / 2; S.append(dict(cx=float(c[0]), cy=float(c[1]), sx=float(u1 - u0), sy=float(f), yaw=y, z=float(z), de=f"chimenea_{w['nombre']}_{k}", repisa=("chimenea", w["nombre"], k)))
    return S


def ahondar(esc, S, C):
    """cada ventana con cosas en la repisa: cuánto se mete en el muro y cuánto sale, para que quepan donde están → cuántas ventanas"""
    P = {w["nombre"]: w for w in esc["paredes"]}; n = 0
    for i, s in enumerate(S):
        if (s.get("repisa") or ("",))[0] != "ventana": continue
        Q = [q for q in C if q["apoyo"] == i]
        if not Q: continue
        v = P[s["repisa"][1]]["ventanas"][s["repisa"][2]]; r = lambda q: 0.5 * (q.get("an_maceta") or 0.42 * q["an"] if q["tipo"] == "planta" else min(q["an"], q["fo"])); lv = lambda q: -(q["v"]) - 0.0      # v propio: el eje y del apoyo mira hacia dentro del muro
        d = [(-0.01 - q["v"], r(q)) for q in Q]                               # a cuánto de la pared está el centro (negativo: metido en el muro)
        ho = float(np.clip(max(b - a for a, b in d) + 0.012, 0.10, 0.34)); re = float(np.clip(max(a + b for a, b in d) + 0.008, 0.035, 0.24)); v["hondo"], v["repisa"] = round(ho, 3), round(re, 3); n += 1
        for q, (a, b) in zip(Q, d): a = float(np.clip(a, -ho + b + 0.008, max(-ho + b + 0.008, re - b))); q["v"] = -0.01 - a; q["fijo"] = True
    return n


def borrar_de_la_foto(t, esc, S, C):
    """de la foto de esas ventanas, lo que está en la repisa: se busca, se recorta su silueta y se tapa con lo de alrededor"""
    import cv2, menudo, siluetas
    P = {w["nombre"]: w for w in esc["paredes"]}; n = 0
    for i, s in enumerate(S):
        if (s.get("repisa") or ("",))[0] != "ventana" or not any(q["apoyo"] == i for q in C): continue
        v = P[s["repisa"][1]]["ventanas"][s["repisa"][2]]
        if not v.get("foto"): continue
        r = t.ruta("texturas", v["foto"])
        if not os.path.exists(r): continue
        im = np.asarray(Image.open(r).convert("RGB")); H, W = im.shape[:2]; B = [(u0 * W, (1 - v1) * H, u1 * W, (1 - v0) * H) for e, x, u0, u1, v0, v1 in menudo.detectar([Image.fromarray(im)], minimo=0.2)[0] if e in COSAS and v0 < 0.42 and v1 - v0 < 0.62 and (u1 - u0) * (v1 - v0) < 0.35]
        if not B: continue
        M = np.zeros((H, W), bool)
        for b, m in zip(B, siluetas.mascaras([im] * len(B), B, lado=620, por=1)): M |= m if 0.2 < m.sum() / max(1.0, (b[2] - b[0]) * (b[3] - b[1])) < 1.3 else False
        if not M.any() or M.mean() > 0.45: continue
        k = max(3, int(0.012 * max(H, W))); D = cv2.dilate(M.astype(np.uint8), np.ones((2 * k + 1, 2 * k + 1), np.uint8)); q = cv2.inpaint(im[:, :, ::-1].copy(), D, 5, cv2.INPAINT_TELEA)[:, :, ::-1]; f = cv2.GaussianBlur(q.astype(np.float32), (0, 0), 1.6 * k); a = cv2.GaussianBlur(D.astype(np.float32), (0, 0), 0.6 * k)[:, :, None]; Image.fromarray(np.clip(im * (1 - a) + (0.4 * q + 0.6 * f) * a, 0, 255).astype(np.uint8)).save(r, quality=94); n += 1
    return n


COSAS = {"cup", "plate", "bottle", "bowl", "vase", "potted plant", "flower", "book", "candle", "box", "basket", "kettle", "jug", "teapot", "pot", "toiletry", "picture frame", "stuffed toy", "wine glass", "clock", "speaker", "Faucet", "lamp", "globe", "tissue box", "Fruit", "Apple"}
