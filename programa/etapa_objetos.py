# Etapa 4: separar los muebles de la nube (lo que no es pared/suelo/techo), medirlos y saber qué son (CLIP)
import math, os, json, re
import numpy as np
from PIL import Image
from scipy import ndimage
from comun import CFG, acelera
import geometria as g

ETIQUETAS = {
    "sofa": "a sofa or couch", "sillon": "an armchair", "silla": "a dining chair", "mesa": "a dining table or desk",
    "mesita": "a small coffee table or side table", "tele": "a flat screen television", "mueble_bajo": "a low TV cabinet or sideboard",
    "armario": "a tall cabinet, wardrobe or bookshelf", "estanteria": "an open shelf with objects", "cama": "a bed",
    "lampara_pie": "a floor lamp", "lampara_techo": "a ceiling pendant lamp", "planta": "a potted plant",
    "radiador": "a wall radiator", "cortina": "a curtain", "escalera": "a staircase with steps", "puerta": "a door",
    "cuadro": "a picture frame on a wall", "alfombra": "a rug on the floor", "electrodomestico": "a fridge or washing machine",
    "otro": "a household object",
}
NOMBRE_ES = {"sofa": "sofá", "sillon": "sillón", "silla": "silla", "mesa": "mesa", "mesita": "mesita", "tele": "tele",
             "mueble_bajo": "mueble bajo", "armario": "mueble alto", "estanteria": "estantería", "cama": "cama",
             "lampara_pie": "lámpara de pie", "lampara_techo": "lámpara de techo", "planta": "planta", "radiador": "radiador",
             "cortina": "cortina", "escalera": "escalera", "puerta": "puerta", "cuadro": "cuadro", "alfombra": "alfombra",
             "electrodomestico": "electrodoméstico", "otro": "objeto", "inodoro": "inodoro", "lavabo": "lavabo", "banera": "bañera"}
SANITARIOS = {"inodoro", "lavabo", "banera"}   # (23 dic) los reconocía el detector propio y se tiraban


def dos_cuerpos(P_, b, zt, minimo=0.5):
    """(25 dic) ¿el mueble sigue por encima de esa tapa, entero de lado a lado y hasta arriba? Es un aparador con su vitrina: la repisa que hace el de abajo se tomaba por la tapa y una vitrina de 1,93 m se quedaba en 0,80. (Lo que hay encima de una cómoda no la cubre entera ni pasa de medio metro:
    en 24 muebles cortados por su tapa y medidos por Apple, el corte más grande fue de 33 cm.) P_: los puntos del mueble"""
    z1 = b["z1"]; zs = np.arange(zt + 0.06, z1 - 0.03, 0.08)
    if z1 - zt < minimo or len(zs) < 4: return False
    c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); d = P_[:, :2] - [b["cx"], b["cy"]]; u = c * d[:, 0] + s * d[:, 1] if b["sx"] >= b["sy"] else -s * d[:, 0] + c * d[:, 1]; L = max(b["sx"], b["sy"]); n = max(3, int(L / 0.06)); i = np.floor((P_[:, 2] - zs[0]) / 0.08).astype(int); j = np.clip(((u + L / 2) / L * n).astype(int), 0, n - 1)
    M = np.zeros((len(zs), n), bool); ok = (i >= 0) & (i < len(zs)); M[i[ok], j[ok]] = True; return bool(M.mean() > 0.62 and M[-max(1, len(zs) // 4):].mean() > 0.5 and M.any(1).mean() > 0.9)


def tapa_real(P, b, desde=0.3, minimo=0.55):
    """Altura de la tapa de verdad de una mesa o un mueble: la superficie horizontal más alta que cubre buena parte
    de la planta. Lo que hay encima (jarrones, figuras, la bandeja, lámparas) ocupa poco y no cuenta."""
    c, s = np.cos(b["yaw"]), np.sin(b["yaw"])
    d = P[:, :2] - [b["cx"], b["cy"]]; lx = d[:, 0] * c + d[:, 1] * s; ly = -d[:, 0] * s + d[:, 1] * c
    ix = np.clip(((lx / max(b["sx"], 1e-3) + 0.5) * 12).astype(int), 0, 11); iy = np.clip(((ly / max(b["sy"], 1e-3) + 0.5) * 12).astype(int), 0, 11)
    zs = np.arange(b["z1"], b["z0"] + desde, -0.01)
    for z in zs:
        m = np.abs(P[:, 2] - z) < 0.015
        if m.sum() < 40: continue
        cubre = len(set(zip(ix[m].tolist(), iy[m].tolist()))) / 144.0
        if cubre > minimo: return float(z + 0.01), m
    return None, None


def lado_alto(P, b):
    """¿En qué borde se concentra la parte alta del mueble? 'largo', 'corto' o None"""
    if len(P) < 200: return None
    c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); d = P[:, :2] - [b["cx"], b["cy"]]
    lx = d[:, 0] * c + d[:, 1] * s; ly = -d[:, 0] * s + d[:, 1] * c
    if b["sy"] > b["sx"]: lx, ly = ly, lx            # lx a lo largo, ly a lo corto
    L, A = max(b["sx"], b["sy"]) / 2, min(b["sx"], b["sy"]) / 2
    zc = np.percentile(P[:, 2], 85); alto = P[:, 2] >= zc
    if alto.sum() < 30: return None
    en_largo = (np.abs(ly[alto]) > 0.55 * A).mean()   # pegado a un lado largo
    en_corto = (np.abs(lx[alto]) > 0.70 * L).mean()   # pegado a un lado corto
    if en_corto > 0.6 and en_corto > en_largo + 0.15: return "corto"
    if en_largo > 0.6 and en_largo > en_corto + 0.15: return "largo"
    return None


def obb_xy(P):
    """caja orientada en planta (PCA) + alturas"""
    xy = P[:, :2]; m = xy.mean(0); cov = np.cov((xy - m).T)
    w, V = np.linalg.eigh(cov); eje = V[:, 1]
    yaw = float(np.arctan2(eje[1], eje[0]))
    # ajustar a múltiplos de 90° si está casi alineado con las paredes (lo normal en una casa)
    r = (yaw + np.pi / 4) % (np.pi / 2) - np.pi / 4
    if abs(r) < np.radians(12):
        yaw -= r
    elif CFG.get("obb_area", True):
        # (11 dic, salón de Pol: la mesa cuadrada y el radiador salían girados 35–60°) con una mesa casi cuadrada o con sillas
        # pegadas, el eje principal (PCA) sale torcido: si la caja alineada con las paredes no es claramente más grande
        # (≤ 15 %), se queda alineada
        def area(y_):
            c_, s_ = np.cos(y_), np.sin(y_); L_ = (xy - m) @ np.array([[c_, s_], [-s_, c_]]).T
            d_ = np.percentile(L_, 98.5, 0) - np.percentile(L_, 1.5, 0); return d_[0] * d_[1]
        if w[1] < float(CFG.get("obb_cuadrado", 0)) * w[0] and area(yaw - r) <= 1.15 * area(yaw): yaw -= r   # (apagado: ver alinear_cajas)
    c, s = np.cos(yaw), np.sin(yaw); Rr = np.array([[c, s], [-s, c]])
    loc = (xy - m) @ Rr.T
    lo, hi = np.percentile(loc, 1.5, 0), np.percentile(loc, 98.5, 0)
    cen = m + ((lo + hi) / 2) @ Rr
    return dict(cx=float(cen[0]), cy=float(cen[1]), sx=float(hi[0] - lo[0]), sy=float(hi[1] - lo[1]), yaw=yaw,
                z0=float(max(0.0, np.percentile(P[:, 2], 1))), z1=float(np.percentile(P[:, 2], 99.5)))


PROMPT = {"sofa": "sofa", "sillon": "armchair", "silla": "chair", "mesa": "table", "tele": "tv",
          "mueble_bajo": "cabinet", "armario": "tall cabinet", "estanteria": "shelf", "cama": "bed", "lampara_pie": "floor lamp",
          "lampara_techo": "ceiling lamp", "planta": "potted plant", "radiador": "radiator", "cortina": "curtain",
          "escalera": "staircase", "alfombra": "rug", "electrodomestico": "refrigerator",
          # cosas que NO son muebles: se buscan para quitarlas (sus puntos no cuentan para ningún mueble)
          "estorbo_gato": "cat", "estorbo_perro": "dog", "estorbo_rascador": "cat tree", "estorbo_cama": "pet bed",
          "estorbo_juguete": "toy", "estorbo_peluche": "stuffed animal", "estorbo_caja": "cardboard box", "estorbo_bolsa": "bag",
          "estorbo_ropa": "clothes", "estorbo_persona": "person", "estorbo_cesto": "laundry basket"}
ESTORBO = lambda t: t.startswith("estorbo")
# GroundingDINO con ~30 cosas en un solo texto se lía: no devolvía NUNCA «tv» ni «cabinet» y juntaba frases («armchair chair»).
# Se pregunta en varias pasadas cortas; «armchair» va separada de «chair» para que no se mezclen (banco de casas, ronda 8).
PASADAS = [["sofa", "silla", "mesa", "cama", "tele"],
           ["sillon", "mueble_bajo", "armario", "estanteria", "electrodomestico", "escalera"],
           ["cortina", "lampara_techo", "lampara_pie", "radiador", "alfombra", "planta"],
           [k for k in PROMPT if ESTORBO(k)]]


ETIQ_CRUDAS = {}   # lo que devuelve GroundingDINO tal cual (diagnóstico)


def lo_que_usa_gdino():
    """(24 dic) los tipos de GroundingDINO que se van a usar (los muebles salen del detector propio), o None si son todos: lo demás no se mira, que es tiempo tirado"""
    q = set(CFG.get("gdino_tipos") or [])
    if q and CFG.get("gdino_armario_lampara"): q.add("armario")
    return q if q and CFG.get("gdino_solo_lo_util", True) else None


def detectar(fotos, umbral=0.32):
    """GroundingDINO (cajas por nombre) + SAM (máscara exacta) en cada foto elegida -> lista de (foto, tipo, máscara, puntuación)"""
    import torch
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection, SamModel, SamProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    gp = AutoProcessor.from_pretrained("IDEA-Research/grounding-dino-base")
    gm = acelera(AutoModelForZeroShotObjectDetection.from_pretrained("IDEA-Research/grounding-dino-base").to(dev).eval())
    sp = SamProcessor.from_pretrained("facebook/sam-vit-base"); sm = acelera(SamModel.from_pretrained("facebook/sam-vit-base").to(dev).eval())
    if CFG.get("gdino_lado"): gp.image_processor.size = dict(shortest_edge=int(CFG["gdino_lado"]), longest_edge=int(CFG["gdino_lado"] * 1.667))   # sin gráfica: fotos más pequeñas
    out = []; util = lo_que_usa_gdino()
    for ruta in fotos:
        im = Image.open(ruta).convert("RGB"); im.thumbnail((1024, 1024))
        cajas, tipos, notas = [], [], []
        det = []
        for claves in [p for p in PASADAS if util is None or util & set(p)]:
            texto = ". ".join(PROMPT[k] for k in claves) + "."
            with torch.no_grad():
                ent = gp(images=im, text=texto, return_tensors="pt").to(dev)
                res = gm(**ent)
                r = gp.post_process_grounded_object_detection(res, ent.input_ids, threshold=umbral, text_threshold=0.25, target_sizes=[im.size[::-1]])[0]
            etiquetas = r.get("text_labels", r.get("labels"))
            det += [(bx, lb, sc_, claves) for bx, lb, sc_ in zip(r["boxes"].tolist(), etiquetas, r["scores"].tolist())]
        for bx, lb, sc_, claves in det:
            lb = str(lb).strip().lower(); tipo = None; ETIQ_CRUDAS[lb] = ETIQ_CRUDAS.get(lb, 0) + 1
            for k in claves:   # la etiqueta más larga que coincida ("tall cabinet" antes que "cabinet")
                if PROMPT[k] in lb and (tipo is None or len(PROMPT[k]) > len(PROMPT[tipo])): tipo = k
            if tipo is None or util is not None and tipo not in util: continue
            w_, h_ = bx[2] - bx[0], bx[3] - bx[1]
            if w_ * h_ > 0.85 * im.size[0] * im.size[1]: continue   # cajas que cogen toda la foto: no sirven
            cajas.append(bx); tipos.append(tipo); notas.append(sc_)
        if not cajas: continue
        with torch.no_grad():
            si = sp(im, input_boxes=[cajas], return_tensors="pt").to(dev)
            so = sm(**si, multimask_output=False)
            ms = sp.image_processor.post_process_masks(so.pred_masks.cpu(), si["original_sizes"].cpu(), si["reshaped_input_sizes"].cpu())[0][:, 0].numpy()
        for m, tp, sc_ in zip(ms, tipos, notas):
            out.append((ruta, tp, m, sc_, im.size))
    return out


def cams_dir(cams): return cams[0].dir_fotos if cams else ""


def _grupos(t, cache, firma, elegidas, P, fn):
    """detecciones de un detector -> grupos de puntos 3D (con caché en disco: ver las fotos es lo caro)"""
    import pickle
    util = lo_que_usa_gdino() if fn is detectar else None; vale = lambda d: d.get("solo") is None or util is not None and util <= set(d["solo"])      # lo guardado mirando solo unos tipos no sirve si ahora hacen falta más
    if os.path.exists(cache):
        d_ = pickle.load(open(cache, "rb"))
        if isinstance(d_, dict) and d_.get("firma") == firma and vale(d_): return d_["grupos"]
    if CFG.get("cache_por_habitacion"):   # al probar otras paredes, una caché por habitación (sin pisar la anterior)
        import hashlib
        cache = cache[:-4] + "_" + hashlib.md5(firma.encode()).hexdigest()[:8] + ".pkl"
        if os.path.exists(cache):
            d_ = pickle.load(open(cache, "rb"))
            if vale(d_): return d_["grupos"]
    if CFG.get("sin_detectar"): raise RuntimeError("sin caché de detecciones " + os.path.basename(cache))
    t.mensaje(f"Buscando muebles en {len(elegidas)} fotos…")
    # (23 dic) lo caro es mirar las fotos: las máscaras se guardan aparte y no dependen de las paredes (al cambiar una pared solo se repite el reparto de puntos)
    import hashlib
    fotos_ = [os.path.join(c.dir_fotos, c.nombre) for c in elegidas]; fm = hashlib.md5("|".join([c.nombre for c in elegidas] + [fn.__name__, str(CFG.get("modelo_propio", "")), str(CFG.get("umbral_propio", "")), str(CFG.get("gdino_lado", "")), str(PROMPT), str(DE_APPLE)]).encode()).hexdigest()[:8]
    rm = t.ruta(f"mascaras_{fm}.pkl")
    if util is not None and not os.path.exists(rm): rm = t.ruta(f"mascaras_{fm}_{hashlib.md5('|'.join(sorted(util)).encode()).hexdigest()[:6]}.pkl")
    if os.path.exists(rm): dets = [(os.path.join(cams_dir(elegidas), n), tp, np.unpackbits(m, count=s_[0] * s_[1]).reshape(s_).astype(bool), q, z) for n, tp, m, s_, q, z in pickle.load(open(rm, "rb"))]
    else:
        dets = fn(fotos_); pickle.dump([(os.path.relpath(r, cams_dir(elegidas)), tp, np.packbits(m), m.shape, q, z) for r, tp, m, q, z in dets], open(rm, "wb"))
    porfoto = {}
    for d in dets: porfoto.setdefault(os.path.normpath(d[0]), []).append(d)
    # cada detección -> conjunto de puntos 3D que caen dentro de su máscara y se ven en esa foto
    grupos = []
    for c in elegidas:
        L = porfoto.get(os.path.normpath(os.path.join(c.dir_fotos, c.nombre)))
        if not L: continue
        ok, u, v, z = g.visibles(c, P)
        for ruta, tipo, mask, sc_, (w_, h_) in L:
            iu = np.clip((u * w_ / c.w).astype(int), 0, w_ - 1); iv = np.clip((v * h_ / c.h).astype(int), 0, h_ - 1)
            dentro = ok & mask[iv, iu]
            idx = np.where(dentro)[0]
            if len(idx) < 150: continue
            # quedarse con lo más cercano (lo de detrás de la máscara es otra cosa)
            zz = z[idx]; lim = np.percentile(zz, 15) * 1.35 + 0.15 / c.d.get("escala", 1)
            idx = idx[zz < lim]
            if len(idx) >= 150: grupos.append(dict(tipo=tipo, idx=set(idx.tolist()), nota=sc_, foto=c.nombre))
        c.libre()
    pickle.dump(dict(firma=firma, grupos=grupos, solo=None if util is None else sorted(util)), open(cache, "wb"))
    return grupos


_MODELOS = {}


def cache_propio(t):
    """una caché por modelo (así se pueden comparar modelos sin volver a detectar): detecciones_propio_<modelo>.pkl"""
    nom = os.path.splitext(os.path.basename(str(CFG.get("modelo_propio", ""))))[0]
    return t.ruta(f"detecciones_propio_{nom}.pkl")


def detectar_owl(fotos, umbral=None):
    """OWLv2 (Google, licencia Apache 2.0) + SAM: igual que detectar() pero con otro detector. Todas las preguntas en una
    sola pasada (OWLv2 puntúa cada texto por separado, no se lía como GroundingDINO). Sus puntuaciones son más bajas:
    se pasan a la escala de GroundingDINO (umbral → 0,32) para que el resto de reglas sirvan igual."""
    import torch
    from transformers import Owlv2Processor, Owlv2ForObjectDetection, SamModel, SamProcessor
    u = float(umbral if umbral is not None else CFG.get("umbral_owl", 0.2))
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if "owl" not in _MODELOS:   # cargar una vez por proceso (el banco pasa muchas casas seguidas)
        _MODELOS["owl"] = (Owlv2Processor.from_pretrained("google/owlv2-base-patch16-ensemble"),
                           Owlv2ForObjectDetection.from_pretrained("google/owlv2-base-patch16-ensemble").to(dev).eval(),
                           SamProcessor.from_pretrained("facebook/sam-vit-base"), acelera(SamModel.from_pretrained("facebook/sam-vit-base").to(dev).eval()))
    op, om, sp, sm = _MODELOS["owl"]
    claves = list(PROMPT); textos = [["a photo of a " + PROMPT[k] for k in claves]]
    out = []
    for ruta in fotos:
        im = Image.open(ruta).convert("RGB"); im.thumbnail((1024, 1024))
        with torch.no_grad():
            ent = op(text=textos, images=im, return_tensors="pt").to(dev)
            res = om(**ent)
            lado = max(im.size)   # OWLv2 rellena la foto hasta un cuadrado: las cajas van en ese cuadrado
            pp = getattr(op, "post_process_object_detection", None) or getattr(op, "post_process_grounded_object_detection", None) \
                or op.image_processor.post_process_object_detection   # (el nombre cambia según la versión de transformers)
            r = pp(res, threshold=u, target_sizes=torch.tensor([[lado, lado]]))[0]
        cajas, tipos, notas = [], [], []
        for bx, lb, sc_ in zip(r["boxes"].tolist(), r["labels"].tolist(), r["scores"].tolist()):
            tipo = claves[int(lb)]; ETIQ_CRUDAS["owl:" + PROMPT[tipo]] = ETIQ_CRUDAS.get("owl:" + PROMPT[tipo], 0) + 1
            bx = [max(0, bx[0]), max(0, bx[1]), min(im.size[0], bx[2]), min(im.size[1], bx[3])]
            if bx[2] - bx[0] < 4 or bx[3] - bx[1] < 4: continue
            if (bx[2] - bx[0]) * (bx[3] - bx[1]) > 0.85 * im.size[0] * im.size[1]: continue
            cajas.append(bx); tipos.append(tipo); notas.append(min(0.95, 0.32 + (sc_ - u) * 1.2))
        if not cajas: continue
        with torch.no_grad():
            si = sp(im, input_boxes=[cajas], return_tensors="pt").to(dev)
            so = sm(**si, multimask_output=False)
            ms = sp.image_processor.post_process_masks(so.pred_masks.cpu(), si["original_sizes"].cpu(), si["reshaped_input_sizes"].cpu())[0][:, 0].numpy()
        for m, tp, sc_ in zip(ms, tipos, notas):
            out.append((ruta, tp, m, sc_, im.size))
    return out


DE_APPLE = {"cabinet": "mueble_bajo", "refrigerator": "electrodomestico", "shelf": "estanteria", "stove": "electrodomestico",
            "bed": "cama", "washer": "electrodomestico", "oven": "electrodomestico", "dishwasher": "electrodomestico",
            "stool": "silla", "chair": "silla", "table": "mesa", "tv_monitor": "tele", "sofa": "sofa",
            "toilet": "inodoro", "sink": "lavabo", "bathtub": "banera"}   # «cabinet» alto → armario (reglas de altura)
CLASES_APPLE = ["cabinet", "refrigerator", "shelf", "stove", "bed", "sink", "washer", "toilet", "bathtub", "oven",
                "dishwasher", "fireplace", "stool", "chair", "table", "tv_monitor", "sofa"]   # mismo orden que banco/entreno/preparar.py


def detectar_rtdetr(fotos, u):
    """detector propio GRANDE: RT-DETRv2 (Apache 2.0) entrenado con casas de Apple (banco/entreno/entrenar_rtdetr.py) + SAM"""
    import torch
    from transformers import SamModel, SamProcessor, RTDetrImageProcessor, RTDetrV2ForObjectDetection
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if "rtdetr" not in _MODELOS:
        ruta = CFG["modelo_propio"]
        _MODELOS["rtdetr"] = (RTDetrImageProcessor.from_pretrained(ruta), RTDetrV2ForObjectDetection.from_pretrained(ruta).to(dev).eval(),
                              SamProcessor.from_pretrained("facebook/sam-vit-base"), acelera(SamModel.from_pretrained("facebook/sam-vit-base").to(dev).eval()))
    pr, m, sp, sm = _MODELOS["rtdetr"]
    out = []
    for ruta in fotos:
        im = Image.open(ruta).convert("RGB"); im.thumbnail((1024, 1024))
        with torch.no_grad():
            r = pr.post_process_object_detection(m(**pr(images=im, return_tensors="pt").to(dev)), threshold=u,
                                                 target_sizes=torch.tensor([[im.size[1], im.size[0]]]))[0]
        import torchvision   # la misma caja con dos etiquetas: se queda la más segura
        keep = torchvision.ops.nms(r["boxes"].float(), r["scores"].float(), float(CFG.get("propio_nms", 0.7))).tolist()
        r = {k: v[keep] for k, v in r.items()}
        cajas, tipos, notas = [], [], []
        for bx, lb, sc_ in zip(r["boxes"].tolist(), r["labels"].tolist(), r["scores"].tolist()):
            tipo = DE_APPLE.get(CLASES_APPLE[int(lb)])
            if tipo is None: continue
            bx = [max(0, bx[0]), max(0, bx[1]), min(im.size[0], bx[2]), min(im.size[1], bx[3])]
            if bx[2] - bx[0] < 4 or bx[3] - bx[1] < 4: continue
            cajas.append(bx); tipos.append(tipo); notas.append(min(0.95, 0.32 + (sc_ - u) * 0.8))
        if not cajas: continue
        with torch.no_grad():
            si = sp(im, input_boxes=[cajas], return_tensors="pt").to(dev)
            so = sm(**si, multimask_output=False)
            ms = sp.image_processor.post_process_masks(so.pred_masks.cpu(), si["original_sizes"].cpu(), si["reshaped_input_sizes"].cpu())[0][:, 0].numpy()
        for mk, tp, sc_ in zip(ms, tipos, notas):
            out.append((ruta, tp, mk, sc_, im.size))
    return out


def detectar_propio(fotos, umbral=None):
    """detector PROPIO (Faster R-CNN entrenado con casas de Apple, banco/entreno/entrenar.py) + SAM"""
    import torch
    from transformers import SamModel, SamProcessor
    from torchvision.models.detection import fasterrcnn_resnet50_fpn_v2
    from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
    import torchvision.transforms.functional as TF
    u = float(umbral if umbral is not None else CFG.get("umbral_propio", 0.4))
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if os.path.isdir(str(CFG.get("modelo_propio", ""))):   # carpeta = RT-DETRv2 (entrenar_rtdetr.py), el modelo grande
        return detectar_rtdetr(fotos, u)
    if "propio" not in _MODELOS:
        m = fasterrcnn_resnet50_fpn_v2(weights=None, weights_backbone=None, min_size=480, max_size=640)
        m.roi_heads.box_predictor = FastRCNNPredictor(m.roi_heads.box_predictor.cls_score.in_features, len(CLASES_APPLE) + 1)
        m.load_state_dict(torch.load(CFG["modelo_propio"], map_location="cpu")); m.to(dev).eval()
        _MODELOS["propio"] = (m, SamProcessor.from_pretrained("facebook/sam-vit-base"), acelera(SamModel.from_pretrained("facebook/sam-vit-base").to(dev).eval()))
    m, sp, sm = _MODELOS["propio"]
    out = []
    for ruta in fotos:
        im = Image.open(ruta).convert("RGB"); im.thumbnail((1024, 1024))
        with torch.no_grad(): r = m([TF.to_tensor(im).to(dev)])[0]
        # un mismo mueble sale a veces con dos etiquetas (cama y sofá, mesa y silla): Faster R-CNN solo quita cajas repetidas
        # de la MISMA clase. Aquí se quita también entre clases: de dos cajas casi iguales se queda la más segura.
        import torchvision
        keep = torchvision.ops.nms(r["boxes"], r["scores"], float(CFG.get("propio_nms", 0.7))).tolist()
        r = {k: v[keep] for k, v in r.items()}
        cajas, tipos, notas = [], [], []
        for bx, lb, sc_ in zip(r["boxes"].tolist(), r["labels"].tolist(), r["scores"].tolist()):
            if sc_ < u: continue
            tipo = DE_APPLE.get(CLASES_APPLE[int(lb) - 1])
            if tipo is None: continue
            ETIQ_CRUDAS["propio:" + tipo] = ETIQ_CRUDAS.get("propio:" + tipo, 0) + 1
            cajas.append(bx); tipos.append(tipo); notas.append(min(0.95, 0.32 + (sc_ - u) * 0.8))
        if not cajas: continue
        with torch.no_grad():
            si = sp(im, input_boxes=[cajas], return_tensors="pt").to(dev)
            so = sm(**si, multimask_output=False)
            ms = sp.image_processor.post_process_masks(so.pred_masks.cpu(), si["original_sizes"].cpu(), si["reshaped_input_sizes"].cpu())[0][:, 0].numpy()
        for mk, tp, sc_ in zip(ms, tipos, notas):
            out.append((ruta, tp, mk, sc_, im.size))
    return out


_QUITADOS = []


def no_puede_ser_escalera(b):
    """una escalera arranca del suelo, y ocupa y sube algo"""
    return b["z0"] > 0.55 or max(b["sx"], b["sy"]) < 0.55 or b["z1"] - b["z0"] < 0.35


def ejecutar(t):
    _QUITADOS.clear()
    try:                                                                      # (25 dic) los muebles se buscan en las fotos tal como salieron
        import luz
        luz.quitar(t)
    except Exception as e_: t.log(f"luz: {e_}")
    med = t.leer("medidas.json"); cj = np.load(t.ruta("nube.npz"))
    X, C = cj["xyz"].astype(np.float64), cj["rgb"]
    cj_ = med["caja"]; H = med["alto"]
    # margen con las paredes (lo que está más pegado es pared)
    M_ = float(CFG.get("margen_pared", 0.05))   # probado 2,5 cm en la ronda 5: no salieron teles y bajaron 2 casas → se vuelve a 5 cm
    m = ((X[:, 0] > cj_["x0"] + M_) & (X[:, 0] < cj_["x1"] - M_) & (X[:, 1] > cj_["y0"] + M_) & (X[:, 1] < cj_["y1"] - M_)
         & (X[:, 2] > 0.04) & (X[:, 2] < H - 0.04))
    cand = np.where(m)[0]
    rng = np.random.default_rng(0)
    sub = cand[rng.choice(len(cand), min(len(cand), 500000), replace=False)]   # puntos para votar
    P = X[sub]
    cams = g.camaras(t)
    # fotos para detectar: repartidas entre todos los vídeos
    step = max(1, len(cams) // int(CFG.get("fotos_deteccion", 70)))
    elegidas = cams[::step]
    import pickle
    cache = t.ruta("detecciones.pkl")
    firma = "|".join(f"{k}={v}" for k, v in PROMPT.items()) + f"|margen={M_}|pasadas={PASADAS}"   # los índices dependen de los puntos candidatos
    # (ronda PC 2) y de la habitación: si cambian las paredes cambian los puntos candidatos (dormitorio 42899139: «index out of bounds»)
    firma += "|con_foto"
    firma += "|caja=" + ",".join(f"{cj_[k]:.3f}" for k in ("x0", "x1", "y0", "y1")) + f"|n={len(cand)}"
    # (9 dic) detector: «gdino» (GroundingDINO, el de siempre), «owlv2» (OWLv2 de Google, Apache 2.0) o «ambos» (se suman
    # las detecciones de los dos; un mueble que ven los dos sale con más votos). Cada uno guarda su caché aparte.
    # (10 dic) por defecto: el detector PROPIO (entrenado con 1.134 casas de Apple) para los muebles que conoce, muy seguro
    # (umbral_propio_nota 0,56), y GroundingDINO solo para lo que el propio no conoce (lámparas, cortinas, plantas, estorbos…).
    # Banco de 40 casas en GitHub: casas NUEVAS 41,1 → 52,2 (solo propio: 53,9). Sin modelo en el equipo: GroundingDINO como antes.
    hay_propio = bool(CFG.get("modelo_propio")) and os.path.exists(str(CFG.get("modelo_propio")))
    det_ = CFG.get("detector", "gdino+propio" if hay_propio else "gdino"); grupos = []
    if "propio" in det_ and "gdino" in det_ and "gdino_tipos" not in CFG:
        CFG["gdino_tipos"] = [k for k in PROMPT if k not in set(DE_APPLE.values()) | {"armario"}]   # lo que no sale del propio
    if "propio" in det_ and not os.path.isdir(str(CFG.get("modelo_propio", ""))): CFG.setdefault("umbral_propio_nota", 0.68)   # 0,56 → 0,62 (GitHub) → 0,68 (PC, modelo v2: 39 casas 57,8 → 58,4)
    if "propio" in det_ and os.path.isdir(str(CFG.get("modelo_propio", ""))):   # RT-DETRv2 (más prudente: umbrales más bajos)
        CFG.setdefault("umbral_propio", 0.15); CFG["umbral_propio_nota"] = CFG.get("umbral_propio_nota_rt", 0.48)
        # (13 dic) sillas: 4 fotos en vez de 3. 39 casas en GitHub: 60,86 → 61,16 (suben 4, bajan 2; una 4 puntos)
        CFG.setdefault("min_det_tipo", {"silla": 4})
    if "propio" in det_:   # (10 dic, PC 39 casas) pedir 3 fotos por mueble y voto 0,2: entreno 52,0→54,3 · prueba 51,6→57,2
        CFG.setdefault("min_detecciones", 3); CFG.setdefault("voto_frac", 0.2)
        # (11 dic, salón de Pol) tope de 4 votos por punto (el sofá en L salía de 1,0 × 0,9 m → 2,3 × 1,1) y lámpara de pie desde
        # los armarios de GroundingDINO (no salía); en el banco de 40 casas, igual (58,8 → 58,8)
        CFG.setdefault("voto_max", 4); CFG.setdefault("gdino_armario_lampara", True)
    det_ = {"ambos": "gdino+owlv2"}.get(det_, det_); usar = set(det_.split("+"))   # p. ej. «gdino+propio»
    if "gdino" in usar:
        gt_ = list(CFG.get("gdino_tipos") or [])
        if gt_ and CFG.get("gdino_armario_lampara") and "armario" not in gt_: gt_.append("armario")   # ver más abajo
        grupos += [dict(g_, fuente="gdino") for g_ in _grupos(t, cache, firma, elegidas, P, detectar)
                   if not gt_ or g_["tipo"] in gt_]
    if "propio" in usar:   # detector entrenado con miles de casas de Apple (banco/entreno); solo los tipos que conoce
        grupos += [g_ for g_ in _grupos(t, cache_propio(t), firma + "|propio+bano|" + str(CFG.get("modelo_propio", "")), elegidas, P, detectar_propio)
                   if g_["nota"] >= float(CFG.get("umbral_propio_nota", 0.0))]
    if "owlv2" in usar:
        u_ = float(CFG.get("umbral_owl_nota", 0.0))   # OWLv2 ve mucho más (y más basura): se le puede exigir más nota
        grupos += [g_ for g_ in _grupos(t, t.ruta("detecciones_owl.pkl"), firma + "|owl", elegidas, P, detectar_owl) if g_["nota"] >= u_
                   and (not CFG.get("owl_tipos") or g_["tipo"] in CFG["owl_tipos"])]   # OWLv2 solo para los tipos en que ayuda
    if CFG.get("grupos_extra"): grupos += CFG["grupos_extra"](t, elegidas, P)   # (banco) detector perfecto
    t.log(f"detecciones con puntos: {len(grupos)}")
    if CFG.get("solo_detectar"): return grupos   # (afinador) solo llenar la caché de detecciones, sin tocar objetos.json
    # (9 dic, afinador) umbrales que el afinador automático (banco/afinar.py) puede mover; por defecto, los de siempre
    U_SOL, N_MIN = float(CFG.get("union_solape", 0.3)), int(CFG.get("min_detecciones", 2))
    F_VOTO, P_MIN = float(CFG.get("voto_frac", 0.3)), int(CFG.get("min_puntos", 400))   # afinador 9 dic: 150 → 400 (también sube en las 24 casas de prueba)
    NOTA_MIN = float(CFG.get("nota_min_grupo", 0.0))
    grupos = [g_ for g_ in grupos if g_["nota"] >= NOTA_MIN]
    # unir detecciones del mismo mueble vistas desde fotos distintas
    inst = []
    for gr in sorted(grupos, key=lambda x: -len(x["idx"])):
        mejor, solape = None, 0
        for ins in inst:
            if ins["tipo"] != gr["tipo"] and not ({ins["tipo"], gr["tipo"]} <= {"mueble_bajo", "armario", "estanteria"}) \
                    and not (ESTORBO(ins["tipo"]) and ESTORBO(gr["tipo"])): continue
            if CFG.get("gdino_armario_lampara") and gr.get("fuente") == "gdino" and gr["tipo"] in ("armario", "estanteria") \
                    and ins["fuentes"] != {"gdino"}: continue   # sus armarios van aparte (solo para buscar la lámpara)
            if CFG.get("gdino_armario_lampara") and ins["fuentes"] == {"gdino"} and ins["tipo"] in ("armario", "estanteria") \
                    and gr.get("fuente") != "gdino": continue
            inter = len(gr["idx"] & ins["union"])
            s_ = inter / min(len(gr["idx"]), len(ins["union"]))
            if s_ > solape: mejor, solape = ins, s_
        if mejor is not None and solape > U_SOL:
            for i in gr["idx"]: mejor["votos"][i] = mejor["votos"].get(i, 0) + 1
            mejor["union"] |= gr["idx"]; mejor["n"] += 1; mejor["fuentes"].add(gr.get("fuente", "propio")); mejor["tipos"][gr["tipo"]] = mejor["tipos"].get(gr["tipo"], 0) + gr["nota"]
        else:
            inst.append(dict(tipo=gr["tipo"], union=set(gr["idx"]), votos={i: 1 for i in gr["idx"]}, n=1, tipos={gr["tipo"]: gr["nota"]},
                             fuentes={gr.get("fuente", "propio")}))
    objetos = []
    usados = np.zeros(len(P), bool)
    # primero los estorbos (gato, cosas de mascota, trastos…): sus puntos quedan fuera de todo
    quitados = 0; basura = []
    # (si la "cosa" está encima de un mueble —el gato o una manta en el sofá— no se quita: el mueble manda)
    de_mueble = set()
    for ins in inst:
        if not ESTORBO(ins["tipo"]) and ins["n"] >= 3 and not (CFG.get("gdino_armario_lampara") and ins["fuentes"] == {"gdino"}
                                                               and ins["tipo"] in ("armario", "estanteria")): de_mueble |= ins["union"]
    for ins in inst:
        if not ESTORBO(ins["tipo"]) or ins["n"] < 2: continue
        idx = np.array([i for i, v in ins["votos"].items() if v >= max(1, int(round(ins["n"] * 0.3))) and i not in de_mueble], int)
        if len(idx) < 100: continue
        usados[idx] = True; quitados += 1; basura.append(sub[idx])
    if quitados: t.log(f"cosas que no son muebles quitadas: {quitados}")
    solo_gd = lambda x: CFG.get("gdino_armario_lampara") and x["tipo"] in ("armario", "estanteria") and x.get("fuentes") in ({"gdino"}, ["gdino"])
    for ins in sorted(inst, key=lambda x: -x["n"]):
        if ESTORBO(ins["tipo"]) or solo_gd(ins) or ins["tipo"] in SANITARIOS: continue   # (los del baño, al final: no quitan puntos a los muebles) los armarios que solo ve GroundingDINO: solo para la lámpara (abajo)
        # (10 dic) mínimo de fotos por TIPO: las sillas y mesas se tapan unas a otras y salen en menos fotos que un armario
        if ins["n"] < int((CFG.get("min_det_tipo") or {}).get(ins["tipo"], N_MIN)): continue
        # (11 dic, salón de Pol) voto por TIPO: un sofá en L grande sale a trozos en cada foto, así que cada punto tiene pocos
        # votos; con el voto general (0,2) se quedaba solo la parte más vista (1,0 × 0,9 m en vez de 2,6 × 1,5)
        minv = max(1, int(round(ins["n"] * float((CFG.get("voto_tipo") or {}).get(ins["tipo"], F_VOTO)))))
        if CFG.get("voto_max"): minv = min(minv, int(CFG["voto_max"]))   # con muchas fotos, no exigir más de N votos por punto
        idx = np.array([i for i, v in ins["votos"].items() if v >= minv], int)
        idx = idx[~usados[idx]]
        if len(idx) < P_MIN: continue
        # quitar trozos sueltos: componente principal en vóxeles de 4 cm
        Q = P[idx]; ij = np.floor((Q - Q.min(0)) / 0.04).astype(int)
        occ = np.zeros(ij.max(0) + 1, bool); occ[tuple(ij.T)] = True
        lab, n = ndimage.label(occ, np.ones((3, 3, 3)))
        if n > 1:
            tam = ndimage.sum(occ, lab, range(1, n + 1)); keep = np.argmax(tam) + 1
            idx = idx[lab[tuple(ij.T)] == keep]; Q = P[idx]
        usados[idx] = True
        b = obb_xy(Q)
        if max(b["sx"], b["sy"]) < 0.1: continue
        tipo = max(ins["tipos"], key=ins["tipos"].get)
        objetos.append(dict(id=len(objetos), tipo=tipo, nombre=NOMBRE_ES[tipo], fuentes=sorted(ins["fuentes"]), confianza=round(ins["tipos"][tipo] / ins["n"], 2), detecciones=ins["n"],
                            votos_tipo={k_: round(v_, 2) for k_, v_ in ins["tipos"].items()},
                            puntos=int(len(idx)), caja=b, color=[int(v) for v in np.median(C[sub[idx]], 0)], idx=sub[idx].tolist()))
    # completar cada mueble: crecer por los vóxeles ocupados vecinos (sin invadir otros muebles)
    objetos = crecer_y_unir(objetos, X, C, cand, sub, med, np.concatenate(basura) if basura else None)
    objetos = quitar_ruido(t, objetos)
    if CFG.get("sillas_dobles", True): objetos = sillas_dobles(t, objetos, X, grupos, sub)
    objetos = visto_y_no_detectado(t, objetos, X, elegidas)
    t.mensaje(f"Encontrados {len(objetos)} muebles: " + ", ".join(o["nombre"] for o in objetos))
    # (11 dic, salón de Pol) la lámpara de pie solo la encuentra GroundingDINO… llamándola «armario» (luego la regla de la
    # columna la separa). Con «gdino_armario_lampara» se dejan entrar sus armarios, pero los que solo vio él y no han acabado
    # siendo lámpara se quitan (en el banco, sus armarios bajaban la nota 2 puntos).
    objetos = alinear_cajas(objetos, X)
    if CFG.get("ajustar_mesas", True): ajustar_mesas(t, objetos, X, cj["n"] if "n" in cj.files else None)
    if CFG.get("escalera_peldanos", True) and "n" in cj.files: escalera_por_peldanos(t, objetos, X, cj["n"], med)
    objetos[:] = [o for o in objetos if not o.get("_de_aire")]
    if CFG.get("ajustar_tapas", False) and "n" in cj.files: ajustar_tapas(t, objetos, X, cj["n"])
    if CFG.get("ajustar_radiadores", True): objetos = ajustar_radiadores(t, objetos, X, med, cj["n"] if "n" in cj.files else None)
    if CFG.get("gdino_armario_lampara"):
        objetos = objetos + lamparas_de_gdino(t, [i_ for i_ in inst if solo_gd(i_)], objetos, P, sub, X, F_VOTO)
        for k, o in enumerate(objetos): o["id"] = k
    if CFG.get("columnas", True) and "n" in cj.files:
        objetos = objetos + columnas_por_geometria(t, objetos, X, cj["n"], med, C)
        for k, o in enumerate(objetos): o["id"] = k
    if CFG.get("aire_acondicionado", True) and "n" in cj.files:
        objetos = objetos + aires_por_geometria(t, objetos, X, cj["n"], med, C)
        for k, o in enumerate(objetos): o["id"] = k
    if CFG.get("baldas_geometria", True) and "n" in cj.files:
        objetos = objetos + baldas_por_geometria(t, objetos, X, cj["n"], med, C)
        for k, o in enumerate(objetos): o["id"] = k
    if CFG.get("patas_geometria", True): patas_por_geometria(t, objetos, X, C)   # solo el dibujo (la caja no cambia)
    nombres_unicos(objetos)
    if CFG.get("recortes", True): vistas_y_recortes(t, objetos, X)   # el afinador no los necesita (solo cajas)
    objetos = poco_visto(t, objetos, len(elegidas) / max(1, len(cams)))
    if CFG.get("armario_fondo_min", 0):   # «armarios» casi planos: suelen ser una puerta, una cortina o la pared
        objetos = [o for o in objetos if not (o["tipo"] == "armario" and min(o["caja"]["sx"], o["caja"]["sy"]) < CFG["armario_fondo_min"])]
    objetos = filtrar_sobrantes(objetos)
    if CFG.get("segunda_mirada", 0.12):                                      # (23 dic noche) puertas, espejos y esquinas que el detector llama «armario»
        try:
            import verificador
            objetos = verificador.quitar_falsos(t, objetos, X, cams, med["alto"])
        except Exception as e_: t.log(f"segunda mirada sin hacer: {e_}")      # (sin internet la primera vez no se puede bajar el modelo)
    if any(o.get("era_silla") for o in objetos):                             # la «silla» que era un inodoro: se dibuja como inodoro si el detector no lo da ya por su cuenta
        ino_ = [o for o in objetos if o.get("era_silla")]; objetos = [o for o in objetos if not o.get("era_silla")]
    else: ino_ = []
    if CFG.get("sanitarios", True): objetos = sanitarios(t, [i_ for i_ in inst if i_["tipo"] in SANITARIOS], objetos, sub, X, C, med, F_VOTO, cams)
    for o in ino_:
        b_ = medida_sanitario("inodoro", o["caja"], med["caja"]); o.pop("era_silla")
        if b_ is None or not CFG.get("sanitarios", True) or any(q["tipo"] == "inodoro" and np.hypot(q["caja"]["cx"] - b_["cx"], q["caja"]["cy"] - b_["cy"]) < 0.8 for q in objetos): continue
        mi_ = rumbo_inodoro(X[np.array(o["idx"], int)]) if o.get("idx") is not None and len(o["idx"]) else None; o.update(caja=b_, nombre=NOMBRE_ES["inodoro"], **(dict(mira=mi_) if mi_ else {})); objetos.append(o)
    np.savez_compressed(t.ruta("objetos_idx.npz"), **{str(o["id"]): np.array(o.pop("idx"), np.int32) for o in objetos})
    if CFG.get("sin_puntos", True) and hay_propio:                           # (23 dic noche) mesas de cristal: se ven en las fotos pero no dejan puntos
        try:
            import sin_puntos, verificador
            for q in sin_puntos.muebles_sin_puntos(t, objetos, cams, med, "mesa"):
                f_ = verificador.recortes(cams, q, X, sin_puntos=True); p_ = verificador.es_un("mesa", f_) if f_ else 0.0; ok_ = p_ >= float(CFG.get("sin_puntos_mirada", 0.35)); t.log(f"  de cerca parece una mesa: {p_:.2f}" + ("" if ok_ else " → no se pone"))
                if ok_: objetos.append(dict(q, id=max([o["id"] for o in objetos] + [-1]) + 1, nombre=NOMBRE_ES["mesa"], fuentes=["fotos"], votos_tipo={}, puntos=0, color=[200, 204, 204], estilo="cristal", redonda=bool(max(q["caja"]["sx"], q["caja"]["sy"]) < 1.3 * min(q["caja"]["sx"], q["caja"]["sy"]) and verificador.elegir(f_, {"redonda": "a small round glass table", "cuadrada": "a rectangular glass table"})[0] == "redonda"), mirada=dict(mesa=round(p_, 2))))
            nombres_unicos(objetos)
        except Exception as e_: t.log(f"muebles sin puntos: {e_}")
    if CFG.get("revisor", True) and hay_propio and os.path.isdir(str(CFG.get("modelo_propio", ""))):   # (24 dic) contar los muebles otra vez, mirando todas las fotos a la vez
        try:
            import revisor
            ix_ = dict(np.load(t.ruta("objetos_idx.npz"))); antes_ = {o["id"] for o in objetos}; objetos = revisor.revisar(t, objetos, cams, med, X, C, N=cj["n"] if "n" in cj.files else None); nue_ = [o for o in objetos if o["id"] not in antes_]
            if nue_:
                if CFG.get("patas_geometria", True): patas_por_geometria(t, nue_, X, C)
                if CFG.get("recortes", True): vistas_y_recortes(t, [o for o in nue_ if len(o["idx"]) > 60], X)
            for o in objetos:
                if o["id"] not in antes_: o["nombre"] = NOMBRE_ES.get(o["tipo"], o["tipo"]); q_ = o.pop("idx"); ix_.update({str(o["id"]): np.array(q_, np.int32)} if len(q_) else {})
                else: o["nombre"] = re.sub(r" \d+$", "", o["nombre"])
            np.savez_compressed(t.ruta("objetos_idx.npz"), **{k: v for k, v in ix_.items() if int(k) in {o["id"] for o in objetos}}); nombres_unicos(objetos)
        except Exception as e_:
            import traceback; t.log("revisor: " + traceback.format_exc())
    if med.get("espejos"):                                                    # (25 dic) los muebles que se ven dentro de un espejo grande
        try:
            import espejos_grandes
            im_ = [o for o in objetos if espejos_grandes.dentro(med["espejos"], o["caja"], cams)]
            if im_: t.log("dentro del espejo, fuera: " + ", ".join(o["nombre"] for o in im_)); objetos = [o for o in objetos if not any(o is q for q in im_)]
        except Exception as e_: t.log(f"muebles dentro del espejo: {type(e_).__name__} {e_}")
    im_ = [o for o in objetos if o["tipo"] == "escalera" and no_puede_ser_escalera(o["caja"])]      # (24 dic) un botellero de madera colgado en la pared, con sus baldas, se dibujaba como una escalera en el aire
    if im_: t.log(f"escalera a {im_[0]['caja']['z0']:.2f} m del suelo y de {max(im_[0]['caja']['sx'], im_[0]['caja']['sy']):.2f} m: no lo es, fuera"); objetos = [o for o in objetos if not any(o is q for q in im_)]
    # (salón de Pol) lo que se quitó (trastos, la «silla» del radiador) sigue en las fotos de la pared: etapa_escena limpia
    # la pared detrás de estas cajas igual que detrás de los muebles
    est_ = list(_QUITADOS)
    for b_ in basura:
        if len(b_) >= 100: bb = obb_xy(X[b_]); est_.append(bb)
    t.escribir("estorbos.json", est_)
    t.escribir("objetos.json", objetos)
    return objetos


SIN_FILTRO = {"cortina", "alfombra", "lampara_techo", "lampara_pie", "radiador", "planta", "cuadro", "escalera", "puerta", "otro"}


def ajustar_mesas(t, objetos, X, N):
    """(11 dic, salón de Pol: la mesa salía 1,0 × 0,65 m y es 1,73 × 1,0) las sillas alrededor tapan la mesa y su caja sale
    pequeña o torcida. Se busca el TABLERO: puntos mirando hacia arriba a la altura de la tapa, pegados entre sí, alrededor de
    la mesa; la caja de la mesa pasa a ser la del tablero si es más grande (y razonable para una mesa)."""
    from scipy import ndimage
    if N is None: return
    N = np.asarray(N)
    for o in objetos:
        if o["tipo"] not in CFG.get("tablero_tipos", ("mesa", "mesita")) or len(o["idx"]) < 200: continue
        b = o["caja"]; P_ = X[np.array(o["idx"])]; ztop = float(np.percentile(P_[:, 2], 92))
        if not 0.3 < ztop < 1.2: continue
        lo, hi = P_[:, :2].min(0) - 0.6, P_[:, :2].max(0) + 0.6
        m = ((np.abs(X[:, 2] - ztop) < 0.035) & (N[:, 2] > 0.8) & (X[:, 0] > lo[0]) & (X[:, 0] < hi[0]) & (X[:, 1] > lo[1]) & (X[:, 1] < hi[1]))
        Q = X[m]
        if len(Q) < 300: continue
        vs = 0.04; ij = np.floor((Q[:, :2] - lo) / vs).astype(int); dims = ij.max(0) + 1
        occ = np.zeros(dims, bool); occ[tuple(ij.T)] = True
        # (salón de Pol) del tablero solo salen bien los BORDES (el centro, liso, casi no tiene puntos): cerrar huecos y rellenar
        occ = ndimage.binary_closing(np.pad(occ, 4), iterations=int(CFG.get("mesa_cierre", 1)))[4:-4, 4:-4]
        if CFG.get("mesa_rellenar", False): occ = ndimage.binary_fill_holes(occ)
        lab, n = ndimage.label(occ, structure=np.ones((3, 3)))
        if n == 0: continue
        c_ = np.floor((np.array([b["cx"], b["cy"]]) - lo) / vs).astype(int); c_ = np.clip(c_, 0, dims - 1)
        k = lab[tuple(c_)]
        if k == 0:   # el centro no cae en el tablero: la pieza con más puntos de la mesa
            lp = lab[tuple(np.clip(np.floor((P_[:, :2] - lo) / vs).astype(int), 0, dims - 1).T)]
            lp = lp[lp > 0]
            if not len(lp): continue
            k = np.bincount(lp).argmax()
        sel = lab[tuple(ij.T)] == k
        T = Q[sel]
        if len(T) < 300: continue
        nb = obb_xy(np.c_[T[:, :2], np.full(len(T), ztop)])
        # (salón de Pol) el tablero salía girado 20°: las mesas van casi siempre rectas con las paredes; si la caja recta no es
        # mucho más grande, se queda recta
        lo_, hi_ = np.percentile(T[:, :2], 1.5, 0), np.percentile(T[:, :2], 98.5, 0)
        if (hi_ - lo_).prod() <= float(CFG.get("mesa_recta", 1.3)) * nb["sx"] * nb["sy"]:
            nb.update(cx=float((lo_[0] + hi_[0]) / 2), cy=float((lo_[1] + hi_[1]) / 2), sx=float(hi_[0] - lo_[0]), sy=float(hi_[1] - lo_[1]), yaw=0.0)
        if CFG.get("mesa_alargar", True) and nb.get("yaw") == 0.0:
            # (salón de Pol: la mesa salía 1,17 m de largo y mide 1,73) el final del tablero, liso y con sillas delante, casi no
            # tiene puntos y queda suelto: se alarga la caja a tiras de 10 cm mientras cada tira tenga tablero (≥ 15 % ocupado;
            # se perdona una tira vacía). Salón: 0,97×1,17 → 1,17×1,77 (real 1,0×1,73); banco 39 casas 59,25 → 59,39
            x0_, x1_, y0_, y1_ = nb["cx"] - nb["sx"] / 2, nb["cx"] + nb["sx"] / 2, nb["cy"] - nb["sy"] / 2, nb["cy"] + nb["sy"] / 2
            sillas_ = [(q["caja"]["cx"], q["caja"]["cy"]) for q in objetos if q["tipo"] == "silla"]
            def ocup(xa, xb, ya, yb):
                # una silla EN LA CABECERA (dentro de la tira y no en un lado de la mesa): ahí acaba la mesa (su respaldo, a la
                # altura del tablero, engañaba; salón de Pol). Las de los lados no cuentan.
                en_x = xb - xa < yb - ya   # tira vertical (alargando en x) o horizontal (alargando en y)
                for sx_, sy_ in sillas_:
                    if en_x and xa - 0.05 < sx_ < xb + 0.05 and ya + 0.25 < sy_ < yb - 0.25: return -1.0
                    if not en_x and ya - 0.05 < sy_ < yb + 0.05 and xa + 0.25 < sx_ < xb - 0.25: return -1.0
                k = (Q[:, 0] > xa) & (Q[:, 0] < xb) & (Q[:, 1] > ya) & (Q[:, 1] < yb)
                if not k.any(): return 0.0
                n_ = len(np.unique(np.floor(Q[k, :2] / 0.04).astype(int), axis=0))
                return n_ / max(1.0, (xb - xa) * (yb - ya) / 0.0016)
            for lado_ in (("y0", "y1", "x0", "x1") if nb["sy"] >= nb["sx"] else ("x0", "x1", "y0", "y1")):   # primero a lo largo
                hueco = 0
                # (12 dic, pruebas sintéticas) dos defectos, en opciones APAGADAS hasta probarlas en el banco:
                # - mesa_alargar_margen: la primera tira empieza justo en el percentil 98,5 y recoge la cola de puntos del
                #   propio borde (celdas de 4 cm a caballo): la mesa crecía 10 cm de más por lado (salón: ancho 0,97 → 1,17).
                # - mesa_hueco_avanza: al perdonar una tira vacía se volvía a mirar LA MISMA tira (nunca se saltaba el hueco).
                mg_ = float(CFG.get("mesa_alargar_margen", 0.0)); av_ = bool(CFG.get("mesa_hueco_avanza", False))
                for _ in range(8):
                    a_ = mg_ + (0.1 * hueco if av_ else 0.0)
                    if lado_ == "x0": o_ = ocup(x0_ - 0.1 - a_, x0_ - a_, y0_, y1_)
                    elif lado_ == "x1": o_ = ocup(x1_ + a_, x1_ + 0.1 + a_, y0_, y1_)
                    elif lado_ == "y0": o_ = ocup(x0_, x1_, y0_ - 0.1 - a_, y0_ - a_)
                    else: o_ = ocup(x0_, x1_, y1_ + a_, y1_ + 0.1 + a_)
                    if o_ < 0: break
                    if o_ < float(CFG.get("mesa_alargar_ocup", 0.15)):
                        hueco += 1
                        if hueco > 1: break
                        continue
                    paso = 0.1 * (hueco + 1); hueco = 0
                    if lado_ == "x0": x0_ -= paso
                    elif lado_ == "x1": x1_ += paso
                    elif lado_ == "y0": y0_ -= paso
                    else: y1_ += paso
            nb.update(cx=(x0_ + x1_) / 2, cy=(y0_ + y1_) / 2, sx=x1_ - x0_, sy=y1_ - y0_)
        a0, a1 = b["sx"] * b["sy"], nb["sx"] * nb["sy"]
        if a1 > 1.1 * a0 and a1 < 4.0 and max(nb["sx"], nb["sy"]) < 3.2 and min(nb["sx"], nb["sy"]) > 0.35:
            t.log(f"mesa ajustada al tablero: {b['sx']:.2f} × {b['sy']:.2f} → {nb['sx']:.2f} × {nb['sy']:.2f} m")
            for k_ in ("cx", "cy", "sx", "sy", "yaw"): b[k_] = nb[k_]
            b["z1"] = ztop + 0.02


def escalera_de_aire(X, b, H, paso=0.25):
    """(1 ene) por una puerta se veían los primeros peldaños de la escalera del pasillo y se alargaba tres metros, cruzando la cocina entera (42447226). b: la escalera alargada. Entre uno y dos metros de altura, donde tendría que haber peldaños, la nube tiene miles de puntos por encima y por debajo y ninguno en ellos: se está viendo a través"""
    c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); D = X[:, :2] - [b["cx"], b["cy"]]; u = D @ [c, s] + b["sx"] / 2; m = (u > 0) & (u < b["sx"]) & (np.abs(D @ [-s, c]) < b["sy"] / 2); u, z = u[m], X[m, 2]; mal = bien = 0
    for k in range(int(b["sx"] / paso)):
        zs = b["z1"] * (k + 0.5) * paso / b["sx"]
        if not 0.8 < zs < H - 0.25: continue
        q = z[(u >= k * paso) & (u < (k + 1) * paso)]; cerca, deb, enc = (np.abs(q - zs) < 0.15).sum(), (q < zs - 0.3).sum(), (q > zs + 0.3).sum()
        if cerca > 0.10 * max(1, len(q)): bien += 1
        elif deb > 150 and enc > 150 and cerca < 0.02 * len(q): mal += 1
    return mal >= 3 and mal > 2 * bien


def escalera_por_peldanos(t, objetos, X, N, med):
    """(11 dic, Pol: «las escaleras fatal») la caja de la escalera salía de 1,4 × 1,18 m y el modelo la subía a lo largo de x,
    cuando la de verdad sube a lo largo de y, mide 0,9 m de ancho y sigue por encima de la pared hasta el piso de arriba.
    Se mide con los PELDAÑOS: cada huella es una capa horizontal (puntos mirando arriba) a una altura; el centro de cada
    capa avanza en la dirección de subida. De ahí salen la dirección, la huella (~25 cm), el ancho y por dónde empieza."""
    N = np.asarray(N); H = float(med["alto"])
    for o in objetos:
        if o["tipo"] != "escalera": continue
        b = o["caja"]; r = max(b["sx"], b["sy"]) / 2 + 0.8
        m = (np.abs(X[:, 0] - b["cx"]) < r) & (np.abs(X[:, 1] - b["cy"]) < r) & (N[:, 2] > 0.9) & (X[:, 2] > 0.06) & (X[:, 2] < H + 0.5)
        for q in objetos:   # sin lo que es de otros muebles (el asiento del sofá parecía un peldaño)
            if q is o or q["tipo"] in ("lampara_techo", "cortina", "alfombra"): continue
            bq = q["caja"]; sxq, syq = (bq["sx"], bq["sy"]) if abs(np.sin(bq.get("yaw", 0.0))) < 0.5 else (bq["sy"], bq["sx"])
            m &= ~((np.abs(X[:, 0] - bq["cx"]) < sxq / 2 + 0.05) & (np.abs(X[:, 1] - bq["cy"]) < syq / 2 + 0.05) & (X[:, 2] < bq["z1"] + 0.05))
        # y dentro de la caja que detectó el detector (con 30 cm de margen): fuera de ella había el sofá en L y el suelo
        c0_, s0_ = np.cos(b["yaw"]), np.sin(b["yaw"]); d0_ = X[:, :2] - [b["cx"], b["cy"]]
        m &= (np.abs(d0_ @ [c0_, s0_]) < b["sx"] / 2 + 0.3) & (np.abs(d0_ @ [-s0_, c0_]) < b["sy"] / 2 + 0.3) & (X[:, 2] > 0.1)
        Q = X[m]
        if len(Q) < 500: continue
        hz, ez = np.histogram(Q[:, 2], bins=np.arange(0.06, H + 0.5, 0.02))
        capas = []
        for k in range(len(hz)):
            if hz[k] < 60 or hz[k] < hz[max(0, k - 4):k + 5].max(): continue
            S = Q[np.abs(Q[:, 2] - (ez[k] + 0.01)) < 0.02]
            capas.append((ez[k] + 0.01, np.median(S[:, :2], 0), S[:, :2]))
        nmax = max(len(c_[2]) for c_ in capas)
        capas = [c_ for c_ in capas if len(c_[2]) >= 0.05 * nmax]   # las capas con pocos puntos (arriba del todo) engañan
        if len(capas) < 3: continue
        # recta centro = a + v·z con las capas bajas (las de arriba tienen pocos puntos), descartando las que no encajan
        Z = np.array([c_[0] for c_ in capas]); C = np.array([c_[1] for c_ in capas])
        ok = np.ones(len(Z), bool)
        for _ in range(3):
            A = np.c_[np.ones(ok.sum()), Z[ok]]; coef, *_ = np.linalg.lstsq(A, C[ok], rcond=None)
            res = np.linalg.norm(C - (coef[0] + np.outer(Z, coef[1])), axis=1)
            ok = res < max(0.25, np.percentile(res[ok], 70) * 2)
        v = coef[1]; run = float(np.linalg.norm(v))
        if ok.sum() < 3 or not 0.9 < run < 2.2:
            t.log(f"escalera: peldaños no claros (huella/tabica {run:.2f}, {ok.sum()} capas)"); continue
        u = v / run
        ang = np.arctan2(u[1], u[0]); r90 = (ang + np.pi / 4) % (np.pi / 2) - np.pi / 4
        if abs(r90) < np.radians(float(CFG.get("escalera_recta_grados", 20))):   # casi recta con las paredes: recta
            ang -= r90; u = np.array([np.cos(ang), np.sin(ang)])
        # huella/tabica robusta (Theil-Sen: mediana de las pendientes entre pares de capas buenas)
        Zo, Uo = Z[ok], C[ok] @ u
        pend = [(Uo[j] - Uo[i]) / (Zo[j] - Zo[i]) for i in range(len(Zo)) for j in range(i + 1, len(Zo)) if abs(Zo[j] - Zo[i]) > 0.1]
        if pend:
            run = float(np.median(pend))
            if run < 0: u = -u; run = -run   # la recta puede salir al revés con pocas capas: manda la pendiente
        w = np.array([-u[1], u[0]])
        if CFG.get("escalera_debug"):
            for (z_, c_, S_), k_ in zip(capas, ok): t.log(f"  capa z {z_:.2f} centro ({c_[0]:.2f}, {c_[1]:.2f}) puntos {len(S_)} {'ok' if k_ else 'fuera'}")
        w = np.array([-u[1], u[0]])
        anchos = [np.percentile(c_[2] @ w, 95) - np.percentile(c_[2] @ w, 5) for c_, k_ in zip(capas, ok) if k_]
        cen_w = float(np.median([np.median(c_[2] @ w) for c_, k_ in zip(capas, ok) if k_]))
        ancho = float(np.clip(np.median(anchos), 0.6, 1.6))
        z_ini = float(Z[ok].min()); tabica = float(np.median(np.diff(np.sort(Z[ok])))) if ok.sum() > 2 else 0.18
        tabica = float(np.clip(tabica, 0.15, 0.21))
        primera = [c_[2] for c_, k_ in zip(capas, ok) if k_ and abs(c_[0] - z_ini) < 0.01][0]
        u_ini = float(np.percentile(primera @ u, 3))                       # borde delantero del primer peldaño
        z_fin = H + float(CFG.get("escalera_sobre_techo", 0.3))           # sigue hasta el piso de arriba (atraviesa el techo)
        L = (z_fin - 0.0) / tabica * (tabica * run)                       # huella = tabica · run
        c_u = u_ini + L / 2 - (z_ini - tabica) / tabica * tabica * run    # (el primer peldaño ya tiene una tabica de alto)
        cen = c_u * u + cen_w * w
        t.log(f"escalera por peldaños: sube hacia ({u[0]:.2f}, {u[1]:.2f}), huella {tabica * run:.2f} m, tabica {tabica:.2f} m, "
              f"ancho {ancho:.2f} m, largo {L:.2f} m (antes {b['sx']:.2f} × {b['sy']:.2f})")
        nueva = dict(cx=float(cen[0]), cy=float(cen[1]), sx=float(L), sy=ancho, yaw=float(np.arctan2(u[1], u[0])), z0=0.0, z1=float(z_fin))
        if CFG.get("escalera_de_aire", True) and escalera_de_aire(X, nueva, H):
            t.log(f"  {o.get('nombre', 'escalera')}: por donde subiría se ve lo de detrás y no hay ni un peldaño: no está"); o["_de_aire"] = True; continue
        b.update(nueva)
        o["sube"] = 1; o["peldanos_medidos"] = True


def ajustar_tapas(t, objetos, X, N):   # APAGADO: banco 60,42 → 60,24 (la casa 47430251 baja 57,7 → 50,7) y en el salón no cambia nada
    """(11 dic, Pol: «los muebles de pared se ven apilados, los objetos de encima salen raros; los quitaría») la caja de un
    mueble bajo o un armario llegaba hasta lo más alto de lo que tiene ENCIMA (jarrones, cajas, la tele). Su alto de verdad es el
    de la TAPA: la superficie plana mirando arriba que cubre buena parte de su planta. Lo de encima se queda fuera."""
    N = np.asarray(N)
    for o in objetos:
        if o["tipo"] not in CFG.get("tapa_tipos", ("mueble_bajo", "armario")) or o.get("colgado") or len(o["idx"]) < 200: continue
        b = o["caja"]; c, s_ = np.cos(b["yaw"]), np.sin(b["yaw"])
        d = X[:, :2] - [b["cx"], b["cy"]]; lx, ly = d @ [c, s_], d @ [-s_, c]
        dentro = (np.abs(lx) < b["sx"] / 2 * 0.9) & (np.abs(ly) < b["sy"] / 2 * 0.9) & (X[:, 2] > b["z0"] + 0.25) & (X[:, 2] < b["z1"] + 0.02)
        arriba = dentro & (N[:, 2] > 0.85)
        if arriba.sum() < 80: continue
        Z = X[arriba, 2]; hz, ez = np.histogram(Z, bins=np.arange(b["z0"] + 0.25, b["z1"] + 0.04, 0.02))
        celdas_tot = max(1, int(b["sx"] * 0.9 / 0.04) * int(b["sy"] * 0.9 / 0.04))
        mejor = None
        for k in np.argsort(-hz)[:6]:   # alturas con más superficie plana; la tapa es la MÁS ALTA que cubre bastante planta
            zk = ez[k] + 0.01; sel = arriba & (np.abs(X[:, 2] - zk) < 0.025)
            cub = len(np.unique(np.floor(np.c_[lx[sel], ly[sel]] / 0.04).astype(int), axis=0)) / celdas_tot
            if cub >= float(CFG.get("tapa_cubre", 0.35)) and (mejor is None or zk > mejor): mejor = zk
        if mejor is None or mejor > b["z1"] - 0.06: continue   # la tapa ya es lo de arriba
        t.log(f"{o['tipo']}: tapa a {mejor:.2f} m (la caja llegaba a {b['z1']:.2f} por lo que tiene encima)")
        b["z1"] = float(mejor + 0.015)


def columnas_por_geometria(t, objetos, X, N, med, C=None):
    """(12 dic, Pol: «la pared de ladrillo al lado de la escalera se la ha zampado, la ha pintado como si fuera la misma
    pared») pilares y trozos de tabique que salen de una pared y llegan del suelo al techo. La habitación es una caja y
    quedaban pintados en la pared de detrás. Celdas de 5 cm con superficie VERTICAL de casi todo el alto, pegadas entre sí y
    a una pared: una caja «columna» con sus fotos."""
    N = np.asarray(N); B, H = med["caja"], float(med["alto"])
    m = (np.abs(N[:, 2]) < 0.3) & (X[:, 2] > 0.3) & (X[:, 2] < H - 0.3)
    dpar = np.minimum.reduce([X[:, 0] - B["x0"], B["x1"] - X[:, 0], X[:, 1] - B["y0"], B["y1"] - X[:, 1]])
    m &= dpar > 0.06
    for o in objetos:   # sin muebles altos ni cortinas
        bq = o["caja"]; sxq, syq = (bq["sx"], bq["sy"]) if abs(np.sin(bq.get("yaw", 0.0))) < 0.5 else (bq["sy"], bq["sx"])
        m &= ~((np.abs(X[:, 0] - bq["cx"]) < sxq / 2 + 0.05) & (np.abs(X[:, 1] - bq["cy"]) < syq / 2 + 0.05) & (X[:, 2] < bq["z1"] + 0.1))
    P = X[m]
    if len(P) < 500: return []
    o0 = np.array([B["x0"], B["y0"]]); ij = np.floor((P[:, :2] - o0) / 0.05).astype(int)
    dims = ij.max(0) + 1; cl, inv = np.unique(ij, axis=0, return_inverse=True); inv = inv.ravel()
    zmin = np.full(len(cl), 9.0); zmax = np.full(len(cl), -9.0); cnt = np.bincount(inv)
    np.minimum.at(zmin, inv, P[:, 2]); np.maximum.at(zmax, inv, P[:, 2])
    alto = (zmax - zmin) > 0.75 * (H - 0.6)
    occ = np.zeros(dims, bool); occ[tuple(cl[alto & (cnt >= 30)].T)] = True
    occ = ndimage.binary_closing(occ, iterations=1)
    lab, n = ndimage.label(occ, structure=np.ones((3, 3)))
    nuevos = []
    for k in range(1, n + 1):
        ii = np.argwhere(lab == k)
        if len(ii) < 6: continue
        lo, hi = o0 + ii.min(0) * 0.05, o0 + (ii.max(0) + 1) * 0.05
        # se alarga hasta la pared más cercana (el pilar sale de ella)
        dist = {"x0": lo[0] - B["x0"], "x1": B["x1"] - hi[0], "y0": lo[1] - B["y0"], "y1": B["y1"] - hi[1]}
        lado = min(dist, key=dist.get)
        if dist[lado] > 0.25: continue
        if lado == "x0": lo[0] = B["x0"]
        elif lado == "x1": hi[0] = B["x1"]
        elif lado == "y0": lo[1] = B["y0"]
        else: hi[1] = B["y1"]
        sx, sy = hi - lo
        # (12 dic, banco: 61 «columnas» en 40 casas) los bloques gruesos (0,76 × 0,85; 0,70 × 1,35; 0,6 × 0,6) eran muebles
        # altos sin detectar o el mueble bajo + la tele; un pilar o un trozo de tabique es fino por un lado (el del salón: 0,20)
        if not (0.08 < min(sx, sy) < float(CFG.get("columna_lado_max", 0.45)) and 0.2 < max(sx, sy) < 1.5):
            t.log(f"  columna descartada (pared {lado}): {sx:.2f} × {sy:.2f} m, demasiado gruesa"); continue
        # ni encima de otro mueble o de una puerta (marcos): en el banco salían dentro de puertas y armarios. La escalera no
        # cuenta: el pilar del salón de Pol está pegado a ella
        solape = 0.0
        for o in objetos:
            if o["tipo"] == "escalera": continue
            bq = o["caja"]; sxq, syq = (bq["sx"], bq["sy"]) if abs(np.sin(bq.get("yaw", 0.0))) < 0.5 else (bq["sy"], bq["sx"])
            w_ = min(hi[0], bq["cx"] + sxq / 2) - max(lo[0], bq["cx"] - sxq / 2); h_ = min(hi[1], bq["cy"] + syq / 2) - max(lo[1], bq["cy"] - syq / 2)
            solape = max(solape, max(0.0, w_) * max(0.0, h_) / max(1e-6, sx * sy))
        if solape > float(CFG.get("columna_solape_max", 0.3)):
            t.log(f"  columna descartada (pared {lado}): {sx:.2f} × {sy:.2f} m, encima de otro objeto ({solape:.0%})"); continue
        sel = (P[:, 0] > lo[0] - 0.05) & (P[:, 0] < hi[0] + 0.05) & (P[:, 1] > lo[1] - 0.05) & (P[:, 1] < hi[1] + 0.05)
        caja = dict(cx=float((lo[0] + hi[0]) / 2), cy=float((lo[1] + hi[1]) / 2), sx=float(sx), sy=float(sy), yaw=0.0, z0=0.0, z1=float(H))
        idx = np.where(m)[0][sel]
        nuevos.append(dict(id=0, tipo="otro", nombre="columna", fuentes=["forma"], confianza=0.4, detecciones=0, votos_tipo={},
                           puntos=int(sel.sum()), caja=caja, columna=True, idx=idx.tolist(),
                           color=([int(v) for v in np.median(C[idx], 0)[:3]] if C is not None and len(idx) else [200, 200, 200])))
        t.log(f"columna o tabique en la pared {lado}: {sx:.2f} × {sy:.2f} m")
    return nuevos


def patas_por_geometria(t, objetos, X, C=None):
    """(12 dic, Pol: «los muebles con patas se integran mal con el suelo») un mueble bajo con patas salía como una caja
    maciza hasta el suelo. Si bajo su planta NO hay puntos entre 3 cm y el fondo del cuerpo (salvo en las esquinas), en las
    esquinas SÍ (las patas) y se ve el suelo por debajo (si no se ve, puede ser un zócalo cerrado), el cuerpo empieza a la
    altura del hueco y lleva 4 patas finas. Solo para el dibujo: la caja (y el banco) no cambian."""
    tipos = CFG.get("patas_tipos", ("mueble_bajo", "armario"))
    z_ini, alto_max = float(CFG.get("patas_z_min", 0.03)), float(CFG.get("patas_mueble_alto_max", 1.3))
    for o in objetos:
        if o["tipo"] not in tipos or o.get("colgado") or o.get("columna") or o.get("balda"): continue
        b = o["caja"]
        if b["z0"] > 0.06 or b["z1"] - b["z0"] > alto_max or min(b["sx"], b["sy"]) < 0.25: continue
        c, s_ = np.cos(b.get("yaw", 0.0)), np.sin(b.get("yaw", 0.0))
        ex, ey = b["sx"] / 2 - 0.01, b["sy"] / 2 - 0.01
        cerca = (np.abs(X[:, 0] - b["cx"]) < ex + ey + 0.05) & (np.abs(X[:, 1] - b["cy"]) < ex + ey + 0.05) & (X[:, 2] < 0.5)
        I = np.where(cerca)[0]
        if len(I) < 50: continue
        d = X[I, :2] - [b["cx"], b["cy"]]; lx, ly = d @ [c, s_], d @ [-s_, c]; z = X[I, 2]
        dentro = (np.abs(lx) < ex) & (np.abs(ly) < ey)
        esq_ = 0.10
        esquina = dentro & (np.abs(lx) > ex - esq_) & (np.abs(ly) > ey - esq_)
        interior = dentro & (np.abs(lx) < ex - 0.04) & (np.abs(ly) < ey - 0.04) & ~esquina
        # fondo del cuerpo: lo más bajo que hay dentro de la planta (fuera de las esquinas) por encima de 3 cm
        cuerpo = interior & (z > z_ini)
        if cuerpo.sum() < 30: continue
        hueco = float(np.percentile(z[cuerpo], 2))
        if not (0.06 <= hueco <= 0.35) or hueco > 0.5 * (b["z1"] - b["z0"]): continue
        banda = (z > z_ini) & (z < hueco - 0.01)
        n_int = int((interior & banda).sum()); suelo = int((interior & (z < 0.02)).sum())
        patas = []
        for sx_ in (-1, 1):
            for sy_ in (-1, 1):
                q = esquina & banda & (np.sign(lx) == sx_) & (np.sign(ly) == sy_)
                if q.sum() >= 5: patas.append((np.abs(lx[q]), np.abs(ly[q])))
        if len(patas) < 2 or suelo < 20 or n_int > max(5, 0.05 * sum(len(p[0]) for p in patas)): continue
        # dónde van: a la distancia del borde que dicen las esquinas vistas, las 4 simétricas
        mx = float(np.median([np.median(p[0]) for p in patas])); my = float(np.median([np.median(p[1]) for p in patas]))
        lado = float(np.clip(np.median([np.percentile(p[0], 95) - np.percentile(p[0], 5) for p in patas]), 0.025, 0.06))
        # se guarda lo que entran desde el borde (no la posición): así valen tras partir el mueble o ajustar su tamaño
        dx_, dy_ = max(lado / 2, b["sx"] / 2 - mx), max(lado / 2, b["sy"] / 2 - my)
        o["patas"] = dict(alto=round(hueco, 3), lado=round(lado, 3), dentro=[round(float(dx_), 3), round(float(dy_), 3)])
        if C is not None:
            qq = I[esquina & banda]; o["color_patas"] = [int(v) for v in np.median(np.asarray(C)[qq], 0)[:3]]
        t.log(f"{o['tipo']} con patas: hueco de {hueco:.2f} m, {len(patas)} esquinas vistas, patas de {lado * 100:.0f} cm")


def aires_por_geometria(t, objetos, X, N, med, C=None):
    """(11 dic, Pol: «el aire acondicionado sale plano») el split de la pared: una caja de 0,6-1,3 m de largo y 20-45 cm de
    alto, colgada a menos de 70 cm del techo, que sobresale 12-40 cm de la pared y tiene un frente liso mirando a la
    habitación. No lo ve ningún detector: se busca por la forma."""
    B, H = med["caja"], float(med["alto"]); nuevos = []
    for lado in ("x0", "x1", "y0", "y1"):
        perp = 0 if lado[0] == "x" else 1; eje = 1 - perp
        d = np.abs(X[:, perp] - B[lado])
        m = (d > 0.08) & (d < 0.42) & (X[:, 2] > H - 0.75) & (X[:, 2] < H - 0.04)
        for o in objetos:
            bq = o["caja"]; m &= ~((np.abs(X[:, 0] - bq["cx"]) < bq["sx"] / 2 + 0.05) & (np.abs(X[:, 1] - bq["cy"]) < bq["sy"] / 2 + 0.05)
                                 & (X[:, 2] > bq["z0"] - 0.05) & (X[:, 2] < bq["z1"] + 0.05))
        I = np.where(m)[0]
        if len(I) < 300: continue
        V = np.floor(np.c_[X[I, eje], X[I, 2]] / 0.04).astype(int); V -= V.min(0)
        occ = np.zeros(V.max(0) + 1, np.uint16); np.add.at(occ, tuple(V.T), 1)
        lab, nl = ndimage.label(occ >= 3, structure=np.ones((3, 3)))
        for k in range(1, nl + 1):
            J = I[lab[tuple(V.T)] == k]
            if len(J) < 300: continue
            u, z, dd = X[J, eje], X[J, 2], d[J]
            lu = np.percentile(u, 97) - np.percentile(u, 3); hz = np.percentile(z, 97) - np.percentile(z, 3); hd = np.percentile(dd, 80)
            frente = (np.abs(np.asarray(N)[J, perp]) > 0.7).mean()   # (el del salón de Pol: 0,38, es blanco y brillante)
            if not (0.6 < lu < 1.3 and 0.15 < hz < 0.45 and 0.12 < hd < 0.42 and frente > 0.3): continue
            ua, ub = np.percentile(u, 3), np.percentile(u, 97); sg = 1 if lado.endswith("0") else -1
            # (12 dic, banco: 3 «aires» en la cocina de 47429788, otro dentro de un armario alto de Apple en 47430251) un split
            # cuelga suelto: justo DEBAJO de él se ve la pared, no algo que sobresale. Los armarios altos de cocina siguen por
            # debajo de la franja que se mira y su trozo de arriba parecía un aire
            zb = float(np.percentile(z, 3))
            w = (X[:, eje] > ua) & (X[:, eje] < ub) & (d > 0.08) & (d < 0.42) & (X[:, 2] > zb - 0.15) & (X[:, 2] < zb - 0.03)
            cub = len(np.unique(np.floor(np.c_[X[w, eje], X[w, 2]] / 0.04).astype(int), axis=0)) / max(1, int((ub - ua) / 0.04) * 3)
            if cub > float(CFG.get("aire_debajo_max", 0.35)):
                t.log(f"  aire descartado (pared {lado}): {lu:.2f} × {hz:.2f} m, sigue por debajo ({cub:.0%}): armario alto"); continue
            hd = float(np.clip(hd, 0.18, 0.3))
            cp = B[lado] + sg * hd / 2
            cx, cy = ((ua + ub) / 2, cp) if eje == 0 else (cp, (ua + ub) / 2)
            sx, sy = (ub - ua, hd) if eje == 0 else (hd, ub - ua)
            caja = dict(cx=float(cx), cy=float(cy), sx=float(sx), sy=float(sy), yaw=0.0, z0=float(np.percentile(z, 3)), z1=float(np.percentile(z, 97)))
            nuevos.append(dict(id=0, tipo="otro", nombre="aire acondicionado", fuentes=["forma"], confianza=0.4, detecciones=0, votos_tipo={},
                               puntos=int(len(J)), caja=caja, colgado=True, aire=True,
                               color=([int(v) for v in np.median(C[J], 0)[:3]] if C is not None else [235, 235, 232]), idx=J.tolist()))
            t.log(f"aire acondicionado en la pared {lado}: {lu:.2f} × {hz:.2f} m, sobresale {hd:.2f} m")
    return nuevos


def baldas_por_geometria(t, objetos, X, N, med, C=None):
    """(11 dic, salón de Pol) las baldas colgadas de la pared casi no las ve ningún detector (1 foto de 70): se buscan por la
    forma. Una balda es una superficie HORIZONTAL fina, por encima de 1,05 m, pegada a una pared y que no es de otro mueble.
    Varias baldas una encima de otra (mismo tramo de pared) son una sola estantería."""
    B, H = med["caja"], float(med["alto"])
    zmin, dmax = float(CFG.get("balda_z_min", 1.05)), float(CFG.get("balda_pared_max", 0.4))
    m = (N[:, 2] > 0.85) & (X[:, 2] > zmin) & (X[:, 2] < H - float(CFG.get("balda_techo", 0.4)))   # pegado al techo: dintel o caja de persiana
    for o in objetos:   # fuera lo que ya es de otro mueble (con un margen)
        b = o["caja"]; mg = 0.08; esc = o["tipo"] == "escalera"   # la escalera sigue subiendo por encima de su caja: peldaños ≠ baldas
        sx_, sy_ = (b["sx"], b["sy"]) if abs(np.sin(b.get("yaw", 0.0))) < 0.5 else (b["sy"], b["sx"])
        m &= ~((np.abs(X[:, 0] - b["cx"]) < sx_ / 2 + (0.4 if esc else mg)) & (np.abs(X[:, 1] - b["cy"]) < sy_ / 2 + (0.4 if esc else mg))
               & (X[:, 2] > b["z0"] - mg) & ((X[:, 2] < b["z1"] + mg) | esc))
    nuevas = []
    for lado in ("x0", "x1", "y0", "y1"):
        perp = 0 if lado[0] == "x" else 1; eje = 1 - perp
        d = np.abs(X[:, perp] - B[lado]); I = np.where(m & (d < dmax) & (d > 0.02))[0]
        if len(I) < 150: continue
        # (salón de Pol) por CAPAS de altura: en 3D, una balda se pegaba con la de abajo (libros, el pie de la lámpara) y no salía.
        # Cada pico del histograma de alturas es una capa; en cada capa, componentes conexas en planta (largo × hondo)
        hz_, ez_ = np.histogram(X[I, 2], bins=np.arange(zmin, H, 0.02))
        picos = [k for k in range(len(hz_)) if hz_[k] >= 40 and hz_[k] == hz_[max(0, k - 3):k + 4].max()]
        piezas = []
        for k in picos:
            zp = ez_[k] + 0.01; Ik = I[np.abs(X[I, 2] - zp) < 0.035]
            V = np.floor(np.c_[X[Ik, eje], d[Ik]] / 0.04).astype(int); V -= V.min(0)
            occ = np.zeros(V.max(0) + 1, np.uint16); np.add.at(occ, tuple(V.T), 1)
            lab, nl = ndimage.label(occ >= 2, structure=np.ones((3, 3)))
            piezas += [Ik[lab[tuple(V.T)] == q] for q in range(1, nl + 1)]
        tablas = []
        for J in piezas:
            if len(J) < 120: continue
            u, z, dd = X[J, eje], X[J, 2], d[J]
            lu = np.percentile(u, 97) - np.percentile(u, 3); hz = np.percentile(z, 95) - np.percentile(z, 5)
            hd = np.percentile(dd, 97) - np.percentile(dd, 3)
            dbg = (lambda r_: t.log(f"  balda descartada ({lado}, {np.percentile(u, 3):.2f}..{np.percentile(u, 97):.2f}, z {np.median(z):.2f}): {r_}")) \
                if CFG.get("balda_debug") else (lambda r_: None)
            if not (float(CFG.get("balda_corta_min", 0.2)) < lu < 2.2 and hz < 0.07 and 0.08 < hd < dmax):
                dbg(f"forma largo {lu:.2f} alto {hz:.3f} hondo {hd:.2f}"); continue
            # debajo del techo de un armario o de una campana hay un FRENTE liso (plano vertical a la profundidad del mueble que
            # cubre todo el largo); debajo de una balda, la pared o cosas sueltas (otras baldas con libros, en el salón de Pol)
            ua, ub, zt, dh = np.percentile(u, 3), np.percentile(u, 97), float(np.median(z)), float(np.percentile(dd, 97))
            q = ((X[:, eje] > ua) & (X[:, eje] < ub) & (np.abs(d - dh) < 0.07) & (X[:, 2] > zt - 0.4) & (X[:, 2] < zt - 0.06)
                 & (np.abs(N[:, perp]) > 0.7))
            if q.sum() > 20:
                cub = len(np.unique(np.floor(np.c_[X[q, eje], X[q, 2]] / 0.04).astype(int), axis=0)) / max(1, int((ub - ua) / 0.04) * 8)
                if cub > float(CFG.get("balda_frente_max", 0.5)): dbg(f"frente {cub:.2f}"); continue
            # una balda va colgada de una pared MACIZA: encima o debajo de ella se ve la pared (en una ventana —cristal— no; el
            # salón de Pol tenía dos «baldas» en la ventana del radiador)
            if CFG.get("balda_pared_detras", True):
                cubs = []
                for za, zb in ((zt + 0.04, zt + 0.3), (zt - 0.3, zt - 0.04)):
                    w = (X[:, eje] > ua) & (X[:, eje] < ub) & (np.abs(X[:, perp] - B[lado]) < 0.04) & (X[:, 2] > za) & (X[:, 2] < zb)
                    cubs.append(len(np.unique(np.floor(np.c_[X[w, eje], X[w, 2]] / 0.04).astype(int), axis=0)) / max(1, int((ub - ua) / 0.04) * 6))
                if max(cubs) < float(CFG.get("balda_pared_min", 0.5)): dbg(f"sin pared {max(cubs):.2f}"); continue
            # (salón de Pol, banco) las baldas de verdad casi siempre están ENCIMA de un mueble pegado a esa pared (sofá, cama,
            # mueble bajo, escritorio); sueltas en una pared vacía, en el banco eran casi siempre inventos
            corta = lu <= float(CFG.get("balda_largo_min", 0.4))   # las cortas (20-40 cm) solo valen junto a una buena
            ok_ = not CFG.get("balda_sobre_mueble", True) and not corta
            if not ok_ and not corta:
                for o in objetos:
                    if o["tipo"] not in ("sofa", "sillon", "cama", "mueble_bajo", "mesa", "escritorio"): continue
                    bo = o["caja"]; ext = (bo["sx"] if abs(np.sin(bo.get("yaw", 0.0))) < 0.5 else bo["sy"]) if eje == 0 else \
                        (bo["sy"] if abs(np.sin(bo.get("yaw", 0.0))) < 0.5 else bo["sx"])
                    cu, cp = (bo["cx"], bo["cy"]) if eje == 0 else (bo["cy"], bo["cx"])
                    fondo = (bo["sy"] if eje == 0 else bo["sx"]) if abs(np.sin(bo.get("yaw", 0.0))) < 0.5 else (bo["sx"] if eje == 0 else bo["sy"])
                    if abs(cp - B[lado]) - fondo / 2 < 0.5 and min(ub, cu + ext / 2) - max(ua, cu - ext / 2) > 0.5 * (ub - ua) and zt > bo["z1"] + 0.2:
                        ok_ = True; break
                if not ok_: dbg("no está encima de un mueble (puede valer por vecina)")
            tablas.append((np.percentile(u, 3), np.percentile(u, 97), float(np.median(z)), float(np.percentile(dd, 97)), J, ok_, ok_))
        # (salón de Pol) las baldas van en grupo: una que no está encima del mueble pero queda AL LADO (≤ 30 cm a lo largo de la
        # pared y a una altura parecida) de una buena, también vale (las del rincón de la lámpara, junto al sofá)
        cambia = True
        while cambia:
            cambia = False
            for k_, tb in enumerate(tablas):
                if tb[5]: continue
                if any(o_[6] and max(o_[0], tb[0]) - min(o_[1], tb[1]) < float(CFG.get("balda_vecina", 0.3)) and abs(o_[2] - tb[2]) < 0.8
                       for o_ in tablas):
                    tablas[k_] = tb[:5] + (True, tb[6]); cambia = True   # (sin cadena: solo junto a una buena de por sí)
        tablas = [tb[:5] for tb in tablas if tb[5]]
        # juntar las tablas apiladas en el mismo tramo de pared
        tablas.sort(key=lambda x: x[2]); grupos_ = []
        for tb in tablas:
            for gr in grupos_:
                u0, u1 = gr["u0"], gr["u1"]; sol = min(u1, tb[1]) - max(u0, tb[0])
                if sol > 0.5 * min(u1 - u0, tb[1] - tb[0]) and tb[2] - gr["z1"] < 0.6:
                    gr.update(u0=min(u0, tb[0]), u1=max(u1, tb[1]), z1=tb[2], hd=max(gr["hd"], tb[3]), J=np.r_[gr["J"], tb[4]], n=gr["n"] + 1); break
            else: grupos_.append(dict(u0=tb[0], u1=tb[1], z0=tb[2], z1=tb[2], hd=tb[3], J=tb[4], n=1))
        for gr in grupos_:
            sg = 1 if lado.endswith("0") else -1; c_perp = B[lado] + sg * gr["hd"] / 2
            cx, cy = ((gr["u0"] + gr["u1"]) / 2, c_perp) if eje == 0 else (c_perp, (gr["u0"] + gr["u1"]) / 2)
            lx, ly = (gr["u1"] - gr["u0"], gr["hd"]) if eje == 0 else (gr["hd"], gr["u1"] - gr["u0"])
            caja = dict(cx=float(cx), cy=float(cy), sx=float(lx), sy=float(ly), yaw=0.0, z0=float(gr["z0"] - 0.03),
                        z1=float(min(H - 0.05, gr["z1"] + 0.25)))
            nuevas.append(dict(id=0, tipo="estanteria", nombre=NOMBRE_ES["estanteria"], fuentes=["forma"], confianza=0.4, detecciones=0,
                               votos_tipo={}, puntos=int(len(gr["J"])), caja=caja, color=([int(v) for v in np.median(C[gr["J"]], 0)[:3]] if C is not None else [160, 160, 160]), idx=gr["J"].tolist(),
                               colgado=True, balda=True))
            t.log(f"estantería colgada por la forma (pared {lado}): {gr['u1'] - gr['u0']:.2f} m, {gr['n']} balda(s), {caja['z0']:.2f}-{caja['z1']:.2f} m")
    return nuevas


def ajustar_radiadores(t, objetos, X, med, N=None):
    """(11 dic, salón de Pol: el radiador salía 0,7 × 0,6 m, torcido y lejos de la pared) un radiador va pegado a una pared
    y es fino: se pega a la pared más cercana y se mide a lo largo de ella con los puntos pegados a la pared a su altura.
    Si no hay pared cerca, no es un radiador y se quita."""
    B = med["caja"]; fuera = []
    for o in objetos:
        if o["tipo"] != "radiador": continue
        b = o["caja"]; P_ = X[np.array(o["idx"])]
        dist = {"x0": b["cx"] - B["x0"], "x1": B["x1"] - b["cx"], "y0": b["cy"] - B["y0"], "y1": B["y1"] - b["cy"]}
        lado = min(dist, key=dist.get)
        if dist[lado] > float(CFG.get("radiador_pared_max", 0.6)): continue   # lejos de la pared: no se toca (en el banco, quitarlos bajaba 43828250)
        eje = 1 if lado[0] == "x" else 0   # coordenada a lo largo de la pared
        pared = B[lado]; sgn = -1 if lado.endswith("0") else 1
        z0, z1 = float(np.percentile(P_[:, 2], 3)), float(np.percentile(P_[:, 2], 97))
        u0, u1 = float(np.percentile(P_[:, eje], 3)), float(np.percentile(P_[:, eje], 97))
        ud0, ud1 = u0, u1   # lo que vio el detector (para quitar la «silla» que en realidad es el radiador)
        perp = X[:, 1 - eje]
        m = (np.abs(perp - pared) < 0.22) & (X[:, 2] > z0) & (X[:, 2] < z1) & (X[:, eje] > u0 - 0.6) & (X[:, eje] < u1 + 0.6)
        Q = X[m]
        if len(Q) > 200:
            prof = np.abs(Q[:, 1 - eje] - pared)
            Q = Q[prof > np.percentile(prof, 20)]   # sin la pared misma: lo que sobresale de ella
            if len(Q) > 100: u0, u1 = float(np.percentile(Q[:, eje], 2)), float(np.percentile(Q[:, eje], 98))
        ud0, ud1 = min(ud0, u0), max(ud1, u1)
        if N is not None and CFG.get("radiador_frente", True):
            # (salón de Pol: salía 1,50 m y mide 1,28) el FRENTE del radiador: cara vertical mirando a la habitación, a 4-16 cm de
            # la pared y a media altura; el tramo seguido (huecos ≤ 8 cm) que contiene el centro detectado es su largo
            mf = ((np.abs(perp - pared) > 0.04) & (np.abs(perp - pared) < 0.16) & (X[:, 2] > 0.3) & (X[:, 2] < 0.7)
                  & (np.abs(np.asarray(N)[:, 1 - eje]) > 0.7) & (X[:, eje] > u0 - 0.6) & (X[:, eje] < u1 + 0.6))
            if mf.sum() > 150:
                cel = np.floor(X[mf, eje] / 0.04).astype(int); cnt = np.bincount(cel - cel.min())
                occ_ = cnt >= max(3, np.percentile(cnt[cnt > 0], 30) * 0.5); base = cel.min()
                c_ = int(np.floor(float(np.median(P_[:, eje])) / 0.04)) - base
                if 0 <= c_ < len(occ_):
                    if not occ_[c_]:   # el centro cae en un hueco: el tramo ocupado más cercano
                        idx_ = np.where(occ_)[0]; c_ = int(idx_[np.argmin(np.abs(idx_ - c_))]) if len(idx_) else c_
                    def extremo(paso):
                        k, ult, hue = c_, c_, 0
                        while 0 <= k + paso < len(occ_):
                            k += paso
                            if occ_[k]: ult, hue = k, 0
                            else:
                                hue += 1
                                if hue > int(CFG.get("radiador_hueco", 4)): break   # entre elementos o tapado por una silla
                        return ult
                    i0, i1 = extremo(-1), extremo(1)
                    a_, b_ = (base + i0) * 0.04, (base + i1 + 1) * 0.04
                    if b_ - a_ >= 0.3: u0, u1 = a_, b_
        if u1 - u0 < 0.3: continue
        fondo = 0.1; c_perp = pared - sgn * (fondo / 2 + 0.03)
        if eje == 0: b.update(cx=(u0 + u1) / 2, cy=c_perp, sx=u1 - u0, sy=fondo, yaw=0.0)
        else: b.update(cx=c_perp, cy=(u0 + u1) / 2, sx=fondo, sy=u1 - u0, yaw=0.0)
        b["z0"], b["z1"] = max(0.05, z0), min(z1, 1.0)
        # los radiadores casi siempre empiezan a ~10-20 cm del suelo; la nube suele perder la parte baja (sombra, sofá delante)
        if b["z0"] > 0.22: b["z0"] = CFG.get("radiador_z0", 0.15)
        t.log(f"radiador pegado a la pared {lado}: {u1 - u0:.2f} m")
        # (salón de Pol) un trozo del radiador salía como «silla» delante de él: silla baja delante del radiador → fuera
        if CFG.get("radiador_quita_sillas", True):
            for s_ in objetos:
                if s_["tipo"] != "silla" or s_ is o: continue
                q = s_["caja"]; uq = q["cx"] if eje == 0 else q["cy"]; pq = q["cy"] if eje == 0 else q["cx"]
                if min(u0, ud0) - 0.1 < uq < max(u1, ud1) + 0.1 and abs(pq - pared) < 0.55 and q["z1"] < 0.7:
                    fuera.append(s_); t.log("silla delante del radiador quitada (era el radiador)"); _QUITADOS.append(dict(s_["caja"]))
    if fuera: t.log("quitados junto a radiadores: " + str(len(fuera)))
    return [o for o in objetos if not any(o is f for f in fuera)]


def alinear_cajas(objetos, X):
    """(11 dic, salón de Pol: la mesa y el radiador salían girados 35–60°) al final, los muebles que no son sillas se alinean
    con las paredes si la caja alineada no es claramente más grande que la girada (≤ alinear_holgura). Las sillas se dejan
    como estén: alrededor de una mesa suelen estar giradas de verdad."""
    hol = float(CFG.get("alinear_holgura", 1.15))
    if not hol: return objetos
    for o in objetos:
        b = o["caja"]
        if o["tipo"] in ("silla", "sillon") or len(o["idx"]) < 100: continue
        r = (b["yaw"] + np.pi / 4) % (np.pi / 2) - np.pi / 4
        if abs(r) < 1e-3: continue
        xy = X[np.array(o["idx"])][:, :2]; m = xy.mean(0)
        def caja(y_):
            c_, s_ = np.cos(y_), np.sin(y_); Rr = np.array([[c_, s_], [-s_, c_]]); L_ = (xy - m) @ Rr.T
            lo, hi = np.percentile(L_, 1.5, 0), np.percentile(L_, 98.5, 0); cen = m + ((lo + hi) / 2) @ Rr
            return (hi - lo).prod(), dict(cx=float(cen[0]), cy=float(cen[1]), sx=float(hi[0] - lo[0]), sy=float(hi[1] - lo[1]), yaw=float(y_))
        a0, _ = caja(b["yaw"]); a1, nb = caja(b["yaw"] - r)
        if a1 <= hol * a0: b.update(nb)
    return objetos


def lamparas_de_gdino(t, insts, objetos, P, sub, X, f_voto):
    """armarios que solo vio GroundingDINO: si dentro hay una columna alta y estrecha que baja hacia el suelo (el pie de una
    lámpara), se añade la lámpara de pie; el resto se descarta. No toca los demás muebles."""
    usados = set()
    for o in objetos: usados.update(o["idx"])
    nuevas = []
    for ins in insts:
        if ins["n"] < 3: continue
        minv = max(1, int(round(ins["n"] * f_voto)))
        I = np.array([sub[i] for i, v in ins["votos"].items() if v >= minv and sub[i] not in usados], int)
        if len(I) < 300: continue
        P_ = X[I]; celda = np.floor(P_[:, :2] / 0.05).astype(int)
        claves, inv = np.unique(celda, axis=0, return_inverse=True); inv = inv.ravel()
        zmin = np.full(len(claves), 9.0); zmax = np.full(len(claves), -9.0)
        np.minimum.at(zmin, inv, P_[:, 2]); np.maximum.at(zmax, inv, P_[:, 2])
        col = ((zmax - zmin) > 0.9) & (zmin < 1.0)
        J = I[:0]
        if col.any() and ((claves[col].max(0) - claves[col].min(0) + 1) * 0.05).max() <= 0.35:
            cerca = np.zeros(len(claves), bool)
            for k in np.where(col)[0]: cerca |= np.abs(claves - claves[k]).max(1) <= 1
            J = I[cerca[inv]]
        # (salón de Pol) baldas colgadas de la pared: lo que queda ARRIBA (sin la columna de la lámpara), fino y pegado a la pared
        if CFG.get("gdino_estanterias", False):   # banco 39 casas: 59,25 → 58,18 si se activa (inventa baldas)
            R = np.setdiff1d(I, J); R = R[X[R, 2] > 0.9]
            if len(R) >= 250:
                be = obb_xy(X[R]); be["z0"], be["z1"] = float(np.percentile(X[R, 2], 2)), float(np.percentile(X[R, 2], 98))
                if min(be["sx"], be["sy"]) < 0.35 and 0.3 < max(be["sx"], be["sy"]) < 2.2 and be["z0"] > 0.9 and be["z1"] - be["z0"] < 1.1:
                    nuevas.append(dict(id=0, tipo="estanteria", nombre=NOMBRE_ES["estanteria"], fuentes=["gdino"], confianza=0.45, detecciones=ins["n"],
                                       votos_tipo={"armario": round(ins["tipos"].get("armario", 0), 2)}, puntos=int(len(R)), caja=be,
                                       color=[128, 128, 128], idx=R.tolist(), colgado=True, balda=True))
                    t.log(f"estantería colgada encontrada (GroundingDINO): {max(be['sx'], be['sy']):.2f} m a {be['z0']:.2f}-{be['z1']:.2f} m")
        if len(J) < 150: continue
        b = obb_xy(X[J]); b["z0"] = 0.0
        nuevas.append(dict(id=0, tipo="lampara_pie", nombre=NOMBRE_ES["lampara_pie"], fuentes=["gdino"], confianza=0.5, detecciones=ins["n"],
                           votos_tipo={"armario": round(ins["tipos"].get("armario", 0), 2)}, puntos=int(len(J)), caja=b,
                           color=[128, 128, 128], idx=J.tolist()))
    if nuevas: t.log(f"lámparas de pie encontradas en armarios de GroundingDINO: {len(nuevas)}")
    return nuevas


def medida_sanitario(tipo, b, B):
    """caja creíble de un inodoro o una bañera, pegada a su pared; None si no tiene sentido"""
    larg, corto, alto = max(b["sx"], b["sy"]), min(b["sx"], b["sy"]), b["z1"]
    lim = {"inodoro": (0.25, 1.0, 0.3, 1.25), "banera": (0.7, 2.1, 0.3, 1.0), "lavabo": (0.2, 1.3, 0.6, 1.25)}[tipo]
    if not (lim[0] <= larg <= lim[1] and lim[2] <= alto <= lim[3]): return None
    b = dict(b); d = {"x0": b["cx"] - B["x0"], "x1": B["x1"] - b["cx"], "y0": b["cy"] - B["y0"], "y1": B["y1"] - b["cy"]}; l = min(d, key=d.get)
    if tipo == "inodoro":   # fondo 0,68 desde la pared si la tiene detrás; ancho 0,38
        if d[l] > 0.75:                                                       # (25 dic) la caja de la casa no es su pared (un baño que se ve con el pasillo): se deja donde está y se arrima a la suya cuando se conozca la planta
            b.update(sx=0.38, sy=0.68, z0=0.0, z1=float(np.clip(alto, 0.72, 0.9)), suelto=True); return b
        sg = 1 if l.endswith("0") else -1
        if l[0] == "x": b.update(cx=B[l] + sg * 0.345, sx=0.68, sy=0.38)
        else: b.update(cy=B[l] + sg * 0.345, sx=0.38, sy=0.68)
        b.update(yaw=0.0, z0=0.0, z1=float(np.clip(alto, 0.72, 0.9)))
    elif tipo == "banera":
        sx, sy = (b["sx"], b["sy"]) if abs(np.sin(b["yaw"])) < 0.5 else (b["sy"], b["sx"]); L_ = float(np.clip(max(sx, sy), 1.2, 1.8)); A_ = float(np.clip(min(sx, sy), 0.68, 0.85))
        b.update(yaw=0.0, sx=L_ if sx >= sy else A_, sy=A_ if sx >= sy else L_, z0=0.0, z1=float(np.clip(alto, 0.5, 0.62)))
        for e, k in (("x", "cx"), ("y", "cy")): h = b["s" + e] / 2; b[k] = float(np.clip(b[k], B[e + "0"] + h, max(B[e + "0"] + h, B[e + "1"] - h)))
    return b


def rumbo_inodoro(P):
    """hacia dónde mira: de la cisterna (lo alto) a la taza (lo bajo) → [x, y] unitario, o None si no se ve una de las dos"""
    a, b = P[(P[:, 2] > 0.52) & (P[:, 2] < 0.95)], P[(P[:, 2] > 0.15) & (P[:, 2] < 0.45)]
    if min(len(a), len(b)) < 40: return None
    v = np.median(b[:, :2], 0) - np.median(a[:, :2], 0); n = float(np.hypot(*v)); return [float(v[0] / n), float(v[1] / n)] if n > 0.10 else None


def arrimar_inodoros(t, objs, muros):
    """(25 dic) con la planta de verdad: la cisterna, contra la pared que tiene detrás; el que no tiene ninguna cerca no es un inodoro. muros: [[xa, ya, xb, yb]] en sentido horario → los muebles que quedan"""
    fuera = []
    for o in objs:
        if o["tipo"] != "inodoro" or not (o["caja"].get("suelto") or o.get("mira")): continue
        b = o["caja"]; c = np.array([b["cx"], b["cy"]]); v = np.array(o["mira"]) if o.get("mira") else None; me = None
        for xa, ya, xb, yb in muros:
            a = np.array([xa, ya], float); e = np.array([xb, yb], float) - a; L = float(np.hypot(*e))
            if L < 0.3: continue
            e = e / L; n = np.array([e[1], -e[0]]); d, u = float((c - a) @ n), float((c - a) @ e)
            if not -0.1 < u < L + 0.1 or not -0.15 < d < 0.95: continue
            k = d + (0.6 * (1 - float(v @ n)) if v is not None else 0.0)       # cerca, y mirando hacia dentro de la habitación
            if me is None or k < me[0]: me = (k, a, e, n, u, L, d)
        b.pop("suelto", None)
        if me is None: fuera.append(o); t.log("inodoro en medio de la nada: fuera"); continue
        _, a, e, n, u, L, d = me; u = float(np.clip(u, min(0.24, L / 2), max(L - 0.24, L / 2))); p = a + e * u + n * 0.345; b.update(cx=float(p[0]), cy=float(p[1]), sx=0.38, sy=0.68, yaw=float(np.arctan2(e[1], e[0])))
        o["frente"] = "y0"; t.log(f"inodoro contra su pared, a {d:.2f} m")
    return [o for o in objs if not any(o is f for f in fuera)]


def sanitarios(t, insts, objetos, sub, X, C, med, f_voto, cams):
    """(23 dic) inodoro, lavabo y bañera del detector propio. Van al final: no quitan puntos a ningún mueble. Lo que estaba en el sitio
    del inodoro o la bañera con otro nombre (una «silla», una «mesa») era él mismo y se quita; el lavabo va encima de su mueble."""
    B = med["caja"]; nuevos = []; quitar = set()
    for ins in sorted(insts, key=lambda i: -i["n"]):
        if ins["n"] < int(CFG.get("sanitario_min", 3)): continue
        mv = min(4, max(1, int(round(ins["n"] * f_voto)))); I = np.array([sub[i] for i, v in ins["votos"].items() if v >= mv], int)
        if len(I) < 150: continue
        tp = ins["tipo"]; b = medida_sanitario(tp, obb_xy(X[I]), B)
        if b is None or any(o["tipo"] == tp and np.hypot(o["caja"]["cx"] - b["cx"], o["caja"]["cy"] - b["cy"]) < 0.6 for o in nuevos): continue
        lum = C[I].astype(float).mean(1); mi_ = rumbo_inodoro(X[I]) if tp == "inodoro" else None; o = dict(id=0, tipo=tp, nombre=NOMBRE_ES[tp], fuentes=["propio"], confianza=round(ins["tipos"][tp] / ins["n"], 2) if tp in ins["tipos"] else 0.4, detecciones=ins["n"], votos_tipo={},
                 puntos=int(len(I)), caja=b, color=[int(v) for v in np.median(C[I][lum >= np.percentile(lum, 50)], 0)], idx=I.tolist(), **(dict(mira=mi_) if mi_ else {}))
        if tp == "lavabo":
            for q in objetos:
                if q["tipo"] in ("mueble_bajo", "armario", "mesa", "mesita") and _cubre(b, q["caja"]) > 0.5 and abs(q["caja"]["z1"] - b["z1"]) < 0.35:
                    o["sobre"] = True; b["z1"] = q["caja"]["z1"]; b["yaw"] = q["caja"]["yaw"]; k = min(q["caja"]["sx"], q["caja"]["sy"]) - 0.06
                    b["sx"], b["sy"] = min(b["sx"], 0.55 if q["caja"]["sx"] >= q["caja"]["sy"] else k), min(b["sy"], k if q["caja"]["sx"] >= q["caja"]["sy"] else 0.55); o["mueble"] = q["id"]; break
        else:
            # (23 dic noche) el banco cazó una bañera inventada encima de una silla de verdad (42898752: 81,6 → 40,8): si el mueble que hay en el sitio
            # se detectó más veces que la pieza de baño, manda el mueble; y una bañera sola, sin inodoro, necesita verse mucho
            en_sitio = [q for q in objetos if q["tipo"] in ("silla", "sillon", "mesa", "mesita", "sofa", "cama", "electrodomestico", "mueble_bajo") and _cubre(q["caja"], b) > 0.6]
            if any(q.get("detecciones", 0) >= ins["n"] for q in en_sitio): continue
            if tp == "banera" and ins["n"] < 8 and not any(i_["tipo"] == "inodoro" and i_["n"] >= 3 for i_ in insts): continue
            quitar.update(id(q) for q in en_sitio)
        nuevos.append(o)
    if not nuevos: return objetos
    objetos = [o for o in objetos if id(o) not in quitar]; viejo = {o["id"]: o for o in objetos}
    sig = max(viejo, default=-1) + 1
    for k, o in enumerate(nuevos): o["id"] = sig + k
    if CFG.get("recortes", True): vistas_y_recortes(t, nuevos, X)
    nombres_unicos(nuevos); t.log("baño: " + ", ".join(o["nombre"] for o in nuevos) + (f"; {len(quitar)} mueble(s) que eran eso, quitados" if quitar else "")); return objetos + nuevos


def visto_y_no_detectado(t, objetos, X, elegidas):
    """(10 dic, parte 3D) un mueble de verdad lo detecta el detector en buena parte de las fotos DE DETECCIÓN en que se ve
    entero y sin tapar. Si se ve en muchas (≥ visto_min) y se detecta en pocas (detecciones / vistas < visto_frac), es un
    invento: armarios colgados que son sombras o cuadros, sillas fantasma. A diferencia de poco_visto (que usa las vistas
    de vistas_y_recortes), cuenta sobre las mismas fotos en que se detectó y no necesita los recortes (sirve en el banco)."""
    fr = float(CFG.get("visto_frac", 0.8))   # PC 39 casas (modelo v2): 58,4 → 58,8 (entreno 58,7 → 59,5; prueba 58,1 → 58,4)
    # (11 dic noche, RT-DETRv2 + geometría nueva) 0,4 → 0,8: entreno 61,0 → 62,0 · prueba 58,2 → 59,0 · todas 59,38 → 60,24
    # (0,9 → 60,54; 1,0 → 60,6; 1,2 → 59,0: se coge 0,8, lejos del bajón). En el salón de Pol no quita nada hasta 0,9.
    if not fr or not objetos: return objetos
    fs, vmin = float(CFG.get("visto_frac_silla", fr * 0.7)), int(CFG.get("visto_min", 4))   # visto_min 6 → 4 (11 dic): 60,24 → 60,42 (3: 60,42; 5: 60,39). Silla 0,7 daba 60,61 pero en el salón de Pol quitaba una silla de verdad (7 det. / 11 fotos): se queda 0,56
    # (13 dic) umbral aparte para mesas: con 0,8 quitaba mesas de verdad. 39 casas (RT-DETRv2): 60,72 → 60,86, sube 1 y no baja ninguna
    fm = float(CFG.get("visto_frac_mesa", min(fr, 0.6)))
    rng = np.random.default_rng(1); muestras = []
    for o in objetos:
        I = np.array(o["idx"]); muestras.append(X[I[rng.choice(len(I), min(len(I), 150), replace=False)]])
    todos = np.concatenate(muestras); cortes = np.cumsum([0] + [len(m_) for m_ in muestras])
    vistas = np.zeros(len(objetos), int)
    for c in elegidas:
        ok, *_ = g.visibles(c, todos)
        for k in range(len(objetos)):
            if ok[cortes[k]:cortes[k + 1]].mean() >= 0.6: vistas[k] += 1
        c.libre()
    fuera = []
    for o, v in zip(objetos, vistas):
        o["vistas_det"] = int(v)
        if o["tipo"] in SIN_FILTRO or v < vmin: continue
        if o.get("detecciones", 99) / v < {"silla": fs, "mesa": fm}.get(o["tipo"], fr): fuera.append(o)
    if fuera: t.log("visto y no detectado (quitado): " + ", ".join(f'{o["tipo"]} ({o["detecciones"]}/{o["vistas_det"]})' for o in fuera))
    return [o for o in objetos if not any(o is f for f in fuera)]


def poco_visto(t, objetos, frac_det):
    """(9 dic 23:30, config "poco_visto") mueble que sale ENTERO en muchas fotos (n_vistas ≥ 12) pero que el detector casi
    nunca ve (detecciones / fotos de detección donde sale < 0,4; sillas < 0,3, que se tapan con la mesa): es un invento
    (armarios colgados, sillas y sillones fantasma). frac_det = fotos de detección / fotos (en ARKit 90/180 = 0,5), para
    que no dependa de cuántas fotos tenga el vídeo. Necesita n_vistas (vistas_y_recortes); el afinador no lo usa.
    SIMULADO con el comprobador sobre las rondas PC 28+29 (40 casas): media 43,2 → 44,6 (entreno 52,2 → 54,0;
    prueba 37,2 → 38,4), ninguna casa baja."""
    if not CFG.get("poco_visto", True): return objetos
    N, r, rs = int(CFG.get("poco_visto_n", 12)), float(CFG.get("poco_visto_frac", 0.4)), float(CFG.get("poco_visto_silla", 0.3))
    fuera = []
    for o in objetos:
        nv = o.get("n_vistas")
        if o["tipo"] in SIN_FILTRO or o.get("balda") or nv is None or nv < N: continue   # las baldas salen por la forma, no por el detector
        if o.get("detecciones", 99) / (nv * frac_det) < (rs if o["tipo"] == "silla" else r): fuera.append(o)
    if fuera:
        t.log("poco visto (quitado): " + ", ".join(f'{o["tipo"]} ({o.get("detecciones")} det. / {o["n_vistas"]} fotos)' for o in fuera))
    return [o for o in objetos if not any(o is f for f in fuera)]


def _rect(c):
    co, si = np.cos(c["yaw"]), np.sin(c["yaw"])
    return np.array([(c["cx"] + a * c["sx"] / 2 * co - d * c["sy"] / 2 * si, c["cy"] + a * c["sx"] / 2 * si + d * c["sy"] / 2 * co)
                     for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def _iou_planta(ca, cb, paso=0.02):
    pa, pb = _rect(ca), _rect(cb); pts = np.vstack([pa, pb]); lo, hi = pts.min(0), pts.max(0)
    G = np.stack(np.meshgrid(np.arange(lo[0], hi[0], paso), np.arange(lo[1], hi[1], paso)), -1).reshape(-1, 2)
    def den(p):
        ok1 = np.ones(len(G), bool); ok2 = np.ones(len(G), bool)
        for i in range(4):
            a, b = p[i], p[(i + 1) % 4]; cr = (b[0] - a[0]) * (G[:, 1] - a[1]) - (b[1] - a[1]) * (G[:, 0] - a[0])
            ok1 &= cr >= 0; ok2 &= cr <= 0
        return ok1 | ok2
    da, db = den(pa), den(pb); u = (da | db).sum()
    return (da & db).sum() / u if u else 0.0


def filtrar_sobrantes(objetos):
    """Muebles que sobran, al final de todo:
    - sillas_repetidas: una silla con más de esa parte de su planta dentro de otra silla más grande es la misma silla;
    - armario_area_min: «armarios» de menos de esos m² de planta.
    6.ª ronda (14 dic, 39 casas): sillas_repetidas 0,5 → 63,07 a 63,19 (suben 2, baja 1): ACTIVADA. armario_area_min 0,15
    → 62,71 (una casa −16,6, aunque el simulador daba subida): APAGADA."""
    U, A = float(CFG.get("sillas_repetidas", 0.5)), float(CFG.get("armario_area_min", 0))
    if A: objetos = [o for o in objetos if not (o["tipo"] == "armario" and o["caja"]["sx"] * o["caja"]["sy"] < A)]
    Z = float(CFG.get("armario_z0_max", 0))   # «armarios» que empiezan por encima de esa altura (apagada)
    if Z: objetos = [o for o in objetos if not (o["tipo"] == "armario" and o["caja"]["z0"] > Z)]
    if U:
        sillas, fuera = [], set()
        for o in sorted((o for o in objetos if o["tipo"] == "silla"), key=lambda o: -o["caja"]["sx"] * o["caja"]["sy"]):
            if any(_cubre(o["caja"], x["caja"]) > U for x in sillas): fuera.add(id(o))
            else: sillas.append(o)
        objetos = [o for o in objetos if id(o) not in fuera]
    return objetos


def _cubre(ca, cb, paso=0.02):
    """parte de la planta de ca que queda dentro de cb"""
    pa, pb = _rect(ca), _rect(cb); lo, hi = pa.min(0), pa.max(0)
    G = np.stack(np.meshgrid(np.arange(lo[0], hi[0], paso), np.arange(lo[1], hi[1], paso)), -1).reshape(-1, 2)
    def den(p):
        cr = np.stack([(p[(i + 1) % 4][0] - p[i][0]) * (G[:, 1] - p[i][1]) - (p[(i + 1) % 4][1] - p[i][1]) * (G[:, 0] - p[i][0]) for i in range(4)])
        return (cr >= 0).all(0) | (cr <= 0).all(0)
    da = den(pa)
    return (da & den(pb)).sum() / max(1, da.sum())


def quitar_ruido(t, objetos):
    """Muebles que son ruido del detector (banco de casas, ronda 9):
    - vistos en muy pocas fotos (≤ 4 detecciones) y con poca confianza (< 0,35): casi siempre inventados;
    - dos muebles del MISMO tipo que se pisan en planta (IoU > 0,3): es el mismo mueble partido → se queda el grande."""
    dmax, cmin = CFG.get("ruido_detecciones", 3), CFG.get("ruido_confianza", 0.35)
    fuera = set()
    for k, o in enumerate(objetos):
        # (9 dic 16:30) un mueble de cocina o armario LARGO (≥ 1,2 m) no es ruido aunque se vea poco (cocina 47429788: una fila
        # de muebles de 1,76 m vista en 2 fotos se quitaba)
        grande = o["tipo"] in ("armario", "mueble_bajo") and max(o["caja"]["sx"], o["caja"]["sy"]) >= 1.2 and CFG.get("ruido_respeta_grandes", True)
        if o["tipo"] not in SIN_FILTRO and o.get("detecciones", 99) <= dmax and o.get("confianza", 1) < cmin and not grande: fuera.add(k)
    for i, a in enumerate(objetos):
        for j, b in enumerate(objetos):
            if i >= j or i in fuera or j in fuera or a["tipo"] != b["tipo"]: continue
            if _iou_planta(a["caja"], b["caja"]) > 0.3:
                fuera.add(j if a["caja"]["sx"] * a["caja"]["sy"] >= b["caja"]["sx"] * b["caja"]["sy"] else i)
    if fuera:
        t.log("ruido quitado: " + ", ".join(f'{objetos[k]["tipo"]} (conf {objetos[k].get("confianza")}, {objetos[k].get("detecciones")} det.)' for k in sorted(fuera)))
    objetos = [o for k, o in enumerate(objetos) if k not in fuera]
    for k, o in enumerate(objetos): o["id"] = k
    return objetos


GRUPOS = [{"sofa", "sillon", "cama"}, {"mueble_bajo", "armario", "estanteria", "mesa", "electrodomestico"}, {"tele"}, {"silla"},
          {"escalera"}, {"radiador"}, {"cortina"}, {"lampara_techo"}, {"lampara_pie"}, {"planta"}, {"alfombra"}]


def sillas_dobles(t, objetos, X, grupos, sub):
    """(23 dic, aviso de Pol: «a veces duplica sillas») En 75 salas, la mitad de las sillas inventadas estaban a menos de 90 cm de una buena.
    1) «silla» que es solo una lámina a la altura de una mesa: es lo que hay encima (teclado, mantel), no una silla.
    2) dos trozos que juntos miden lo que UNA silla: son la misma (el respaldo por un lado y el asiento por otro).
    3) dos trozos que el detector coge a la vez con una sola máscara y nunca vio por separado en la misma foto: la misma."""
    es = lambda o: o["tipo"] in ("silla", "sillon") and o.get("idx") is not None and max(o["caja"]["sx"], o["caja"]["sy"]) < 1.0; fuera = []
    for o in objetos:
        if not es(o) or o["tipo"] != "silla": continue
        z = X[np.array(o["idx"])][:, 2]; a, m, b = np.percentile(z, [8, 50, 95])
        if a > 0.58 and b - a < 0.24 and b < 1.15: fuera.append(o); t.log(f"{o.get('nombre', 'silla')} quitada: solo es una capa de {100 * (b - a):.0f} cm a {m:.2f} m de alto (cosas sobre una mesa)")
    objetos = [o for o in objetos if not any(o is f for f in fuera)]
    L = [o for o in objetos if es(o)]; pos = {int(v): k for k, v in enumerate(sub)}; loc = {id(o): {pos[i] for i in o["idx"] if i in pos} for o in L}
    G = [g_ for g_ in grupos if g_["tipo"] in ("silla", "sillon", "taburete", "sofa")]
    seguir = True
    while seguir:
        seguir = False
        for i, a in enumerate(L):
            for b in L[i + 1:]:
                ca, cb = a["caja"], b["caja"]
                if math.hypot(ca["cx"] - cb["cx"], ca["cy"] - cb["cy"]) > 0.95: continue
                P = X[np.array(a["idx"] + b["idx"])]; lo, hi = np.percentile(P[:, :2], 2, axis=0), np.percentile(P[:, :2], 98, axis=0); u = obb_xy(P[(P[:, :2] >= lo).all(1) & (P[:, :2] <= hi).all(1)]); cabe = max(u["sx"], u["sy"]) < 0.72 and min(u["sx"], u["sy"]) < 0.68
                A, B = loc[id(a)], loc[id(b)]; una, por = 0, {}
                for g_ in G:
                    qa, qb = len(g_["idx"] & A) / max(1, len(A)), len(g_["idx"] & B) / max(1, len(B))
                    if qa > 0.25 and qb > 0.25: una += 1
                    elif (qa > 0.2 and qb < 0.05) or (qb > 0.2 and qa < 0.05): por.setdefault(g_.get("foto"), set()).add("a" if qa > qb else "b")
                sep = sum(len(v) == 2 for k, v in por.items() if k)          # fotos con dos sillas señaladas a la vez, una en cada trozo: son dos de verdad
                if not (cabe and sep < 2 or una >= 2 and sep == 0): continue
                g_, c_ = (a, b) if (a.get("detecciones", 0), len(a["idx"])) >= (b.get("detecciones", 0), len(b["idx"])) else (b, a)
                g_["idx"] = sorted(set(g_["idx"]) | set(c_["idx"])); g_["caja"] = obb_xy(X[np.array(g_["idx"])]); g_["puntos"] = len(g_["idx"]); loc[id(g_)] = A | B
                t.log(f"dos trozos de la misma silla unidos (a {100 * math.hypot(ca['cx'] - cb['cx'], ca['cy'] - cb['cy']):.0f} cm; {una} fotos con una sola máscara, {sep} con dos)")
                objetos = [o for o in objetos if o is not c_]; L = [o for o in L if o is not c_]; seguir = True; break
            if seguir: break
    return objetos


def mismo_grupo(a, b):
    return any(a in g_ and b in g_ for g_ in GRUPOS)


def crecer_y_unir(objetos, X, C, cand, sub, med, basura=None):
    if not objetos: return objetos
    Q = X[cand]; lo = Q.min(0); vs = 0.03
    ij = np.floor((Q - lo) / vs).astype(int); dims = ij.max(0) + 1
    occ = np.zeros(dims, np.int32); np.add.at(occ, tuple(ij.T), 1); occ = occ >= 2
    if basura is not None and len(basura):   # los muebles no crecen hacia el gato, la cama del gato, los trastos…
        bij = np.clip(np.floor((X[basura] - lo) / vs).astype(int), 0, dims - 1)
        prohib = np.zeros(dims, bool); prohib[tuple(bij.T)] = True
        occ &= ~ndimage.binary_dilation(prohib, iterations=1)
    lab = np.zeros(dims, np.int32)
    pos = {int(s_): k for k, s_ in enumerate(cand)}
    for o in objetos:
        k = np.array([pos[i] for i in o["idx"] if i in pos], int)
        if len(k): lab[tuple(ij[k].T)] = o["id"] + 1
    for _ in range(7):   # hasta ~20 cm
        dil = ndimage.grey_dilation(lab, size=(3, 3, 3))
        nuevo = (lab == 0) & occ & (dil > 0)
        if not nuevo.any(): break
        lab[nuevo] = dil[nuevo]
    pl = lab[tuple(ij.T)]
    for o in objetos:
        o["idx"] = cand[pl == o["id"] + 1].tolist()
    # unir trozos del mismo mueble (el sofá visto por partes, la mesa partida…)
    def caja_de(o): return obb_xy(X[np.array(o["idx"])])
    def aabb(o):
        P_ = X[np.array(o["idx"])][:, :2]; lo_, hi_ = np.percentile(P_, 3, 0), np.percentile(P_, 97, 0)
        return (lo_[0], hi_[0], lo_[1], hi_[1])
    for o in objetos: o["caja"] = caja_de(o) if len(o["idx"]) > 50 else o["caja"]
    unido = True
    while unido:
        unido = False
        for a in objetos:
            for b in objetos:
                if a is b or not a["idx"] or not b["idx"] or not mismo_grupo(a["tipo"], b["tipo"]): continue
                if CFG.get("gdino_armario_lampara") and (a.get("fuentes") == ["gdino"]) != (b.get("fuentes") == ["gdino"]) \
                        and "armario" in (a["tipo"], b["tipo"]): continue   # no mezclar sus armarios con los muebles del propio
                A, B = a["caja"], b["caja"]
                ra, rb = aabb(a), aabb(b)
                ix = max(0, min(ra[1], rb[1]) - max(ra[0], rb[0]) + 0.04); iy = max(0, min(ra[3], rb[3]) - max(ra[2], rb[2]) + 0.04)
                pequeño = min((ra[1] - ra[0]) * (ra[3] - ra[2]), (rb[1] - rb[0]) * (rb[3] - rb[2])) + 1e-6
                iz = max(0, min(A["z1"], B["z1"]) - max(A["z0"], B["z0"]))
                if ix * iy / pequeño > 0.35 and iz > 0.3 * min(A["z1"] - A["z0"], B["z1"] - B["z0"]):
                    grande, chico = (a, b) if len(a["idx"]) >= len(b["idx"]) else (b, a)
                    grande["idx"] = grande["idx"] + chico["idx"]; chico["idx"] = []
                    grande["detecciones"] = grande.get("detecciones", 1) + chico.get("detecciones", 1)
                    if chico["tipo"] == "sofa": grande["tipo"] = "sofa"
                    grande["caja"] = caja_de(grande); unido = True
    objetos = [o for o in objetos if len(o["idx"]) > 300]
    # trozos pequeños metidos dentro de un mueble más grande (un trozo de mesa que salió como "silla"): se lo come el grande
    def zr(o):
        z = X[np.array(o["idx"])][:, 2]; return np.percentile(z, 2), np.percentile(z, 98)
    # (9 dic 17:30) una silla que el detector ha visto MUCHAS veces (≥ 6 fotos; con 5 bajaba la cocina 47429788) es una silla de verdad, aunque esté metida bajo la
    # mesa: no se la come la mesa ni otro mueble que no sea silla/sofá (salón 45663218: 3 sillas del comedor dentro de la «mesa»;
    # 47670291, 47429799: 2 cada una). Del sofá SÍ se deja comer (salón 47670315: un cojín visto como «silla» salía de más).
    N_SF = int(CFG.get("sillas_fuertes", 4))   # afinador 9 dic (con min_puntos 400 y ruido 3: entreno 51,1→51,8, prueba 37,6→37,9)
    def fuerte(o): return N_SF > 0 and o["tipo"] in ("silla", "sillon") and o.get("detecciones", 0) >= N_SF
    cambio = True
    while cambio:
        cambio = False
        objetos.sort(key=lambda o: -len(o["idx"]))
        for i, chico in enumerate(objetos):
            if not chico["idx"] or chico["tipo"] == "tele": continue   # la tele nunca se la come otro mueble
            Pc = X[np.array(chico["idx"])]; zc = zr(chico)
            for grande in objetos[:i]:
                if not grande["idx"] or len(grande["idx"]) < 2 * len(chico["idx"]): continue
                if fuerte(chico) and grande["tipo"] not in ("silla", "sillon", "sofa", "cama"): continue
                ra = aabb(grande); zg = zr(grande)
                dentro = ((Pc[:, 0] > ra[0] - 0.05) & (Pc[:, 0] < ra[1] + 0.05) & (Pc[:, 1] > ra[2] - 0.05) & (Pc[:, 1] < ra[3] + 0.05)).mean()
                bajo = zc[0] >= zg[0] - 0.05 and zc[1] <= zg[1] + 0.05
                fragmento = (zc[1] - zc[0]) < 0.4 or len(chico["idx"]) < 6000
                if dentro > 0.6 and bajo and (fragmento or mismo_grupo(chico["tipo"], grande["tipo"])):
                    grande["idx"] = grande["idx"] + chico["idx"]; chico["idx"] = []; grande["caja"] = caja_de(grande); cambio = True
                    break
    objetos = [o for o in objetos if len(o["idx"]) > 300]
    # trozos planos pegados a otro mueble con la tapa a la misma altura (el otro extremo de la mesa, media fila del radiador)
    # y piezas de un sofá en L (chaise longue, la manta encima): se unen al grande
    def hueco(ra, rb):
        return max(ra[0] - rb[1], rb[0] - ra[1], ra[2] - rb[3], rb[2] - ra[3], 0)
    BLANDO = ("sofa", "sillon", "cama")
    cambio = True
    while cambio:
        cambio = False
        objetos.sort(key=lambda o: -len(o["idx"]))
        for i, chico in enumerate(objetos):
            if not chico["idx"]: continue
            zc = zr(chico); rc = aabb(chico); alto_c = zc[1] - zc[0]
            for grande in objetos[:i]:
                if not grande["idx"]: continue
                zg = zr(grande); rg = aabb(grande); gap = hueco(rc, rg)
                sofa = chico["tipo"] in BLANDO and grande["tipo"] in BLANDO and gap < 0.12 and zc[1] < 1.1
                tapa = gap < 0.06 and abs(zc[1] - zg[1]) < 0.08 and alto_c < 0.4 and grande["tipo"] not in BLANDO and not fuerte(chico)
                if sofa or tapa:
                    grande["idx"] = grande["idx"] + chico["idx"]; chico["idx"] = []; grande["caja"] = caja_de(grande)
                    if sofa: grande["tipo"] = "sofa"
                    cambio = True; break
    objetos = [o for o in objetos if len(o["idx"]) > 300]
    # la mesa blanca casi no da puntos en el centro de la tapa: unir trozos de tapa alineados (a la misma altura) aunque haya hueco
    cambio = True
    while cambio:
        cambio = False
        objetos.sort(key=lambda o: -len(o["idx"]))
        for grande in objetos:
            if grande["tipo"] not in ("mesa", "mesita") or not grande["idx"]: continue
            zg = zr(grande); rg = aabb(grande)
            for chico in objetos:
                if chico is grande or not chico["idx"] or chico["tipo"] not in ("mesa", "mesita", "silla", "otro") or fuerte(chico): continue
                zc = zr(chico); rc = aabb(chico)
                # (9 dic 17:30) dos trozos de «mesa» que se tocan o se pisan en planta (hueco < 5 cm), con lo alto a una altura
                # parecida (± 15 cm: los respaldos de las sillas pegadas suben el 98 %) y que juntos no pasan de 2,5 m, son la misma
                # mesa aunque cada trozo lleve sus patas (comedor 44358397: la mesa salía en 3 trozos al no comerse ya las sillas)
                alta_ok = (chico["tipo"] in ("mesa", "mesita") and CFG.get("mesa_trozos_altos", True)
                           and hueco(rc, rg) < CFG.get("mesa_trozos_hueco", 0.05) and abs(zc[1] - zg[1]) <= 0.15
                           and max(max(rc[1], rg[1]) - min(rc[0], rg[0]), max(rc[3], rg[3]) - min(rc[2], rg[2])) <= 2.5)
                if not alta_ok and (zc[1] - zc[0] > 0.4 or abs(zc[1] - zg[1]) > 0.12): continue
                solx = min(rc[1], rg[1]) - max(rc[0], rg[0]); soly = min(rc[3], rg[3]) - max(rc[2], rg[2])
                gx = max(rc[0] - rg[1], rg[0] - rc[1], 0); gy = max(rc[2] - rg[3], rg[2] - rc[3], 0)
                ok = alta_ok or (solx > 0.5 * (rc[1] - rc[0]) and gy < 0.7) or (soly > 0.5 * (rc[3] - rc[2]) and gx < 0.7)
                if ok:
                    grande["idx"] = grande["idx"] + chico["idx"]; chico["idx"] = []; grande["caja"] = caja_de(grande)
                    cambio = True; break
            if cambio: break
    # dos "sillas" casi en el mismo sitio son la misma silla vista a trozos
    objetos.sort(key=lambda o: -len(o["idx"]))
    for i, a in enumerate(objetos):
        if a["tipo"] != "silla" or not a["idx"]: continue
        for b_ in objetos[i + 1:]:
            if b_["tipo"] != "silla" or not b_["idx"]: continue
            if np.hypot(a["caja"]["cx"] - b_["caja"]["cx"], a["caja"]["cy"] - b_["caja"]["cy"]) < CFG.get("sillas_juntar", 0.3):
                a["idx"] = a["idx"] + b_["idx"]; b_["idx"] = []; a["caja"] = caja_de(a)
    # basura: trocitos casi planos pegados AL SUELO. (9 dic 18:10) Si lo plano está en alto no es basura: de una cama a menudo solo
    # se ve el colchón (todo a ~0,55 m) y se tiraba entera (dormitorio 42898714: cama vista 18 veces y nota 0).
    objetos = [o for o in objetos if len(o["idx"]) > 300 and (o["tipo"] == "alfombra" or zr(o)[1] - zr(o)[0] > 0.15 or zr(o)[0] > 0.3)]
    # (9 dic 19:00) muebles de cocina de abajo + armarios colgados de arriba salían como UN armario del suelo al techo (en 4 casas
    # del banco faltaban los altos). Si entre 0,7 y 1,8 m hay una franja de ≥ 20 cm casi sin puntos (la pared de la encimera),
    # se parte en dos: el de abajo y el colgado.
    for o in list(objetos):
        if o["tipo"] not in ("armario", "mueble_bajo", "electrodomestico") or not CFG.get("partir_altos", True): continue
        I = np.array(o["idx"]); z = X[I, 2]
        if np.percentile(z, 98) - np.percentile(z, 2) < float(CFG.get("partir_rango", 1.6)): continue
        h_, e_ = np.histogram(z, bins=np.arange(0, 2.8, 0.05))
        vacio = h_ <= float(CFG.get("partir_vacio", 0.03)) * h_.max()   # (10 dic) el hueco entre encimera y muebles altos tiene cosas (azulejo, hervidor)
        mejor = None; k = 0
        while k < len(h_):
            if vacio[k] and 0.7 <= e_[k] <= 1.8:
                j = k
                while j + 1 < len(h_) and vacio[j + 1]: j += 1
                if (j - k + 1) * 0.05 >= float(CFG.get("partir_hueco", 0.2)) and (mejor is None or j - k > mejor[1] - mejor[0]): mejor = (k, j)
                k = j + 1
            else: k += 1
        if not mejor: continue
        z_a, z_b = e_[mejor[0]], e_[mejor[1] + 1]
        abajo, arriba = I[z < z_a], I[z > z_b]
        if len(abajo) < 300 or len(arriba) < 300: continue
        alto_ = dict(o); alto_["idx"] = arriba.tolist(); alto_["tipo"] = "armario"; alto_["colgado"] = True; alto_["caja"] = caja_de(alto_)
        o["idx"] = abajo.tolist(); o["caja"] = caja_de(o)
        if o["tipo"] == "armario" and o["caja"]["z1"] < 1.1: o["tipo"] = "mueble_bajo"
        objetos.append(alto_)
    # lámpara de pie pegada a otra cosa (una balda de la pared, una planta): separar la columna que baja hasta el suelo
    for o in list(objetos):
        b = o["caja"]
        if o["tipo"] not in ("estanteria", "armario", "otro", "planta") or b["z1"] < 1.4: continue
        I = np.array(o["idx"]); P_ = X[I]; celda = np.floor(P_[:, :2] / 0.05).astype(int)
        claves, inv = np.unique(celda, axis=0, return_inverse=True); inv = inv.ravel()
        zmin = np.full(len(claves), 9.0); zmax = np.full(len(claves), -9.0)
        np.minimum.at(zmin, inv, P_[:, 2]); np.maximum.at(zmax, inv, P_[:, 2])
        col = ((zmax - zmin) > max(0.9, 0.6 * (b["z1"] - b["z0"]))) & (zmin < 1.0)   # columna de verdad: alta y que baja hacia el suelo
        if not col.any(): continue
        cc = claves[col]; ancho = (cc.max(0) - cc.min(0) + 1) * 0.05
        if ancho.max() > 0.35: continue
        cerca = np.zeros(len(claves), bool)
        for k in np.where(col)[0]: cerca |= np.abs(claves - claves[k]).max(1) <= 1
        en_col = cerca[inv]
        if en_col.sum() < 150 or (~en_col).sum() < 150: continue
        lamp = dict(o); lamp["idx"] = I[en_col].tolist(); lamp["tipo"] = "lampara_pie"; lamp["caja"] = caja_de(lamp); lamp["caja"]["z0"] = 0.0
        o["idx"] = I[~en_col].tolist(); o["caja"] = caja_de(o)
        objetos.append(lamp)
    # reglas de sentido común con las medidas
    B = med["caja"]
    for o in objetos:
        b = o["caja"]; larg = max(b["sx"], b["sy"]); alto = b["z1"] - b["z0"]
        d_pared = min(abs(b["cx"] - B["x0"]), abs(B["x1"] - b["cx"]), abs(b["cy"] - B["y0"]), abs(B["y1"] - b["cy"])) - min(b["sx"], b["sy"]) / 2
        if o["tipo"] == "sillon" and larg < 0.8: o["tipo"] = "silla"
        if o["tipo"] in ("cama", "sillon", "sofa") and larg > 1.2 and alto < 1.3:
            # cama o sofá por DÓNDE está lo alto: el sofá tiene el respaldo en un lado LARGO, la cama el cabecero en uno CORTO
            # (antes toda «cama» baja pasaba a sofá y en los dormitorios las camas salían como sofás)
            lado = lado_alto(X[np.array(o["idx"])], b); v_ = o.get("votos_tipo", {})
            # (banco de casas, tarea de las 08:20) nunca «cama» si el detector no la vio NI UNA vez como cama: en el salón
            # 41254555 el sofá de 3 plazas y la mesa del comedor con sus sillas salían «cama» solo por la forma
            if lado == "corto" and min(b["sx"], b["sy"]) > 0.8 and v_.get("cama", 0) > 0: o["tipo"] = "cama"
            elif lado == "largo": o["tipo"] = "sofa"
            elif larg >= 1.7 and min(b["sx"], b["sy"]) >= 0.85 and v_.get("cama", 0) > 0 and v_.get("cama", 0) >= v_.get("sofa", 0):
                o["tipo"] = "cama"   # del tamaño de una cama y el detector la vio más como cama que como sofá
            elif o["tipo"] == "sillon": o["tipo"] = "sofa"
        # tamaños imposibles para su tipo (banco de casas: «sofás» de 0,7 m que eran sillas, «camas» de 1,1 m…)
        corto_ = min(b["sx"], b["sy"])
        v_ = o.get("votos_tipo", {}); cama_ = v_.get("cama", 0) / max(1e-9, sum(v_.values()))
        # cama vista solo en parte (la colcha tapa un trozo, o queda al borde del vídeo): si el detector la ve casi siempre como
        # cama, ancha y baja, se queda cama aunque mida menos de 1,6 m (dormitorio 41159586: dos camas de 2,15 m vistas de 1,4 m)
        # (tarea de las 10:20) solo si mide MENOS de una cama entera (< 1,6 m): en el salón 45663218 un sofá de 2,13 × 0,86 con
        # un solo voto «cama» pasaba a cama y la casa bajó de 16,7 a 13,4. Con ≥ 1,6 m ya decide la forma (respaldo/cabecero).
        cama_parcial = cama_ >= 0.7 and corto_ >= 0.8 and b["z1"] < 0.9 and 1.2 <= larg < 1.6
        if cama_parcial and o["tipo"] in ("sofa", "sillon", "silla"): o["tipo"] = "cama"   # p. ej. el «respaldo» era la almohada
        if o["tipo"] == "cama" and (larg < 1.6 or corto_ < 0.75) and not cama_parcial:
            o["tipo"] = "silla" if larg < 0.85 else ("sofa" if larg >= 1.2 else "sillon")
        if o["tipo"] == "sofa" and larg < 1.0:
            o["tipo"] = "silla" if larg < 0.75 else "sillon"
        # comedores (banco de casas, tarea de las 04:20): las sillas pegadas salen como un «sofá» estrecho (fondo < 0,85 m;
        # los sofás de verdad del banco miden 0,88–1,1 de fondo) y la mesa con sus sillas alrededor sale como una «silla» enorme
        if o["tipo"] == "sofa" and corto_ < 0.85: o["tipo"] = "silla"
        if o["tipo"] == "silla" and corto_ > 0.9: o["tipo"] = "mesa"   # luego la mesa se recorta a su tablero (tapa_real)
        # (banco de casas, ronda PC 7) lo que dice el detector cuenta más que la forma cuando lo dice CLARO (> 50 % de los votos):
        # - «silla/sillón/sofá» de cama (≥ 1,2 × 0,6 m) que el detector ve sobre todo como cama: es la cama vista a medias
        #   (dormitorio 45261289: la cama salía en dos «sillas» de 1,3 y 1,7 m con todos los votos «cama»; 42899139: «sofá»)
        # - (más abajo) «silla» que el detector ve sobre todo como sofá: es un trozo de sofá → sillón (salón 47115358)
        tot_v = sum(v_.values()) or 1.0
        if o["tipo"] in ("silla", "sillon", "sofa") and v_.get("cama", 0) > 0.5 * tot_v and larg >= 1.2 and corto_ >= 0.6:
            o["tipo"] = "cama"
        # «sillas» imposibles (banco de casas, tarea de las 08:20: era lo que más SOBRABA, 18 en 9 de 16 casas):
        # más altas de 1,35 m (algo colgado en la pared), de menos de 28 cm de lado (un trozo; con 35 cm caía una silla de verdad medio tapada) o largas y estrechas
        # (> 1,2 m con < 0,5 m de fondo: el borde de otro mueble). Las sillas de verdad del banco: 0,40–0,95 m y hasta 1,17 m de alto.
        # (ronda PC 7) y de menos de 24 cm de fondo: un respaldo suelto o el canto de otro mueble (sobraban en 4 casas; la silla de
        # verdad más fina que se encuentra en el banco mide 27 cm de fondo)
        if o["tipo"] == "silla" and (b["z1"] > 1.35 or larg < 0.28 or corto_ < 0.24 or (larg > 1.2 and corto_ < 0.5)):
            o["tipo"] = "descartar"
        # (ronda PC 7) silla que el detector ve sobre todo como sofá → sillón (después de quitar las sillas imposibles: un canto
        # de sofá de 1,65 × 0,24 se tiene que ir, no pasar a sillón)
        if o["tipo"] == "silla" and v_.get("sofa", 0) > 0.5 * tot_v: o["tipo"] = "sillon"
        if o["tipo"] == "mesa" and min(b["sx"], b["sy"]) < float(CFG.get("mesa_estrecha_max", 0.35)) and larg > 0.8: o["tipo"] = "mueble_bajo" if b["z1"] < 0.95 else "armario"
        if o["tipo"] == "mueble_bajo" and b["z1"] > 1.0: o["tipo"] = "armario"
        # balda colgada en la pared: fina de fondo Y de poca altura. (9 dic 19:15) Si mide más de 50 cm de alto y está colgada
        # por encima de 1 m es un ARMARIO colgado del que solo se ve el frente (cocina 42899486: los 5 altos salían «estantería»
        # de 4–25 cm de fondo); se queda armario y luego llega hasta la pared (hasta_pared)
        if o["tipo"] == "armario" and min(b["sx"], b["sy"]) < 0.25 and b["z0"] > 0.4 and b["z1"] - b["z0"] < 0.5: o["tipo"] = "estanteria"
        if o["tipo"] == "estanteria" and not o.get("balda") and b["z0"] > 1.0 and b["z1"] - b["z0"] >= 0.5: o["tipo"] = "armario"; o["colgado"] = True
        if o["tipo"] == "tele" and min(b["sx"], b["sy"]) > 0.15 and CFG.get("tele_fina", True):
            # (9 dic 19:30) la tele es fina (≈ 8 cm) y suele estar contra la pared: la caja salía de 60–70 cm de fondo (lo que hay
            # delante o el mueble de debajo) y no cuadraba con la tele de verdad (faltaban teles en 3 casas y «sobraban» otras)
            c_, s_ = np.cos(b["yaw"]), np.sin(b["yaw"])
            corto = np.array([-s_, c_]) if b["sx"] >= b["sy"] else np.array([c_, s_])
            p_ = np.array([b["cx"], b["cy"]]); prof = min(b["sx"], b["sy"])
            dist = lambda q: min(q[0] - B["x0"], B["x1"] - q[0], q[1] - B["y0"], B["y1"] - q[1])
            sg = 1 if dist(p_ + corto * prof / 2) < dist(p_ - corto * prof / 2) else -1
            p_ = p_ + corto * sg * (prof - 0.08) / 2
            b["cx"], b["cy"] = float(p_[0]), float(p_[1])
            if b["sx"] >= b["sy"]: b["sy"] = 0.08
            else: b["sx"] = 0.08
        if o["tipo"] == "radiador":   # radiador: fino (≈10 cm) y pegado a la pared; empieza a unos 15 cm del suelo
            c_, s_ = np.cos(b["yaw"]), np.sin(b["yaw"])
            corto = np.array([-s_, c_]) if b["sx"] >= b["sy"] else np.array([c_, s_])
            p_ = np.array([b["cx"], b["cy"]]); prof = min(b["sx"], b["sy"])
            dist = lambda q: min(q[0] - B["x0"], B["x1"] - q[0], q[1] - B["y0"], B["y1"] - q[1])
            sg = 1 if dist(p_ + corto * prof / 2) < dist(p_ - corto * prof / 2) else -1
            nuevo = min(prof, 0.11); p_ = p_ + corto * sg * (prof - nuevo) / 2
            b["cx"], b["cy"] = float(p_[0]), float(p_[1])
            if b["sx"] >= b["sy"]: b["sy"] = nuevo
            else: b["sx"] = nuevo
            if b["z0"] > 0.2: b["z0"] = 0.15
            # el borde de arriba: donde la cantidad de puntos cae de golpe (lo de encima es pared o ruido)
            zz = X[np.array(o["idx"]), 2]; h_, e_ = np.histogram(zz, bins=np.arange(0, b["z1"] + 0.04, 0.02))
            if h_.max() > 0:
                vivos = np.where(h_ >= 0.25 * h_.max())[0]
                if len(vivos): b["z1"] = float(min(b["z1"], e_[vivos.max() + 1]))
        if o["tipo"] == "armario" and min(b["sx"], b["sy"]) < 0.38 and 0.7 <= larg <= 1.1 and b["z1"] - b["z0"] > 1.85 and b["z0"] < 0.1:
            # (9 dic 18:45) «armario» de 0,7–1,1 m de ancho, menos de 38 cm de fondo y más de 1,85 m de alto que llega al suelo:
            # es una PUERTA con su marco (sobraba un «armario» así en 7 de 16 casas). Probado sin lanzar: sube 2 casas, no baja ninguna.
            o["tipo"] = "puerta"
        if o["tipo"] in ("silla", "sillon", "sofa", "cama", "electrodomestico") and 0.05 < b["z0"] < 0.6:
            # (9 dic 18:35) también apoyan en el suelo: las patas casi nunca se ven (las tapa la mesa) y las sillas salían
            # 32 cm más bajas de lo que son (mediana del banco de casas, 34 sillas)
            b["z0"] = 0.0
        if o["tipo"] in ("armario", "mueble_bajo") and 0.05 < b["z0"] < 0.9:   # los muebles apoyan en el suelo (la parte de abajo suele quedar tapada por la mesa o las sillas)
            b["z0"] = 0.0
        if o["tipo"] in ("sofa", "sillon") and larg > 1.2:
            r_ = forma_sofa(X[np.array(o["idx"])], b)
            if isinstance(r_, tuple): o["partes"], o["respaldo"] = r_
        if o["tipo"] == "escalera":   # hacia dónde sube: la altura de lo más alto crece a lo largo del eje largo
            P_ = X[np.array(o["idx"])]; c_, s_ = np.cos(b["yaw"]), np.sin(b["yaw"])
            d_ = P_[:, :2] - [b["cx"], b["cy"]]; lx_ = d_[:, 0] * c_ + d_[:, 1] * s_
            if b["sy"] > b["sx"]: lx_ = -d_[:, 0] * s_ + d_[:, 1] * c_
            q = np.digitize(lx_, np.linspace(lx_.min(), lx_.max(), 9))
            zs = [np.percentile(P_[q == k, 2], 95) for k in range(1, 10) if (q == k).sum() > 50]
            if len(zs) > 3: o["sube"] = 1 if np.polyfit(np.arange(len(zs)), zs, 1)[0] > 0 else -1
        if o["tipo"] in ("estanteria", "armario", "otro") and b["z1"] > 1.4 and max(b["sx"], b["sy"]) < float(CFG.get("lampara_ancho_max", 0.45)) and min(b["sx"], b["sy"]) < float(CFG.get("lampara_fondo_max", 0.35)) and b["z0"] < 1.0:
            # alto y estrecho pero SIN baldas (ninguna superficie horizontal que cubra su planta): es una lámpara de pie, no una estantería.
            # (la de Pol, junto al sofá, salía como «estantería» porque el sofá le tapa la parte de abajo)
            zt_, _ = tapa_real(X[np.array(o["idx"])], b, desde=0.0, minimo=0.55)
            if zt_ is None:
                o["tipo"] = "lampara_pie"; b["z0"] = 0.0
        if o["tipo"] in ("mesa", "mesita", "armario", "mueble_bajo"):   # altura y planta por la tapa, no por lo que hay encima
            P_ = X[np.array(o["idx"])]; zt, m_ = tapa_real(P_, b, minimo=0.35 if o["tipo"] in ("mesa", "mesita") else 0.55)   # el tablero blanco brillante da pocos puntos
            if zt is not None and zt < b["z1"] - 0.04 and o["tipo"] in ("armario", "mueble_bajo") and CFG.get("dos_cuerpos", True) and dos_cuerpos(P_, b, zt):      # (25 dic) una vitrina encima de su aparador no es «lo que hay encima»
                o["dos_cuerpos"] = round(zt, 2)
            elif zt is not None and zt < b["z1"] - 0.04:
                o["altura_antes"] = round(b["z1"], 2); b["z1"] = zt
            if o["tipo"] in ("mesa", "mesita") and m_ is not None and m_.sum() > 200:   # la planta de la mesa es la de su tablero (sin sillas pegadas)
                bt = obb_xy(P_[m_])
                if bt["sx"] * bt["sy"] < b["sx"] * b["sy"] * 0.95:
                    for k_ in ("cx", "cy", "sx", "sy", "yaw"): b[k_] = bt[k_]
        if o["tipo"] == "mesa" and CFG.get("mesa_encimera", True) and b["z1"] >= 0.88 and min(b["sx"], b["sy"]) <= 0.75:
            # (banco de casas, ronda PC 1) «mesa» alta (tablero ≥ 0,88 m), de fondo de encimera y PEGADA a la pared (≤ 25 cm):
            # es la encimera de la cocina o un mueble bajo, no una mesa (cabinet → mesa era el error de tipo más repetido: 6).
            # Las mesas de verdad del banco que miden ≥ 0,88 están en medio de la habitación (≥ 1 m de la pared).
            c_, s_ = np.cos(b["yaw"]), np.sin(b["yaw"]); ex_, ey_ = [], []
            for a_ in (-1, 1):
                for d_ in (-1, 1):
                    ex_.append(b["cx"] + a_ * b["sx"] / 2 * c_ - d_ * b["sy"] / 2 * s_); ey_.append(b["cy"] + a_ * b["sx"] / 2 * s_ + d_ * b["sy"] / 2 * c_)
            if min(min(ex_) - B["x0"], B["x1"] - max(ex_), min(ey_) - B["y0"], B["y1"] - max(ey_)) <= 0.25:
                o["tipo"] = "mueble_bajo" if b["z1"] <= 1.0 else "armario"
        if o["tipo"] == "mesa" and CFG.get("mesa_alta_pequena", True) and max(b["sx"], b["sy"]) < 1.0 and 0.92 <= b["z1"] <= 1.02:
            # (tarea programada 9 dic 18:30) «mesa» pequeña (< 1 m) con el tablero a 0,92–1,02 m: es una cómoda, una mesilla alta o el
            # bajo de una columna de cocina, no una mesa (las mesas del banco: 0,44–0,86 m de alto). Dormitorio 42898714: la cómoda
            # salía «mesa» (nota 0); salón 41254555: el bajo del horno. Una mesa alta de bar suele pasar de 1,02 m y no se toca.
            o["tipo"] = "mueble_bajo"; b["z0"] = 0.0
        if o["tipo"] in ("armario", "mueble_bajo") and CFG.get("muebles_hasta_pared", True): hasta_pared(b, B)
        if o["tipo"] == "mesa" and b["z0"] > 0.3 and CFG.get("mesa_sin_patas", True) and 0.6 <= b["z1"] <= 0.85 \
                and larg >= 0.9 and min(b["sx"], b["sy"]) >= 0.5:
            # (9 dic 16:30) tablero de comedor a su altura pero sin patas a la vista (las tapan las sillas): es una mesa que llega
            # al suelo, no algo encima de otro mueble (salón 45663218: la mesa de 1,8 m y sus sillas desaparecían enteras)
            b["z0"] = 0.0
        if o["tipo"] == "mesa" and b["z0"] > 0.3:   # "mesa" que no toca el suelo (rascador, cosas encima de otro mueble)
            o["tipo"] = "descartar"
        if o["tipo"] == "mesa" and larg < 0.75 and b["z1"] < 0.8:   # cosas pequeñas a ras de suelo (camas de mascota…): fuera
            o["tipo"] = "descartar"
        if o["tipo"] == "armario" and CFG.get("armario_bajo_mesita", True) and b["z1"] <= 0.78 and b["z0"] < 0.2 \
                and max(b["sx"], b["sy"]) <= 1.3 and min(b["sx"], b["sy"]) <= 0.65:
            # (tarea programada 9 dic 19:40) un «armario» que no pasa de 0,78 m de alto no es un armario: es una mesilla de noche,
            # una mesa auxiliar o un banco bajo de la tele (Apple los llama «table»; table → armario era el error de tipo más
            # repetido en la ronda PC 25: 6 casas). Solo «armario»: los mueble_bajo de verdad (mueble de la tele de Pol) no se tocan.
            o["tipo"] = "mesita"
        if o["tipo"] == "armario" and CFG.get("armario_fino_puerta", True) and b["z0"] < 0.1 and 1.55 <= b["z1"] <= 2.3 \
                and 0.65 <= max(b["sx"], b["sy"]) <= 1.4 and min(b["sx"], b["sy"]) <= float(CFG.get("puerta_fondo_max", 0.30)):
            # (tarea programada 9 dic 22:30) la regla de la puerta de arriba mira la caja ANTES de bajarla al suelo y de llevarla a la
            # pared, y se le escapaban puertas: «armario» que sobraba en 29 de 39 casas de la ronda PC 28; 7 de ellos son esto, un
            # «armario» que llega al suelo, de 0,65–1,4 m de ancho, 1,55–2,3 m de alto y que con todo sigue sin pasar de 30 cm de
            # fondo (no es un armario de verdad: esos los alarga hasta_pared). Ningún mueble de Apple cae ahí. Simulado sobre la
            # ronda 28: sube 7 casas (42898714 35,4→50,0; 41069162 23,6→33,3), no baja ninguna. El salón de Pol no tiene ninguno.
            o["tipo"] = "puerta"
        if o["tipo"] == "descartar": continue
        if o["tipo"] == "silla":   # el color de la carcasa (lo más claro), no la media con patas y suelo
            Cc = C[np.array(o["idx"])].astype(float); lum = Cc.mean(1)
            o["color_fijo"] = [int(v) for v in np.median(Cc[lum >= np.percentile(lum, 70)], 0)]
        o["nombre"] = NOMBRE_ES[o["tipo"]]
        o["color"] = [int(v) for v in np.median(C[np.array(o["idx"])], 0)]
        if "color_fijo" in o: o["color"] = o.pop("color_fijo")
        colores_detalle(o, X, C)
        o["puntos"] = len(o["idx"])
    objetos = [o for o in objetos if o["tipo"] != "descartar"]
    for k, o in enumerate(objetos): o["id"] = k
    return objetos


def hasta_pared(b, B, fondo_max=0.35, hueco_max=0.5):
    """(banco de casas, 9 dic 16:30) De un armario o un mueble de cocina contra la pared la cámara solo ve el FRENTE: la caja
    salía de 15–20 cm de fondo y separada de la pared (cocina 47429788: armarios de 0,55 m medidos de 0,18 m). Si el mueble es
    fino (≤ 35 cm) y la pared de detrás está a ≤ 50 cm, se alarga hacia atrás hasta la pared (máx. 62 cm de fondo; 40 si cuelga)."""
    c, s = np.cos(b["yaw"]), np.sin(b["yaw"])
    if b["sx"] >= b["sy"]: n, f, k = (-s, c), b["sy"], "sy"
    else: n, f, k = (c, s), b["sx"], "sx"
    if f > fondo_max: return
    if abs(n[0]) > 0.95: ax = 0
    elif abs(n[1]) > 0.95: ax = 1
    else: return   # en diagonal: no se toca
    cc = b["cx"] if ax == 0 else b["cy"]; lo, hi = (B["x0"], B["x1"]) if ax == 0 else (B["y0"], B["y1"])
    g_lo, g_hi = (cc - f / 2) - lo, hi - (cc + f / 2)
    if min(g_lo, g_hi) > hueco_max or min(g_lo, g_hi) < 0: return
    tope = 0.62 if b["z0"] < 0.4 else 0.40
    if g_lo < g_hi: nuevo = min(f + g_lo, tope); c2 = (cc + f / 2) - nuevo / 2   # el frente se queda donde está
    else: nuevo = min(f + g_hi, tope); c2 = (cc - f / 2) + nuevo / 2
    if nuevo <= f: return
    b[k] = float(nuevo)
    if ax == 0: b["cx"] = float(c2)
    else: b["cy"] = float(c2)


def forma_sofa(P, b):
    """sofá en L: partes rectangulares en coordenadas locales de la caja (x a lo largo, y a lo ancho).
    Se mira, columna a columna (5 cm), hasta dónde llega el sofá a lo ancho; si hay dos fondos distintos es un chaise longue."""
    c, s_ = np.cos(b["yaw"]), np.sin(b["yaw"])
    d = P[:, :2] - [b["cx"], b["cy"]]
    lx = d[:, 0] * c + d[:, 1] * s_; ly = -d[:, 0] * s_ + d[:, 1] * c
    m = (P[:, 2] > 0.2) & (P[:, 2] < 0.75)
    lx, ly = lx[m], ly[m]
    ex, ey = b["sx"] / 2, b["sy"] / 2
    paso = 0.05; nb = max(1, int(round(2 * ex / paso)))
    cols = np.clip(((lx + ex) / paso).astype(int), 0, nb - 1)
    y0s, y1s = np.full(nb, np.nan), np.full(nb, np.nan)
    for k in range(nb):
        q = ly[cols == k]
        if len(q) > 30: y0s[k], y1s[k] = np.percentile(q, 3), np.percentile(q, 97)
    ok = ~np.isnan(y0s)
    if ok.sum() < 6: return [[-ex, ex, -ey, ey]]
    prof = y1s - y0s
    # lado común (el del respaldo): el borde que menos varía entre columnas
    lado = 1 if np.nanstd(y1s) < np.nanstd(y0s) else -1
    borde = np.nanmedian(y1s if lado > 0 else y0s)
    pr = np.where(ok, (borde - y0s) if lado > 0 else (y1s - borde), np.nan); corta, larga = np.nanpercentile(pr, 25), np.nanpercentile(pr, 90)
    if larga - corta < 0.35:   # sofá recto
        return [[-ex, ex, -ey, ey]]
    umbral = (corta + larga) / 2
    larg = np.where(ok, pr > umbral, False)
    # el chaise está en un extremo: el tramo largo más grande pegado a un extremo
    idx = np.where(larg)[0]
    izq = idx.min() < nb * 0.2 if len(idx) else False
    if izq: k1 = idx.min(); k2 = k1 + 1
    else: k2 = idx.max() + 1; k1 = k2 - 1
    while izq and k2 < nb and (larg[k2] or not ok[k2]): k2 += 1
    while not izq and k1 > 0 and (larg[k1 - 1] or not ok[k1 - 1]): k1 -= 1
    xa, xb = -ex + k1 * paso, -ex + k2 * paso
    fondo_c = float(np.nanmedian(pr[~larg & ok])); fondo_l = float(np.nanmedian(pr[larg]))
    # el respaldo es el extremo de la caja (sus puntos altos no entran en la franja 0,2-0,75 m)
    if lado > 0:
        principal = [xb if izq else -ex, ex if izq else xa, borde - fondo_c, ey]
        chaise = [xa, xb, max(-ey, borde - fondo_l), ey]
    else:
        principal = [xb if izq else -ex, ex if izq else xa, -ey, borde + fondo_c]
        chaise = [xa, xb, -ey, min(ey, borde + fondo_l)]
    return [[float(v) for v in principal], [float(v) for v in chaise]], lado


def de_la_misma_tela(cen, cuenta, salto=0.42):
    """(31 dic) los tonos de una tela con sus sombras forman una escalera: cada uno se parece al siguiente. cen: los colores del sofá, cuenta: cuántos puntos tiene cada uno → los de la familia más grande, del más visto al menos"""
    L = np.log(np.maximum(np.asarray(cen, float), 8.0)); n = len(L); f = list(range(n))
    for i in range(n):
        for j in range(i):
            if cuenta[i] and cuenta[j] and np.abs(L[i] - L[j]).max() < salto and np.ptp(L[i] - L[j]) < 0.30: a, b = f[i], f[j]; f = [b if q == a else q for q in f]
    m = max(set(f), key=lambda q: sum(cuenta[k] for k in range(n) if f[k] == q)); return sorted([k for k in range(n) if f[k] == m], key=lambda k: -cuenta[k])


def ni_tan_claro(tela, todo):
    """(31 dic) tela: el montón de color más visto de un sofá; todo: el color de en medio de todos sus puntos. Uno gris con la ventana encima salía blanco (47334963): el montón es lo que le da el sol, y lo de en medio lleva sombras y cojines.
    Si son del mismo tono y se llevan mucho en claridad, lo de en medio de los dos; si no, la tela"""
    a, b = np.maximum(np.asarray(tela, float), 6.0), np.maximum(np.asarray(todo, float), 6.0); d = np.log(a) - np.log(b); m = float(d.mean())
    return np.sqrt(a * b) if m > 0.28 and np.ptp(d) < 0.25 and b.mean() > 70 else np.asarray(tela, float)


def colores_detalle(o, X, C):
    """colores reales por partes: tela y cojines del sofá, tablero y patas de la mesa, huella de la escalera…"""
    idx = np.array(o["idx"]); P = X[idx]; Cc = C[idx].astype(np.float32); b = o["caja"]
    rng = np.random.default_rng(0)
    if o["tipo"] in ("sofa", "sillon"):
        from scipy.cluster.vq import kmeans2
        sel = rng.choice(len(Cc), min(len(Cc), 8000), replace=False)
        cen, lab = kmeans2(Cc[sel], 5, seed=1, minit="++")
        cuenta = np.bincount(lab, minlength=5); orden = np.argsort(-cuenta)
        g_ = de_la_misma_tela(cen, cuenta) if CFG.get("tela_por_familias", True) else [orden[0]]      # (31 dic) la tela clara se reparte en tres tonos por las sombras y ganaba un cojín negro
        tela = (cen[g_] * cuenta[g_][:, None]).sum(0) / cuenta[g_].sum() if orden[0] not in g_ else cen[orden[0]]; tela = ni_tan_claro(tela, np.median(Cc, 0)) if CFG.get("tela_ni_tan_clara", True) else tela; cols = [tela]
        sat = lambda c: float(c.max() - c.min())
        if orden[0] not in g_: orden = [g_[0]] + [k for k in orden if k not in g_]
        orden = [orden[0]] + sorted(orden[1:], key=lambda k: -sat(cen[k]))   # cojines: primero los colores con más color (terracota, gris…)
        for k in orden[1:]:   # cojines: colores distintos de la tela y con algo de presencia
            if cuenta[k] > 0.04 * len(sel) and np.linalg.norm(cen[k] - tela) > 35 and all(np.linalg.norm(cen[k] - c) > 30 for c in cols) \
                    and cen[k].mean() > 0.55 * tela.mean():   # las sombras no son cojines
                cols.append(cen[k])
        def avivar(c, f=1.35):   # la luz de la casa apaga los colores: devolverles algo de saturación
            m_ = c.mean(); return np.clip(m_ + (c - m_) * f, 0, 255)
        o["colores"] = [[int(v) for v in c] for c in [cols[0]] + [avivar(c) for c in cols[1:]]]
    if o["tipo"] in ("mesa", "mesita"):
        arriba = P[:, 2] > b["z1"] - 0.05
        if arriba.sum() > 50: o["color_tablero"] = [int(v) for v in np.median(Cc[arriba], 0)]
        c_, s_ = np.cos(b["yaw"]), np.sin(b["yaw"]); d = P[:, :2] - [b["cx"], b["cy"]]
        lx = np.abs(d[:, 0] * c_ + d[:, 1] * s_); ly = np.abs(-d[:, 0] * s_ + d[:, 1] * c_)
        patas = (P[:, 2] < b["z1"] - 0.15) & (P[:, 2] > 0.1) & (lx > b["sx"] / 2 - 0.15) & (ly > b["sy"] / 2 - 0.15)
        if patas.sum() > 50: o["color_patas"] = [int(v) for v in np.median(Cc[patas], 0)]
    if o["tipo"] == "silla":
        bajo = (P[:, 2] < 0.35) & (P[:, 2] > 0.05)
        if bajo.sum() > 30:   # lo más claro de abajo: la madera de las patas (lo oscuro es sombra o suelo)
            lum = Cc[bajo].mean(1); o["color_patas"] = [int(v) for v in np.median(Cc[bajo][lum >= np.percentile(lum, 75)], 0)]
    if o["tipo"] == "escalera":
        # huellas: los puntos con la normal hacia arriba no están, así que se usan los más bajos de cada franja (lo pisable)
        o["color_huella"] = [int(v) for v in np.median(Cc[P[:, 2] < np.percentile(P[:, 2], 30)], 0)]


def nombres_unicos(objetos):
    cuenta = {}
    for o in objetos: cuenta[o["nombre"]] = cuenta.get(o["nombre"], 0) + 1
    vistos = {}
    for o in objetos:
        nb = o["nombre"]
        if cuenta[nb] > 1:
            vistos[nb] = vistos.get(nb, 0) + 1; o["nombre"] = f"{nb} {vistos[nb]}"


def vistas_y_recortes(t, objetos, X):
    cams = g.camaras(t); os.makedirs(t.ruta("recortes"), exist_ok=True)
    for o in objetos:
        P = X[np.array(o["idx"])]
        vis = vistas_de(cams, P)
        sel = vis if len(vis) <= 150 else [vis[i] for i in np.linspace(0, len(vis) - 1, 150).astype(int)]
        o["vistas"] = [v[1].nombre for v in sel]; o["n_vistas"] = len(vis)   # la revisión elige entre ellas las más variadas
        if vis:
            _, c, (u0, v0, u1, v1) = vis[0]
            im = Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB"); pad = 0.12 * max(u1 - u0, v1 - v0)
            im.crop((max(0, u0 - pad), max(0, v0 - pad), min(c.w, u1 + pad), min(c.h, v1 + pad))).save(t.ruta("recortes", "obj%02d.jpg" % o["id"]), quality=88)


def separar_pegados(lab, n):
    """muebles que se tocan (sillas con la mesa, cojines con el sofá…): erosionar hasta que se separen y repartir
    los vóxeles al trozo más cercano"""
    out = np.zeros_like(lab); m = 0
    for k in range(1, n + 1):
        reg = lab == k
        if reg.sum() < 50:
            continue
        mejor = None
        for it in (1, 2, 3):
            er = ndimage.binary_erosion(reg, np.ones((3, 3, 3)), iterations=it)
            l2, n2 = ndimage.label(er, np.ones((3, 3, 3)))
            if n2 > 1:
                tam = ndimage.sum(er, l2, range(1, n2 + 1))
                grandes = [i + 1 for i, s_ in enumerate(tam) if s_ > 40]
                if len(grandes) > 1:
                    mejor = (l2, grandes); break
        if mejor is None:
            m += 1; out[reg] = m; continue
        l2, grandes = mejor
        semillas = np.isin(l2, grandes)
        _, (ia, ib, ic) = ndimage.distance_transform_edt(~semillas, return_indices=True)
        dueño = l2[ia, ib, ic]
        for gi in grandes:
            m += 1; out[reg & (dueño == gi)] = m
    return out, m


def vistas_de(cams, P, n=4):
    """las n fotos donde el objeto se ve más entero y más grande"""
    puntos = []
    sub = P[np.random.default_rng(0).choice(len(P), min(len(P), 1500), replace=False)]
    for c in cams:
        ok, u, v, z = g.visibles(c, sub)
        frac = ok.mean()
        if frac < 0.5:
            c.libre(); continue
        area = (np.ptp(u[ok]) * np.ptp(v[ok])) / (c.w * c.h) if ok.sum() > 10 else 0
        puntos.append((frac * min(area, 0.5), c, (u[ok].min(), v[ok].min(), u[ok].max(), v[ok].max())))
        c.libre()
    puntos.sort(key=lambda x: -x[0])
    return puntos


def clasificar(t, objetos, X):
    import torch
    from transformers import CLIPModel, CLIPProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    mod = CLIPModel.from_pretrained(CFG.get("clip_modelo", "openai/clip-vit-base-patch32")).to(dev).eval()
    pro = CLIPProcessor.from_pretrained(CFG.get("clip_modelo", "openai/clip-vit-base-patch32"))
    claves = list(ETIQUETAS); textos = ["a photo of " + ETIQUETAS[k] for k in claves]
    cams = g.camaras(t)
    os.makedirs(t.ruta("recortes"), exist_ok=True)
    for o in objetos:
        P = X[np.array(o["idx"])]
        vis = vistas_de(cams, P)
        o["vistas"] = [v[1].nombre for v in vis[:8]]
        o["n_vistas"] = len(vis)
        if not vis:
            o["tipo"] = "otro"; o["confianza"] = 0; continue
        crops = []
        for _, c, (u0, v0, u1, v1) in vis[:3]:
            im = Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")
            pad = 0.12 * max(u1 - u0, v1 - v0)
            crops.append(im.crop((max(0, u0 - pad), max(0, v0 - pad), min(c.w, u1 + pad), min(c.h, v1 + pad))))
        crops[0].save(t.ruta("recortes", "obj%02d.jpg" % o["id"]), quality=88)
        with torch.no_grad():
            ii = pro(text=textos, images=crops, return_tensors="pt", padding=True).to(dev)
            pr = mod(**ii).logits_per_image.softmax(-1).mean(0).cpu().numpy()
        # pistas de tamaño/altura para corregir confusiones típicas
        b = o["caja"]; alto = b["z1"] - b["z0"]; larg = max(b["sx"], b["sy"])
        if b["z0"] > 1.6: pr[claves.index("lampara_techo")] *= 3
        if alto < 0.12 and b["z0"] < 0.05: pr[claves.index("alfombra")] *= 3
        if larg > 1.6 and alto < 1.1 and b["z0"] < 0.15: pr[claves.index("sofa")] *= 1.5
        k = int(np.argmax(pr)); o["tipo"] = claves[k]; o["confianza"] = float(pr[k])
        o["nombre"] = NOMBRE_ES[o["tipo"]]
        t.log(f"objeto {o['id']}: {o['tipo']} ({pr[k]:.2f}) {larg:.2f} m x alto {alto:.2f}")
    # nombres únicos legibles ("silla 1", "silla 2"…)
    cuenta = {}
    for o in objetos:
        cuenta[o.get("nombre", "objeto")] = cuenta.get(o.get("nombre", "objeto"), 0) + 1
    vistos = {}
    for o in objetos:
        nb = o.get("nombre", "objeto")
        if cuenta[nb] > 1:
            vistos[nb] = vistos.get(nb, 0) + 1; o["nombre"] = f"{nb} {vistos[nb]}"
