"""(24 dic) Qué planta es y en qué está plantada, mirando su foto: cada una se dibuja con su porte (modelos_plantas.py). Antes todas salían con la misma mata de hojas."""
import os, numpy as np
from PIL import Image

ESPECIE = {"yuca": ["a yucca plant with a woody trunk", "a dracaena plant with long pointed leaves on a cane"], "palmera": ["an areca palm plant", "a kentia palm in a pot"], "arbolito": ["a ficus benjamina tree in a pot", "a small olive tree in a pot", "an indoor tree with small leaves"],
           "grande": ["a monstera plant with large leaves", "a rubber plant with big leaves", "a peace lily plant", "a fiddle leaf fig"], "sansevieria": ["a snake plant with upright leaves"], "helecho": ["a fern in a pot", "a spider plant with thin arching leaves"],
           "cactus": ["a cactus in a pot"], "suculenta": ["a small succulent plant", "an aloe vera plant"], "orquidea": ["an orchid with flowers"], "potos": ["a trailing pothos plant", "an ivy hanging from a pot"], "flores": ["a bouquet of flowers in a vase", "a flowering plant in a pot"],
           "ramas": ["dried branches in a vase", "pampas grass in a vase"], "mata": ["a bushy green houseplant", "a potted herb"]}
RECIPIENTE = {"ceramica": ["a plant in a ceramic pot", "a plant in a plastic pot"], "barro": ["a plant in a terracotta pot"], "cesta": ["a plant in a wicker basket"], "cristal": ["flowers in a clear glass vase"]}


def _frases(M, L):
    """lo que significa cada frase, para compararla con las fotos: se calcula una sola vez (con cada pregunta se repetía, y costaba más que mirar la foto)"""
    import torch
    G = M.setdefault("_frases", {}); F = [f for f in dict.fromkeys(L) if f not in G]
    for i in range(0, len(F), 32):
        x = M["sp"](text=F[i:i + 32], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
        with torch.no_grad(): e = M["sm"].text_model(input_ids=x).pooler_output
        for f, v in zip(F[i:i + 32], e / e.norm(dim=-1, keepdim=True)): G[f] = v
    return torch.stack([G[f] for f in L])


def _por_foto(M, imgs, D, plantilla="This is a photo of {}.", lote=16):
    """→ (fotos, clases de D): la probabilidad de cada clase en cada foto"""
    import torch
    K = list(D); T = _frases(M, [plantilla.format(q) for k in K for q in D[k]]); P = []
    for i in range(0, len(imgs), lote):
        with torch.no_grad(): v = M["sm"].vision_model(**{k: x for k, x in M["sp"](images=imgs[i:i + lote], return_tensors="pt").to(M["sdev"]).items()}).pooler_output; v = v / v.norm(dim=-1, keepdim=True); P.append(((v @ T.to(v.dtype).T) * M["sm"].logit_scale.exp() + M["sm"].logit_bias).softmax(-1).float().cpu().numpy())
    P = np.concatenate(P); i = 0; R = np.zeros((len(P), len(K)))
    for j, k in enumerate(K): R[:, j] = P[:, i:i + len(D[k])].sum(1); i += len(D[k])
    return R


def _notas(M, imgs, D, plantilla="This is a photo of {}."):
    return dict(zip(D, (float(x) for x in _por_foto(M, imgs, D, plantilla).mean(0))))


def color_hojas(im):
    """el verde de las hojas (sin fondo ni maceta) y, si tiene flores, su color"""
    q = np.asarray(im.resize((96, 96))).reshape(-1, 3).astype(float); r, v, a = q.T; ve = (v > r * 1.03) & (v > a * 1.10) & (q.sum(1) > 90) & (q.sum(1) < 620); c = [int(x) for x in np.median(q[ve], 0)] if ve.mean() > 0.04 else None
    ma, mi = q.max(1), q.min(1); fl = ((ma - mi) > 70) & ~ve & ((r > v * 1.25) | (a > v * 1.1)) & (ma > 120) | (mi > 205); return c, ([int(x) for x in np.median(q[fl], 0)] if fl.mean() > 0.03 else None)


FLOR = {"blancas": (["white", "cream white"], [240, 237, 226]), "amarillas": (["yellow"], [238, 198, 62]), "naranjas": (["orange"], [232, 128, 52]), "rosas": (["pink"], [232, 150, 178]), "rojas": (["red"], [186, 34, 40]), "moradas": (["purple", "lilac"], [142, 98, 168]), "azules": (["blue"], [92, 114, 190])}


QUE_FLOR = {"lirio": ["a bouquet of lilies in a vase", "large lily flowers with long petals"], "tulipan": ["tulips in a vase"], "rosa": ["roses in a vase", "a bouquet of peonies or carnations"], "margarita": ["daisies in a vase", "gerberas or sunflowers in a vase"], "mezcla": ["a mixed bouquet of small flowers", "dried flowers in a vase", "a flowering houseplant"]}


def color_flor(M, fotos, medido):
    """(25 dic) de qué color son las flores: unos lirios blancos junto a una cortina dorada salían naranjas. Lo dice SigLIP con una palabra; lo medido solo vale si es de ese color"""
    d = _notas(M, fotos, {k: [f"a bouquet of {c} flowers" for c in v[0]] for k, v in FLOR.items()}); k = max(d, key=d.get)
    if d[k] < 0.40: return medido, None
    c = np.array(FLOR[k][1], float); m = None if medido is None else np.array(medido, float); return [int(v) for v in (c if m is None or np.abs(m / max(1, m.sum()) - c / c.sum()).max() > 0.05 or m.max() < 0.7 * c.max() else 0.5 * c + 0.5 * m)], k


def reconocer(fotos):
    """→ dict(especie, voto, recipiente, verde, flor)"""
    import verificador
    M = verificador._siglip(); I_ = [f if isinstance(f, Image.Image) else Image.fromarray(np.ascontiguousarray(f)) for f in fotos][:3]; I_ = [i.convert("RGB") for i in I_ if min(i.size) >= 12]
    if not I_: return None
    e, r = _notas(M, I_, ESPECIE), _notas(M, I_, RECIPIENTE); k, q = max(e, key=e.get), max(r, key=r.get); c, f = color_hojas(I_[0])
    ti = None
    if k in ("orquidea", "flores"): f, _ = color_flor(M, I_, f)
    if k == "flores": z = _notas(M, I_, QUE_FLOR); ti = max(z, key=z.get); ti = ti if z[ti] > 0.45 else None
    return dict(flor_tipo=ti, especie=k, voto=round(e[k], 2), recipiente=q if r[q] > 0.45 else "ceramica", verde=c, flor=f if k in ("orquidea", "flores") else None, notas={a: round(b, 2) for a, b in sorted(e.items(), key=lambda z: -z[1])[:3]})


JARRON = {"vacio": ["an empty vase", "a decorative ceramic jar", "a bottle"], "flores": ["a vase with a bouquet of flowers", "flowers in a vase"], "ramas": ["a vase with dried branches", "a vase with pampas grass"]}


def en_jarron(fotos):
    """un jarrón, ¿tiene algo dentro? → como reconocer(), o None si está vacío"""
    import verificador
    M = verificador._siglip(); I_ = [Image.fromarray(np.ascontiguousarray(f)).convert("RGB") for f in fotos][:3]; I_ = [i for i in I_ if min(i.size) >= 16]
    if not I_: return None
    j = _notas(M, I_, JARRON); k = max(j, key=j.get)
    if k == "vacio" or j[k] < 0.6: return None
    c, f = color_hojas(I_[0]); r = _notas(M, I_, RECIPIENTE); return dict(especie=k, voto=round(j[k], 2), recipiente="cristal" if r["cristal"] > 0.5 else "ceramica", verde=c, flor=f if k == "flores" else None, notas={a: round(b, 2) for a, b in j.items()})


CESTA = {"redonda": ["a round wicker basket", "a round seagrass basket"], "mimbre": ["a rectangular wicker basket"], "alambre": ["a black wire metal basket", "a metal wire crate"], "tela": ["a fabric storage bin", "a felt basket"], "plastico": ["a plastic laundry basket", "a plastic storage box"]}


PAPELERA = {"acero": ["a stainless steel trash can", "a round shiny metal kitchen bin with a black lid"], "tapa": ["a plastic trash can with a lid", "a white pedal bin"], "abierta": ["an open plastic waste basket without lid", "a small open wastebasket"], "malla": ["a black metal mesh wastebasket"], "mimbre": ["a wicker waste basket"]}


def que_papelera(fotos):
    """(24 dic) de qué es la papelera: una de acero junto a una lámpara sale marrón en las fotos y se dibujaba como un cubo de plástico marrón"""
    import verificador
    M = verificador._siglip(); I_ = [Image.fromarray(np.ascontiguousarray(f)).convert("RGB") for f in fotos][:3]; I_ = [i for i in I_ if min(i.size) >= 16]
    if not I_: return None, 0.0
    e = _notas(M, I_, PAPELERA); k = max(e, key=e.get); return (k, e[k]) if e[k] > 0.4 else (None, e[k])


def que_cesta(fotos):
    import verificador
    M = verificador._siglip(); I_ = [Image.fromarray(np.ascontiguousarray(f)).convert("RGB") for f in fotos][:3]; I_ = [i for i in I_ if min(i.size) >= 16]
    if not I_: return None, 0.0
    e = _notas(M, I_, CESTA); k = max(e, key=e.get); return (k, e[k]) if e[k] > 0.4 else (None, e[k])


def poner(t, esc, cams, X):
    """a cada planta de la escena (muebles y cosas), su especie"""
    n = 0
    for o in esc["objetos"]:
        if o["tipo"] != "planta" or o.get("especie"): continue
        try:
            import verificador
            F = [f[0] for f in verificador.recortes(cams, o, X, n=3)]
        except Exception: F = []
        r = t.ruta("recortes", "obj%02d.jpg" % o["id"])
        if not F and os.path.exists(r): F = [Image.open(r)]
        q = reconocer(F) if F else None
        if q is None: continue
        o["especie"], o["recipiente"] = q["especie"], q["recipiente"]; n += 1
        if q["verde"]: o["color"] = q["verde"]
        if q["flor"]: o["flor"] = q["flor"]
        if q.get("flor_tipo"): o["flor_tipo"] = q["flor_tipo"]
        t.log(f"{o.get('nombre', 'planta')}: {q['especie']} {q['notas']} en {q['recipiente']}, hojas {o['color']}")
    return n
