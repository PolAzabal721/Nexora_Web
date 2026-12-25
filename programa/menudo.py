"""(25 dic) Las cosas pequeñas. Comparando 19 casas con sus fotos, de cada diez tazas, botellas, cajas o libros que se ven solo salían dos en el dibujo: se buscaban en 5 fotos, porque cada mirada del detector de siempre tarda diez segundos.
Un segundo detector (D-FINE, aprendido con Objects365, licencia Apache 2.0) conoce 365 clases de cosas y mira una foto cinco veces más deprisa: se le enseñan 60 fotos de la casa y lo que ve en varias, en el mismo sitio, está.
Para acertar muebles no sirve (medido: no sube la nota); para esto, sí. Aquí solo se mira; dónde se apoya cada cosa y cuánto mide lo deciden cosas.py y de_pie.py, como antes."""
import json, math, os
import numpy as np
from PIL import Image
import verificador as ve
from cojines import desgirar
from comun import CFG

RED = "ustc-community/dfine-large-obj365"
# clase del detector → etiqueta de cosas.py y de_pie.py
ETIQUETA = {"Cup": "cup", "Plate": "plate", "Wine Glass": "wine glass", "Bottle": "bottle", "Bowl/Basin": "bowl", "Vase": "vase", "Potted Plant": "potted plant", "Flower": "flower", "Book": "book", "Laptop": "laptop", "Keyboard": "keyboard", "Candle": "candle", "Clock": "clock", "Storage box": "box", "Basket": "basket",
            "Microwave": "microwave", "Coffee Machine": "coffee machine", "Kettle": "kettle", "Toaster": "toaster", "Speaker": "speaker", "Printer": "printer", "Picture/Frame": "picture frame", "Stuffed Toy": "stuffed toy", "Towel": "towel", "Toiletry": "toiletry", "Cleaning Products": "toiletry", "Cosmetics": "toiletry", "Canned": "toiletry",
            "Soap": "toiletry", "Remote": "remote", "Telephone": "telephone", "Handbag/Satchel": "handbag", "Backpack": "handbag", "Tissue": "tissue box", "Pot": "pot", "Tea pot": "teapot", "Jug": "jug", "Globe": "globe", "Cutting/chopping Board": "cutting board", "Trash bin Can": "trash can", "Barrel/bucket": "trash can", "Lamp": "lamp",
            "Computer Box": "computer tower", "Sneakers": "shoes", "Leather Shoes": "shoes", "Other Shoes": "shoes", "Boots": "shoes", "Slippers": "shoes", "High Heels": "shoes", "Fan": "fan", "Pillow": "pillow", "Monitor/TV": "tv", "Toilet Paper": "toilet paper", "Luggage": "suitcase", "Rice Cooker": "pot"}
_D, _M = {}, {}


def red():
    if not _D:
        import torch
        from transformers import AutoImageProcessor, DFineForObjectDetection
        n = CFG.get("menudo_red", RED); dev = "cuda" if torch.cuda.is_available() else "cpu"; m = DFineForObjectDetection.from_pretrained(n).to(dev).eval(); _D.update(p=AutoImageProcessor.from_pretrained(n), m=m, dev=dev, cl={int(k): v for k, v in m.config.id2label.items()})
    return _D


def detectar(fotos, minimo=0.25, lote=4):
    """fotos: [imagen] → por cada una, [(etiqueta, voto, u0, u1, v0, v1)] (de 0 a 1; v, desde abajo), como el detector de siempre"""
    import torch
    r = red(); out = []
    for i in range(0, len(fotos), lote):
        F = fotos[i:i + lote]
        with torch.no_grad(): o = r["m"](**{k: v.to(r["dev"]) for k, v in r["p"](images=F, return_tensors="pt").items()})
        for q in r["p"].post_process_object_detection(o, target_sizes=[(1, 1)] * len(F), threshold=minimo):
            L = []
            for a, s, b in zip(q["labels"].tolist(), q["scores"].tolist(), q["boxes"].tolist()):
                n = r["cl"].get(int(a), "?"); x0, y0, x1, y1 = (min(1.0, max(0.0, v)) for v in b); L.append((ETIQUETA.get(n, n), round(float(s), 3), round(x0, 4), round(x1, 4), round(1 - y1, 4), round(1 - y0, 4)))      # lo que no es menudo, con su nombre: sirve de segunda opinión de los muebles
            out.append(L)
    return out


def mirar(t, cams):
    """→ {foto: [(etiqueta, voto, u0, u1, v0, v1)]} en unas 60 fotos repartidas por todo el vídeo, derechas. Se guarda: lo usan varios pasos"""
    k = (str(getattr(t, "dir", id(t))), len(cams))
    if k in _M: return _M[k]
    r = t.ruta("menudo2.json"); paso = max(1, round(len(cams) / float(CFG.get("menudo_fotos", 60)))); I = list(range(0, len(cams), paso)); no = [cams[i].nombre for i in I]
    if os.path.exists(r):
        try:
            z = json.load(open(r))
            if z["fotos"] == no: _M[k] = {i: [tuple(q) for q in L] for i, L in zip(I, z["ve"])}; return _M[k]
        except Exception: pass
    out = {}
    for j in range(0, len(I), 8):
        F = [Image.fromarray(np.ascontiguousarray(np.rot90(np.asarray(Image.open(os.path.join(getattr(cams[i], "dir_crudas", None) or cams[i].dir_fotos, cams[i].nombre)).convert("RGB")), ve.giro(cams[i])))) for i in I[j:j + 8]]
        for i, L in zip(I[j:j + 8], detectar(F)): out[i] = L
    json.dump(dict(fotos=no, ve=[out[i] for i in I]), open(r, "w")); _M[k] = out; return out


# ---------------------------------------------------------------- la misma cosa en muchas fotos
def _iou(a, b):
    x = max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1])); return x / max(1e-9, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - x)


def una_por_foto(L, igual=0.6):
    """el mismo recuadro con dos nombres (hervidor y tetera) es una sola cosa con dos votos → [(recuadro, {etiqueta: voto})]"""
    out = []
    for e, s, u0, u1, v0, v1 in sorted(L, key=lambda q: -q[1]):
        b = (u0, 1 - v1, u1, 1 - v0); q = next((q for q in out if _iou(q[0], b) > igual), None)
        if q is None: out.append((b, {e: s}))
        else: q[1][e] = max(q[1].get(e, 0.0), s)
    return out


def senales(cams, D, clases=None, lado=9):
    """las señales de cada foto, con su sitio aproximado: [dict(foto, votos, px (centro, en la foto tal cual), an, al (píxeles, con la foto derecha), d (rayo), z (distancia medida), X, corte)]"""
    out = []
    for i, L in D.items():
        c = cams[i]; k = ve.giro(c); W, H = (c.w, c.h) if k % 2 == 0 else (c.h, c.w); P = None
        for b, votos in una_por_foto([q for q in L if clases is None or q[0] in clases]):
            a = (b[0] * W, b[1] * H, b[2] * W, b[3] * H); an, al = a[2] - a[0], a[3] - a[1]
            if min(an, al) < lado or an * al > 0.35 * W * H: continue
            if P is None: P = c.profundidad(); P = np.zeros((2, 2)) if P is None else P
            pc = desgirar(((a[0] + a[2]) / 2, (a[1] + a[3]) / 2), c.w, c.h, k); hx, hy = (0.22 * an, 0.22 * al) if k % 2 == 0 else (0.22 * al, 0.22 * an); sx, sy = P.shape[1] / c.w, P.shape[0] / c.h
            z = P[max(0, int((pc[1] - hy) * sy)):int((pc[1] + hy) * sy) + 1, max(0, int((pc[0] - hx) * sx)):int((pc[0] + hx) * sx) + 1]; z = z[z > 0]; z = float(np.median(z)) if len(z) else 0.0
            d = np.linalg.inv(np.asarray(c.R)) @ np.array([(pc[0] - c.cx) / c.fx, (pc[1] - c.cy) / c.fy, 1.0]); s = max(votos.values())
            out.append(dict(foto=i, votos=votos, voto=s, a=a, px=pc, an=an, al=al, d=d, z=z, X=c.C + d * (z + 0.30 * min(an, al) * z / c.fx) if z > 0.2 else None, corte=a[0] < 3 or a[1] < 3 or a[2] > W - 3 or a[3] > H - 3, valor=s * min(1.0, min(an, al) / 45)))
        c.libre()
    return out


def _cruce(cams, L):
    """el punto donde se cruzan los rayos de varias fotos, sin olvidar la distancia medida"""
    A, b = np.zeros((3, 3)), np.zeros(3)
    for q in L:
        u = q["d"] / np.linalg.norm(q["d"]); M = np.eye(3) - np.outer(u, u); w = q["valor"] * (0.3 if q["corte"] else 1.0) + 1e-3; A += w * M; b += w * M @ cams[q["foto"]].C
        if q["X"] is not None: A += 0.12 * w * np.eye(3); b += 0.12 * w * q["X"]
    return np.linalg.solve(A + 1e-9 * np.eye(3), b)


def _sin_distancia(cams, q, por, familias):
    """un jarrón de cristal o una taza lisa no salen en el mapa de distancias: su sitio se saca cruzando su rayo con el de la misma cosa en las fotos de al lado, y vale el cruce en el que más fotos coinciden → el punto, o None"""
    I = sorted(por); k = I.index(q["foto"]); c = cams[q["foto"]]; d = q["d"] / np.linalg.norm(q["d"]); R = []; K = []
    for i in I[max(0, k - 7):k + 8]:
        if i == q["foto"]: continue
        for r in por[i]:
            if r["de"] is None and _familia(q["votos"], r["votos"], familias) and 0.55 < max(r["an"], r["al"]) / max(q["an"], q["al"]) < 1.8: R.append(r)
    for r in R:
        e = r["d"] / np.linalg.norm(r["d"]); w = cams[r["foto"]].C - c.C; b = float(d @ e); D = 1 - b * b
        if D < 0.0012: continue                                               # casi paralelos (menos de 2°): el cruce no dice nada
        s, u = (float(d @ w) - b * float(e @ w)) / D, (b * float(d @ w) - float(e @ w)) / D
        if 0.35 < s < 6 and u > 0.35 and np.linalg.norm(c.C + s * d - cams[r["foto"]].C - u * e) < 0.03 + 0.015 * s: K.append((s, r))
    mej = None
    for s, _ in K:
        X = c.C + s * d; z = s / np.linalg.norm(q["d"]); m = max(q["an"], q["al"]) * z / c.fx; F = set()
        for r in R:
            a = cams[r["foto"]]; u, v, zr = (float(x[0]) for x in a.proyectar(X[None]))
            if zr > 0.25 and max(abs(r["px"][0] - u), abs(r["px"][1] - v)) < 0.35 * m * a.fx / zr + 5 and 0.6 < max(r["an"], r["al"]) / max(1.0, m * a.fx / zr) < 1.6: F.add(r["foto"])
        if len(F) >= 2 and (mej is None or len(F) > mej[0]): mej = (len(F), X, z)
    return mej


def _familia(a, b, F): return bool(set(a) & set(b)) or any(set(a) & f and set(b) & f for f in F)


def agrupar(cams, D, clases=None, familias=(), minimo=2, vueltas=2):
    """Cada cosa se sigue de foto en foto: se pone en su sitio con la foto que mejor la ve, se mira dónde caería en las demás y se casa con la señal que hay ahí (sitio, tamaño y distancia). Con varias, los rayos se cruzan y el sitio sale fino.
    → [dict(X (su centro), an, al, fo, votos {etiqueta: suma}, tipo (etiqueta con más votos), veces, vistas (fotos en las que se tendría que ver), voto, L)]"""
    S = senales(cams, D, clases); por = {}
    for q in S: por.setdefault(q["foto"], []).append(q)
    for q in S: q["de"] = None
    G = []
    for sem in sorted((q for q in S if not q["corte"]), key=lambda q: -q["valor"] - (1 if q["X"] is not None else 0)):
        if sem["de"] is not None: continue
        if sem["X"] is None:
            r = _sin_distancia(cams, sem, por, familias)
            if r is None: continue
            sem["X"], sem["z"] = r[1], r[2]
        X = sem["X"]; m = max(sem["an"], sem["al"]) * sem["z"] / cams[sem["foto"]].fx; L = [sem]; r = (sem["an"] * sem["z"] / cams[sem["foto"]].fx, sem["al"] * sem["z"] / cams[sem["foto"]].fx)
        for _ in range(vueltas):
            L2 = [sem]
            for i, Q in por.items():
                if i == sem["foto"]: continue
                c = cams[i]; u, v, z = (float(k[0]) for k in c.proyectar(X[None]))
                if z < 0.25 or not (-0.1 * c.w < u < 1.1 * c.w and -0.1 * c.h < v < 1.1 * c.h): continue
                f = c.fx / z; pw, ph = r[0] * f, r[1] * f; mej = None
                for q in Q:
                    if q["de"] is not None: continue
                    dx, dy = abs(q["px"][0] - u), abs(q["px"][1] - v); t = max(q["an"], q["al"]) / max(1.0, m * f)
                    if max(dx, dy) > 0.42 * m * f + 7 or not (0.5 < t < 1.9 or q["corte"] and t < 1.9): continue
                    if q["z"] > 0 and abs(q["z"] - z) > 0.14 + 0.5 * m + 0.05 * z: continue
                    fam = _familia(q["votos"], sem["votos"], familias); w = min(q["an"], pw) * min(q["al"], ph) / max(1.0, max(q["an"], pw) * max(q["al"], ph)); e = math.hypot(dx, dy) / max(1.0, m * f)
                    if not fam and (w < 0.45 or e > 0.25): continue
                    n = (0.4 if fam else 0.0) + w - e
                    if mej is None or n > mej[0]: mej = (n, q)
                if mej is not None: L2.append(mej[1])
            L = L2; X = _cruce(cams, L) if len(L) > 1 else X
        if len(L) < minimo: continue
        for q in L: q["de"] = len(G)
        G.append(dict(X=X, L=L))
    out = []
    for g_ in G: _medir(cams, g_); out.append(g_)
    out = _sin_repetir(out, familias); _a_la_vista(cams, sorted(D), out); return out


def _medir(cams, g_):
    """cuánto mide: de las fotos que la ven de cerca y entera. Mirando hacia abajo, el alto del recuadro lleva también algo de su fondo"""
    L = [q for q in g_["L"] if not q["corte"]] or g_["L"]; M = []
    for q in L:
        c = cams[q["foto"]]; z = float(c.proyectar(g_["X"][None])[2][0]); v = g_["X"] - c.C; M.append((q["an"] * z / c.fx, q["al"] * z / c.fx, abs(v[2]) / max(1e-6, np.linalg.norm(v)), q["valor"] * min(1.0, 2.0 / max(0.5, z)), q))
    M.sort(key=lambda x: -x[3]); M = M[:max(3, (len(M) + 1) // 2)]; an = float(np.median([x[0] for x in M])); s = np.array([x[2] for x in M]); k = np.sqrt(np.maximum(0.05, 1 - s ** 2)); h = np.array([x[1] for x in M])
    votos = {}
    for q in g_["L"]:
        for e, x in q["votos"].items(): votos[e] = votos.get(e, 0.0) + x
    g_.update(an=an, inclinadas=[(float(a), float(b)) for a, b in zip(h, s)], votos=votos, tipo=max(votos, key=votos.get), veces=len(g_["L"]), voto=max(q["voto"] for q in g_["L"]))
    fo = an; g_["al"] = float(np.median(np.maximum(0.01, (h - fo * s) / k))); g_["fo"] = fo


def alto_y_fondo(g_, razon, tope=(0.0, 9.0)):
    """alto y fondo a la vez: alto·cos + fondo·sen = lo que mide el recuadro. Con fotos a distinta altura salen los dos; si no, manda la proporción de siempre (razón = fondo / ancho)"""
    h, s = np.array([x[0] for x in g_["inclinadas"]]), np.array([x[1] for x in g_["inclinadas"]]); k = np.sqrt(np.maximum(0.05, 1 - s ** 2)); f0 = float(np.clip(g_["an"] * razon, *tope)); w = 0.35
    A = np.vstack([np.c_[k, s], [[0.0, w * math.sqrt(len(h))]]]); b = np.r_[h, w * math.sqrt(len(h)) * f0]; al, fo = np.linalg.lstsq(A, b, rcond=None)[0]; fo = float(np.clip(fo, max(0.5 * f0, tope[0]), min(1.8 * f0, tope[1]))); return max(0.005, float(np.median((h - fo * s) / k))), fo


def _sin_repetir(G, familias):
    """dos grupos en el mismo sitio son la misma cosa, que en unas fotos llevaba otro recuadro"""
    out = []
    for g_ in sorted(G, key=lambda q: -sum(x["valor"] for x in q["L"])):
        r = next((r for r in out if np.linalg.norm((r["X"] - g_["X"])[:2]) < 0.45 * min(max(r["an"], 0.6 * r["al"]), max(g_["an"], 0.6 * g_["al"])) + 0.015 and abs(r["X"][2] - g_["X"][2]) < 0.5 * max(r["al"], g_["al"]) + 0.03 and (_familia(r["votos"], g_["votos"], familias) or 0.5 < g_["an"] / max(1e-6, r["an"]) < 2.0 and 0.5 < g_["al"] / max(1e-6, r["al"]) < 2.0)), None)
        if r is None: out.append(g_); continue
        ya = {q["foto"] for q in r["L"]}; r["L"] += [q for q in g_["L"] if q["foto"] not in ya]; r["veces"] = len(r["L"])
        for e, x in g_["votos"].items(): r["votos"][e] = r["votos"].get(e, 0.0) + x
        r["tipo"] = max(r["votos"], key=r["votos"].get)
    return out


def _a_la_vista(cams, I, G, lado=22):
    """en cuántas de las fotos miradas se tendría que ver: dentro de la foto, sin nada delante y a un tamaño que se distinga"""
    if not G: return
    P = np.array([q["X"] for q in G]); m = np.array([max(0.03, min(q["an"], max(q["al"], 0.5 * q["an"]))) for q in G]); r = np.array([0.5 * max(q["an"], q["al"]) for q in G]); V = np.zeros(len(G), int)
    for i in I:
        c = cams[i]; u, v, z = c.proyectar(P); f = c.fx / np.maximum(1e-3, z); D = c.profundidad(); ok = (z > 0.3) & (u - r * f > 0) & (v - r * f > 0) & (u + r * f < c.w) & (v + r * f < c.h) & (m * f > lado)
        if D is not None and ok.any(): d = D[np.clip((v * D.shape[0] / c.h).astype(int), 0, D.shape[0] - 1), np.clip((u * D.shape[1] / c.w).astype(int), 0, D.shape[1] - 1)]; ok &= ~((d > 0) & (d < z - 0.08 - r - 0.04 * z))
        V += ok; c.libre()
    for q, n in zip(G, V): q["vistas"] = max(int(n), 0)


def que_ve(cams, D, b, minimo=0.45, entero=0.7):
    """segunda opinión de un mueble: qué ve este detector donde cae su caja → ({etiqueta: suma de votos}, fotos en las que se ve bien)"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); P = np.array([[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y, z] for x in (-b["sx"] / 2, b["sx"] / 2) for y in (-b["sy"] / 2, b["sy"] / 2) for z in (b["z0"], b["z1"])]); M = P.mean(0); V, n = {}, 0
    for i, L in D.items():
        a = cams[i]; u, v, z = a.proyectar(P)
        if (z < 0.3).any(): continue
        q = (max(0.0, u.min()), max(0.0, v.min()), min(a.w, u.max()), min(a.h, v.max())); ar = (u.max() - u.min()) * (v.max() - v.min())
        if q[2] - q[0] < 12 or q[3] - q[1] < 12 or (q[2] - q[0]) * (q[3] - q[1]) < entero * ar: continue      # cortado por el borde de la foto
        pr = a.profundidad(); um, vm, zm = (float(x[0]) for x in a.proyectar(M[None]))
        if pr is not None and 0 <= um < a.w and 0 <= vm < a.h:
            d = pr[max(0, int((vm - 0.15 * (q[3] - q[1])) * pr.shape[0] / a.h)):int((vm + 0.15 * (q[3] - q[1])) * pr.shape[0] / a.h) + 1, max(0, int((um - 0.15 * (q[2] - q[0])) * pr.shape[1] / a.w)):int((um + 0.15 * (q[2] - q[0])) * pr.shape[1] / a.w) + 1]; d = d[d > 0]
            if len(d) and np.median(d) < zm - 0.6 * max(b["sx"], b["sy"]) - 0.15: a.libre(); continue      # hay algo delante
        a.libre(); n += 1; k = ve.giro(a); W, H = (a.w, a.h) if k % 2 == 0 else (a.h, a.w); r = ve.girar_caja(q, a.w, a.h, k); r = (r[0] / W, r[1] / H, r[2] / W, r[3] / H); ya = set()
        for e, x, u0, u1, v0, v1 in sorted(L, key=lambda q: -q[1]):
            if e not in ya and _iou(r, (u0, 1 - v1, u1, 1 - v0)) >= minimo: V[e] = V.get(e, 0.0) + x; ya.add(e)
    return V, n


def solo(L, etiquetas, minimo=0.0): return [q for q in L if q[0] in etiquetas and q[1] >= minimo]
