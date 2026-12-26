"""(24 dic) Las lámparas del techo. En un vídeo casi nunca se enfocan: salen cortadas en un par de fotos y el detector de muebles las pierde, y una habitación sin su lámpara se nota mucho.
Se buscan aparte en las fotos que más techo enseñan. Dónde está cada una sale de cruzar las miradas de varias fotos (una araña o un cristal no dan distancia fiable); si solo hay una mirada,
vale si está pegada al techo."""
import math, os
import numpy as np
from PIL import Image
import techos_bajos
import verificador as ve
from cojines import desgirar
from comun import CFG

TEXTOS = ("chandelier. ceiling lamp. pendant light. ceiling light.", "spotlight. ceiling fan.")


def dentro(p, B, m=0.05):
    if B.get("muros"):
        M = np.array(B["muros"], float); x, y = p[:2]; r = False; j = len(M) - 1
        for i in range(len(M)):
            if (M[i][1] > y) != (M[j][1] > y) and x < (M[j][0] - M[i][0]) * (y - M[i][1]) / (M[j][1] - M[i][1]) + M[i][0]: r = not r
            j = i
        return r
    return B["x0"] - m < p[0] < B["x1"] + m and B["y0"] - m < p[1] < B["y1"] + m


def fotos_del_techo(cams, B, H, tope=14, veces=3):
    """las que enseñan más trozos de techo, y cada trozo desde sitios distintos → índices"""
    G = np.array([[x, y, H] for x in np.arange(B["x0"] + .25, B["x1"], .4) for y in np.arange(B["y0"] + .25, B["y1"], .4) if dentro((x, y), B)])
    if not len(G): return []
    V = []
    for c in cams: u, v, z = c.proyectar(G); V.append((z > 0.3) & (u > 0) & (v > 0) & (u < c.w) & (v < c.h) & (z < 6))
    V = np.array(V); n = np.zeros(len(G)); I = []
    while len(I) < tope:
        gan = (V * np.clip(1 - n / veces, 0, 1)).sum(1).astype(float)
        for i in I: gan[max(0, i - len(cams) // 60 - 1):i + len(cams) // 60 + 2] = 0                                  # nada de fotos seguidas
        k = int(gan.argmax())
        if gan[k] < 1.5: break
        I.append(k); n += V[k]
    return I


def _rayo(c, px): d = np.linalg.inv(np.asarray(c.R)) @ np.array([(px[0] - c.cx) / c.fx, (px[1] - c.cy) / c.fy, 1.0]); return d / np.linalg.norm(d)


def mirar(c, detectar, H):
    """las lámparas de una foto → [dict(c: centro de la cámara, d: hacia dónde, an, al (en radianes), voto, et, corta, z: distancia medida, foto)]"""
    k = ve.giro(c); im = np.ascontiguousarray(np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k)); h, w = im.shape[:2]; D = c.profundidad(); R = []
    for et, s, u0, u1, v0, v1 in detectar(Image.fromarray(im), TEXTOS):
        a = (u0 * w, (1 - v1) * h, u1 * w, (1 - v0) * h); an, al = a[2] - a[0], a[3] - a[1]
        if s < 0.28 or min(an, al) < 5 or an * al > 0.35 * w * h: continue
        cen = ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2); q = desgirar(cen, c.w, c.h, k); d = _rayo(c, q)
        if d[2] < 0.03 and c.C[2] < H - 0.6: continue                          # por debajo de la altura de los ojos no cuelga una lámpara de techo
        z = None
        if D is not None: x, y = int(np.clip(q[0] * D.shape[1] / c.w, 0, D.shape[1] - 1)), int(np.clip(q[1] * D.shape[0] / c.h, 0, D.shape[0] - 1)); z_ = D[max(0, y - 2):y + 3, max(0, x - 2):x + 3]; z = float(np.median(z_[z_ > 0]) / max(0.2, (np.asarray(c.R) @ d)[2])) if (z_ > 0).any() else None
        co = sum((a[0] < 3, a[2] > w - 3, a[1] < 3, a[3] > h - 3)); m = 0.12; x0, y0, x1, y1 = int(max(0, a[0] - m * an)), int(max(0, a[1] - m * al)), int(min(w, a[2] + m * an)), int(min(h, a[3] + m * al))
        R.append(dict(db=_rayo(c, desgirar((cen[0], a[3]), c.w, c.h, k)), arriba=a[1] < 3, c=np.array(c.C, float), d=d, an=float(an / c.fx), al=float(al / c.fy), voto=float(s), et=et, corta=co, z=z, foto=im[y0:y1, x0:x1], area=an * al))
    c.libre(); return R


def cruzar(L, B, H, alto=None):
    """junta las miradas que se cruzan en el mismo punto → [(punto, [miradas])]; las que quedan sueltas, contra el techo"""
    L = list(L); fin = []
    def dist(q, p): v = p - q["c"]; t = max(0.05, float(v @ q["d"])); return float(np.linalg.norm(v - q["d"] * t)), t
    def vale(p): return dentro(p, B) and 1.45 < p[2] < H + 0.15
    while True:
        me = None
        for i in range(len(L)):
            for j in range(i + 1, len(L)):
                a, b = L[i], L[j]
                if a["n"] == b["n"]: continue
                co = float(a["d"] @ b["d"]); w0 = a["c"] - b["c"]; de = 1 - co * co
                if de < math.sin(math.radians(5)) ** 2: continue               # casi la misma mirada: no afina
                ta, tb = (co * (b["d"] @ w0) - (a["d"] @ w0)) / de, ((b["d"] @ w0) - co * (a["d"] @ w0)) / de; p = (a["c"] + a["d"] * ta + b["c"] + b["d"] * tb) / 2; ga = float(np.linalg.norm(a["c"] + a["d"] * ta - b["c"] - b["d"] * tb))
                if min(ta, tb) < 0.35 or max(ta, tb) > 7 or not vale(p): continue
                wa, wb = a["an"] * ta, b["an"] * tb; r = max(0.10, 0.35 * min(wa, wb))
                if ga > r or not a["corta"] and not b["corta"] and max(wa, wb) > 2.2 * min(wa, wb): continue
                S = {}
                for q in L:
                    e, t = dist(q, p)
                    if e < r + 0.02 * t and 0.35 < t < 7 and (q["z"] is None or q["z"] > 0.72 * t) and (q["n"] not in S or S[q["n"]][0] > e): S[q["n"]] = (e, q)
                v = sum(q["voto"] * (1 - 0.5 * e / (r + 0.1)) for e, q in S.values())
                if len(S) >= 2 and (me is None or v > me[0]): me = (v, p, [q for _, q in S.values()])
        if me is None: break
        A = np.zeros((3, 3)); y = np.zeros(3)
        for q in me[2]: M = (np.eye(3) - np.outer(q["d"], q["d"])) * q["voto"] * (0.35 if q["corta"] else 1.0); A += M; y += M @ q["c"]
        try: p = np.linalg.solve(A, y)
        except Exception: p = me[1]
        p = p if vale(p) and np.linalg.norm(p - me[1]) < 0.4 else me[1]
        ab = max(math.degrees(math.acos(float(np.clip(a["d"] @ b["d"], -1, 1)))) for a in me[2] for b in me[2]); Z = np.array([q["c"] + q["d"] * q["z"] for q in me[2] if q["z"] is not None])
        if ab < 25 and len(Z) >= 2 and np.linalg.norm(Z - np.median(Z, 0), axis=1).max() < 0.4 and vale(np.median(Z, 0)): p = np.median(Z, 0)      # miradas casi paralelas: afina más la distancia medida, si todas coinciden
        fin.append((p, me[2])); ids = {id(q) for q in me[2]}; L = [q for q in L if id(q) not in ids]
    while True:                                                               # casi la misma mirada o cortadas por arriba: si la distancia medida las pone en el mismo sitio, también vale
        P = [(q, q["c"] + q["d"] * q["z"]) for q in L if q["z"] is not None and 0.5 < q["z"] < 6]; P = [(q, p) for q, p in P if dentro(p, B) and 1.6 < p[2] < H + 0.1]; me = []
        for q, p in P:
            G = {}
            for r, o in P:
                if np.hypot(*(o - p)[:2]) < 0.45 and abs(o[2] - p[2]) < 0.6 and (r["n"] not in G or G[r["n"]][0]["voto"] < r["voto"]): G[r["n"]] = (r, o)
            if len(G) > len(me) or len(G) == len(me) and me and sum(r["voto"] for r, _ in G.values()) > sum(r["voto"] for r, _ in me): me = list(G.values())
        if len(me) < 2 or sum(r["voto"] for r, _ in me) < 0.75: break
        p = np.median([o for _, o in me], 0); ids = {id(r) for r, _ in me}; L = [q for q in L if id(q) not in ids and not (q["z"] is not None and np.hypot(*(q["c"] + q["d"] * q["z"] - p)[:2]) < 0.5)]
        if not any(np.hypot(*(p - f[0])[:2]) < 0.5 for f in fin): fin.append((p, [r for r, _ in me]))
    for q in sorted(L, key=lambda q: -q["voto"]):                             # una sola mirada: solo pegada al techo, muy clara y con la distancia medida de acuerdo
        if q["voto"] < 0.5 or q["corta"] or q["d"][2] < 0.12: continue
        t = (H - 0.05 - q["c"][2]) / q["d"][2]; p = q["c"] + q["d"] * t
        if alto is not None and (z_ := alto(p[0], p[1])) < H - 0.05: t = (z_ - 0.05 - q["c"][2]) / q["d"][2]; p = q["c"] + q["d"] * t      # (25 dic) el techo de la cocina suele estar más bajo
        if vale(p) and t < 5 and q["z"] is not None and abs(q["z"] - t) < 0.15 + 0.08 * t and not any(np.linalg.norm(p[:2] - f[0][:2]) < 0.4 for f in fin): fin.append((p, [q]))
    return fin


def poner(t, esc, cams, detectar):
    """añade a la escena las lámparas de techo que falten"""
    B, H = esc["medidas"]["caja"], float(esc["medidas"]["alto"]); objs = esc["objetos"]; I = fotos_del_techo(cams, B, H, tope=int(CFG.get("fotos_techo", 14))); L = []
    for n, i in enumerate(I): L += [dict(q, n=n) for q in mirar(cams[i], detectar, H)]
    # donde asoma una, se mira otra vez desde fotos que la vean entera y desde otro sitio
    vis = set(I); C_ = []
    for q in sorted(L, key=lambda q: -q["voto"]):
        t_ = q["z"] if q["z"] is not None else (H - 0.3 - q["c"][2]) / max(0.05, q["d"][2]); p = q["c"] + q["d"] * min(t_, 6)
        if dentro(p, B, 0.2) and 1.5 < p[2] < H + 0.2 and not any(np.hypot(*(p - r)[:2]) < 0.6 for r in C_) and not any(o["tipo"] in ("lampara_techo", "lampara_pie") and math.hypot(o["caja"]["cx"] - p[0], o["caja"]["cy"] - p[1]) < 0.6 for o in objs): C_.append(p)
    for p in C_[:4]:
        V = []
        for i, c in enumerate(cams):
            u, v, z = c.proyectar(np.array([p])); u, v, z = float(u[0]), float(v[0]), float(z[0])
            if i in vis or not 0.7 < z < 5.5 or not (0.14 * c.w < u < 0.86 * c.w and 0.14 * c.h < v < 0.86 * c.h): continue
            V.append((min(u / c.w, 1 - u / c.w) + min(v / c.h, 1 - v / c.h) + 0.6 / z, i, (p - c.C) / np.linalg.norm(p - c.C)))
        el = []
        for s_, i, d in sorted(V, key=lambda q: -q[0]):
            if all(float(d @ e[1]) < math.cos(math.radians(9)) for e in el): el.append((i, d))
            if len(el) == 3: break
        for i, _ in el: vis.add(i); I.append(i); L += [dict(q, n=len(I) - 1) for q in mirar(cams[i], detectar, H)]
    ya = [o for o in objs if o["tipo"] in ("lampara_techo", "lampara_pie")]; sig = max([o["id"] for o in objs] + [0]) + 1; pu = 0
    H0 = H
    for p, Q in sorted(cruzar(L, B, H, lambda x, y: techos_bajos.alto_en(esc, x, y)), key=lambda q: -sum(x["voto"] for x in q[1])):
        H = techos_bajos.alto_en(esc, p[0], p[1])                             # el techo que tiene encima
        en = [q for q in Q if not q["corta"]] or Q; T = [float(max(0.3, (p - q["c"]) @ q["d"])) for q in en]; an = float(np.median([q["an"] * t_ for q, t_ in zip(en, T)])); al = float(np.median([max(0.03, (q["al"] * t_ - an * abs(q["d"][2])) / max(0.25, math.sqrt(1 - q["d"][2] ** 2))) for q, t_ in zip(en, T)])); v = max(q["voto"] for q in Q)
        if not 0.06 < an < 1.7 or len(Q) < 2 and v < 0.5 or sum(q["voto"] for q in Q) < 0.75: continue
        if any(math.hypot(o["caja"]["cx"] - p[0], o["caja"]["cy"] - p[1]) < max(0.45, 0.5 * an + 0.25) and (o["tipo"] == "lampara_techo" or p[2] - al / 2 < o["caja"]["z1"] + 0.15) for o in ya): continue
        if an < 0.17 and H - p[2] > 0.25: continue                             # un foquito a medio metro del techo es un reflejo
        if an >= 0.15 and len(Q) == 2 and v < 0.5 and H - p[2] > 0.3 and not any(q["z"] is not None and abs(q["z"] - t_) < 0.15 * t_ for q, t_ in zip(Q, [float(max(0.3, (p - q["c"]) @ q["d"])) for q in Q])): continue      # (24 dic) dos fotos dudosas de algo colgado que la distancia medida no ve: dos focos distintos o un reflejo
        z0, z1 = p[2] - al / 2, p[2] + al / 2
        if an < 0.15: z0, z1 = H - 0.07, H                                    # (24 dic) redonda y de menos de 15 cm: un foco metido en el techo, aunque el cálculo lo deje un palmo más abajo
        if an >= 0.15 and all(q["corta"] for q in Q):                         # cortada por arriba: se sabe hasta dónde baja, y lo alto se supone
            z0 = float(np.median([q["c"][2] + q["db"][2] * np.hypot(*(p - q["c"])[:2]) / max(0.05, np.hypot(*q["db"][:2])) for q in Q])); z1 = max(z0 + 0.12, min(H, z0 + float(np.clip(0.75 * an, 0.15, 0.7))))
        z1 = H if z1 > H - 0.16 else z1; z0 = float(min(z0, H - 0.07)); f = max(en, key=lambda q: q["area"] * q["voto"])["foto"]; o = dict(id=sig, tipo="lampara_techo", nombre="lámpara de techo", confianza=round(v, 2), detecciones=len(Q), puntos=0, desde_fotos=True, cuelga=round(H - z0, 2), color=[240, 236, 228], caja=dict(cx=float(p[0]), cy=float(p[1]), sx=an, sy=an, yaw=0.0, z0=z0, z1=float(min(H, z1))))
        if an < 0.17 and z1 >= H - 0.02: o["estilo"] = "empotrado"
        else: os.makedirs(t.ruta("recortes"), exist_ok=True); Image.fromarray(np.ascontiguousarray(f)).save(t.ruta("recortes", "obj%02d.jpg" % sig), quality=93)
        o["_miradas"] = [([float(v_) for v_ in q["c"]], [float(v_) for v_ in q["d"]]) for q in Q]      # desde dónde y hacia dónde se vio: si resulta ser un aplique, su sitio es donde esas miradas tocan la pared
        objs.append(o); ya.append(o); sig += 1; pu += 1; t.log(f"lámpara del techo: {100 * an:.0f} cm de ancho, cuelga {100 * (H - z0):.0f} cm, vista en {len(Q)} fotos ({max(Q, key=lambda q: q['voto'])['et']} {v:.2f})")
    t.log(f"lámparas del techo: {pu} nuevas ({len(I)} fotos, {len(L)} miradas)")
