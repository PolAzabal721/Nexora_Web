"""(23 dic) Segunda mirada: con el mueble ya medido, se recorta en sus mejores fotos (enderezadas) y se pregunta qué es.
El detector ve cosas sueltas; aquí se pregunta por UNA caja concreta, así se cazan las puertas tomadas por armarios, los trozos de pared, etc.
mirar(t, objetos) → {id: {"dino": {etiqueta: nota × solape}, "clip": {etiqueta: probabilidad}, "visto": fracción}} (solo números, ninguna imagen)"""
import os, math, numpy as np
from PIL import Image
import geometria as g
from comun import CFG, acelera

DINO = ["door", "window", "wardrobe", "cabinet", "shelf", "refrigerator", "curtain", "radiator", "chair", "table", "sofa", "bed", "television", "stool", "washing machine", "oven", "mirror", "picture"]
CLIP = {"puerta": "a closed door", "puerta_abierta": "an open doorway", "ventana": "a window", "pared": "a plain wall", "armario": "a wardrobe or closet", "colgado": "kitchen wall cabinets", "bajo": "a low cabinet or sideboard",
        "cocina": "a kitchen counter with cabinets", "estanteria": "a bookshelf", "nevera": "a refrigerator", "silla": "a chair", "taburete": "a stool", "sillon": "an armchair", "sofa": "a sofa", "mesa": "a table", "escritorio": "a desk",
        "tele": "a television or monitor", "cama": "a bed", "cortina": "a curtain", "radiador": "a radiator", "espejo": "a mirror", "cuadro": "a picture on the wall", "ropa": "clothes hanging on hooks", "campana": "a kitchen range hood",
        "horno": "an oven or stove", "lavadora": "a washing machine", "ducha": "a shower", "lampara": "a lamp", "caja": "boxes and clutter"}
_M = {}


def _modelos():
    import torch
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection, CLIPModel, CLIPProcessor
    if not _M:
        dev = "cuda" if torch.cuda.is_available() else "cpu"; G = "IDEA-Research/grounding-dino-base"; n = CFG.get("clip_modelo", "openai/clip-vit-base-patch32")
        _M.update(dev=dev, gp=AutoProcessor.from_pretrained(G), gm=acelera(AutoModelForZeroShotObjectDetection.from_pretrained(G).to(dev).eval()), cp=CLIPProcessor.from_pretrained(n), cm=CLIPModel.from_pretrained(n).to(dev).eval())
    return _M


def giro(c):
    """cuartos de vuelta (antihorarios) para que la foto quede derecha"""
    u = np.asarray(c.R)[:, 2]                                                 # hacia dónde cae «arriba» en la foto (y hacia abajo)
    return (0 if u[1] < 0 else 2) if abs(u[1]) >= abs(u[0]) else (1 if u[0] > 0 else 3)


def girar_caja(b, w, h, k):
    """la caja (u0, v0, u1, v1) de una foto w × h tras np.rot90(foto, k)"""
    u0, v0, u1, v1 = b
    for _ in range(k): u0, v0, u1, v1 = v0, w - u1, v1, w - u0; w, h = h, w
    return u0, v0, u1, v1


def superficie(b, n=9):
    """puntos de las caras de la caja"""
    q = np.linspace(-0.5, 0.5, n); A = np.array(np.meshgrid(q, q, q)).reshape(3, -1).T; A = A[(np.abs(A) > 0.49).any(1)]
    x, y, z = A[:, 0] * b["sx"], A[:, 1] * b["sy"], A[:, 2] * (b["z1"] - b["z0"]) + (b["z0"] + b["z1"]) / 2; c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
    return np.c_[b["cx"] + c * x - s * y, b["cy"] + s * x + c * y, z]


def mejores(cams, b, X, n=3, sin_puntos=False):
    """las fotos donde la caja sale más entera, grande y despejada, separadas entre sí"""
    S = superficie(b); d = X - [b["cx"], b["cy"], 0]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
    m = (np.abs(d[:, 0] * c + d[:, 1] * s) < b["sx"] / 2 + 0.03) & (np.abs(-d[:, 0] * s + d[:, 1] * c) < b["sy"] / 2 + 0.03) & (X[:, 2] > b["z0"] - 0.02) & (X[:, 2] < b["z1"] + 0.02); P = X[m]
    if len(P) < 30 and not sin_puntos: return []
    if len(P) < 30 or sin_puntos: P = S                                       # cristal: no hay puntos propios; valen las caras de la caja
    P = P[np.random.default_rng(0).choice(len(P), min(600, len(P)), replace=False)]; L = []
    for i, c_ in enumerate(cams):
        R, t = np.asarray(c_.R), np.asarray(c_.t); q = S @ R.T + t; f = q[:, 2] > 0.15
        if f.mean() < 0.7: continue
        u, v = c_.fx * q[f, 0] / q[f, 2] + c_.cx, c_.fy * q[f, 1] / q[f, 2] + c_.cy; den = ((u > 0) & (u < c_.w) & (v > 0) & (v < c_.h)).mean()
        if den < 0.4: continue
        q0 = (max(0, u.min()), max(0, v.min()), min(c_.w, u.max()), min(c_.h, v.max())); ar = (q0[2] - q0[0]) * (q0[3] - q0[1]) / (c_.w * c_.h); L.append((den * f.mean() * min(ar, 0.45) ** 0.5, i, q0))
    out = []
    for no, i, q0 in sorted(L, reverse=True)[:14]:
        ok = g.visibles(cams[i], P)[0].mean(); cams[i].libre(); out.append((no * (0.2 + ok), i, q0, float(ok)))
    ele = []
    for x in sorted(out, reverse=True):
        if all(abs(x[1] - y[1]) > max(3, len(cams) // 40) for y in ele): ele.append(x)
        if len(ele) == n: break
    return ele


def mirar(t, objetos, tipos=None, n=2):
    import torch
    X = np.load(t.ruta("nube.npz"))["xyz"].astype(np.float64); cams = g.camaras(t); M = _modelos(); out = {}; tx = ". ".join(DINO) + "."; kc = list(CLIP)
    for o in objetos:
        if tipos and o["tipo"] not in tipos: continue
        V = mejores(cams, o["caja"], X, n + 1); D = {}; K = []
        if not V: out[o["id"]] = dict(visto=0.0, dino={}, clip={}); continue
        for j, (_, i, q, ok) in enumerate(V):
            c = cams[i]; k = giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k); q = girar_caja(q, c.w, c.h, k); H, W = im.shape[:2]
            def rec(p): m = p * max(q[2] - q[0], q[3] - q[1]); return [int(max(0, q[0] - m)), int(max(0, q[1] - m)), int(min(W, q[2] + m)), int(min(H, q[3] + m))]
            r = rec(0.08)
            if r[2] - r[0] < 24 or r[3] - r[1] < 24: continue
            K.append(Image.fromarray(im[r[1]:r[3], r[0]:r[2]].copy()))
            if j < n:
                r = rec(0.45); f = Image.fromarray(im[r[1]:r[3], r[0]:r[2]].copy()); b = (q[0] - r[0], q[1] - r[1], q[2] - r[0], q[3] - r[1])
                with torch.no_grad(): e = M["gp"](images=f, text=tx, return_tensors="pt").to(M["dev"]); z = M["gp"].post_process_grounded_object_detection(M["gm"](**e), e.input_ids, threshold=0.2, text_threshold=0.18, target_sizes=[f.size[::-1]])[0]
                D_ = {}
                for bx, sc, lb in zip(z["boxes"].tolist(), z["scores"].tolist(), z.get("text_labels", z.get("labels"))):
                    a = max(0, min(b[2], bx[2]) - max(b[0], bx[0])) * max(0, min(b[3], bx[3]) - max(b[1], bx[1])); un = (b[2] - b[0]) * (b[3] - b[1]) + (bx[2] - bx[0]) * (bx[3] - bx[1]) - a
                    for l in DINO:
                        if l in str(lb): D_[l] = max(D_.get(l, 0), sc * a / max(1, un))
                for l, v in D_.items(): D[l] = D.get(l, 0) + v / min(n, len(V))
        if K:
            with torch.no_grad(): pr = M["cm"](**M["cp"](text=["a photo of " + CLIP[k] for k in kc], images=K, return_tensors="pt", padding=True).to(M["dev"])).logits_per_image.softmax(-1).mean(0).cpu().numpy()
        out[o["id"]] = dict(visto=round(max(v[3] for v in V), 2), dino={k: round(float(v), 3) for k, v in D.items() if v > 0.03}, clip={k: round(float(v), 3) for k, v in zip(kc, pr) if v > 0.02} if K else {})
    return out


# ------------------------------------------------------------------ (23 dic noche) quitar lo que no es un mueble
# Con las fotos de 13 casas de ajuste se vio qué son los «armarios» inventados: puertas (abiertas y cerradas), marcos, espejos, ventanas y esquinas de pared.
# SigLIP2 (Apache 2.0) los separa mejor que CLIP (0,81 frente a 0,71 de acierto por parejas).
MUEBLE = ["a cabinet", "a wardrobe with doors", "kitchen cabinets", "wall-mounted kitchen cupboards", "a chest of drawers", "a bookcase full of things", "a sideboard", "a built-in closet"]
OTRO = {"puerta": ["an open door", "a closed interior door", "a doorway with a door frame"], "pared": ["a plain painted wall", "the corner of a wall", "a tiled wall", "a ceiling"], "espejo": ["a mirror on the wall"], "ventana": ["a window"],
        "lavabo": ["a bathroom sink"], "escalera": ["a staircase"], "cortina": ["a curtain"]}
QUITAN = ("puerta", "pared", "espejo", "ventana")                             # lo demás (lavabo sobre su mueble, barandilla delante…) no es motivo para quitar nada


def _siglip():
    import torch
    from transformers import AutoModel, AutoProcessor
    if "sm" not in _M:
        n = CFG.get("siglip_modelo", "google/siglip2-base-patch16-384"); dev = "cuda" if torch.cuda.is_available() else "cpu"; p = AutoProcessor.from_pretrained(n); tx = ["This is a photo of " + x + "." for x in MUEBLE + [y for v in OTRO.values() for y in v]]
        _M.update(sdev=dev, sm=AutoModel.from_pretrained(n).to(dev).eval(), sp=p, stx=p(text=tx, return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(dev))
    return _M


def recortes(cams, o, X, n=3, sin_puntos=False):
    """las n mejores fotos del mueble, derechas: [(ceñido, con su alrededor)]"""
    out = []
    for _, i, q, _ok in mejores(cams, o["caja"], X, n, sin_puntos):
        c = cams[i]; k = giro(c); im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), k); q = girar_caja(q, c.w, c.h, k); H, W = im.shape[:2]; m = max(q[2] - q[0], q[3] - q[1])
        r = [[int(max(0, q[0] - f * m)), int(max(0, q[1] - f * m)), int(min(W, q[2] + f * m)), int(min(H, q[3] + f * m))] for f in (0.06, 0.4)]
        if min(r[0][2] - r[0][0], r[0][3] - r[0][1]) >= 20: out.append([Image.fromarray(im[a[1]:a[3], a[0]:a[2]].copy()) for a in r])
    return out


def parece(fotos):
    """→ (probabilidad de que sea un mueble, {motivo: probabilidad}) media de todas las vistas"""
    import torch
    M = _siglip()
    with torch.no_grad(): p = M["sm"](input_ids=M["stx"], **M["sp"](images=[x for f in fotos for x in f], return_tensors="pt").to(M["sdev"])).logits_per_image.softmax(-1).mean(0).cpu().numpy()
    k = len(MUEBLE); r = {}
    for nm, v in OTRO.items(): r[nm] = float(p[k:k + len(v)].sum()); k += len(v)
    return float(p[:len(MUEBLE)].sum()), r


ES = {"mesa": (["a coffee table", "a glass table", "a dining table", "a side table", "a desk"], ["a chair", "a sofa", "a cabinet", "a door", "a plain wall", "the floor of a room", "a rug", "a bed", "a radiator", "a lamp", "a window", "a plant in a pot", "a cardboard box", "a bookcase", "a kitchen counter", "a staircase"])}


def es_un(tipo, fotos):
    """probabilidad de que lo recortado sea un mueble de ese tipo"""
    import torch
    M = _siglip(); si, no = ES[tipo]; k = "stx_" + tipo
    if k not in M: M[k] = M["sp"](text=["This is a photo of " + x + "." for x in si + no], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    with torch.no_grad(): p = M["sm"](input_ids=M[k], **M["sp"](images=[x for f in fotos for x in f], return_tensors="pt").to(M["sdev"])).logits_per_image.softmax(-1).mean(0).cpu().numpy()
    return float(p[:len(si)].sum())


def elegir(fotos, opciones):
    """cuál de las descripciones encaja mejor → (nombre, probabilidad)"""
    import torch
    M = _siglip(); ks = list(opciones); x = M["sp"](text=["This is a photo of " + opciones[k] + "." for k in ks], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    with torch.no_grad(): p = M["sm"](input_ids=x, **M["sp"](images=[y for f in fotos for y in f], return_tensors="pt").to(M["sdev"])).logits_per_image.softmax(-1).mean(0).cpu().numpy()
    return ks[int(p.argmax())], float(p.max())


def decidir(s, r, corte):
    """motivo por el que no es un mueble, o None"""
    if s >= corte: return None
    q = max(r, key=r.get); return q if q in QUITAN else None


# «sillas» que al mirarlas de cerca son un inodoro, una cama, una nevera o una puerta (63 casas: 9 inventadas fuera, ninguna buena; en las 34 no vistas la nota simulada sube 0,9)
ASIENTO = ["a chair", "an office chair", "a stool", "an armchair", "a sofa", "a high chair for babies"]; CON_SILLAS = ["a dining table", "a coffee table", "a desk", "a kitchen island", "a rug on the floor"]   # junto a una mesa la foto enseña sobre todo la mesa: no es motivo
NO_ASIENTO = {"a toilet": "inodoro", "a bed": "cama", "a refrigerator": "nevera", "a washing machine": "lavadora", "an oven": "horno", "a bathtub": "bañera", "a radiator": "radiador", "a television": "tele", "a pile of clothes": "ropa", "a cardboard box": "caja",
              "a plant in a pot": "planta", "a shelf": "estante", "a fireplace": "chimenea", "a lamp": "lámpara", "a stair railing": "barandilla"}


def es_asiento(fotos):
    """→ (probabilidad de asiento, de la mesa que tiene al lado, qué parece si no, con cuánta probabilidad)"""
    import torch
    M = _siglip(); otros = MUEBLE + [y for v in OTRO.values() for y in v] + list(NO_ASIENTO); L = ASIENTO + CON_SILLAS + otros
    if "stx_asiento" not in M: M["stx_asiento"] = M["sp"](text=["This is a photo of " + x + "." for x in L], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    with torch.no_grad(): p = M["sm"](input_ids=M["stx_asiento"], **M["sp"](images=[x for f in fotos for x in f], return_tensors="pt").to(M["sdev"])).logits_per_image.softmax(-1).mean(0).cpu().numpy()
    a, m = len(ASIENTO), len(CON_SILLAS); k = int(np.argmax(p[a + m:])); return float(p[:a].sum()), float(p[a:a + m].sum()), otros[k], float(p[a + m + k])


def hoja_de_puerta(P, alto):
    """plano vertical de una puerta abierta a partir de sus puntos → caja fina con su ángulo real, o None"""
    P = P[(P[:, 2] > 0.25) & (P[:, 2] < min(1.95, alto - 0.1))]
    if len(P) < 200: return None
    r = np.random.default_rng(0); xy = P[:, :2]; mejor = (0, None)
    for _ in range(300):
        a, b = xy[r.integers(len(xy), size=2)]; d = b - a; L = np.hypot(*d)
        if L < 0.25: continue
        n = np.array([-d[1], d[0]]) / L; m = np.abs((xy - a) @ n) < 0.025; u = (xy[m] - a) @ (d / L); an = np.percentile(u, 98) - np.percentile(u, 2)
        if 0.5 < an < 1.05 and m.sum() > mejor[0]: mejor = (int(m.sum()), m)
    if mejor[1] is None or mejor[0] < 0.35 * len(P): return None
    q = xy[mejor[1]]; c = q.mean(0); w, V = np.linalg.eigh(np.cov((q - c).T)); e = V[:, 1]; u = (q - c) @ e; u0, u1 = np.percentile(u, 1.5), np.percentile(u, 98.5); m = c + e * (u0 + u1) / 2
    return dict(cx=float(m[0]), cy=float(m[1]), sx=float(np.clip(u1 - u0, 0.6, 0.95)), sy=0.045, yaw=float(math.atan2(e[1], e[0])), z0=0.0, z1=float(np.clip(np.percentile(P[:, 2], 99.5) + 0.08, 1.95, 2.1)))


def quitar_falsos(t, objetos, X, cams, alto):
    corte = float(CFG.get("segunda_mirada", 0.12)); out = []
    if not corte: return objetos
    cs = float(CFG.get("segunda_mirada_sillas", 0.05))
    for o in objetos:
        if o["tipo"] in ("silla", "sillon") and cs:
            f = recortes(cams, o, X)
            if f:
                s, m_, q, pq = es_asiento(f); o["mirada"] = dict(asiento=round(s, 3), mesa=round(m_, 2), otro=q, p=round(pq, 2))
                if s < cs and m_ < 0.4:
                    t.log(f"segunda mirada: {o.get('nombre', o['tipo'])} quitada, parece {NO_ASIENTO.get(q, q)} ({pq:.2f}; asiento {s:.2f})")
                    if q == "a toilet" and pq > 0.6: out.append(dict(o, tipo="inodoro", era_silla=True))
                    continue
            out.append(o); continue
        if o["tipo"] not in ("armario", "mueble_bajo", "estanteria") or o.get("balda") or o.get("columna"): out.append(o); continue
        f = recortes(cams, o, X)
        if not f: out.append(o); continue
        s, r = parece(f); o["mirada"] = dict(mueble=round(s, 3), **{k: round(v, 2) for k, v in r.items() if v > 0.05}); q = decidir(s, r, corte)
        if q is None: out.append(o); continue
        t.log(f"segunda mirada: {o.get('nombre', o['tipo'])} quitado, es {q} (mueble {s:.2f}, {q} {r[q]:.2f})")
        if q == "puerta" and o["caja"]["z0"] < 1.4 and o.get("idx") is not None:
            b = hoja_de_puerta(X[np.array(o["idx"])], alto)
            if b: p = dict(o, tipo="puerta", nombre="puerta abierta", caja=b, abierta=True); out.append(p); t.log(f"  dibujada como puerta abierta: {b['sx']:.2f} × {b['z1']:.2f} m")
    return out
