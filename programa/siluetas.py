"""(25 dic) Qué es exactamente cada cosa pequeña y qué forma tiene. El detector dice «botella» del rollo de cocina, de la campana de cristal y del bote de jabón; aquí se le pregunta al que reconoce fotos (SigLIP), mirando varias, entre sesenta cosas de casa.
Y su forma sale de su silueta: lo que es redondo visto desde arriba (jarrones, botellas, botes) se hace girándola en un torno, con sus colores por franjas; una figura o un peluche, inflándola. Así un jarrón panzudo azul no sale como cualquier jarrón."""
import math
import numpy as np
from PIL import Image
import verificador as ve
from comun import CFG

# lo que puede ser → (tipo de cosas.py, forma o clase que se dibuja, de qué está hecho) y cómo se dice
ES = {
    "jarrón": ("jarron", {}, ["a ceramic vase", "a decorative vase"]), "jarrón de cristal": ("jarron", dict(de="cristal"), ["a clear glass vase"]), "planta": ("planta", {}, ["a potted plant", "a small houseplant in a pot"]), "flores": ("planta", {}, ["flowers in a vase", "a bouquet of flowers"]),
    "botella de vino": ("botella", dict(de="cristal"), ["a wine bottle", "a liquor bottle"]), "botella de agua": ("botella", dict(de="plastico"), ["a plastic water bottle", "a sports water bottle"]), "aceite": ("botella", dict(de="cristal"), ["a bottle of cooking oil or vinegar", "a glass bottle"]),
    "tarro de cristal": ("tarro", dict(de="cristal"), ["a glass jar with a lid", "a jar of food"]), "bote de cocina": ("tarro", dict(de="ceramica"), ["a ceramic kitchen canister with a lid", "a tea or sugar tin"]), "molinillo": ("tarro", dict(de="madera"), ["a pepper mill", "a salt shaker"]),
    "dosificador": ("bote", dict(clase="dosificador"), ["a soap dispenser with a pump", "a hand wash bottle"]), "pulverizador": ("bote", dict(clase="pulverizador"), ["a cleaning spray bottle", "an air freshener spray"]), "champú": ("bote", dict(clase="tapon"), ["a shampoo bottle", "a bottle of washing up liquid", "a lotion bottle"]), "tubo": ("bote", dict(clase="tubo"), ["a tube of toothpaste", "a tube of cream"]),
    "taza": ("taza", {}, ["a mug", "a coffee cup"]), "vaso": ("vaso", {}, ["a drinking glass", "a glass of water"]), "copa": ("copa", {}, ["a wine glass"]), "vela": ("vela", {}, ["a pillar candle"]), "vela en vaso": ("vela", dict(forma="vela_vaso"), ["a candle in a glass jar", "a scented candle"]), "candelabro": ("vela", dict(forma="candelabro"), ["a candlestick holder", "a candle holder with a tall candle"]),
    "campana": ("lamparita", dict(forma="campana"), ["a small lamp with a glass dome", "a light bulb under a glass cloche"]), "farol": ("vela", dict(forma="farol"), ["a lantern"]), "lámpara": ("lamparita", {}, ["a table lamp with a lampshade"]),
    "figura": ("figura", {}, ["a porcelain figurine", "a small statue", "a decorative ornament"]), "peluche": ("peluche", {}, ["a stuffed animal toy", "a teddy bear"]), "muñeca": ("figura", {}, ["a doll", "a toy figure"]), "juguete": ("juguete", {}, ["a toy car", "a plastic toy"]),
    "altavoz": ("altavoz", {}, ["a loudspeaker", "a smart speaker"]), "radio": ("altavoz", dict(forma="radio"), ["a radio"]), "olla": ("olla", {}, ["a cooking pot with a lid", "a saucepan"]), "sartén": ("sarten", {}, ["a frying pan", "a wok"]), "hervidor": ("hervidor", {}, ["a kettle"]), "tetera": ("tetera", {}, ["a teapot"]), "jarra": ("jarra", {}, ["a jug", "a pitcher"]),
    "tostadora": ("tostadora", {}, ["a toaster"]), "cafetera": ("cafetera", {}, ["a coffee machine"]), "microondas": ("microondas", {}, ["a microwave oven"]), "batidora": ("tarro", {}, ["a blender", "a food processor"]), "rollo de cocina": ("papel", dict(alto=1), ["a roll of kitchen paper towels on a holder"]), "papel higiénico": ("papel", {}, ["a roll of toilet paper"]),
    "tabla": ("tabla", {}, ["a wooden cutting board"]), "utensilios": ("utensilios", {}, ["kitchen utensils in a holder", "wooden spoons and spatulas in a jar"]), "cuchillos": ("cuchillos", {}, ["a knife block with knives"]), "cuenco": ("cuenco", dict(vacio=1), ["a bowl", "an empty bowl"]), "frutero": ("cuenco", {}, ["a bowl of fruit", "a fruit basket"]), "plato": ("plato", {}, ["a plate"]), "platos": ("plato", dict(pila=1), ["a stack of plates"]), "bandeja": ("bandeja", {}, ["a serving tray"]),
    "mando": ("mando", {}, ["a remote control"]), "teléfono": ("telefono", {}, ["a cordless telephone", "a mobile phone"]), "tableta": ("tableta", {}, ["a tablet computer on a stand", "an iPad"]), "portátil": ("portatil", {}, ["a laptop computer"]), "teclado": ("teclado", {}, ["a computer keyboard"]), "monitor": ("monitor", {}, ["a computer monitor"]), "router": ("router", {}, ["a wifi router", "a set-top box"]), "impresora": ("impresora", {}, ["a printer"]), "ordenador": ("torre", {}, ["a desktop computer tower"]),
    "marco": ("marco", {}, ["a framed photo standing on a table", "a picture frame"]), "tarjeta": ("tarjeta", {}, ["a greeting card standing on a shelf"]), "libro": ("libros", {}, ["a book lying on a table", "a stack of books", "a row of books on a shelf"]), "revista": ("revista", {}, ["a magazine", "a sheet of paper on a table"]), "reloj": ("reloj", {}, ["an alarm clock", "a clock"]),
    "caja": ("caja", {}, ["a cardboard box", "a storage box"]), "caja de madera": ("caja", dict(de="madera"), ["a small wooden box"]), "bandeja de papeles": ("caja", {}, ["a desk organizer", "a paper tray"]), "cesta": ("cesta", {}, ["a wicker basket"]), "leña": ("cesta", dict(lena=1), ["a basket full of firewood logs"]), "cesta de ropa": ("cesta", dict(ropa=1), ["a laundry basket"]), "bolso": ("bolso", {}, ["a handbag", "a tote bag", "a backpack"]), "bolsa": ("bolsa", {}, ["a plastic bag"]), "maleta": ("maleta", {}, ["a suitcase"]),
    "pañuelos": ("panuelos", {}, ["a box of tissues"]), "toalla": ("toalla", {}, ["folded towels", "a folded cloth"]), "zapatos": ("zapatos", {}, ["a pair of shoes", "slippers"]), "globo terráqueo": ("globo", {}, ["a globe"]), "bidón": ("jarra", dict(de="metal"), ["a metal jerrycan", "a watering can"]), "cubo": ("papelera", {}, ["a bucket", "a waste bin"]),
}
# lo que dice el detector → lo que puede ser en la lista de arriba (lo demás, con menos fe)
PARIENTE = {"jarron": ("jarrón", "jarrón de cristal", "flores", "planta", "tarro de cristal", "bote de cocina", "figura", "jarra", "utensilios", "candelabro", "campana"), "botella": ("botella de vino", "botella de agua", "aceite", "champú", "dosificador", "pulverizador", "campana", "rollo de cocina", "molinillo", "tarro de cristal", "jarrón", "figura", "vela"), "cuenco": ("cuenco", "frutero", "plato", "sartén", "olla", "vela en vaso", "bandeja"),
            "taza": ("taza", "vaso", "vela en vaso", "bote de cocina", "tarro de cristal", "vela", "jarrón", "utensilios"), "caja": ("caja", "caja de madera", "bandeja de papeles", "pañuelos", "leña", "cesta", "tarjeta", "bote de cocina", "router", "libro"), "hervidor": ("hervidor", "tetera"), "tetera": ("tetera", "hervidor", "jarra"), "tostadora": ("tostadora", "radio", "microondas"), "altavoz": ("altavoz", "radio")}
MATERIAL = {"cristal": ["a transparent glass object", "a clear glass object"], "ceramica": ["a glossy glazed ceramic object", "a porcelain object"], "metal": ["a shiny metal object", "a stainless steel object"], "madera": ["a wooden object"], "mimbre": ["a woven wicker object"], "plastico": ["a plastic object"], "piedra": ["a stone or concrete object", "a matte terracotta object"], "tela": ["a fabric object"]}
TORNO = {"jarron", "botella", "tarro", "vela"}                                # lo que se hace girando su silueta
BULTO = {"figura", "peluche", "juguete"}                                      # lo que se hace inflándola


def _de_una_vez(M, imgs, *preguntas, lote=8):
    """varias preguntas a la vez a las mismas fotos: la foto se mira una sola vez → [(fotos, clases)] por pregunta"""
    import torch, plantas
    V = []
    for i in range(0, len(imgs), lote):
        with torch.no_grad(): v = M["sm"].vision_model(**{k: x for k, x in M["sp"](images=imgs[i:i + lote], return_tensors="pt").to(M["sdev"]).items()}).pooler_output; V.append(v / v.norm(dim=-1, keepdim=True))
    V = torch.cat(V); out = []
    for D in preguntas:
        T = plantas._frases(M, [f"This is a photo of {q}." for k in D for q in D[k]]); P = ((V @ T.to(V.dtype).T) * M["sm"].logit_scale.exp() + M["sm"].logit_bias).softmax(-1).detach().float().cpu().numpy(); R = np.zeros((len(P), len(D))); i = 0
        for j, k in enumerate(D): R[:, j] = P[:, i:i + len(D[k])].mean(1); i += len(D[k])
        out.append(R / R.sum(1, keepdims=True))
    return out


def que_es(C, fe=1.4):
    """C: [dict(tipo (el del detector), fotos, …)] → a cada una le pone que (nombre), tipo, extra y de (material)"""
    import plantas
    M = ve._siglip(); I, de = [], []
    for n, q in enumerate(C):
        for f in q["fotos"][:3]:
            if min(f.shape[:2]) >= 10: I.append(Image.fromarray(np.ascontiguousarray(f)).convert("RGB")); de.append(n)
    if not I: return
    P, W = _de_una_vez(M, I, {k: v[2] for k, v in ES.items()}, MATERIAL); K, KM = list(ES), list(MATERIAL); de = np.array(de)
    for n, q in enumerate(C):
        m = de == n
        if not m.any(): continue
        tam = np.array([min(i.size) for i, d in zip(I, de) if d == n], float); w = np.minimum(1.0, tam / 50); p = np.exp((np.log(P[m] + 1e-4) * w[:, None]).sum(0) / w.sum()); p = p / p.sum(); fam = PARIENTE.get(q["tipo"], ()); b = np.array([math.exp(fe) if ES[k][0] == q["tipo"] or k in fam else 1.0 for k in K]); s = p * b; s = s / s.sum(); o = np.argsort(-s); k = K[int(o[0])]
        q["que"], q["que_voto"], q["que2"] = k, float(s[o[0]]), K[int(o[1])]; v = np.exp((np.log(W[m] + 1e-4) * w[:, None]).sum(0) / w.sum()); v = v / v.sum(); q["material"], q["material_voto"] = KM[int(v.argmax())], float(v.max())
    return C


def mascaras(ims, cajas, lado=330, por=3, menos=None, mas=None, todas=False):
    """las siluetas de muchos trozos a la vez: nueve en una hoja y una sola pasada de SAM (una a una eran siete segundos por cosa) → [máscara]. menos y mas: por cada trozo, puntos (x, y) que no son de la cosa y que sí; entonces, de las tres siluetas que propone, la que los cumple. todas: las tres de cada trozo → [[máscara, máscara, máscara]]"""
    import torch, telas
    from transformers import SamModel, SamProcessor
    if not telas._SAM: telas.silueta(np.zeros((32, 32, 3), np.uint8), (4, 4, 28, 28))
    S = telas._SAM; dev = next(S["m"].parameters()).device; out = []; L = (lado + 11) * por
    for i in range(0, len(ims), por * por):
        h = Image.new("RGB", (L, L), (128, 128, 128)); B, E, N = [], [], []
        for n, (im, c) in enumerate(zip(ims[i:i + por * por], cajas[i:i + por * por])):
            e = lado / max(im.shape[:2]); x, y = (n % por) * (lado + 11), (n // por) * (lado + 11); h.paste(Image.fromarray(np.ascontiguousarray(im)).resize((max(2, round(im.shape[1] * e)), max(2, round(im.shape[0] * e))), Image.BICUBIC), (x, y)); B.append([x + c[0] * e, y + c[1] * e, x + c[2] * e, y + c[3] * e]); E.append((x, y, e))
            if menos is not None: N.append([[float(x + q[0] * e), float(y + q[1] * e)] for q in list(menos[i + n]) + list(mas[i + n] if mas else [])])
        with torch.no_grad():
            e_ = S["p"](h, input_boxes=[[[float(v) for v in b] for b in B]], **(dict(input_points=[N], input_labels=[[[0] * len(menos[i + k]) + [1] * (len(q) - len(menos[i + k])) for k, q in enumerate(N)]]) if menos is not None else {}), return_tensors="pt").to(dev); s = S["m"](**{k: (v.float() if v.is_floating_point() else v) for k, v in e_.items()}); M = S["p"].image_processor.post_process_masks(s.pred_masks.cpu(), e_["original_sizes"].cpu(), e_["reshaped_input_sizes"].cpu())[0]
        for n, (x, y, e) in enumerate(E):
            im = ims[i + n]; k = int(s.iou_scores[0, n].argmax())
            if menos is not None:
                b = lambda q: M[n][:, max(0, int(q[1]) - 2):int(q[1]) + 3, max(0, int(q[0]) - 2):int(q[0]) + 3].float().mean((1, 2)); f = [b(q) for q in N[n]]; nn = len(menos[i + n]); z = sum((1 - v) if j < nn else v for j, v in enumerate(f)) / max(1, len(f)); k = int((z + 0.05 * s.iou_scores[0, n].cpu()).argmax())
            hh, ww = round(im.shape[0] * e), round(im.shape[1] * e); sac = lambda m: np.asarray(Image.fromarray((m[y:y + hh, x:x + ww] * 255).astype(np.uint8)).resize((im.shape[1], im.shape[0]), Image.BILINEAR)) > 127; out.append([sac(M[n][j].numpy()) for j in range(len(M[n]))] if todas else sac(M[n][k].numpy()))
    return out


def limpia(M):
    """el trozo mayor, sin agujeros"""
    from scipy import ndimage
    l, n = ndimage.label(M)
    if not n: return M
    return ndimage.binary_fill_holes(l == 1 + int(np.argmax(ndimage.sum_labels(np.ones_like(l), l, range(1, n + 1)))))


def perfil(M, seno, n=16):
    """la silueta de algo redondo, vista desde un poco arriba → ([(radio / ancho, alto / alto)], filas por altura) o None si no es simétrica. seno: el del ángulo con que se mira hacia abajo"""
    ys = np.where(M.any(1))[0]
    if len(ys) < 12: return None
    y0, y1 = int(ys[0]), int(ys[-1]); iz = np.array([np.where(M[y])[0][0] if M[y].any() else np.nan for y in range(y0, y1 + 1)], float); de = np.array([np.where(M[y])[0][-1] + 1 if M[y].any() else np.nan for y in range(y0, y1 + 1)], float); w = (de - iz) / 2; c = (de + iz) / 2; ok = np.isfinite(w); ej = np.polyfit(np.where(ok)[0], c[ok], 1, w=w[ok]); des = np.abs(c - np.polyval(ej, np.arange(len(c)))); R = float(np.nanmax(w))
    if np.nanmean(des[ok]) > 0.10 * R + 0.6 or abs(ej[0]) > 0.25: return None  # torcida o con asa: no es de torno
    H = len(w); k = math.sqrt(max(0.05, 1 - seno ** 2)); w = np.where(ok, w, 0.0); y = np.arange(H, dtype=float)      # y = 0 arriba
    r0 = float(np.median(w[int(0.90 * H):int(0.97 * H) + 1])); rt = float(np.median(w[int(0.03 * H):int(0.10 * H) + 1])); al = (H - (r0 + rt) * seno) / k                     # alto de verdad, en píxeles
    if al < 0.35 * H: return None
    z = np.linspace(0, 1, n); base = H - r0 * seno; r = np.interp(base - z * al * k, y, w)
    for _ in range(25):                                                       # la silueta es la envolvente de los aros: se corrige el perfil hasta que la suya sea la de la foto
        cy = base - z * al * k; e = np.zeros(H)
        for ri, ci in zip(np.interp(np.linspace(0, 1, 4 * n), z, r), np.interp(np.linspace(0, 1, 4 * n), z, cy)):
            t = 1 - ((y - ci) / max(1e-3, ri * seno + 0.6)) ** 2; e = np.maximum(e, ri * np.sqrt(np.maximum(0, t)))
        f = np.interp(cy, y, (w + 0.5) / (e + 0.5)); r = np.maximum(0.3, r * np.clip(f, 0.7, 1.4) ** 0.7)
    r = np.convolve(np.r_[r[0], r, r[-1]], [0.2, 0.6, 0.2], "valid")
    for i in (1, 0): r[i] = max(r[i], 0.90 * r[i + 1])                        # lo que se apoya tiene culo: la silueta lo redondea
    return [(round(float(a / r.max()), 3), round(float(b), 3)) for a, b in zip(r, z)], [float(y0 + base - b * al * k + min(0.7, seno) * a) for a, b in zip(r, z)], float(al / (2 * r.max()))


def franjas(im, M, P, filas, tope=4, salto=30):
    """los colores a lo alto, juntando los que se parecen → [(z0, z1, color)]"""
    L = []; ys = np.where(M.any(1))[0]; y0, y1 = ys[0] + 0.06 * len(ys), ys[-1] - 0.10 * len(ys)      # sin los cantos de arriba y de abajo, que se mezclan con lo de detrás y con la mesa
    for (r, z), y in zip(P, filas):
        y = int(np.clip(np.clip(y, y0, y1), 0, im.shape[0] - 1)); x = np.where(M[y])[0]
        if len(x) < 3: L.append(None); continue
        a, b = x[0], x[-1] + 1; q = im[max(0, y - 1):y + 2, int(a + .25 * (b - a)):max(int(a + .25 * (b - a)) + 1, int(a + .75 * (b - a)))].reshape(-1, 3).astype(float); q = q[np.argsort(q.sum(1))][:max(1, int(0.8 * len(q)))]; L.append(np.median(q, 0))      # sin el brillo
    if all(c is None for c in L): return None
    ult = next(c for c in L if c is not None); L = [ult := (c if c is not None else ult) for c in L]; z = [p[1] for p in P]; G = [[i, i + 1, L[i]] for i in range(len(L) - 1)]
    G = [[a, b, (L[a] + L[b]) / 2] for a, b, _ in G]
    while len(G) > 1:
        d = [np.abs(G[i][2] - G[i + 1][2]).mean() * (0.4 if min(G[i][1] - G[i][0], G[i + 1][1] - G[i + 1][0]) == 1 else 1.0) for i in range(len(G) - 1)]; i = int(np.argmin(d))
        if d[i] > salto and len(G) <= tope: break
        a, b = G[i], G[i + 1]; na, nb = a[1] - a[0], b[1] - b[0]; G[i:i + 2] = [[a[0], b[1], (a[2] * na + b[2] * nb) / (na + nb)]]
    return [(z[a], z[b], [int(v) for v in np.median(np.array(L[a + (a > 0):b + (b == len(L) - 1)] or [c]), 0)]) for a, b, c in G]      # el color, sin los dos cantos, que van mezclados


def con_margen(c, q, m=0.22):
    """el trozo de foto con algo de alrededor → (imagen, recuadro dentro de ella)"""
    k = ve.giro(c); im = np.rot90(c.imagen(), k); H, W = im.shape[:2]; a = q["a"]; d = m * max(q["an"], q["al"]) + 3; x0, y0, x1, y1 = max(0, int(a[0] - d)), max(0, int(a[1] - d)), min(W, int(a[2] + d) + 1), min(H, int(a[3] + d) + 1); c.libre()
    return np.ascontiguousarray(im[y0:y1, x0:x1]), (a[0] - x0, a[1] - y0, a[2] - x0, a[3] - y0)


def _bulto(M, n=44):
    """la silueta inflada: en cada punto, cuánto sobresale (0 a 1), más hacia el centro de cada parte"""
    from scipy import ndimage
    ys, xs = np.where(M); M = M[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; e = n / max(M.shape); h, w = max(8, round(M.shape[0] * e)), max(8, round(M.shape[1] * e)); m = np.asarray(Image.fromarray((M * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) > 127; d = ndimage.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]; r = max(1.0, d.max()); g = np.where(m, np.sqrt(np.clip(1 - (1 - np.minimum(d, 0.75 * r) / (0.75 * r)) ** 2, 0, 1)), 0.0)
    g = ndimage.gaussian_filter(g, 0.8) * m; return np.where(m, np.maximum(0.03, g), 0.0), (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)


def formas(t, cams, C, n=2):
    """a lo que es de torno le pone perfil y bandas; a las figuras, su bulto y su foto"""
    I, B, de = [], [], []
    for k, q in enumerate(C):
        g_ = q.get("_g")
        if g_ is None or q["tipo"] not in TORNO | BULTO | ({"reloj"} if CFG.get("reloj_de_sobremesa", True) else set()): continue
        L = []
        for x in g_["L"]:
            if x["corte"] or min(x["an"], x["al"]) < 16: continue
            c = cams[x["foto"]]; v = g_["X"] - c.C; se = float(np.clip(-v[2] / np.linalg.norm(v), -1, 1))
            if se < 0.80: L.append((x["valor"] * (1.05 - abs(se)), se, x))
        for _, se, x in sorted(L, key=lambda z: -z[0])[:n]: im, a = con_margen(cams[x["foto"]], x); I.append(im); B.append(a); de.append((k, se, x))
    if not I: return 0
    R = {}; nh = 0
    for im, a, (k, se, x), M in zip(I, B, de, mascaras(I, B)):
        q = C[k]; ar = (a[2] - a[0]) * (a[3] - a[1]); M = limpia(M); xs = np.where(M.any(0))[0]; ys = np.where(M.any(1))[0]
        if not len(xs) or not 0.28 < M.sum() / ar < 1.15 or (xs[-1] - xs[0]) < 0.6 * (a[2] - a[0]) or (ys[-1] - ys[0]) < 0.6 * (a[3] - a[1]): continue
        ga = np.array(getattr(cams[x["foto"]], "gan", np.ones(3)), float); im = np.clip(im * ga, 0, 255).astype(np.uint8)
        if q["tipo"] == "reloj":                                              # (26 dic) redondo o de caja: uno de madera, de repisa, salía como una rueda con dos agujas
            R.setdefault(k, []).append((x["valor"] * (1.05 - abs(se)) * min(1.0, min(M.any(0).sum(), M.any(1).sum()) / 40), None, None, im, M)); continue
        if q["tipo"] in TORNO:
            p = perfil(M, max(0.0, se))
            if p is None: continue
            f = franjas(im, M, p[0], p[1]); R.setdefault(k, []).append((x["valor"] * (1.05 - abs(se)), p, f, im, M))
        else: R.setdefault(k, []).append((x["valor"] * (1.05 - abs(se)), None, None, im, M))
    for k, L in R.items():
        q = C[k]; v, p, f, im, M = max(L, key=lambda z: z[0])
        if q["tipo"] == "reloj":
            ys, xs = np.where(M); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; ll = float(M[y0:y1, x0:x1].mean()); r_ = (x1 - x0) / max(1, y1 - y0)
            if min(y1 - y0, x1 - x0) >= 26 and (ll > 0.86 or not 0.8 < r_ < 1.25): q["forma"] = "sobremesa"; q["foto"] = _relleno(im, M)[y0:y1, x0:x1]; q["lado"] = max(q.get("lado", 0), 34); nh += 1      # un círculo llena el 78 % de su recuadro
            continue
        if p is not None:
            P = p[0]; lado = min(M.any(0).sum(), M.any(1).sum())
            if len(L) > 1:
                a, b = (np.array([r for r, _ in z[1][0]]) for z in sorted(L, key=lambda z: -z[0])[:2]); d = float(np.abs(a - b).mean())
                if d > 0.17 and lado < 60: continue                           # dos fotos, dos formas: no se sabe; la de siempre
                P = [(round(float(r), 3), z) for r, (_, z) in zip((0.6 * a + 0.4 * b) if d < 0.17 else a, P)]
            elif lado < 34: continue
            q["perfil"] = P; q["bandas"] = [(a, b, c, None) for a, b, c in f] if f else None; q["razon"] = p[2]; nh += 1
        else:
            g, (y0, y1, x0, x1) = _bulto(M); q["bulto"], q["bulto_img"] = g, _relleno(im, M)[y0:y1, x0:x1]; nh += 1
    return nh


def _relleno(im, M):
    """la foto con lo de fuera tapado con el color del borde más cercano: que al curvarla no asome el fondo"""
    from scipy import ndimage
    N = ndimage.binary_erosion(M, iterations=1); N = N if N.sum() > 30 else M; j = ndimage.distance_transform_edt(~N, return_distances=False, return_indices=True); return im[j[0], j[1]]
