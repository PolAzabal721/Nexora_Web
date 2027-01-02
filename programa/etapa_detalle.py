# Etapa 5b (23 dic): lo que hace que cada mueble se parezca al de verdad, sacado de las fotos:
#  - a qué lado mira cada mueble, dónde están las juntas de sus puertas y cajones y qué estantes van abiertos;
#  - el tipo de silla, mesa y electrodoméstico (CLIP mirando el recorte del mueble);
#  - la cama: altura del colchón, cabecero y colores de colcha y almohadas;
#  - ventanas, puertas y cuadros de cada pared (GroundingDINO + SAM en unas fotos, proyectado sobre la pared);
#  - paredes lisas: pintura limpia con su color en vez de la foto a parches.
# Todo se puede apagar en config: "detalle": false (o "detalle_huecos", "detalle_estilos", "pared_lisa", "detalle_paneles").
import os, math, json
import numpy as np
from PIL import Image
from scipy import ndimage
from comun import CFG, acelera
import a_salvo
import geometria as g
import cuadros
import frentes
import techos_bajos
from puertas_fotos import mide_como_puerta

CARAS = {"y0": (0, -1), "y1": (0, 1), "x0": (-1, 0), "x1": (1, 0)}


# ------------------------------------------------------------------ orientación
def esquina_mundo(b, lx, ly):
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); return np.array([b["cx"] + lx * c - ly * s, b["cy"] + lx * s + ly * c])


def a_pared(p, B):
    """metros a la pared más cercana (con la planta real, si la hay)"""
    if B.get("muros"):
        import habitacion
        return habitacion.distancia(p, B["muros"])
    return min(p[0] - B["x0"], B["x1"] - p[0], p[1] - B["y0"], B["y1"] - p[1])


def cara_frente(b, B, cama=False, rumbos=None, tipo="armario"):
    """la cara contraria a la que está pegada a la pared; si dudan dos, manda la larga (la cama, al revés: los pies son una cara corta). Con «rumbos» (lo que dicen sus fotos), las dos cosas a la vez"""
    if rumbos and not cama:
        import orientacion
        return orientacion.cara(b, lambda p: a_pared(p, B), rumbos["v"], tipo)[0]
    ex, ey = b["sx"] / 2, b["sy"] / 2; op = {"y0": "y1", "y1": "y0", "x0": "x1", "x1": "x0"}; L = []
    for k, (nx, ny) in CARAS.items():
        ancho = b["sx"] if ny else b["sy"]; otro = b["sy"] if ny else b["sx"]
        if cama and ancho > otro * 1.12: continue
        d = max(0.0, a_pared(esquina_mundo(b, nx * ex, ny * ey), B))
        coste = d - (0 if cama else 0.18 * (ancho >= otro * 1.12)) + (0 if cama else 0.18 * (otro >= ancho * 1.12)); L.append((d, coste, op[k]))
    m = min(q[0] for q in L)                                                  # (24 dic) tocando una sola pared no hay duda: la nevera, algo más honda que ancha, se quedaba de lado
    if not cama and m < 0.06 and sum(q[0] < 0.15 for q in L) == 1: return min(L)[2]
    return min(L, key=lambda q: q[1])[2]


# ------------------------------------------------------------------ juntas de puertas y cajones en la foto del frente
def panelar(img, W, H, px=160):
    """img: foto del frente (fila 0 arriba), W × H metros → lista de paneles u0,u1,v0,v1 (v desde abajo) con tipo y color; None si no se ve nada claro"""
    w, h = max(24, int(W * px)), max(24, int(H * px)); im = np.asarray(Image.fromarray(img).convert("RGB").resize((w, h), Image.LANCZOS)).astype(np.float32)
    gr = ndimage.gaussian_filter(im.mean(2), 0.8); lado = max(3, int(0.02 * px))
    # junta = línea fina más oscura (o más clara) que sus dos lados, o escalón de color
    def linea(a, eje):
        m1, m2 = np.roll(a, lado, eje), np.roll(a, -lado, eje); fina = np.maximum(np.minimum(m1, m2) - a, (a - np.maximum(m1, m2)) * 0.7); paso = np.abs(np.roll(a, 2, eje) - np.roll(a, -2, eje)) * 0.55
        return np.maximum(fina, paso)
    V, Z = linea(gr, 1), linea(gr, 0); mv, mh = int(0.14 * px), int(0.09 * px); U = float(CFG.get("junta_min", 6.0)); hojas = []; fuerza = []
    def cortar(r0, r1, c0, c1, prof):
        mejor = None; q = ndimage.maximum_filter1d(V[r0:r1, c0:c1], 3, axis=1); s = np.percentile(q, 45, axis=0) if q.size else np.zeros(1)
        pic = (s > 1.6 * U) & (s >= ndimage.maximum_filter1d(s, 5)); _, np_ = ndimage.label(pic)
        if r1 - r0 < 0.6 * px and np_ >= 4 and np_ / ((c1 - c0) / px) > 5: hojas.append((r0, r1, c0, c1, True)); fuerza.append(1); return   # muchas rayas juntas: libros o cosas en un estante
        if prof < 6:
            if c1 - c0 >= 2 * mv:
                s = np.percentile(ndimage.maximum_filter1d(V[r0:r1, c0:c1], 5, axis=1), 25, axis=0); uv = float(np.clip(3.2 * np.median(s), U * 0.5, U)); s[:mv] = 0; s[c1 - c0 - mv:] = 0; k = int(np.argmax(s))
                if s[k] > uv: mejor = (s[k], "v", c0 + k)
            if r1 - r0 >= 2 * mh:
                s = np.percentile(ndimage.maximum_filter1d(Z[r0:r1, c0:c1], 5, axis=0), 25, axis=1); uh = float(np.clip(3.2 * np.median(s), U * 0.5, U)); s[:mh] = 0; s[r1 - r0 - mh:] = 0; k = int(np.argmax(s))
                if s[k] > uh and (mejor is None or s[k] > mejor[0]): mejor = (s[k], "h", r0 + k)
        if mejor is None: hojas.append((r0, r1, c0, c1, False)); return
        fuerza.append(mejor[0])
        if mejor[1] == "v": cortar(r0, r1, c0, mejor[2], prof + 1); cortar(r0, r1, mejor[2], c1, prof + 1)
        else: cortar(r0, mejor[2], c0, c1, prof + 1); cortar(mejor[2], r1, c0, c1, prof + 1)
    cortar(0, h, 0, w, 0)
    if not fuerza: return None
    gen = np.median(im.reshape(-1, 3), 0); out = []
    for r0, r1, c0, c1, lleno in hojas:
        m = max(2, int(0.02 * px)); q = im[r0 + m:max(r0 + m + 1, r1 - m), c0 + m:max(c0 + m + 1, c1 - m)]; col = np.median(q.reshape(-1, 3), 0); an, al = (c1 - c0) / px, (r1 - r0) / px
        var = float(np.percentile(np.abs(q - col).mean(2), 75)); osc = col.mean() < gen.mean() * 0.72
        tipo = "hueco" if lleno or (var > 26 or (osc and var > 13)) and al > 0.14 else ("cajon" if al < 0.55 and an > al * 1.3 else "puerta")
        out.append(dict(u0=c0 / w, u1=c1 / w, v0=1 - r1 / h, v1=1 - r0 / h, tipo=tipo, color=[int(v) for v in col], textura=round(var, 1), lleno=bool(lleno)))
    return out


def veta(q, px=160):
    """cuánto dibujo fino tiene un frente: un lacado casi nada, la madera bastante (los tiradores y sombras no cuentan: es la mediana)"""
    a = q.astype(np.float32).mean(2); return float(np.median(np.abs(a - ndimage.gaussian_filter(a, 0.02 * px))) * 128 / max(40.0, float(np.median(a))))


def _parecido(a, b): return float(np.abs(np.asarray(a, float) - np.asarray(b, float)).mean())


def color_del_mueble(P):
    """el color que más superficie de frente ocupa (los que se parecen suman juntos)"""
    A = [((p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) * (0.35 if p["tipo"] == "hueco" else 1.0) * (0.3 if p.get("visto", 1) < 0.6 else 1.0), p["color"]) for p in P]
    return max(A, key=lambda x: sum(a for a, c in A if _parecido(c, x[1]) < 24))[1] if A else None


def ajustar_frente(P, W, H):
    """la caja medida coge a veces cosas de los lados (una chaqueta, la pared, el suelo): se quitan de los bordes los trozos que no son del
    mueble y se corrigen los «huecos» que en realidad son un frente tapado o con veta marcada. Devuelve (paneles, u0, u1): la parte de la caja que es mueble"""
    if not P: return P, 0.0, 1.0
    base = color_del_mueble(P); P = [dict(p) for p in P]; es = lambda p: _parecido(p["color"], base) < 34
    lim = dict(u0=0.0, u1=1.0, v0=0.0, v1=1.0)
    for lado, otro in (("u0", "u1"), ("u1", "u0"), ("v0", "v1"), ("v1", "v0")):
        for _ in range(3):
            toca = [p for p in P if abs(p[lado] - lim[lado]) < 0.012]
            if not toca or len(toca) == len(P) or any(es(p) for p in toca): break
            nuevo = (min if lado[1] == "0" else max)(p[otro] for p in toca)
            if (nuevo if lado[1] == "0" else 1 - nuevo) > (0.45 if lado[0] == "u" else 0.3): break
            lim[lado] = nuevo; Q = []
            for p in P:                                                       # lo que queda dentro del nuevo límite
                p = dict(p); p[lado] = max(p[lado], nuevo) if lado[1] == "0" else min(p[lado], nuevo)
                if p["u1"] - p["u0"] > 0.012 and p["v1"] - p["v0"] > 0.012: Q.append(p)
            P = Q
    an, al = lim["u1"] - lim["u0"], lim["v1"] - lim["v0"]
    for p in P:
        for a, b, l, e in (("u0", "u1", lim["u0"], an), ("v0", "v1", lim["v0"], al)): p[a], p[b] = (p[a] - l) / e, (p[b] - l) / e
        w, h = (p["u1"] - p["u0"]) * W * an, (p["v1"] - p["v0"]) * H * al
        tapado = p.get("visto", 1) < 0.6
        if p["tipo"] == "hueco" and (tapado or (es(p) and p.get("textura", 0) < 40)): p["tipo"] = "cajon" if h < 0.55 and w > h * 1.3 else "puerta"
        if tapado: p["color"] = list(base)
    return P, lim["u0"], lim["u1"]


def tiradores(q, px=160):
    """tiradores en la foto de un frente: manchas alargadas y finas que destacan del fondo → [(u, v desde abajo, horizontal, largo m)]"""
    h, w = q.shape[:2]
    if h < 10 or w < 10: return []
    a = q.astype(np.float32).mean(2); f = ndimage.median_filter(a, size=(max(3, int(0.09 * px)) | 1,) * 2, mode="nearest"); d = ndimage.gaussian_filter(np.abs(a - f), 0.7); u = max(11.0, 4 * float(np.median(d)) + 4); lab, n = ndimage.label(ndimage.binary_closing(d > u, iterations=1)); C = []
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        r, c = sl; al, an = (r.stop - r.start) / px, (c.stop - c.start) / px; lg, gr = max(al, an), min(al, an); m = 0.012 * px
        if not (0.05 <= lg <= 0.34 and gr <= 0.055 and lg > 2.1 * gr) or c.start < m * (an < al) or c.stop > w - m * (an < al) or r.start < m * 0.5 or r.stop > h - m * 0.5: continue
        C.append((float(d[sl][lab[sl] == k].sum()), (c.start + c.stop) / 2 / w, 1 - (r.start + r.stop) / 2 / h, an > al, round(float(np.clip(lg, 0.08, 0.32)), 3)))
    C.sort(reverse=True)
    if not C: return []
    out = [C[0]] + [x for x in C[1:2] if x[0] > 0.5 * C[0][0] and x[3] == C[0][3] and abs(x[2] - C[0][2]) < 0.12 and abs(x[1] - C[0][1]) > 0.3]
    return [x[1:] for x in out]


def demasiados(P, W, H):
    """un frente con muchos más trozos de los que caben de verdad es que la foto estaba borrosa o torcida"""
    return len(P) > 4 + 3.0 * W * H and len(P) > 6


def limpiar_paneles(P, W, H):
    """paneles creíbles: una puerta de 1,5 m son varias; los frentes de tono parecido quedan del mismo color; las bisagras, según el tirador"""
    if P is None: return None
    out = []
    for p in P:
        an = (p["u1"] - p["u0"]) * W
        if p["tipo"] == "puerta" and (p["v1"] - p["v0"]) * H < 0.75 and not p.get("cristal") and any(q[2] and q[3] > 0.075 and abs(q[0] - 0.5) < 0.3 for q in p.get("tiradores", [])): p["tipo"] = "cajon"   # tirador tumbado: cajón o abatible
        if p["tipo"] == "puerta" and an > 0.75:                             # puerta demasiado ancha: es un par (o más) cuya junta no se ve
            n = max(2, round(an / 0.5)); ps = [dict(p, u0=p["u0"] + (p["u1"] - p["u0"]) * i / n, u1=p["u0"] + (p["u1"] - p["u0"]) * (i + 1) / n) for i in range(n)]
            for q in ps: q.pop("tiradores", None)
            out += ps
        else: out.append(p)
    fr = [p for p in out if p["tipo"] != "hueco"]
    if fr:
        C = np.array([p["color"] for p in fr], float); base = np.median(C, 0)
        for p, c in zip(fr, C):
            if np.abs(c - base).mean() < 26: p["color"] = [int(v) for v in base]
    pt = sorted((p for p in out if p["tipo"] == "puerta"), key=lambda p: (round(p["v0"], 1), p["u0"]))
    for i, p in enumerate(pt):                                                # puertas vecinas: tiradores juntos; si se ve el tirador, manda él
        T_ = p.get("tiradores"); p["bisagra"] = ("i" if T_[0][0] > 0.5 else "d") if T_ else ("i" if i % 2 == 0 else "d")
    return out


def sin_lo_de_delante(vista, o, objs, cara):
    """marca como no visto el trozo de frente que tapa otro mueble arrimado (la cama delante de la cajonera)"""
    org, eu, _, an, al, nor = cara; h, w = vista.shape
    for q in objs:
        if q is o or q["tipo"] in ("lampara_techo", "cortina", "alfombra", "cuadro", "puerta", "tele", "silla"): continue
        b = q["caja"]; E = np.array([esquina_mundo(b, sx * b["sx"] / 2, sy * b["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]) - org[:2]; d, u = E @ nor[:2], E @ eu[:2]
        if d.max() < 0.05 or d.min() > 0.30: continue
        u0, u1 = max(0, u.min()), min(an, u.max()); z1 = min(al, b["z1"] - org[2]); z0 = max(0, b["z0"] - org[2])
        if u1 > u0 and z1 > z0: vista[int((1 - z1 / al) * h):int((1 - z0 / al) * h), int(u0 / an * w):int(u1 / an * w)] = False
    return vista


def frente_de_foto(img, W, H, vista=None, px=160):
    """foto del frente → (paneles listos para dibujar, u0, u1). vista: qué parte de la foto se vio de verdad (lo demás es relleno)"""
    P = panelar(img, W, H, px)
    if P is None: return None, 0.0, 1.0
    if vista is not None:
        h, w = vista.shape
        for p in P: q = vista[int((1 - p["v1"]) * h):int((1 - p["v0"]) * h) + 1, int(p["u0"] * w):int(p["u1"] * w) + 1]; p["visto"] = float(q.mean()) if q.size else 0.0
    w, h = max(24, int(W * px)), max(24, int(H * px)); im = np.asarray(Image.fromarray(img).resize((w, h), Image.LANCZOS)); m = int(0.015 * px)
    for p in P:
        p["veta"] = round(veta(im[int((1 - p["v1"]) * h) + m:int((1 - p["v0"]) * h) - m, int(p["u0"] * w) + m:int(p["u1"] * w) - m], px), 2) if (p["u1"] - p["u0"]) * w > 3 * m and (p["v1"] - p["v0"]) * h > 3 * m else None
        k = (max(p["color"]) - min(p["color"])) / max(1, max(p["color"])); r_, g_, b_ = p["color"]; p["madera"] = bool(((p["veta"] or 0) > 1.2 and k > 0.07 or k > 0.36) and r_ >= g_ >= b_ and g_ - b_ >= 0.22 * (r_ - b_))
        if p["tipo"] == "hueco": continue
        T_ = tiradores(im[int((1 - p["v1"]) * h) + m:int((1 - p["v0"]) * h) - m, int(p["u0"] * w) + m:int(p["u1"] * w) - m], px)
        if T_ and p.get("visto", 1) > 0.6: p["tiradores"] = T_
    P, u0, u1 = ajustar_frente(P, W, H)
    if demasiados(P, W * (u1 - u0), H):                                       # frente normal de puertas iguales, con el color del mueble
        L_ = W * (u1 - u0); n = max(2, 2 * round(L_ / 0.9)) if H < 1.2 else max(2, round(L_ / 0.5)); c_ = color_del_mueble(P)
        return limpiar_paneles([dict(u0=i / n, u1=(i + 1) / n, v0=0.0, v1=1.0, tipo="puerta", color=list(c_), visto=1.0, veta=0.0, madera=False) for i in range(n)], L_, H), u0, u1
    return limpiar_paneles(P, W * (u1 - u0), H), u0, u1


def cuarteron(q):
    """¿la puerta lleva moldura rectangular? → margen (0..0,5 del lado corto) o None. q: recorte de la puerta"""
    a = q.astype(np.float32).mean(2); h, w = a.shape
    if min(h, w) < 40: return None
    a = ndimage.gaussian_filter(a, 1.0); L_ = min(h, w); r = []
    for P, n in ((np.median(np.abs(np.gradient(a, axis=1))[int(h * 0.3):int(h * 0.7)], 0), w), (np.median(np.abs(np.gradient(a, axis=0))[:, int(w * 0.3):int(w * 0.7)], 1), h)):
        base = np.median(P[int(n * 0.38):int(n * 0.62)]) + 0.35; i0, i1 = int(0.07 * L_), int(0.34 * L_)
        for T_ in (P[i0:i1], P[::-1][i0:i1]): r.append((float(T_.max() / base), (i0 + int(T_.argmax())) / L_))
    si = [x for x in r if x[0] > 3.0]; return round(float(np.median([x[1] for x in si])), 3) if len(si) >= 3 and max(x[1] for x in si) - min(x[1] for x in si) < 0.2 else None


def hojas_de_cajas(D, W, H):
    """D: [(etiqueta, voto, u0, u1, v0, v1)] → (contorno del mueble, [hojas]) o None. Una caja que contiene varias hojas es el conjunto, no una hoja"""
    ar = lambda b: max(0, b[1] - b[0]) * max(0, b[3] - b[2]); cor = lambda a, b: ar((max(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), min(a[3], b[3])))
    F = [(v, b) for e, v, *b in D if any(k in e for k in ("wardrobe", "sideboard", "dresser")) and ar(b) > 0.25]; H_ = [(v, b) for e, v, *b in D if ("door" in e or "drawer" in e) and (b[1] - b[0]) * W > 0.12 and (b[3] - b[2]) * H > 0.08]
    hojas = []
    for v, b in sorted(H_, key=lambda x: -x[0]):
        dentro = [c for w, c in H_ if c is not b and cor(b, c) > 0.8 * ar(c) and ar(c) < 0.62 * ar(b)]
        if any(cor(c, d) < 0.25 * min(ar(c), ar(d)) for i, c in enumerate(dentro) for d in dentro[i + 1:]): continue
        if ar(b) > 0.85 and len(H_) > 1 or any(cor(b, c) > 0.3 * min(ar(b), ar(c)) for c in hojas): continue
        hojas.append(b)
    if not hojas: return None
    todo = (min(b[0] for b in hojas), max(b[1] for b in hojas), min(b[2] for b in hojas), max(b[3] for b in hojas)); con = [b for v, b in F if cor(b, todo) > 0.85 * ar(todo)]
    M = max(con, key=ar) if con else todo; hojas = [b for b in hojas if cor(b, M) > 0.7 * ar(b)]
    return (tuple(M), hojas) if sum(ar(b) for b in hojas) > 0.45 * ar(M) else None


def sin_lo_del_lado(img, U0, U1, hojas):
    """(23 dic noche) una hoja del borde de color muy distinto a las demás, que son todas iguales, es lo que hay al lado (una puerta abierta, la nevera…): el mueble acaba antes"""
    h, w = img.shape[:2]; col = lambda b: np.median(img[int((1 - b[3]) * h):int((1 - b[2]) * h) + 1, int(b[0] * w):int(b[1] * w) + 1].reshape(-1, 3), 0).astype(float)
    if len(hojas) < 3: return U0, U1, hojas
    C_ = [col(b) for b in hojas]
    for lado in (0, 1):
        k = min(range(len(hojas)), key=lambda i: hojas[i][0]) if lado == 0 else max(range(len(hojas)), key=lambda i: hojas[i][1]); otros = [i for i in range(len(hojas)) if i != k]
        if any((hojas[i][0] < hojas[k][1] - 0.03) if lado == 0 else (hojas[i][1] > hojas[k][0] + 0.03) for i in otros): continue   # no está sola en su lado
        m_ = np.median([C_[i] for i in otros], 0)
        if max(np.abs(C_[i] - m_).mean() for i in otros) < 28 and np.abs(C_[k] - m_).mean() > 70:
            q = [hojas[i] for i in otros]; return (min(b[0] for b in q), U1, q) if lado == 0 else (U0, max(b[1] for b in q), q)
    return U0, U1, hojas


_GD = {}


def cajas_en_foto(f, textos): return cajas_en_frente(f, textos, min(800, max(480, min(f.size))))      # (24 dic) una foto entera, a su propio tamaño: ampliarla no enseña más y tarda casi el triple


def cajas_en_frente(f, textos=("cabinet door. drawer. open shelf.", "cabinet. sideboard. wardrobe."), lado=None):
    """lo que el detector señala en la foto enderezada de un mueble → [(etiqueta, voto, u0, u1, v0, v1)] (v desde abajo)"""
    import torch
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
    dev = "cuda" if torch.cuda.is_available() else "cpu"; G = "IDEA-Research/grounding-dino-base"; w, h = f.size; D = []
    if not _GD: _GD.update(p=AutoProcessor.from_pretrained(G), m=acelera(AutoModelForZeroShotObjectDetection.from_pretrained(G).to(dev).eval()))
    for tx in textos:
        with torch.no_grad(): e = _GD["p"](images=f, text=tx, return_tensors="pt", **(dict(size=dict(shortest_edge=lado, longest_edge=int(lado * 1.667))) if lado else {})).to(dev); q = _GD["p"].post_process_grounded_object_detection(_GD["m"](**e), e.input_ids, threshold=0.25, text_threshold=0.2, target_sizes=[(h, w)])[0]
        D += [(str(l), float(v), max(0, b[0]) / w, min(w, b[2]) / w, 1 - min(h, b[3]) / h, 1 - max(0, b[1]) / h) for b, l, v in zip(q["boxes"].tolist(), q.get("text_labels", q.get("labels")), q["scores"].tolist())]
    return D


def tiradores_dino(img, W, H):
    """(24 dic) tiradores y pomos en la foto enderezada del mueble (W × H m) → [dict(u, v, an, al, voto)] en metros desde la esquina de abajo a la izquierda"""
    Q = []
    for _, s, u0, u1, v0, v1 in sorted(cajas_en_frente(Image.fromarray(img), ("handle. knob.", "door handle. drawer handle.")), key=lambda q: -q[1]):
        an, al = (u1 - u0) * W, (v1 - v0) * H
        if not 0.012 < max(an, al) < 0.45 or min(an, al) > 0.115 or (min(an, al) > 0.075 and max(an, al) > 0.13): continue
        Q.append(dict(u=(u0 + u1) / 2 * W, v=(v0 + v1) / 2 * H, an=an, al=al, voto=round(s, 2)))
    out = []
    for q in Q:                                                               # el mismo tirador señalado varias veces: manda el más seguro
        if not any(abs(q["u"] - z["u"]) < 0.5 * max(q["an"], z["an"]) + 0.015 and abs(q["v"] - z["v"]) < 0.5 * max(q["al"], z["al"]) + 0.015 for z in out): out.append(q)
    return out


def color_de_cantos(T):
    """el color de las tablas de una estantería, por los cantos entre huecos. Hay mezcladas cosas y fondos: si una parte clara de los cantos es de madera, la tabla es de madera (un papel blanco asomando no la hace blanca)"""
    l_ = T.mean(1); C = T[l_ >= np.percentile(l_, 35)]; r, g_, b = C.T; mad = (r >= g_) & (g_ >= b) & (r - b > 0.20 * r) & (r - b < 0.72 * r) & ((g_ - b) > 0.25 * (r - b)) & (r > 85)      # (lo oscuro es el fondo del estante)
    if 0.30 < mad.mean() < 0.95:
        M = C[mad]; k = np.round(M / 24).astype(int); u, n = np.unique(k, axis=0, return_counts=True); z = np.abs(k - u[n.argmax()]).max(1) <= 1; return [int(v) for v in np.median(M[z], 0)]
    return [int(v) for v in np.median(T[l_ >= np.percentile(l_, 45)], 0)]


def color_de_tapa(cams, o):
    """color de la tapa de un mueble visto desde arriba, o None si casi no se ve"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); m = 0.03; p0 = esquina_mundo(b, -b["sx"] / 2 + m, -b["sy"] / 2 + m); im, cob = g.textura_nitida(cams, np.array([*p0, b["z1"]]), np.array([c, s, 0.0]), np.array([-s, c, 0.0]), b["sx"] - 2 * m, b["sy"] - 2 * m, normal=np.array([0, 0, 1.0]), px_m=160, max_cams=8); v = g.ULTIMA_MASCARA
    if not cob or v.mean() < 0.2: return None
    if not CFG.get("tapa_por_grupos", True): q = im[v].astype(float); k = np.round(q / 18).astype(int); u, n = np.unique(k, axis=0, return_counts=True); z = np.abs(k - u[n.argmax()]).max(1) <= 1; return [int(x) for x in np.median(q[z], 0)] if z.mean() > 0.18 else None
    return color_con_trastos(im, v, 160)


def color_con_trastos(im, v, px, borde=0.05):
    """(24 dic) el color de una mesa con cosas encima. El color que más se repetía era el negro del portátil y el teclado (todos los negros son iguales y la madera no): se agrupan los colores por su tono
    y cuenta tanto lo que ocupan como lo que ocupan en el canto, donde casi nunca hay trastos"""
    from scipy.cluster.vq import kmeans2
    H, W = v.shape; yy, xx = np.where(v); q = im[v].astype(float); f = np.sqrt(q); bo = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)) < max(2, borde * px); np.random.seed(0)
    if len(q) < 60: return None
    C, _ = kmeans2(f[:: max(1, len(f) // 6000)], 5, minit="++", seed=0); d = ((f[:, None] - C[None]) ** 2).sum(2).argmin(1); K = [k for k in range(5) if (d == k).mean() > 0.02]; M = {k: np.median(q[d == k], 0) for k in K}; T = {k: M[k] / max(1.0, M[k].sum()) for k in K}; n_ = {k: 0.5 * float((d == k).mean()) + 0.5 * float((d[bo] == k).mean() if bo.any() else (d == k).mean()) for k in K}; gr = []
    for k in sorted(K, key=lambda k: -n_[k]):                                 # cada color se junta con el principal si es del mismo tono (la madera a la sombra), no en cadena (el reflejo de la ventana no es la madera)
        r = next((r for r in gr if np.abs(T[k] - T[r[0]]).max() < (0.045 if min(M[k].mean(), M[r[0]].mean()) > 60 else 0.03) and max(M[k].mean(), M[r[0]].mean()) < 1.6 * min(M[k].mean(), M[r[0]].mean())), None)
        if r is None: gr.append([k])
        else: r.append(k)
    r = max(gr, key=lambda r: sum(n_[k] for k in r))
    if sum(n_[k] for k in r) <= 0.2: return None
    med_ = lambda z: (lambda l: np.median(z[(l >= np.percentile(l, 35)) & (l <= np.percentile(l, 88))], 0))(z.mean(1)); c = med_(q[np.isin(d, r)])
    if c.max() >= 249 and c.max() - c.min() > 40:                             # (2 ene) con el sol en el barniz el rojo topa en 255 y el resto no: un roble miel salía amarillo verdoso (47334559). Lo quemado no dice el tono: se coge de lo que no lo está
        z = q[(q.max(1) < 246) & (q.max(1) > 70) & (q.argmax(1) == c.argmax())]; return [int(x) for x in med_(z)] if len(z) > 0.08 * len(q) else None
    return [int(x) for x in c]                 # lo más oscuro del grupo es la sombra de los trastos


def poner_tiradores(P, T, W, H, arco=None):
    """reparte los tiradores vistos entre las hojas del mueble; a las hojas sin tirador a la vista se les pone como a sus hermanas. → forma ("arco", "barra" o "pomo") o None si no se vio ninguno"""
    if not T: return None
    J = [p["u1"] * W for p in P if p["tipo"] in ("puerta", "cristal") and any(q is not p and q["tipo"] in ("puerta", "cristal") and abs(q["u0"] - p["u1"]) * W < 0.03 and min(q["v1"], p["v1"]) - max(q["v0"], p["v0"]) > 0.3 for q in P)]; T2 = []
    for q in T:                                                               # (24 dic) lo que cruza la junta de dos puertas no es un tirador: son dos pomos, uno en cada hoja
        if q["an"] > 1.3 * q["al"] and q["an"] < 0.17 and any(abs(q["u"] - x) < 0.3 * q["an"] for x in J): d = min(0.045, q["al"], q["an"] / 2.4); T2 += [dict(q, u=q["u"] + k * (q["an"] / 2 - d / 2), an=d, al=d) for k in (-1, 1)]
        else: T2.append(q)
    T = T2; med = lambda k, f: (lambda L: float(np.median(L)) if L else None)([f(q) for q in k]); hz = [q for q in T if q["an"] > 1.3 * q["al"]]; ve = [q for q in T if q["al"] > 1.3 * q["an"]]
    ra, rv = med(hz, lambda q: q["al"] / q["an"]), med(ve, lambda q: q["an"] / q["al"]); forma = "pomo" if np.median([max(q["an"], q["al"]) for q in T]) < 0.065 else "arco" if (ra is not None and ra > 0.2) or (ra is None and rv is not None and rv > 0.24) or arco else "barra"
    con = []
    for p in P:
        if p["tipo"] not in ("puerta", "cajon", "cristal"): continue
        x0, x1, z0, z1 = p["u0"] * W, p["u1"] * W, p["v0"] * H, p["v1"] * H; L = [q for q in T if x0 - 0.01 < q["u"] < x1 + 0.01 and z0 - 0.01 < q["v"] < z1 + 0.01]; L = sorted(L, key=lambda q: -q["voto"])[: 2 if x1 - x0 > 0.75 else 1]; p.pop("tiradores", None)
        if not L: continue
        p["tiradores"] = []
        for q in L:
            hor = bool(q["an"] > q["al"]) if max(q["an"], q["al"]) > 1.3 * min(q["an"], q["al"]) else p["tipo"] == "cajon"; p["tiradores"].append([round((q["u"] - x0) / max(0.05, x1 - x0), 3), round((q["v"] - z0) / max(0.05, z1 - z0), 3), hor, round(max(q["an"], q["al"]), 3)])
        con.append(p)
    for p in P:                                                               # hermana: misma altura desde el borde y mismo largo; en las puertas, al lado contrario de la vecina
        if p in con or p["tipo"] not in ("puerta", "cajon") or not con: continue
        an, al = (p["u1"] - p["u0"]) * W, (p["v1"] - p["v0"]) * H; h = [q for q in con if q["tipo"] == p["tipo"]] or con; h = min(h, key=lambda q: abs(q["u0"] - p["u0"]) + 0.5 * abs(q["v0"] - p["v0"])); tu, tv, hor, lg = h["tiradores"][0]; ha, hl = (h["v1"] - h["v0"]) * H, (h["u1"] - h["u0"]) * W
        if h["tipo"] != p["tipo"]: p["tiradores"] = [[0.5, 0.6, True, lg]] if p["tipo"] == "cajon" else [[0.9, 0.85, False, lg]]; continue
        if p["tipo"] == "cajon": p["tiradores"] = [[0.5, tv, hor, lg]]; continue
        arr = tv > 0.5; d = (1 - tv) * ha if arr else tv * ha; e = min(tu, 1 - tu) * hl; tv2 = 1 - d / al if arr else d / al; i_h, i_p = int((h["u0"] + h["u1"]) / 2 / max(0.05, h["u1"] - h["u0"])), int((p["u0"] + p["u1"]) / 2 / max(0.05, p["u1"] - p["u0"])); izq = (tu < 0.5) == ((i_h - i_p) % 2 == 0)
        p["tiradores"] = [[round(e / an if izq else 1 - e / an, 3), round(tv2, 3), hor, lg]]
    return forma if con else None


def estanteria_dino(img, W, H, vista=None):
    """estantería: el contorno lo da el detector (la caja medida coge lo que hay al lado); dentro, los huecos por las tablas y las puertas y cajones por el detector"""
    D = cajas_en_frente(Image.fromarray(img)); ar = lambda b: (b[1] - b[0]) * (b[3] - b[2])
    F = [(v * ar(b) ** 0.5, b) for e, v, *b in D if any(k in e for k in ("shelf", "wardrobe", "sideboard")) and "door" not in e and ar(b) > 0.35 and b[1] - b[0] > 0.45 and b[3] - b[2] > 0.6 and v > 0.3]
    if any(ar(b) < 0.9 for _, b in F): F = [x for x in F if ar(x[1]) < 0.9]   # la caja que lo abarca todo no dice nada
    v1 = max(F)[1][3] if F and max(F)[1][3] < 0.92 else 1.0; img = img[int((1 - v1) * img.shape[0]):]; H *= v1; D = [(e, v, b[0], b[1], b[2] / v1, min(1.0, b[3] / v1)) for e, v, *b in D]
    u0, u1 = (max(F)[1][0], max(F)[1][1]) if F else (0.0, 1.0); u0, u1 = (0.0 if u0 < 0.05 else u0), (1.0 if u1 > 0.95 else u1); h, w = img.shape[:2]; im = img[:, int(u0 * w):int(u1 * w)]
    P = panelar(im, W * (u1 - u0), H) or []
    if len(P) > 6 + 22 * W * (u1 - u0) * H: P = []
    H_ = []
    D2 = sorted([(v, b) for e, v, *b in D if ("door" in e or "drawer" in e) and v > 0.4 and ar(b) < 0.4 * (u1 - u0) and b[0] > u0 - 0.04 and b[1] < u1 + 0.04], key=lambda x: -x[0])
    for v, b in D2:                                                           # una puerta de verdad es lisa; lo que tiene cosas dentro es un hueco
        q = [max(0, (b[0] - u0) / (u1 - u0)), min(1, (b[1] - u0) / (u1 - u0)), max(0, b[2]), min(1, b[3])]; z = im[int((1 - q[3]) * h) + 4:int((1 - q[2]) * h) - 4, int(q[0] * im.shape[1]) + 4:int(q[1] * im.shape[1]) - 4]
        if z.size == 0 or q[1] - q[0] < 0.1 or any(min(q[1], k[1]) - max(q[0], k[0]) > 0.03 and min(q[3], k[3]) - max(q[2], k[2]) > 0.03 for k in H_): continue
        c = np.median(z.reshape(-1, 3), 0)
        if float(np.percentile(np.abs(z.astype(float) - c).mean(2), 75)) < 20: H_.append(q + [c])
    out = []
    for p in P:                                                               # huecos y tablas que no estén tapados por una hoja
        t_ = sum(max(0, min(p["u1"], k[1]) - max(p["u0"], k[0])) * max(0, min(p["v1"], k[3]) - max(p["v0"], k[2])) for k in H_) / max(1e-6, (p["u1"] - p["u0"]) * (p["v1"] - p["v0"]))
        if t_ < 0.4: p = dict(p, tipo="hueco"); out.append(p)
    for k in H_:
        an, al = (k[1] - k[0]) * W * (u1 - u0), (k[3] - k[2]) * H
        for p in out:                                                         # el hueco vecino acaba donde empieza la hoja
            if min(p["v1"], k[3]) - max(p["v0"], k[2]) > 0.02 and min(p["u1"], k[1]) - max(p["u0"], k[0]) > 0:
                if k[0] <= p["u0"]: p["u0"] = k[1]
                elif k[1] >= p["u1"]: p["u1"] = k[0]
        out.append(dict(u0=k[0], u1=k[1], v0=k[2], v1=k[3], tipo="cajon" if an > 1.3 * al else "puerta", color=[int(v) for v in k[4]], visto=1.0, madera=es_de_madera(k[4])))
    out = [p for p in out if p["u1"] - p["u0"] > 0.03 and p["v1"] - p["v0"] > 0.03]
    # tiras estrechas del borde: el costado del mueble visto de lado, o lo que hay encima de la tapa
    for lado, otro, lim in (("v1", "v0", 0.16), ("u1", "u0", 0.24), ("u0", "u1", 0.24)):
        fin = 1.0 if lado[1] == "1" else 0.0; T_ = [p for p in out if abs(p[lado] - fin) < 0.02]; res = [p for p in out if not any(p is q for q in T_)]
        if not T_ or len(res) < 2 or any(p["tipo"] != "hueco" for p in T_): continue
        c_ = (min if fin else max)(p[otro] for p in T_); an_ = abs(fin - c_)
        if an_ > lim or max(abs(p[otro] - c_) for p in T_) > 0.05: continue
        if lado[0] == "u":                                                    # solo si es liso (sin cosas dentro)
            z = im[:, int(min(c_, fin) * im.shape[1]) + 3:max(int(min(c_, fin) * im.shape[1]) + 6, int(max(c_, fin) * im.shape[1]) - 3)].astype(float)
            k_ = max(1, z.shape[0] // 8); trozos = [z[i:i + k_].reshape(-1, 3) for i in range(0, z.shape[0] - k_ + 1, k_)]; ruido = float(np.median([np.percentile(np.abs(q - np.median(q, 0)).mean(1), 60) for q in trozos]))
            if CFG.get("chivato"): print("borde", lado, round(an_, 2), round(ruido, 1))
            if ruido > 16: continue
        out = res; e_ = 1 - an_
        for p in out:
            for k in (lado, otro): p[k] = min(1.0, p[k] / e_) if fin else max(0.0, (p[k] - an_) / e_)
        if lado == "u1": u1 = u0 + (u1 - u0) * e_
        elif lado == "u0": u0 = u1 - (u1 - u0) * e_
        else: v1 *= e_
        im = im[:, int((0 if fin else an_) * im.shape[1]):int((e_ if fin else 1) * im.shape[1])] if lado[0] == "u" else im[int(an_ * im.shape[0]):]
    return dict(paneles=limpiar_paneles(out, W * (u1 - u0), H) if out else None, u0=u0, u1=u1, v1=v1)


def frente_dino(img, W, H, viejos=None):
    """(23 dic) el detector señala en la foto enderezada el mueble y cada puerta y cajón → dict(paneles, u0, u1, v1, tapa) o None si no lo ve claro"""
    f = Image.fromarray(img); w, h = f.size; D = cajas_en_frente(f)
    R_ = hojas_de_cajas(D, W, H); HU = frentes.estantes(img, D, W, H, cajas_en_frente) if CFG.get("estantes_abiertos", True) else []
    if HU:                                                                    # (24 dic) con estantes abiertos: las puertas que no los pisan, aunque el detector dude algo más de ellas
        ar_ = lambda b: max(0, b[1] - b[0]) * max(0, b[3] - b[2]); cor_ = lambda a, b: ar_((max(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), min(a[3], b[3]))); ho = []
        for v_, b_ in sorted([(v, tuple(b)) for e, v, *b in D if ("door" in e or "drawer" in e) and v > 0.26 and (b[1] - b[0]) * W > 0.12 and (b[3] - b[2]) * H > 0.08 and ar_(b) < 0.6], key=lambda x: -x[0]):
            den = [c for e, v, *c in D if ("door" in e or "drawer" in e) and v > 0.26 and tuple(c) != b_ and cor_(b_, c) > 0.8 * ar_(c) and ar_(c) < 0.62 * ar_(b_)]
            if any(cor_(c, d) < 0.25 * min(ar_(c), ar_(d)) for i, c in enumerate(den) for d in den[i + 1:]) or any(cor_(b_, c) > 0.25 * min(ar_(b_), ar_(c)) for c in HU + ho): continue
            ho.append(b_)
        T_ = ho + HU; R_ = ((min(b[0] for b in T_), max(b[1] for b in T_), min(b[2] for b in T_), max(b[3] for b in T_)), ho)
    if R_ is None: return None
    (U0, U1, V0, V1), hojas = R_
    if not HU: U0, U1, hojas = sin_lo_del_lado(img, U0, U1, hojas)
    if CFG.get("frente_ajeno", True) and not HU: U0, U1 = frentes.ajeno(img, W, U0, U1, hojas)
    if HU: U0, U1 = 0.0 if U0 < 0.12 else U0, 1.0 if U1 > 0.88 else U1
    if V0 < 0.12: V0 = 0.0
    if V1 > 0.93: V1 = 1.0
    out = []; bajo = min(b[2] for b in hojas + HU)
    for u0, u1, v0, v1 in hojas:
        q = img[int((1 - v1) * h):int((1 - v0) * h) + 1, int(u0 * w):int(u1 * w) + 1]; m = max(2, min(q.shape[:2]) // 12); q = q[m:-m, m:-m]
        if q.size == 0: continue
        col = np.median(q.reshape(-1, 3), 0); an, al = (u1 - u0) * W, (v1 - v0) * H; k = (col.max() - col.min()) / max(1, col.max()); ve = veta(q, w / W)
        p = dict(u0=(u0 - U0) / (U1 - U0), u1=(u1 - U0) / (U1 - U0), v0=max(0.0, (v0 - V0) / (V1 - V0)), v1=min(1.0, (v1 - V0) / (V1 - V0)), tipo="cajon" if an > 1.3 * al and al < 0.55 else "puerta", color=[int(x) for x in col], visto=1.0, veta=round(ve, 2), revuelto=round(float(np.median(np.abs(q.reshape(-1, 3).astype(float) - col).max(1))), 1),
                 madera=bool((ve > 1.2 and k > 0.12 or k > 0.36) and col[0] >= col[1] >= col[2]))
        k_ = min(1.0, 160 * W / w); T_ = tiradores(np.asarray(Image.fromarray(q).resize((max(8, int(q.shape[1] * k_)), max(8, int(q.shape[0] * k_))), Image.LANCZOS)), 160)
        if T_: p["tiradores"] = T_
        c = cuarteron(q)
        if c: p["cuarteron"] = c
        if CFG.get("vitrinas", True) and p["tipo"] == "puerta" and al > 0.28 and an > 0.18:      # (24 dic) puerta con cristal: se ve lo de dentro
            vt = frentes.vitrina(img[int((1 - v1) * h):int((1 - v0) * h) + 1, int(u0 * w):int(u1 * w) + 1])
            if not vt and p["revuelto"] > 14 and CFG.get("vitrina_mirada", True):
                try: vt = frentes.vitrina_mirada(img[int((1 - v1) * h):int((1 - v0) * h) + 1, int(u0 * w):int(u1 * w) + 1])
                except Exception: vt = None
            if vt: p["cristal"] = vt; p.pop("cuarteron", None); m_ = max(2, int(0.05 * min(q.shape[:2]))); p["color"] = [int(x) for x in np.median(np.concatenate([q[:m_].reshape(-1, 3), q[-m_:].reshape(-1, 3), q[:, :m_].reshape(-1, 3), q[:, -m_:].reshape(-1, 3)]), 0)]; p["madera"] = es_de_madera(p["color"])
        out.append(p)
    HU_ = [dict(u0=(b[0] - U0) / (U1 - U0), u1=(b[1] - U0) / (U1 - U0), v0=max(0.0, (b[2] - V0) / (V1 - V0)), v1=min(1.0, (b[3] - V0) / (V1 - V0)), tipo="hueco", lleno=True, visto=1.0, color=[int(x) for x in np.median(img[int((1 - b[3]) * h):int((1 - b[2]) * h) + 1, int(b[0] * w):int(b[1] * w) + 1].reshape(-1, 3), 0)]) for b in HU]
    if out and sum(1 for p in out if p.get("cuarteron")) >= 0.5 * len(out):          # todas las hojas del mueble son iguales
        c = float(np.median([p["cuarteron"] for p in out if p.get("cuarteron")]))
        for p in out: p["cuarteron"] = c; p["madera"] = es_de_madera(p["color"])   # la moldura parece veta: solo es madera si tiene su color
    out += HU_
    # hojas vecinas: comparten borde si casi se tocan
    for a, b in (("u0", "u1"), ("v0", "v1")):
        o_ = ("v0", "v1") if a == "u0" else ("u0", "u1"); esc_ = (W * (U1 - U0)) if a == "u0" else H * (V1 - V0)
        for p in out:
            for q in out:
                if p is not q and min(p[o_[1]], q[o_[1]]) - max(p[o_[0]], q[o_[0]]) > 0.3 * min(p[o_[1]] - p[o_[0]], q[o_[1]] - q[o_[0]]) and abs(p[b] - q[a]) * esc_ < 0.05: p[b] = q[a] = (p[b] + q[a]) / 2
        for p in out:                                                         # y llegan al canto del mueble si quedan a menos de 3 cm
            if p[a] * esc_ < 0.03: p[a] = 0.0
            if (1 - p[b]) * esc_ < 0.03: p[b] = 1.0
    for p in viejos or []:                                                    # los estantes abiertos que ya se veían, si no hay una hoja encima
        q = dict(p); q["u0"], q["u1"] = (max(p["u0"], U0) - U0) / (U1 - U0), (min(p["u1"], U1) - U0) / (U1 - U0); q["v0"], q["v1"] = max(0, (p["v0"] - V0) / (V1 - V0)), min(1, (p["v1"] - V0) / (V1 - V0))
        if p["tipo"] == "hueco" and p.get("lleno") and q["u1"] - q["u0"] > 0.08 and q["v1"] - q["v0"] > 0.08 and not any(min(q["u1"], z["u1"]) - max(q["u0"], z["u0"]) > 0.03 and min(q["v1"], z["v1"]) - max(q["v0"], z["v0"]) > 0.03 for z in out): out.append(q)
    if CFG.get("parejas", True):                                              # (25 dic) la otra hoja de la vitrina
        NP_ = frentes.parejas(out); out = [p for p in out if not (p["tipo"] == "hueco" and any(min(p["u1"], q["u1"]) - max(p["u0"], q["u0"]) > 0.3 * (p["u1"] - p["u0"]) and min(p["v1"], q["v1"]) - max(p["v0"], q["v0"]) > 0.3 * (p["v1"] - p["v0"]) for q in NP_))] + NP_; frentes.marcos_iguales(out)
    out = limpiar_paneles(out, W * (U1 - U0), H * (V1 - V0)); tapa = None; techo_ = max(b[3] for b in hojas + HU)
    if V1 - techo_ > 0.02:
        fr = np.median([p["color"] for p in out if p["tipo"] != "hueco"], 0) if any(p["tipo"] != "hueco" for p in out) else np.zeros(3); C_ = []
        for f0 in np.linspace(V1, techo_, 9)[:-1]:                             # la franja con color de madera entre las hojas y lo alto (la más clara: las otras cogen sombra)
            y = int((1 - f0) * h); q = img[y:y + max(3, int(0.012 / H * h)), int((U0 + 0.15 * (U1 - U0)) * w):int((U1 - 0.15 * (U1 - U0)) * w)].reshape(-1, 3)
            if len(q) and es_de_madera(np.median(q, 0)) and np.median(q) > 95 and not es_de_madera(fr): C_.append([int(x) for x in np.median(q, 0)])
        tapa = max(C_, key=sum) if C_ else None
    return dict(paneles=out, u0=U0, u1=U1, v1=V1, tapa=tapa, marco=bajo > 0.03)


def es_de_madera(c): c = [float(v) for v in c]; return c[0] > c[1] > c[2] and (c[0] - c[2]) > 0.32 * c[0] and c[0] > 70


# ------------------------------------------------------------------ estilo por el recorte (CLIP)
ESTILOS = {
    "silla": {"madera": ["a wooden dining chair", "a folding wooden chair"], "tapizada": ["an upholstered fabric dining chair", "a leather dining chair"], "oficina": ["an office swivel chair with wheels", "a gaming chair"],
              "concha": ["a molded plastic shell chair with wooden legs"], "butaca": ["a small upholstered slipper armchair", "a tub accent chair with fabric upholstery"], "taburete": ["a stool without backrest", "a bar stool"]},
    "mesa": {"redonda": ["a round table"], "escritorio": ["a desk with a computer"], "cristal": ["a glass table"], "patas": ["a rectangular dining table with four legs", "a kitchen table"]},
    "mesita": {"redonda": ["a round coffee table"], "cristal": ["a glass coffee table"], "patas": ["a rectangular coffee table", "a small side table"], "cajonera": ["a bedside table with drawers", "a chest of drawers"]},
    "electrodomestico": {"nevera": ["a refrigerator"], "lavadora": ["a washing machine"], "lavavajillas": ["a dishwasher"], "horno": ["a built-in oven"], "cocina": ["a kitchen stove with an oven", "a gas cooker"]},
}
_CLIP = {}


def estilos_clip(t, objs, cams=None, X=None):
    """de qué estilo es cada mueble, por sus fotos. (24 dic) mira hasta tres vistas y hace la media: con una sola, una silla de oficina vista por el asiento parecía tapizada"""
    import torch, verificador
    from transformers import CLIPModel, CLIPProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if not _CLIP:
        n = CFG.get("clip_modelo", "openai/clip-vit-base-patch32"); _CLIP.update(m=CLIPModel.from_pretrained(n).to(dev).eval(), p=CLIPProcessor.from_pretrained(n))
    out = {}
    for o in objs:
        T_ = ESTILOS.get(o["tipo"]); r = t.ruta("recortes", "obj%02d.jpg" % o["id"])
        if not T_: continue
        I_ = [Image.open(r).convert("RGB")] if os.path.exists(r) else []
        if cams is not None and X is not None and CFG.get("estilo_vistas", 3) > 1:
            try: I_ += [f[0] for f in verificador.recortes(cams, o, X, n=int(CFG.get("estilo_vistas", 3)))]
            except Exception as e_: t.log(f"{o.get('nombre')}: vistas para el estilo: {e_}")
        if not I_: continue
        tx = [(k, s) for k, L in T_.items() for s in L]
        with torch.no_grad():
            e = _CLIP["p"](text=["a photo of " + s for _, s in tx], images=I_, return_tensors="pt", padding=True).to(dev); pr = _CLIP["m"](**e).logits_per_image.softmax(-1).mean(0).cpu().numpy()
        d = {k: float(sum(p for (q, _), p in zip(tx, pr) if q == k)) for k in T_}; out[o["id"]] = d
    return out


def decidir_estilo(o, d, P=None):
    """CLIP propone y las medidas mandan"""
    b = o["caja"]; alto = b["z1"] - b["z0"]; larg, corto = max(b["sx"], b["sy"]), min(b["sx"], b["sy"]); d = dict(d or {})
    if o["tipo"] == "silla":
        if b["z1"] > (0.90 if corto < 0.54 else 1.0) or corto < 0.36: d["butaca"] = 0                    # las butacas son bajas y anchas
        if b["z1"] > 0.80: d["taburete"] = 0
        elif b["z1"] < 0.62 and not d: return "taburete"
        if (b["z1"] < 0.74 and corto >= 0.36 or corto >= 0.54 and b["z1"] < 0.92 and d.get("butaca", 0) > 0.25) and d.get("tapizada", 0) + d.get("butaca", 0) > 0.6: return "butaca"   # tapizada y baja (una silla de comedor pasa de 80 cm), o ancha
        d.setdefault("madera", 0.01)
        if d.get("oficina", 0) < 0.5 and max([v for k, v in d.items() if k != "oficina"] or [0]) > 0.18: d["oficina"] = 0      # (24 dic) una silla normal delante de un escritorio se le parece: con dudas, no
    if o["tipo"] in ("mesa", "mesita"):
        if corto / max(larg, 1e-3) < 0.82: d["redonda"] = 0
        elif P is not None:                                                  # planta del tablero: el círculo ocupa el 78 % de su caja, el cuadrado casi todo
            c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); q = P[P[:, 2] > b["z1"] - 0.06][:, :2] - [b["cx"], b["cy"]]; lx, ly = np.abs(q @ [c, s]) / (b["sx"] / 2), np.abs(q @ [-s, c]) / (b["sy"] / 2)
            esq = ((lx > 0.74) & (ly > 0.74) & (lx < 1.02) & (ly < 1.02)).sum() / max(1, len(q))
            if len(q) > 200: d["redonda"] = d.get("redonda", 0) * (0.15 if esq > 0.035 else 1.0) + (0.35 if esq < 0.008 else 0)
        if larg > 1.9 or b["z1"] < 0.6: d["escritorio"] = 0
    if o["tipo"] == "electrodomestico":
        if alto > 1.2: return "nevera"
        d["nevera"] = d.get("nevera", 0) * (1 if alto > 1.0 else 0.2)
        if b["z0"] > 0.35: return "horno"
    if not d or max(d.values()) <= 0: return None
    k = max(d, key=d.get); return None if k == "patas" else k


def con_o_sin_brazos(t, objs):
    """(24 dic) las butacas, ¿llevan brazos? Lo dice SigLIP mirando su foto"""
    import torch, verificador
    B_ = [o for o in objs if o["tipo"] == "silla" and o.get("estilo") in ("butaca", "oficina") and os.path.exists(t.ruta("recortes", "obj%02d.jpg" % o["id"]))]
    if not B_: return
    M = verificador._siglip(); TX = ["an upholstered chair without armrests", "a slipper chair with a curved back and no arms", "an armchair with armrests", "a tub armchair", "an office chair without armrests", "a small swivel desk chair with no arms", "an office chair with armrests", "an executive office chair with arms"]; x = M["sp"](text=[f"This is a photo of {q}." for q in TX], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    with torch.no_grad(): z = M["sm"](input_ids=x, **M["sp"](images=[Image.open(t.ruta("recortes", "obj%02d.jpg" % o["id"])).convert("RGB") for o in B_], return_tensors="pt").to(M["sdev"])).logits_per_image.cpu().numpy().astype(float)
    p = []
    for o, q in zip(B_, z): k = 4 if o["estilo"] == "oficina" else 0; q = np.exp(q[k:k + 4] - q[k:k + 4].max()); p.append(float(q[:2].sum() / q.sum()))
    for o, q in zip(B_, p): o["sin_brazos"] = bool(q > 0.55); t.log(f"{o.get('nombre')}: {o['estilo']} {'sin' if o['sin_brazos'] else 'con'} brazos ({q:.2f})")


def de_que_es(t, objs, tipos=("sofa", "sillon")):
    """(24 dic) sofás, sillones, butacas y sillas tapizadas: ¿piel o tela? Un sofá de piel dibujado como si fuera de lino no se parece en nada: la piel brilla y se arruga"""
    import torch, verificador
    B_ = [o for o in objs if o["tipo"] in tipos and (o["tipo"] != "silla" or o.get("estilo") in ("butaca", "tapizada", "oficina", "alta", "patin", "moderna", "barra")) and os.path.exists(t.ruta("recortes", "obj%02d.jpg" % o["id"]))]
    if not B_: return
    M = verificador._siglip(); n_ = {"sofa": "sofa", "sillon": "armchair", "silla": "chair"}; TX = [f"a {k}" for q in ("sofa", "armchair", "chair") for k in (f"shiny leather {q}", f"worn leather {q}", f"fabric upholstered {q}", f"velvet {q}", f"{q} covered with a blanket", f"linen {q}")]
    x = M["sp"](text=[f"This is a photo of {q}." for q in TX], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    with torch.no_grad(): z = M["sm"](input_ids=x, **M["sp"](images=[Image.open(t.ruta("recortes", "obj%02d.jpg" % o["id"])).convert("RGB") for o in B_], return_tensors="pt").to(M["sdev"])).logits_per_image.cpu().numpy().astype(float)
    for o, q in zip(B_, z):
        k = ("sofa", "sillon", "silla").index(o["tipo"]) * 6; q = np.exp(q[k:k + 6] - q[k:k + 6].max()); q = float(q[:2].sum() / q.sum())
        if q > 0.62: o["material"] = "piel"; o.pop("tela", None)
        t.log(f"{o.get('nombre')}: {'piel' if q > 0.62 else 'tela'} ({q:.2f})")


def tapiceria(A, R):
    """(31 dic) silla de madera con el asiento forrado: el marco de madera del respaldo y el asiento iban en la misma media, y unas verdes salían camel (48018872). A, R: los colores del asiento y del respaldo.
    Lo que no tiene color de madera, si es bastante, si está sobre todo en el asiento y si es todo de un tono → color o None (y se queda como estaba)"""
    def suelta(Q): x = Q.max(1) - Q.min(1); return ~((Q[:, 0] >= Q[:, 1]) & (Q[:, 1] >= Q[:, 2]) & (x > 0.30 * Q.max(1)) & ((Q[:, 1] - Q[:, 2]) / np.maximum(1, Q[:, 0] - Q[:, 2]) < 0.74))
    if len(A) < 60: return None
    n = suelta(A)
    if n.sum() < 40 or n.mean() < 0.35: return None
    V = A[n]; l = V.mean(1); V = V[(l > np.percentile(l, 25)) & (l < np.percentile(l, 92))]; T = np.log(np.maximum(V, 6.0)); T = T - T.mean(1, keepdims=True); m = np.median(V, 0)
    if len(V) < 25 or np.median(np.abs(T - np.median(T, 0)).max(1)) > 0.13 or max(m) > 205: return None      # (muy claro: la pared o el mantel que asoman)
    if len(R) >= 60 and suelta(R).mean() < 0.12: return None                  # en el respaldo no hay ni rastro: será el suelo o la mesa
    return m


def colores_silla(o, P, Q, gan=None):
    """(24 dic) el color de la silla por partes: respaldo y asiento por un lado, patas por otro. Antes se cogía el 30 % más claro de toda la silla: bien para una silla blanca, pero una morada salía rosa y una gris, blanca.
    Si asiento y patas son de colores muy distintos, no es una silla toda de madera: va tapizada"""
    gan = np.ones(3) if gan is None else np.array(gan, float); z, l_ = P[:, 2], Q.mean(1); f = lambda c: [int(v) for v in juntos(c * gan)]
    def zona(m, a=25, b=95): q, l = Q[m], l_[m]; return np.median(q[(l >= np.percentile(l, a)) & (l <= np.percentile(l, b))], 0)
    r, a = z > 0.55, (z > 0.36) & (z <= 0.55); arr = r if r.sum() >= 60 else r | a
    if arr.sum() < 40: return None
    c = zona(arr); o["color"] = f(c); ba = (z > 0.05) & (z < 0.33)
    if ba.sum() < 40: return 0.0
    p = zona(ba, 10, 60) if l_[ba].mean() < 0.8 * l_[arr].mean() else zona(ba, 40, 95); o["color_patas"] = f(p); d = float(np.abs(c - p).max())      # patas oscuras: lo oscuro de abajo (lo claro es suelo entre patas); patas claras: lo claro (lo oscuro es sombra)
    tono_ = lambda v: v / max(1.0, v.sum())
    if o.get("estilo") in ("madera", "palillos", "clasica", "tubo"):                  # (25 dic) por un respaldo calado se ve lo de detrás: el asiento cogía el color del mantel y la madera, el de la sombra de las patas. La madera es lo que tiene color de madera, a la luz (el respaldo), y de eso lo más vivo: en unos barrotes finos la mitad de los puntos van mezclados con la pared de detrás y salía parda; el asiento, lo que hay a su altura
        x = Q.max(1) - Q.min(1); W = (Q[:, 0] >= Q[:, 1]) & (Q[:, 1] >= Q[:, 2]) & (x > 0.32 * Q.max(1)) & (np.abs((Q[:, 1] - Q[:, 2]) / np.maximum(1, Q[:, 0] - Q[:, 2]) - 0.42) < 0.28); w_ = W & (z > 0.52); w_ = w_ if w_.sum() >= 40 else W & ((z > 0.52) | ba)
        if w_.sum() >= 40 and w_.sum() > 0.2 * ((z > 0.52) | ba).sum():
            sa_ = x / np.maximum(1, Q.max(1)); v_ = w_ & (sa_ >= np.percentile(sa_[w_], 55)); m_ = zona(v_ if v_.sum() >= 30 else w_, 50, 92); A = (z > 0.40) & (z < 0.52) & ~W; o["color_patas"] = f(m_)
            if o["estilo"] == "clasica": o["color"] = f(zona(A, 20, 80)) if A.sum() >= 40 else o["color"]
            else: o["color"] = f(m_)
            return float(np.abs(np.array(o["color"], float) - o["color_patas"]).max())
    if CFG.get("tapiceria_aparte", True) and o.get("estilo") == "tapizada" and es_de_madera(p):
        q = tapiceria(Q[a], Q[r])
        if q is not None: o["color"] = f(q); o["_tapiceria"] = True; return float(np.abs(q - p).max())
    if o.get("estilo") in ("madera", None) and d > 45 and (np.abs(tono_(c) - tono_(p)).max() > 0.05 or d > 90) and not es_de_madera(c): o["estilo"] = "tapizada"
    return d


# ------------------------------------------------------------------ cama
def lados_a_pared(b, fr, paredes):
    """a qué distancia de la pared más cercana quedan el medio de la cara fr de la caja y el de la cara de enfrente"""
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); nx, ny = CARAS[fr]; R = []
    for k in (1, -1):
        u, v = k * nx * b["sx"] / 2, k * ny * b["sy"] / 2; p = np.array([b["cx"] + c * u - s * v, b["cy"] + s * u + c * v]); r = 9.0
        for w in paredes: a = np.array(w["a"], float); d = np.array(w["b"], float) - a; r = min(r, float(np.hypot(*(p - a - d * np.clip((p - a) @ d / max(1e-9, d @ d), 0, 1)))))
        R.append(r)
    return R


def detalle_cama(o, X, N, C, B, propios=None, paredes=None):
    """propios: qué puntos de la nube son de la cama. Con ellos se decide dónde está la cabecera y si hay cabecero o laterales (la cómoda alta de al lado no cuenta)"""
    b = o["caja"]; fr = cara_frente(b, B, cama=True); c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; lx, ly = d @ [c, s], d @ [-s, c]; ex, ey = b["sx"] / 2, b["sy"] / 2
    m = (np.abs(lx) < ex + 0.03) & (np.abs(ly) < ey + 0.03) & (X[:, 2] > 0.08) & (X[:, 2] < 1.5); nx, ny = CARAS[fr]; L = ey if ny else ex
    u = (lx * nx + ly * ny)[m] / L; P = X[m]; Q = C[m].astype(float); Nz = N[m][:, 2]; r = {}                       # u = 1 pies, −1 cabecera
    # ¿la cabecera está de verdad al otro lado? lo alto (almohadas, cabecero) manda si es claro
    pro = np.zeros(len(X), bool); pro[propios if propios is not None and len(propios) > 400 else slice(None)] = True; pro = pro[m]
    a1, a2 = (np.percentile(P[q & pro, 2], 92) if (q & pro).sum() > 60 else 0 for q in (u < -0.8, u > 0.8))
    if a2 > a1 + 0.18: fr = {"y0": "y1", "y1": "y0", "x0": "x1", "x1": "x0"}[fr]; u = -u; a1 = a2
    if paredes and CFG.get("cama_a_la_pared", True):                          # (29 dic) con un piecero alto de hierro, o el cabecero medido como de otro mueble, salía con los pies contra la pared. En 27 camas, solo dos, y las dos estaban del revés
        pi_, ca_ = lados_a_pared(b, fr, paredes)
        if pi_ < 0.30 and ca_ > 0.50: fr = {"y0": "y1", "y1": "y0", "x0": "x1", "x1": "x0"}[fr]; u = -u; r["_vuelta"] = True
    med = (np.abs(u) < 0.55) & (Nz > 0.8)
    if med.sum() > 80: r["alto_colchon"] = float(np.clip(np.median(P[med, 2]) - 0.02, 0.32, 0.72)); r["color_colcha"] = [int(v) for v in np.median(Q[med], 0)]
    zc = r.get("alto_colchon", 0.5); al = (u < -0.62) & (u > -0.95) & (P[:, 2] > zc) & (P[:, 2] < zc + 0.25)
    if al.sum() > 60: r["color_almohada"] = [int(v) for v in np.percentile(Q[al], 65, axis=0)]
    ba = (P[:, 2] < zc - 0.2) & (np.abs(Nz) < 0.4)
    if ba.sum() > 60: r["color_base"] = [int(v) for v in np.median(Q[ba], 0)]
    v_ = (lx * ny - ly * nx)[m] / (ex if ny else ey)                          # a lo ancho: −1 y 1 son los costados
    if "color_base" in r:                                                     # laterales y piecero: de la misma tela que la base (si no, es la pared o la ropa de cama)
        pocos = {}; cb_ = np.array(r["color_base"], float); viva = cb_.max() - cb_.min() > 0.4 * cb_.max(); igual = (pro | viva) & (np.abs(Q / np.maximum(1, Q.sum(1, keepdims=True)) - cb_ / max(1.0, cb_.sum())).max(1) < 0.09) & (P[:, 2] > zc + 0.05) & (P[:, 2] < max(b["z1"] + 0.12, zc + 0.3))
        for nm_, q in (("piecero", u > 0.84), ("costado_n", v_ < -0.72), ("costado_p", v_ > 0.72)):
            k_ = q & igual; a_ = (v_ if nm_ == "piecero" else u)[k_]; pocos[nm_] = int(k_.sum())   # (con un color vivo basta el color; si es blanco o madera, tienen que ser puntos de la propia cama)
            if k_.sum() < 100: continue
            tr = np.floor(np.clip((a_ + 1) / 2, 0, 0.999) * 12).astype(int); n_ = np.bincount(tr, minlength=12); hay = np.where(n_ >= 8)[0]
            if len(hay) < (8 if nm_ == "piecero" else 4): continue
            r.setdefault("color_brazos", [int(v) for v in np.median(Q[k_], 0)]); alto = [float(np.percentile(P[k_, 2][tr == h], 85)) for h in hay]
            if nm_ == "piecero": r[nm_] = float(np.median(alto))
            elif hay[0] <= 3: r[nm_] = dict(hasta=float((hay[-1] + 1) / 12), alto=round(max(alto[:max(2, len(alto) // 2)]), 3), fin=round(min(alto[-2:]), 3))   # sale de la cabecera y va bajando
        for a_, b_ in (("costado_n", "costado_p"), ("costado_p", "costado_n")):   # un sofá cama tiene dos brazos: si uno está claro y del otro asoma algo (suele quedar contra la pared), es igual
            if a_ in r and b_ not in r and r[a_]["hasta"] < 0.75 and pocos.get(b_, 0) >= 20: r[b_] = dict(r[a_])
        for a_ in ("costado_n", "costado_p"):                                 # (25 dic) un brazo sobresale del colchón: seis centímetros más alto es la ropa de la cama
            if a_ in r and r[a_]["alto"] < zc + 0.12: r.pop(a_)
    al_ = (np.abs(v_) < 0.6) & (u < -0.50) & (u > -0.93) & (Nz > 0.5) & (P[:, 2] < zc + 0.45); ba_ = al_ & (P[:, 2] > zc + 0.09)      # (25 dic) las almohadas debajo de la colcha: un bulto en la cabecera
    if al_.sum() > 150 and ba_.sum() > 0.5 * al_.sum(): r["bulto"] = dict(alto=round(float(np.clip(np.percentile(P[ba_, 2], 60) - zc, 0.10, 0.28)), 3), hasta=round(float(np.clip((1 + np.percentile(u[ba_], 92)) * L, 0.35, 0.75)), 3))
    cab = pro & (u < -0.9) & (P[:, 2] > zc + 0.12); r["con_cabecero"] = bool(cab.sum() > 80)
    if cab.sum() > 80: r["alto_cabecero"] = float(np.clip(np.percentile(P[cab, 2], 90), zc + 0.2, zc + 0.62))
    return fr, r


def brazos_de_cama(o):
    """cajas de los laterales, el cabecero y el piecero: tapan un trozo de colcha según desde dónde se mire"""
    import camas
    d, b = o["cama"], o["caja"]; c0, p, q, L, A = camas.ejes(o); yaw = math.atan2(p[1], p[0]); S = []; pon = lambda u0, u1, v0, v1, z1: S.append(dict(cx=float((c0 + p * (u0 + u1) / 2 + q * (v0 + v1) / 2)[0]), cy=float((c0 + p * (u0 + u1) / 2 + q * (v0 + v1) / 2)[1]), sx=u1 - u0, sy=v1 - v0, yaw=yaw, z0=0.0, z1=z1 + 0.03))
    for k, sg in (("costado_n", 1), ("costado_p", -1)):                       # (v_ de detalle_cama va al revés que el eje q)
        if d.get(k): pon(-L - 0.05, -L + 2 * L * d[k]["hasta"] + 0.05, *sorted((sg * (A - 0.16), sg * (A + 0.16))), d[k]["alto"])
    if d.get("con_cabecero"): pon(-L - 0.12, -L + 0.10, -A, A, d.get("alto_cabecero", 0.9))
    if d.get("piecero"): pon(L - 0.12, L + 0.12, -A, A, d["piecero"])
    return S


# ------------------------------------------------------------------ ventanas, puertas y cuadros de las paredes
HUECOS = {"ventana": ["window", "glass door", "french"], "puerta": ["door"], "cuadro": ["picture frame", "poster", "painting"], "espejo": ["mirror"], "tele": ["tv", "monitor"], "chimenea": ["fireplace"], "cortina": ["curtain"]}


def sin_corregir(cams, esc, H, ims, PX):
    """(25 dic) las paredes enderezadas con las fotos tal cual: si se ha quitado el naranja de las bombillas, para buscar ventanas, puertas y espejos van mejor las de verdad (con las corregidas se perdía una ventana de noche)"""
    if not cams or all(getattr(c, "dir_crudas", c.dir_fotos) == c.dir_fotos for c in cams): return ims
    antes = [c.dir_fotos for c in cams]; out = {}
    try:
        for c in cams: c.libre(); c.dir_fotos = c.dir_crudas
        for w in esc["paredes"]:
            if w["nombre"] not in ims: continue
            a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"]) - a))); eu = (np.array(w["b"]) - a) / L; im, v = g.textura_nitida(cams, np.array([*a, 0.0]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), L, H, normal=np.array([eu[1], -eu[0], 0.0]), px_m=PX, max_cams=10); q = ims[w["nombre"]]
            out[w["nombre"]] = (im, g.ULTIMA_MASCARA.copy(), PX) if v and im.shape == q[0].shape else q
    finally:
        for c, d in zip(cams, antes): c.libre(); c.dir_fotos = d
    return {n: out.get(n, q) for n, q in ims.items()}


def detectar_en_paredes(t, ims):
    """ventanas, puertas y cuadros buscados sobre la imagen ENDEREZADA de cada pared: las cajas ya son rectángulos en metros.
    ims: {nombre: (imagen, vista, px por metro)} → {nombre: {tipo: [rectángulos]}}"""
    import torch
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
    dev = "cuda" if torch.cuda.is_available() else "cpu"; G = "IDEA-Research/grounding-dino-base"; gp, gm = AutoProcessor.from_pretrained(G), acelera(AutoModelForZeroShotObjectDetection.from_pretrained(G).to(dev).eval())
    textos = ("window. door. picture frame. poster. painting. mirror. tv. monitor. fireplace.", "window. glass door. french doors. curtain."); out = {}
    for n, (im, vista, px) in ims.items():
        out[n] = {k: [] for k in HUECOS}
        if vista.mean() < 0.05: continue
        a = im.copy(); a[~vista] = np.median(im[vista], 0); f = Image.fromarray(a); H_, W_ = vista.shape
        if W_ < 0.4 * px: continue
        D_ = []
        for i_, texto in enumerate(textos):                                   # (24 dic) la segunda vuelta, solo cristaleras: una puerta de jardín salía como «puerta» o no salía
            with torch.no_grad():
                e = gp(images=f, text=texto, return_tensors="pt").to(dev); r = gp.post_process_grounded_object_detection(gm(**e), e.input_ids, threshold=min(0.20, float(CFG.get("hueco_umbral", 0.28))), text_threshold=0.22, target_sizes=[(H_, W_)])[0]
            D_ += [(b_, str(l_), s_, i_) for b_, l_, s_ in zip(r["boxes"].tolist(), r.get("text_labels", r.get("labels")), r["scores"].tolist())]
        for bx, lb, sc, i_ in D_:
            k = next((k for k, L in HUECOS.items() if any(x in lb for x in L)), None); x0, y0, x1, y1 = [max(0, v) for v in bx]
            if i_ == 1 and k not in ("ventana", "cortina"): continue
            flojo = sc < float(CFG.get("hueco_umbral", 0.28))
            if flojo and k not in ("cuadro", "ventana", "puerta") or k == "cuadro" and sc < 0.24: continue      # (24 dic) un cuadro con pocos votos se comprueba luego por sus cuatro lados. (25 dic) Ventanas y puertas con pocos votos, aparte: se miran en las fotos (aclarar_huecos)
            grande = (x1 - x0) * (y1 - y0) > 0.8 * W_ * H_
            if k is None or grande and not (k == "ventana" and W_ < 2.4 * px and y1 - y0 < 0.95 * H_): continue   # (en un mirador la ventana ocupa la pared entera)
            if any(k == q["_k"] and abs(x0 / px - q["u0"]) < 0.06 and abs(x1 / px - q["u1"]) < 0.06 and abs((H_ - y1) / px - q["z0"]) < 0.08 and abs((H_ - y0) / px - q["z1"]) < 0.08 for q in out[n][k]): continue
            q = vista[int(y0):int(y1) + 1, int(x0):int(x1) + 1]; ar_ = vista[max(0, int(y0 - 0.22 * px)):max(1, int(y0 - 0.02 * px)), int(x0 + 0.15 * (x1 - x0)):int(x1 - 0.15 * (x1 - x0)) + 1]; sigue = k == "puerta" and ar_.size > 0 and float(ar_.mean()) < 0.35      # (24 dic) por encima no se vio nada: la puerta acaba donde acaba la foto, no ahí
            if i_ == 1 and k == "ventana" and "door" in lb:                   # una puerta blanca maciza también la llama «glass door»: una cristalera deja pasar la luz
                z_ = im[int(y0):int(y1) + 1, int(x0):int(x1) + 1].mean(2)[q] if q.any() else np.zeros(1); fu_ = vista.copy(); fu_[int(y0):int(y1) + 1, int(x0):int(x1) + 1] = False
                if q.mean() < 0.7 or np.percentile(z_, 70) < 1.25 * (np.median(im.mean(2)[fu_]) if fu_.sum() > 500 else 120): continue
            (out[n].setdefault("dudosos", []) if flojo and k != "cuadro" else out[n][k]).append(dict(_k=k, u0=x0 / px, u1=x1 / px, z0=(H_ - y1) / px, z1=(H_ - y0) / px, lleno=float(q.mean()) if q.size else 0.0, voto=float(sc), **(dict(sigue=True) if sigue else {})))
    return out


def ajustar_cuadro(im, vista, px, m):
    """im: trozo de pared con el cuadro y m metros de margen → (recorte, du0, du1, dz0, dz1 en metros) justo por el borde del marco; None si está cortado"""
    k = int(m * px); H_, W_ = im.shape[:2]; ani = np.ones((H_, W_), bool); ani[k:H_ - k, k:W_ - k] = False
    if vista[ani].mean() < 0.72: return None                                 # parte del cuadro o de su alrededor no se ve
    a = im.astype(np.float32); f = np.median(a[ani & vista], 0); d = ndimage.gaussian_filter(np.abs(a - f).mean(2), 1.5) > 14; q = int(0.25 * H_), int(0.25 * W_)
    fi, co = d[:, q[1]:W_ - q[1]].mean(1) > 0.45, d[q[0]:H_ - q[0]].mean(0) > 0.45
    if fi.sum() < 0.4 * H_ or co.sum() < 0.4 * W_: return im[k:H_ - k, k:W_ - k], 0.0, 0.0, 0.0, 0.0
    r0, r1 = np.where(fi)[0][[0, -1]]; c0, c1 = np.where(co)[0][[0, -1]]
    if r0 < 3 or c0 < 3 or r1 > H_ - 4 or c1 > W_ - 4: r0, r1, c0, c1 = max(r0, k), min(r1, H_ - k), max(c0, k), min(c1, W_ - k)
    return im[r0:r1, c0:c1], (c0 - k) / px, (c1 - (W_ - k)) / px, ((H_ - k) - r1) / px, (k - r0) / px


def espejos_del_detector(h, w, X, a, eu, nor, H, t):
    """(24 dic) los espejos colgados pasan a la lista de cuadros marcados como espejo; los de cuerpo entero (puertas correderas de armario) se quedan aparte en w["espejos"], y solo si lo de «detrás» es la propia habitación reflejada"""
    pisa = lambda a_, b_: max(0, min(a_["u1"], b_["u1"]) - max(a_["u0"], b_["u0"])) * max(0, min(a_["z1"], b_["z1"]) - max(a_["z0"], b_["z0"])) / max(1e-6, min((a_["u1"] - a_["u0"]) * (a_["z1"] - a_["z0"]), (b_["u1"] - b_["u0"]) * (b_["z1"] - b_["z0"]))); altos = []
    for q in sorted(h.get("espejo", []), key=lambda q: -q["voto"]):
        an, al = q["u1"] - q["u0"], q["z1"] - q["z0"]
        if q["z0"] > 0.35 and q["voto"] >= 0.36 and 0.2 < an < 2.2 and 0.25 < al < 1.9:
            C = [c for c in h["cuadro"] if pisa(q, c) > 0.55]
            if any(c["voto"] > 0.92 * q["voto"] for c in C): continue
            h["cuadro"] = [c for c in h["cuadro"] if not any(c is z for z in C)] + [dict(q, espejo=True)]
        elif q["z0"] <= 0.35 and q["voto"] >= 0.27 and al > 1.3 and an > 0.35 and reflejo(X, a, eu, nor, q["u0"], q["u1"], H) > 0.2: altos.append(dict(q))
    if altos:                                                                 # las hojas de un mismo armario, juntas
        altos.sort(key=lambda q: q["u0"]); J = [dict(u0=altos[0]["u0"], u1=altos[0]["u1"], z1=altos[0]["z1"], hojas=1)]
        for q in altos[1:]:
            if q["u0"] - J[-1]["u1"] < 0.25: J[-1].update(u1=max(J[-1]["u1"], q["u1"]), z1=max(J[-1]["z1"], q["z1"]), hojas=J[-1]["hojas"] + 1)
            else: J.append(dict(u0=q["u0"], u1=q["u1"], z1=q["z1"], hojas=1))
        w["espejos"] = J; t.log(f"{w['nombre']}: espejo de cuerpo entero " + ", ".join(f"de {q['u0']:.2f} a {q['u1']:.2f} m" for q in J))


def reflejo(X, a, eu, nor, u0, u1, H, tol=0.07):
    """lo que la cámara cree ver detrás de la pared, ¿es la habitación al revés? → cuánto coincide al doblarlo por la pared, menos lo que coincidiría por casualidad (0 si no hay nada detrás)"""
    from scipy.spatial import cKDTree
    d, u, z = (X[:, :2] - a) @ nor, (X[:, :2] - a) @ eu, X[:, 2]; m = (d < -0.15) & (d > -3) & (u > u0 + 0.04) & (u < u1 - 0.04) & (z > 0.2) & (z < H - 0.2); de = X[(d > 0.03) & (d < 3.2) & (z > 0.1) & (z < H - 0.1)]
    if m.sum() < 60 or len(de) < 200: return 0.0
    r = np.random.default_rng(0); k = r.choice(int(m.sum()), min(1200, int(m.sum())), replace=False); P, dd = X[m][k].astype(float), d[m][k]; T = cKDTree(de)
    def f(s): Q = P.copy(); Q[:, :2] -= (2 * dd + s)[:, None] * nor; return float((T.query(Q, distance_upper_bound=tol)[0] < tol).mean())
    return max(f(s) for s in (-0.1, -0.05, 0, 0.05, 0.1)) - float(np.median([f(s) for s in (-0.5, -0.4, -0.3, 0.3, 0.4, 0.5)]))


def elegir_huecos(h, L, H, objs_u):
    """medidas creíbles y sin pisarse. objs_u: tramos (u0, u1, tipo) de lo que ya hay delante de la pared"""
    def pisa(a, b): return max(0, min(a["u1"], b["u1"]) - max(a["u0"], b["u0"])) * max(0, min(a["z1"], b["z1"]) - max(a["z0"], b["z0"])) / max(1e-6, (a["u1"] - a["u0"]) * (a["z1"] - a["z0"]))
    for L_ in h.values():
        for q in L_: q.pop("_k", None)
    ven, pue, cua = [], [], []; T_ = [(k, q) for k in ("ventana", "puerta", "cuadro") for q in h[k]]
    h = {k: [q for q in h[k] if not any(j != k and q["voto"] < 1.15 * r["voto"] and q["voto"] <= r["voto"] * (0.999 if k == "cuadro" else 1.15) and pisa(q, r) > 0.6 and pisa(r, q) > 0.6 for j, r in T_)] for k in ("ventana", "puerta", "cuadro")}   # el mismo rectángulo con dos nombres: ante la duda, cuadro
    for v in sorted(h["ventana"], key=lambda v: -(v["u1"] - v["u0"]) * (v["z1"] - v["z0"])):
        if any(pisa(v, z) > 0.3 for z in ven): continue                       # la hoja de una ventana que ya está
        if v["u1"] - v["u0"] >= (0.28 if L < 0.9 and (v["u0"] < 0.08 or v["u1"] > L - 0.08) else 0.45) and v["z1"] - v["z0"] >= 0.6 and v["lleno"] > 0.55 and v["z1"] > 1.4 and v["z0"] < H - 0.6: ven.append(dict(v, z1=min(v["z1"], H - 0.06), z0=0.0 if v["z0"] < 0.25 else v["z0"], u0=max(0.05, v["u0"]), u1=min(L - 0.05, v["u1"])))
    for q in sorted(h["puerta"], key=lambda v: -v["voto"]):
        an = q["u1"] - q["u0"]
        si_ = q.get("sigue") and q["voto"] > 0.4 and q["z1"] > 1.2
        if si_: ven = [v for v in ven if not (pisa(v, q) > 0.8 and v["z0"] > 0.5)]                                             # los cristales de una puerta no son una ventana
        if mide_como_puerta(q) and not any(pisa(q, v) > 0.3 for v in ven + pue):
            m = (q["u0"] + q["u1"]) / 2; an = min(max(an - 0.1, 0.65), 0.95); zt = float(np.clip(max(q["z1"] - 0.05, 2.02 if si_ else 0), 1.95, min(2.15, H - 0.12)))
            if m - an / 2 > 0.03 and m + an / 2 < L - 0.03: pue.append(dict(u0=m - an / 2, u1=m + an / 2, z0=0.0, z1=zt, voto=q["voto"]))
    for c in sorted(h["cuadro"], key=lambda v: -v["voto"]):
        an, al = c["u1"] - c["u0"], c["z1"] - c["z0"]
        if 0.12 <= an <= 1.8 and 0.12 <= al <= 1.6 and c["z0"] > 0.55 and c["lleno"] > 0.68 and not any(pisa(c, v) > 0.25 for v in ven + pue + cua): cua.append(c)
    return ven, pue, cua


def _pisa(a, b): return max(0, min(a["u1"], b["u1"]) - max(a["u0"], b["u0"])) * max(0, min(a["z1"], b["z1"]) - max(a["z0"], b["z0"])) / max(1e-6, min((a["u1"] - a["u0"]) * (a["z1"] - a["z0"]), (b["u1"] - b["u0"]) * (b["z1"] - b["z0"])))


def aclarar_huecos(h, ven, pue, cua, L, H, que, nota=lambda m: None):
    """(25 dic) lo que el detector llama ventana y puerta a la vez (o puerta, sin medir como una) se mira en las fotos sueltas; y la «ventana» que llega al suelo, por si es una puerta. que(q) → {clase: probabilidad} o None → (ventanas, puertas)"""
    ven, pue = list(ven), list(pue); C = [q for k in ("ventana", "puerta", "dudosos") for q in h.get(k, []) if q["voto"] >= 0.20 and q["lleno"] > 0.55 and 0.35 < q["u1"] - q["u0"] < 2.6 and q["z1"] - q["z0"] > 0.9 and q["z1"] > 1.5]; G = []
    for q in sorted(C, key=lambda q: -q["voto"]):                             # de varios recuadros de lo mismo, el que mejor lo ve
        if not any(_pisa(q, z) > 0.4 for z in ven + pue + cua + G): G.append(q)
    for q in G[:5]:
        p = que(q)
        if p and p["ventana"] > 0.5 and p["ventana"] > 1.8 * p["puerta"]:
            v = dict(q, visto=True, u0=max(0.05, q["u0"]), u1=min(L - 0.05, q["u1"]), z0=0.0 if q["z0"] < 0.1 else q["z0"], z1=min(q["z1"], H - 0.06)); v.pop("_k", None)
            if v["u1"] - v["u0"] > 0.3: ven.append(v); nota(f"ventana de {v['u1'] - v['u0']:.2f} × {v['z1'] - v['z0']:.2f} m que podía ser puerta: en las fotos es ventana ({p['ventana']:.2f}; puerta {p['puerta']:.2f})")
    for v in list(ven):
        if v["z0"] > 0.05 or v["u1"] - v["u0"] > 1.15 or v in G: continue
        p = que(v)
        if p and p["puerta"] > 0.5 and p["puerta"] > 1.8 * p["ventana"]:
            m = (v["u0"] + v["u1"]) / 2; an = float(np.clip(v["u1"] - v["u0"], 0.65, 0.95)); m = float(np.clip(m, an / 2 + 0.03, max(an / 2 + 0.03, L - an / 2 - 0.03)))
            if an + 0.06 > L: continue
            ven = [z for z in ven if z is not v]; pue.append(dict(u0=m - an / 2, u1=m + an / 2, z0=0.0, z1=float(np.clip(v["z1"], 1.95, min(2.15, H - 0.12))), voto=v["voto"])); nota(f"la ventana que llega al suelo es una puerta ({p['puerta']:.2f}; ventana {p['ventana']:.2f})")
    return ven, pue


def pared_lisa(img, quitar, px=220, vista=None):
    """¿pared pintada? → (color o None, detalle). Se mira por trozos de 25 cm que se hayan visto de verdad y sin nada delante: en una pared pintada
    muchos son lisos aunque tenga cosas; en una de ladrillo, madera o azulejo casi ninguno. quitar: rectángulos (u0,u1,z0,z1) que no cuentan"""
    h, w = img.shape[:2]; m = np.ones((h, w), bool) if vista is None else vista.copy()
    for u0, u1, z0, z1 in quitar: m[max(0, h - int(z1 * px)):max(0, h - int(max(0, z0) * px)), max(0, int(u0 * px)):max(0, int(u1 * px))] = False
    n = int(0.25 * px); T_, V_ = [], []; a = img.astype(np.float32); alta = a.mean(2) - ndimage.gaussian_filter(a.mean(2), n * 0.35)
    for r in range(0, h - n + 1, n // 2):
        for c in range(0, w - n + 1, n // 2):
            if m[r:r + n, c:c + n].mean() > 0.93: V_.append(float(np.percentile(np.abs(alta[r:r + n, c:c + n]), 90))); T_.append(np.median(a[r:r + n, c:c + n].reshape(-1, 3), 0))
    if not T_: return [], "nada a la vista"
    T_, V_ = np.array(T_), np.array(V_); ok = V_ < float(CFG.get("pared_lisa_textura", 8.0)); inf = f"{ok.sum()} de {len(ok)} trozos lisos"
    if ok.sum() >= max(3, 0.05 * len(ok)):
        L = T_[ok]; lum = L.mean(1); L = L[lum >= np.percentile(lum, 35)]; return [int(v) for v in np.median(L, 0)], inf
    mezcla = float(np.median(np.abs(T_ - np.median(T_, 0)).mean(1)))          # con textura de verdad, los trozos se parecen entre sí; con cosas delante, no
    if len(ok) >= 24 and mezcla < 22: return None, inf + f", dibujo parejo ({mezcla:.0f})"
    return [], inf                                                            # llena de cosas: que mande el color de las demás paredes


def sin_la_cama(im, tapa, otros, L, H, vista, px=160):
    """(1 ene) un cabecero de barrotes sube mucho más que el colchón y se ve la pared entre sus hierros: pasaba por dibujo de la pared, que se quedaba con su foto emborronada. Se quita hasta 1,45 m detrás de la cama y un palmo en los rincones → [] si casi no queda pared que mirar, None si queda"""
    Q = [(q[0] - 0.20, q[1] + 0.20, 0.0, max(q[3], 1.45)) if q[5] == "cama" else q[:4] for q in tapa] + [(q["u0"] - 0.08, q["u1"] + 0.08, q["z0"] - 0.08, q["z1"] + 0.08) for q in otros] + [(0.0, 0.10, 0.0, H), (L - 0.10, L + 1.0, 0.0, H)]
    c, inf = pared_lisa(im, Q, px=px, vista=vista); n = int(inf.split(" de ")[1].split()[0]) if " de " in inf else 0
    return None if n >= 24 else []                                            # con pared de sobra a la vista, lo que se vio primero (un bosque pintado con el borde liso): solo vale si casi todo era la cama


def franjas(im, vista, quitar, H, px=160):
    """rodapié y franja alta de una pared pintada, por el color medio de cada altura (solo lo visto y sin muebles delante) → (rodapié {alto, color} o None, franja {z, color} o None)"""
    h, w = vista.shape; m = vista.copy()
    for u0, u1, z0, z1 in quitar: m[max(0, h - int(z1 * px)):max(0, h - int(max(0, z0) * px)), max(0, int(u0 * px)):max(0, int(u1 * px))] = False
    a = im.astype(np.float32); per = np.full((h, 3), np.nan, np.float32); n = m.sum(1)
    for r in range(h):
        if n[r] > 0.12 * px: per[r] = np.median(a[r][m[r]], 0)
    z = lambda r: (h - r) / px; med = per[int(h * 0.35):int(h * 0.65)]; med = med[np.isfinite(med[:, 0])]
    if len(med) < 10: return None, None
    base = np.median(med, 0); dif = np.abs(per - base).mean(1); rod = fra = None
    # rodapié: el escalón de color más fuerte en los 40 cm de abajo, con pared lisa encima y un tono parejo debajo (se compara con la pared de al lado, no con la media: abajo hay más sombra)
    g8 = lambda r0, r1: np.nanmedian(per[max(0, r0):max(1, r1)], 0) if np.isfinite(per[max(0, r0):max(1, r1), 0]).sum() >= 4 else None; mejor = None
    for r in range(int(h - 0.37 * px), int(h - 0.045 * px)):
        ar, ab, ar2 = g8(r - 8, r - 1), g8(r + 2, r + 10), g8(r - 22, r - 9)
        if ar is None or ab is None or ar2 is None: continue
        f = float(np.abs(ab - ar).mean())
        if f > 24 and np.abs(ar - ar2).mean() < 0.35 * f and (mejor is None or f > 1.03 * mejor[0]): mejor = (f, r, r)
        elif mejor and abs(f - mejor[0]) <= 0.03 * mejor[0] and r - mejor[2] == 1: mejor = (mejor[0], mejor[1], r)
    if mejor:
        r = (mejor[1] + mejor[2] + 1) // 2; q = per[r + 3:h - 2]; q = q[np.isfinite(q[:, 0])]
        if len(q) > 3 and np.median(np.abs(q - np.median(q, 0)).mean(1)) < 0.45 * mejor[0]: rod = dict(alto=round(z(r), 3), color=[int(v) for v in np.median(q, 0)], largo=round(float(np.median(n[r + 3:h - 2])) / px, 2))
        if rod:                                                               # (24 dic) comparado con la pared de encima, en las mismas columnas: la bombilla y el reflejo del suelo tiñen a los dos
            k = int(rod["alto"] * px); A, Am, D, Dm = a[max(0, h - k - int(.34 * px)):h - k - int(.05 * px)], m[max(0, h - k - int(.34 * px)):h - k - int(.05 * px)], a[h - k + 2:h - 2], m[h - k + 2:h - 2]; co = (Am.mean(0) > 0.8) & (Dm.mean(0) > 0.8) if len(A) and len(D) else np.zeros(w, bool)
            if co.sum() > 0.15 * px: q_ = np.median(D[:, co][Dm[:, co]], 0) / np.maximum(np.median(A[:, co][Am[:, co]], 0), 1); rod["tinte"], rod["claro"] = round(float(q_[0] / max(q_[2], 1e-3)), 2), round(float(q_.mean()), 2)
    alt = [r for r in range(int(0.02 * h), int(0.34 * h)) if np.isfinite(dif[r])]
    if len(alt) > 0.2 * h:
        g_ = np.array([dif[r] for r in alt]); cor = [i for i in range(8, len(alt) - 8) if np.median(g_[:i]) > 24 and np.median(g_[i:]) < 14 and np.median(g_[max(0, i - 6):i]) > 18]
        salto = lambda i: float(np.median(g_[max(0, i - 6):i]) - np.median(g_[i:i + 6]))
        if cor: i = max(cor, key=salto); fra = dict(z=round(z(alt[i]), 3), color=[int(v) for v in np.median(per[alt[:i]], 0)])
    return rod, fra


def rodapie_de_madera(z, paredes):
    """(25 dic) de qué color es un rodapié de madera: abajo, junto al suelo, siempre sale oscuro. Lo que se aparta de su pared, en la misma foto, aplicado al color de verdad de esa pared. z: los vistos → color o None"""
    Z = [r for r in z if r.get("tinte") and r.get("claro") and r["tinte"] > 1.42 and any(w["nombre"] == r.get("pared") and w.get("color_liso") for w in paredes)]
    if not Z: return None
    r = max(Z, key=lambda r: r["largo"]); c = np.array(next(w["color_liso"] for w in paredes if w["nombre"] == r["pared"]), float); k = math.sqrt(min(3.0, r["tinte"])); return [int(v) for v in np.clip(c * r["claro"] * np.array([k, 1.0, 1 / k]), 20, 235)]


def rodapie_pintado(tinte, claro):
    """tinte: cuánto más tostado sale que la pared de encima (madera ≥ 1,4); claro: cuánta luz respecto a ella → ¿pintado (blanco) o de madera/oscuro?"""
    return tinte < 1.42 and claro > 0.80 or tinte < 1.25 and claro > 0.55


def juntas_rectas(z):
    """cuánto destaca la dirección de las juntas (tarima, parqué) sobre las demás: moqueta y cemento ≈ 1,5; tablas ≥ 2,6"""
    a = np.asarray(z).astype(np.float32).mean(2); a -= ndimage.gaussian_filter(a, 6); n = min(a.shape); a = a[:n, :n]; k = n // 6
    v = np.array([ndimage.rotate(a, t, reshape=False, order=1, mode="reflect")[k:-k, k:-k].mean(1).std() for t in range(0, 180, 6)]); return float(v.max() / max(1e-3, np.median(v)))


# ------------------------------------------------------------------ suelo, alfombras y techo
SUELOS = {"espiga": ["a herringbone parquet floor"], "tarima": ["a wooden plank floor", "a laminate wood floor"], "baldosa": ["a ceramic tile floor", "large floor tiles with grout"], "marmol": ["a marble floor"],
          "terrazo": ["a terrazzo floor"], "cemento": ["a smooth concrete floor"], "moqueta": ["a carpet"]}


def cajones_de_mesa(img, W, H, detectar=None):
    """(24 dic) los cajones de un escritorio o una mesa, en la foto enderezada de su frente (W × H metros) → dict(cuerpos=[dict(u0, u1, paneles)], sueltos=[dict(u0, u1, v0, v1)]) o None.
    Un «cuerpo» es una cajonera (dos o más cajones uno encima de otro, o un cajón con su puerta); un «suelto» va colgado debajo del tablero"""
    h, w = img.shape[:2]; D = (detectar or cajas_en_frente)(Image.fromarray(img), ("drawer. desk.", "chest of drawers. drawer. cabinet door.")); J = []
    for e, s, u0, u1, v0, v1 in sorted(D, key=lambda q: -q[1]):
        an, al = (u1 - u0) * W, (v1 - v0) * H
        if not ("drawer" in e and "chest" not in e or "cabinet door" in e) or not (0.18 < an < 1.0 and 0.06 < al < (0.42 if "drawer" in e else 0.8)): continue
        b = (u0, u1, v0, v1); ar = (u1 - u0) * (v1 - v0)
        if any(max(0, min(u1, q[1]) - max(u0, q[0])) * max(0, min(v1, q[3]) - max(v0, q[2])) > 0.35 * min(ar, (q[1] - q[0]) * (q[3] - q[2])) for q, _ in J): continue
        J.append((b, "puerta" if "door" in e and al > 0.8 * an else "cajon"))
    if not J: return None
    col = []                                                                  # columnas: los que comparten ancho
    for b, k in sorted(J, key=lambda q: q[0][0]):
        c = next((c for c in col if min(b[1], c["u1"]) - max(b[0], c["u0"]) > 0.7 * min(b[1] - b[0], c["u1"] - c["u0"]) and max(b[1] - b[0], c["u1"] - c["u0"]) < 1.45 * min(b[1] - b[0], c["u1"] - c["u0"])), None)
        if c: c["H"].append((b, k)); c["u0"], c["u1"] = float(np.median([q[0] for q, _ in c["H"]])), float(np.median([q[1] for q, _ in c["H"]]))
        else: col.append(dict(u0=b[0], u1=b[1], H=[(b, k)]))
    cuerpos, sueltos = [], []
    for c in col:
        L = []; me_ = min((q[3] - q[2] for q, k in c["H"] if k == "cajon"), default=1.0)
        for q, k in c["H"]:                                                   # el doble de alto que su hermano: son dos
            n_ = max(1, int(round((q[3] - q[2]) / me_ - 0.15))) if k == "cajon" and len(c["H"]) > 1 else 1; L += [((q[0], q[1], q[2] + (q[3] - q[2]) * i / n_, q[2] + (q[3] - q[2]) * (i + 1) / n_), k) for i in range(n_)]
        L.sort(key=lambda q: q[0][2]); bajo, alto = L[0][0][2] * H, sum(q[3] - q[2] for q, _ in L) * H
        if len(L) >= 2 and bajo < 0.42 and alto > 0.3 or len(L) == 1 and L[0][1] == "puerta" and bajo < 0.25:
            top = max(q[3] for q, _ in L); base = min(0.10 / H, L[0][0][2]); lim = [base] + [(L[i][0][3] + L[i + 1][0][2]) / 2 for i in range(len(L) - 1)] + [min(1.0, top)]; P = []
            for i, (q, k) in enumerate(L):
                z = img[int((1 - q[3]) * h):int((1 - q[2]) * h), int(q[0] * w):int(q[1] * w)]; m = max(1, min(z.shape[:2]) // 6); z = z[m:-m, m:-m]; P.append(dict(u0=0.0, u1=1.0, v0=(lim[i] - base) / (lim[-1] - base), v1=(lim[i + 1] - base) / (lim[-1] - base), tipo=k, color=[int(x) for x in np.median(z.reshape(-1, 3), 0)] if z.size else None))
            cuerpos.append(dict(u0=round(max(0.0, c["u0"] - 0.012 / W), 3), u1=round(min(1.0, c["u1"] + 0.012 / W), 3), paneles=P))
        else: sueltos += [dict(u0=round(q[0], 3), u1=round(q[1], 3), v0=round(q[2], 3), v1=round(q[3], 3)) for q, _ in L if q[3] * H > 0.75 * H - 0.02]
    for c in cuerpos:                                                         # pegado a un extremo: llega hasta el canto
        if c["u0"] * W < 0.09: c["u0"] = 0.0
        if (1 - c["u1"]) * W < 0.09: c["u1"] = 1.0
    return dict(cuerpos=cuerpos, sueltos=sueltos) if cuerpos or sueltos else None


def mesa_sin_cajonera(t, objs):
    """un escritorio con una cajonera al lado salía como una mesa larga que atraviesa la cajonera: la mesa acaba donde empieza el mueble"""
    for m in objs:
        if m["tipo"] != "mesa": continue
        b = m["caja"]; eje = "x" if b["sx"] >= b["sy"] else "y"; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); L = b["s" + eje]
        for q in objs:
            if q["tipo"] not in ("mueble_bajo", "armario") or q["caja"]["z0"] > 0.3 or q["caja"]["z1"] < b["z1"] - 0.10: continue
            E = np.array([esquina_mundo(q["caja"], sx * q["caja"]["sx"] / 2, sy * q["caja"]["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]) - [b["cx"], b["cy"]]; lx, ly = E @ [c, s], E @ [-s, c]
            if eje == "y": lx, ly = ly, lx
            u0, u1 = lx.min(), lx.max(); w0, w1 = ly.min(), ly.max(); A = b["sy" if eje == "x" else "sx"]
            if min(u1, L / 2) - max(u0, -L / 2) < 0.08 or min(w1, A / 2) - max(w0, -A / 2) < 0.3 * A: continue
            a, z = (-L / 2, u0) if (u0 + u1) > 0 else (u1, L / 2)
            if z - a < 0.6: continue
            m_ = (a + z) / 2; d = np.array([c, s]) if eje == "x" else np.array([-s, c]); b["cx"], b["cy"] = float(b["cx"] + d[0] * m_), float(b["cy"] + d[1] * m_); b["s" + eje] = float(z - a); L = z - a; t.log(f"mesa recortada junto a {q.get('nombre')}: {z - a:.2f} m")


def suelo(t, esc, cams):
    """suelo enderezado: las alfombras se buscan ahí (antes su color se tomaba por el del suelo) y el tipo de suelo lo dice CLIP en los trozos que quedan"""
    import torch
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
    B = esc["medidas"]["caja"]; W, D = B["x1"] - B["x0"], B["y1"] - B["y0"]; px = 160; ex, ey, up = np.eye(3); objs = esc["objetos"]
    ES_ = g.estorban(objs) if CFG.get("tapan_muebles", True) else None; im, cob = g.textura_nitida(cams, np.array([B["x0"], B["y0"], 0.0]), ex, ey, W, D, normal=up, px_m=px, max_cams=14, tapan=ES_)
    if cob < 0.05: return
    vista = g.ULTIMA_MASCARA; h, w = vista.shape; dev = "cuda" if torch.cuda.is_available() else "cpu"; G = "IDEA-Research/grounding-dino-base"; gp, gm = AutoProcessor.from_pretrained(G), acelera(AutoModelForZeroShotObjectDetection.from_pretrained(G).to(dev).eval())
    a = im.copy(); a[~vista] = np.median(im[vista], 0); alf = []
    try:
        import materiales as ma_, alfombras
        li_ = None; den_ = np.ones((h, w), bool)
        if CFG.get("alfombra_borde", True): z_ = np.load(t.ruta("nube.npz")); li_ = ma_.suelo_libre(z_["xyz"], B, vista, px) & (ma_.como_la_nube(im, z_["xyz"], z_["rgb"], B, px) if CFG.get("suelo_como_nube", True) else True)
        if B.get("muros"):
            from PIL import ImageDraw
            z_ = Image.new("L", (w, h), 0); ImageDraw.Draw(z_).polygon([((q[0] - B["x0"]) * px, h - (q[1] - B["y0"]) * px) for q in B["muros"]], fill=1); den_ = np.asarray(z_, bool)
    except Exception as e_: li_ = None; t.log(f"alfombras: {e_}")
    if CFG.get("alfombras_vistas", True) and CFG.get("menudo", True):         # (25 dic) primero, las que se ven en las fotos (alfombras_vistas.py)
        try:
            import alfombras_vistas
            for q in alfombras_vistas.buscar(t, cams, B, W * D):              # y su borde, afinado en la planta si allí se ve
                r_ = alfombras.ajustar(im, li_, (int(max(0, q["x0"] * px)), int(max(0, h - q["y1"] * px)), int(min(w, q["x1"] * px)), int(min(h, h - q["y0"] * px))), px, den_) if li_ is not None and not q["redonda"] else None
                if r_ and alfombras.buena(r_, px, W * D) and all(0.80 < a_ / b_ < 1.30 for a_, b_ in zip(sorted((r_["an"] / px, r_["al"] / px)), sorted((q["an"], q["al"])))) and math.hypot(r_["cx"] / px - q["cx"], (h - r_["cy"]) / px - q["cy"]) < 0.2 * q["an"]:
                    t.log(f"alfombra afinada en la planta: {r_['an'] / px:.2f} × {r_['al'] / px:.2f} m, bordes {[None if b is None else round(b, 2) for b in r_['bordes']]}"); q.update(cx=r_["cx"] / px, cy=(h - r_["cy"]) / px, an=r_["an"] / px, al=r_["al"] / px, giro=-r_["giro"])
                alf.append(q)
        except Exception as e_: t.log(f"alfombras vistas: {type(e_).__name__} {e_}")
    with torch.no_grad():
        e = gp(images=Image.fromarray(a), text="rug. carpet.", return_tensors="pt").to(dev); r = gp.post_process_grounded_object_detection(gm(**e), e.input_ids, threshold=0.28, text_threshold=0.2, target_sizes=[(h, w)])[0]
    for sc, bx in sorted(zip(r["scores"].tolist(), r["boxes"].tolist()), reverse=True):
        q = dict(x0=max(0, bx[0]) / px, x1=min(w, bx[2]) / px, y0=(h - min(h, bx[3])) / px, y1=(h - max(0, bx[1])) / px); an, al = q["x1"] - q["x0"], q["y1"] - q["y0"]
        if not (0.5 < max(an, al) < 4.5 and min(an, al) > 0.35) or an * al > 0.7 * W * D or any(min(q["x1"], z["x1"]) - max(q["x0"], z["x0"]) > 0.05 and min(q["y1"], z["y1"]) - max(q["y0"], z["y0"]) > 0.05 for z in alf): continue
        R_ = (int(max(0, bx[1])), int(bx[3]), int(max(0, bx[0])), int(bx[2])); z, v = im[R_[0]:R_[1], R_[2]:R_[3]].astype(np.float32), vista[R_[0]:R_[1], R_[2]:R_[3]]
        if v.mean() <= 0.5: continue
        r_ = alfombras.ajustar(im, li_, (R_[2], R_[0], R_[3], R_[1]), px, den_) if li_ is not None else None
        if r_ and alfombras.buena(r_, px, W * D):                             # (24 dic) su borde de verdad, aunque esté girada o la tape un mueble
            q = dict(cx=r_["cx"] / px, cy=(h - r_["cy"]) / px, an=r_["an"] / px, al=r_["al"] / px, giro=-r_["giro"], buena=True); c_, s_ = abs(math.cos(math.radians(q["giro"]))), abs(math.sin(math.radians(q["giro"]))); a_, b_ = (q["an"] * c_ + q["al"] * s_) / 2, (q["an"] * s_ + q["al"] * c_) / 2; q.update(x0=q["cx"] - a_, x1=q["cx"] + a_, y0=q["cy"] - b_, y1=q["cy"] + b_)
            if any(min(q["x1"], z["x1"]) - max(q["x0"], z["x0"]) > 0.1 and min(q["y1"], z["y1"]) - max(q["y0"], z["y0"]) > 0.1 for z in alf): continue
            t.log(f"alfombra: {q['an']:.2f} × {q['al']:.2f} m" + (f", girada {q['giro']:.0f}°" if abs(q["giro"]) > 1 else "") + f", bordes {[None if b is None else round(b, 2) for b in r_['bordes']]}"); alf.append(q); continue
        hh, ww = v.shape; c_ = z[hh // 4:hh - hh // 4, ww // 4:ww - ww // 4][v[hh // 4:hh - hh // 4, ww // 4:ww - ww // 4]]   # se ajusta al borde de la alfombra: su color, no el del suelo que asoma
        if len(c_) > 50:
            igual = (np.abs(z - np.median(c_, 0)).mean(2) < 26) & v; fi, co = igual.sum(1) > 0.45 * np.maximum(v.sum(1), 0.3 * ww), igual.sum(0) > 0.45 * np.maximum(v.sum(0), 0.3 * hh)
            if fi.mean() > 0.5 and co.mean() > 0.5: r0, r1 = np.where(fi)[0][[0, -1]]; c0, c1 = np.where(co)[0][[0, -1]]; q = dict(x0=q["x0"] + c0 / px, x1=q["x0"] + (c1 + 1) / px, y0=q["y1"] - (r1 + 1) / px, y1=q["y1"] - r0 / px)
        alf.append(q)
    libre = vista.copy()
    if B.get("muros"):                                                        # lo que queda fuera de la planta real es el suelo de otra habitación
        from PIL import ImageDraw
        z_ = Image.new("L", (w, h), 0); ImageDraw.Draw(z_).polygon([((q[0] - B["x0"]) * px, h - (q[1] - B["y0"]) * px) for q in B["muros"]], fill=1); libre &= np.asarray(z_, bool); alf = [q for q in alf if np.asarray(z_, bool)[max(0, int(h - q["y1"] * px)):int(h - q["y0"] * px), int(q["x0"] * px):int(q["x1"] * px)].mean() > 0.6]
    for q in alf: libre[max(0, int(h - (q["y1"] + 0.05) * px)):int(h - (q["y0"] - 0.05) * px), max(0, int((q["x0"] - 0.05) * px)):int((q["x1"] + 0.05) * px)] = False
    for o in objs:
        if o["tipo"] in ("lampara_techo", "alfombra", "cuadro"): continue
        for b in g.cajas_de(o):
            E = np.array([esquina_mundo(b, sx * b["sx"] / 2, sy * b["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]) - [B["x0"], B["y0"]]; (x0, y0), (x1, y1) = E.min(0), E.max(0)
            libre[max(0, int(h - y1 * px)):max(0, int(h - y0 * px)), max(0, int(x0 * px)):max(0, int(x1 * px))] = False
    tr = []; import materiales
    so_ = materiales.al_sol(im, libre, px) if CFG.get("suelo_sin_sol", True) else None      # (25 dic) lo que quema el sol no dice de qué color es el suelo
    if so_ is not None: t.log(f"suelo: le da el sol en el {100 * (so_ & libre).sum() / max(1, libre.sum()):.0f} % de lo que se ve; se mira lo demás")
    for li2_ in ((libre & ~so_, libre) if so_ is not None else (libre,)):
        tr = []
        for n in (int(0.5 * px), int(0.32 * px)):
            for y in range(0, h - n, n // 2):
                for x in range(0, w - n, n // 2):
                    if li2_[y:y + n, x:x + n].mean() > 0.97: tr.append(im[y:y + n, x:x + n])
            if len(tr) >= 3: break
        if len(tr) >= 3: break
    if tr:
        from transformers import CLIPModel, CLIPProcessor
        if not _CLIP: n_ = CFG.get("clip_modelo", "openai/clip-vit-base-patch32"); _CLIP.update(m=CLIPModel.from_pretrained(n_).to(dev).eval(), p=CLIPProcessor.from_pretrained(n_))
        tx = [(k, z) for k, L in SUELOS.items() for z in L]; tr = tr[:: max(1, len(tr) // 24)]
        with torch.no_grad(): pr = _CLIP["m"](**_CLIP["p"](text=["a photo of " + z for _, z in tx], images=[Image.fromarray(z).resize((224, 224)) for z in tr], return_tensors="pt", padding=True).to(dev)).logits_per_image.softmax(-1).cpu().numpy()
        P = {k: pr[:, [i for i, (q, _) in enumerate(tx) if q == k]].sum(1) for k in SUELOS}; nota = {k: float(np.sort(P[k])[::-1][:3].mean()) * {"moqueta": 0.6, "cemento": 0.6, "espiga": 1.3}.get(k, 1.0) for k in P}   # basta con que se vea claro en 3 trozos (los demás pueden ser una alfombra sin detectar)
        tipo = max(nota, key=nota.get); mej = np.argsort(-P[tipo])[:max(2, min(5, len(tr) // 3))]
        if tipo in ("tarima", "espiga"):                                      # la madera tiene color de madera o juntas rectas; si no, es moqueta, baldosa…
            c_ = np.median(np.concatenate([tr[i].reshape(-1, 3) for i in mej]).astype(float), 0); sat = (c_.max() - c_.min()) / max(1.0, c_.max()); ju = float(np.median([juntas_rectas(tr[i]) for i in mej]))
            if sat < 0.30 and ju < 2.6:
                resto = {k: v for k, v in nota.items() if k not in ("tarima", "espiga")}; resto["moqueta"] /= 0.6; resto["cemento"] /= 0.6; t.log(f"suelo: no es {tipo} (color {sat:.2f}, juntas {ju:.1f})")
                tipo = max(resto, key=resto.get); mej = np.argsort(-P[tipo])[:max(2, min(5, len(tr) // 3))]
        q_ = np.concatenate([tr[i].reshape(-1, 3) for i in mej]).astype(float); l_ = q_.mean(1); col = np.median(q_[(l_ > np.percentile(l_, 45 if tipo in ('tarima', 'espiga', 'laminado') else 25)) & (l_ < np.percentile(l_, 92 if tipo in ('tarima', 'espiga', 'laminado') else 75)) | (len(l_) < 50)], 0); m_ = col.mean(); col = m_ + (col - m_) * min(1.0, 0.62 * m_ / max(1.0, col.max() - col.min()))   # (ningún suelo es de color chillón)
        ME_ = np.array([np.median(z.reshape(-1, 3), 0) for z in tr]); ME_ = ME_[ME_.min(1) < 235] if (ME_.min(1) < 235).sum() >= 3 else ME_; esc["suelo"]["_toda"] = [int(v) for v in np.median(ME_, 0)]      # (25 dic) el de todos los trozos, no el de los cinco que más se parecen al material que ha salido: una moqueta beige, tomada por terrazo, salía gris por los trozos quemados
        esc["suelo"].update(tipo=tipo, color=[int(v) for v in col], _n=len(tr)); t.log(f"suelo: {tipo} {esc['suelo']['color']} ({len(tr)} trozos; " + ", ".join(f"{k} {nota[k]:.2f}" for k in P) + ")")
    pieza_ = None
    if CFG.get("baldosa_real", True):                                         # suelo con dibujo que se repite: la pieza de verdad, sacada de la foto
        try:
            import baldosas
            i2, c2 = g.textura_nitida(cams, np.array([B["x0"], B["y0"], 0.0]), ex, ey, W, D, normal=up, px_m=360, max_cams=14, tapan=ES_); v2 = g.ULTIMA_MASCARA.copy(); h2 = v2.shape[0]
            pz = baldosas.pieza(i2, v2, 360)
            if pz and pz.get("acuerdo", 1.0) < 0.30: t.log(f"suelo: algo se repite, pero sus {pz.get('piezas')} trozos no se parecen entre sí ({pz['acuerdo']}): no es baldosa con dibujo"); pz = None      # (30 dic) un parquet de cuadros viejo salía a rayas rojas; en las paredes ya se pedía
            if pz:                                                            # lo que lleva el mismo dibujo no es una alfombra
                for q in list(alf):
                    rr = slice(max(0, int(h2 - q["y1"] * 360)), max(0, int(h2 - q["y0"] * 360))), slice(max(0, int(q["x0"] * 360)), int(q["x1"] * 360)); z_ = baldosas.pieza(i2[rr], v2[rr], 360) if v2[rr].size else None
                    if z_ and abs(z_["ancho"] - pz["ancho"]) < 0.012 and abs(z_["alto"] - pz["alto"]) < 0.012: alf.remove(q)
                Image.fromarray(pz.pop("textura")).save(t.ruta("texturas", "suelo_pieza.png")); pieza_ = dict(pz, img="suelo_pieza.png"); t.log(f"suelo de baldosa con dibujo: {pz}")
        except Exception as e_: t.log(f"baldosa: {e_}")
    if alf or tr:                                                             # las del detector (trozos sueltos) sobran si el suelo se ve bien
        viejas = [o for o in objs if o["tipo"] == "alfombra"]; objs[:] = [o for o in objs if o["tipo"] != "alfombra"]; sig = max([o["id"] for o in objs] + [-1]) + 1
        z_n = np.load(t.ruta("nube.npz")); BU_ = [q for q in alf if q.get("buena")]
        if li_ is not None and BU_ and CFG.get("alfombra_de_pelo_libre", True): li_ = np.broadcast_to(ma_.como_la_nube(im, z_n["xyz"], z_n["rgb"], B, px), li_.shape)      # (26 dic) los muebles ya no salen en la planta (tapan_muebles); si además se pedía suelo a menos de cuatro centímetros y nada encima, una de pelo largo perdía sus rayas y una persa, media cenefa
        for k, q in enumerate(alf):
            if q.get("buena"):
                o = alfombra_buena(t, q, B, cams, li_, px, sig + k, ES_); o["nombre"] = "alfombra" + (f" {k + 1}" if len(alf) > 1 else ""); objs.append(o); continue
            an, al = q["x1"] - q["x0"], q["y1"] - q["y0"]; ti, c_ = g.textura_nitida(cams, np.array([B["x0"] + q["x0"], B["y0"] + q["y0"], 0.0]), ex, ey, an, al, normal=up, px_m=300, max_cams=10); v = g.ULTIMA_MASCARA; col = [int(x) for x in np.median(ti[v], 0)] if c_ else [150, 140, 130]
            o = dict(id=sig + k, tipo="alfombra", nombre="alfombra" + (f" {k + 1}" if len(alf) > 1 else ""), confianza=0.5, detecciones=1, puntos=0, color=col, texturas={}, desde_fotos=True, caja=dict(cx=float(B["x0"] + (q["x0"] + q["x1"]) / 2), cy=float(B["y0"] + (q["y0"] + q["y1"]) / 2), sx=float(an), sy=float(al), yaw=0.0, z0=0.0, z1=0.012))
            if 0.55 < c_ <= 0.9 and v.any(): ti = ti.copy(); ij = ndimage.distance_transform_edt(~v, return_distances=False, return_indices=True); ti[~v] = ti[tuple(ij)][~v]; ti[~v] = ndimage.uniform_filter(ti.astype(np.float32), (9, 9, 0))[~v].astype(np.uint8)   # lo no visto se completa con lo de al lado
            if c_ > 0.55 and float(np.percentile(np.abs(ti.astype(float) - col).mean(2), 80)) > 14: n_ = f"obj{o['id']}_arriba.jpg"; Image.fromarray(ti).save(t.ruta("texturas", n_), quality=92); o["texturas"]["arriba"] = n_   # con dibujo; si es lisa, mejor limpia
            objs.append(o)
        t.log(f"alfombras: {len(viejas)} → {len(alf)}")
        if CFG.get("alfombra_clase", True):
            import alfombras
            for o in objs:
                if o["tipo"] == "alfombra":
                    try: alfombras.clase(t, o, cams, np.load(t.ruta("nube.npz"))["xyz"])
                    except Exception as e_: t.log(f"clase de alfombra: {e_}")
            if any(o.get("_es_suelo") for o in objs): t.log("lo que parecía una alfombra es el propio suelo: " + ", ".join(o.get("nombre", "alfombra") for o in objs if o.get("_es_suelo"))); objs[:] = [o for o in objs if not o.get("_es_suelo")]
    if CFG.get("suelo_foto", True):                                           # (24 dic) el tipo, por la foto entera; la textura, del catálogo; el color, el medido
        try: suelo_de_verdad(t, esc, cams)
        except Exception as e_:
            import traceback; t.log("suelo: " + traceback.format_exc())
        if CFG.get("dos_suelos", True) and not pieza_:
            try: suelos_por_zonas(t, esc, cams)
            except Exception as e_:
                import traceback; t.log("dos suelos: " + traceback.format_exc())
    if pieza_:                                                                # (24 dic) con dibujo de verdad (hidráulica) manda la de la foto: al igualar los colores se volvía a pintar encima la lisa; si es lisa, mejor la limpia
        con_dibujo = pieza_["parecido"] > 0.5 and np.asarray(Image.open(t.ruta("texturas", "suelo_pieza.png")).convert("RGB")).reshape(-1, 3).astype(float).std(0).mean() > 20
        if con_dibujo or not esc["suelo"].get("baldosa"): esc["suelo"].update(tipo="pieza", pieza=pieza_); esc["suelo"].pop("baldosa", None)


def alfombra_buena(t, q, B, cams, li, px, id_, tapan=None):
    """(24 dic) la alfombra con su medida, su giro y su foto; lo que tapa una silla, unas pesas o un mueble se completa con la propia alfombra"""
    import alfombras
    g_ = math.radians(q["giro"]); e1, e2, up = np.array([math.cos(g_), math.sin(g_), 0.0]), np.array([-math.sin(g_), math.cos(g_), 0.0]), np.array([0, 0, 1.0]); C = np.array([B["x0"] + q["cx"], B["y0"] + q["cy"], 0.0]); P0 = C - e1 * q["an"] / 2 - e2 * q["al"] / 2; p_ = 300
    ti, c_ = g.textura_nitida(cams, P0, e1, e2, q["an"], q["al"], normal=up, px_m=p_, max_cams=10, tapan=tapan, cubrir=q["an"] * q["al"] > 2.5 and CFG.get("alfombra_cubrir", True)); v = g.ULTIMA_MASCARA.copy(); h, w = v.shape; yy, xx = np.mgrid[0:h, 0:w]; M = P0[:2] + ((xx + 0.5) / p_)[..., None] * e1[:2] + ((h - 0.5 - yy) / p_)[..., None] * e2[:2]
    i, j = (li.shape[0] - (M[..., 1] - B["y0"]) * px).astype(int), ((M[..., 0] - B["x0"]) * px).astype(int); de = (i >= 0) & (j >= 0) & (i < li.shape[0]) & (j < li.shape[1]); ok = v & de
    if CFG.get("alfombra_de_pelo_libre", True):                               # (26 dic) lo que no confirma la nube son cuadros de cinco y diez centímetros: solo cuentan las manchas de verdad (una pata, una silla), no los cuadros sueltos en mitad del dibujo
        ma_ = np.zeros(ok.shape, bool); ma_[de] = ~li[i[de], j[de]]; ok &= ~alfombras.manchas(ma_, p_)
    else: ok[de] &= li[i[de], j[de]]
    ok = ndimage.binary_erosion(ok, iterations=4); bd = max(2, int(0.01 * p_)); ok[:bd] = ok[-bd:] = False; ok[:, :bd] = ok[:, -bd:] = False
    o = dict(id=id_, tipo="alfombra", confianza=0.6, detecciones=1, puntos=0, color=[int(x) for x in (np.median(ti[ok], 0) if ok.sum() > 100 else (150, 140, 130))], texturas={}, desde_fotos=True, caja=dict(cx=float(C[0]), cy=float(C[1]), sx=float(q["an"]), sy=float(q["al"]), yaw=float(g_), z0=0.0, z1=0.012)); I = None
    if c_ and ok.sum() > 100 and CFG.get("alfombra_sin_sol", True): ok = ok & ~alfombras.quemado(ti, ok, p_); o["color"] = [int(x) for x in np.median(ti[ok], 0)]
    if c_ and ok.sum() > 100: I, que = alfombras.rellenar(ti, ok, p_)
    if I is not None: n_ = f"obj{id_}_arriba.jpg"; Image.fromarray(np.ascontiguousarray(I)).save(t.ruta("texturas", n_), quality=92); o["texturas"]["arriba"] = n_; o["irregular"] = que == "con dibujo"; t.log(f"alfombra {que}: {o['color']}")
    if q.get("redonda"): o["forma"] = "redonda"
    if q.get("vista") and q.get("area", 0) >= 1.5 and q.get("veces", 0) >= 1.8 and q.get("lleno", 0) >= 0.88 and not q.get("redonda"): o["entera"] = True      # (29 dic) un rectángulo limpio en dos fotos o más
    if q.get("vista") and q.get("area", 0) >= 2.0 and q.get("veces", 0) >= 1.8: o["comprobado"] = "vista en las fotos"      # (25 dic) dos metros de alfombra señalados foto a foto: preguntando otra vez por su recuadro, lleno de patas y de sofás, decía que no había ninguna
    return o


def en_zona(p, r):
    """¿cae el punto (x, y) en la zona? r = (x0, x1, y0, y1) con None donde no hay tope"""
    return all(k is None or (p[j] >= k if i % 2 == 0 else p[j] <= k) for i, (j, k) in enumerate(((0, r[0]), (0, r[1]), (1, r[2]), (1, r[3]))))


def color_medio(q):
    """el color de un suelo: el que más se repite, sin lo más oscuro (sombras) ni los brillos, y sin pasarse de vivo"""
    q = np.asarray(q, float); l_ = q.mean(1); col = np.median(q[(l_ >= np.percentile(l_, 35)) & (l_ <= np.percentile(l_, 90))], 0); m_ = col.mean(); return [int(x) for x in m_ + (col - m_) * min(1.0, 0.62 * m_ / max(1.0, col.max() - col.min()))]


def color_del_suelo(toda, n, cerca):
    """(25 dic) el mismo suelo, medido dos veces: la mediana de todos los trozos libres (toda, con n trozos) y los seis más nítidos, de cerca (cerca). Si no son del mismo tono, los nítidos eran los de un rincón en sombra con luz de ventana: una moqueta beige salía gris azulada. Entonces manda el tono de todos, y la claridad, a medias"""
    if not toda or n < 15: return list(cerca)
    a, b = np.maximum(np.array(toda, float), 4), np.maximum(np.array(cerca, float), 4); d = np.log(a / b); d = d - d.mean()
    if CFG.get("suelo_sin_lo_de_al_lado", True) and b[0] >= b[1] >= b[2] and b[0] / b[2] > 1.30 and np.log(a[0] / a[2]) > np.log(b[0] / b[2]) + 0.20: return list(cerca)      # (31 dic) de cerca ya es cálido, no hay luz fría que quitar: lo que pone más tostada la casa entera no es suelo. Una moqueta beis salía amarilla por los sofás rojos (42445670) y un roble, rojizo por la pared naranja (44358222)
    return list(cerca) if np.abs(d).max() < 0.07 else [int(v) for v in np.clip(a * math.sqrt(b.mean() / a.mean()), 0, 250)]


def color_de_las_dos(c, c1, c2, n1=1, n2=1):
    """(31 dic) c: el color del suelo entero; c1 y c2: el de sus dos zonas, medidas aparte, que han resultado ser el mismo suelo. Si las dos coinciden en el tono y el entero no, el entero lleva dentro algo que no es suelo: un roble claro salía rojizo por la pared naranja y la alfombra roja (44358222) → su color, con el tono de las zonas"""
    T = lambda q: (lambda v: v - v.mean())(np.log(np.maximum(np.asarray(q, float), 4))); a, b, d = T(c1), T(c2), T(c); m = (a * n1 + b * n2) / max(1, n1 + n2)
    if np.abs(a - b).max() > 0.12 or np.abs(d - m).max() < 0.10: return [int(v) for v in c]
    q = np.exp(m); return [int(v) for v in np.clip(q * max(np.mean(c), (np.mean(c1) * n1 + np.mean(c2) * n2) / max(1, n1 + n2)) / q.mean(), 0, 250)]


def misma_moqueta(antes, s1, s2):
    """(31 dic) antes: lo que era el suelo entero; s1 y s2: sus dos zonas. Una moqueta de pared a pared, vista clarísima en las fotos enteras y sin juntas, partida en dos por la luz: junto a la ventana salía azul y en lo demás, una «tarima» de la que nadie estaba seguro (42446595)"""
    if antes.get("tipo") != "moqueta" or antes.get("_nota", 0) < 0.85 or any(s.get("tablas") or s.get("baldosa") for s in (s1, s2)): return False
    M = [s.get("tipo") == "moqueta" for s in (s1, s2)]
    return any(M) and all(m or s.get("_nota", 1) < 0.45 for m, s in zip(M, (s1, s2)))


def solo_es_la_luz(c1, c2, p1=None, p2=None):
    """(24 dic) ¿el mismo suelo con dos luces? La bombilla de la cocina quita azul y algo de verde; un suelo distinto cambia de otra manera, o las paredes de esa zona no cambian con él. c1, c2: color del suelo en cada zona; p1, p2: el de sus paredes (o None)"""
    li = lambda c: (np.maximum(np.array(c, float), 4) / 255) ** 2.2; r = np.log(li(c1) / li(c2)); luz = float(r @ [.3, .6, .1]); r = r - r.mean(); s_ = 1 if r[0] >= r[2] else -1
    if abs(luz) > 0.75 or not (s_ * (r[0] - r[1]) > -0.06 and s_ * (r[1] - r[2]) > -0.06) or r.max() - r.min() > 1.5: return False
    if p1 is None or p2 is None: return True
    w = np.log(li(p1) / li(p2)); w = w - w.mean(); return s_ * (w[0] - w[2]) > 0.35 * s_ * (r[0] - r[2])


def paredes_de_zona(t, esc, z):
    """color de las paredes (de 1,1 a 2,2 m, donde menos muebles hay) junto a la zona z y en el resto → (color o None, color o None)"""
    C = [[], []]
    for w in esc["paredes"]:
        f = t.ruta("texturas", w.get("textura") or "nada")
        if w.get("cobertura", 0) < 0.25 or not os.path.exists(f): continue
        im = np.asarray(Image.open(f).convert("RGB")); H = esc["medidas"]["caja"].get("alto") or esc["medidas"].get("alto") or 2.6; h, n = im.shape[:2]; q = im[int(h * max(0, 1 - 2.2 / H)):max(1, int(h * (1 - 1.1 / H)))]; a, b = np.array(w["a"], float), np.array(w["b"], float)
        for i in range(0, n, max(4, n // 12)):
            c = np.median(q[:, i:i + max(4, n // 12)].reshape(-1, 3), 0); C[0 if en_zona(a + (b - a) * (i + 2) / n, z) else 1].append(c)
    return tuple(np.median(np.array(L), 0) if len(L) >= 3 else None for L in C)


def puerta_ciega(t, q, w, cams):
    """(29 dic) una puerta de la pared que parece con cristales, ¿es maciza en las fotos?"""
    if q["estilo"] not in ("media", "cristalera") or not CFG.get("puerta_ciega", True): return False
    try:
        import puertas
        n = puertas.mirar_cristal(cams, w=w, q=dict(q, z0=0.0)); si = puertas.ciega(n)
        if si: t.log(f"  puerta de {w['nombre']}: parecía {q['estilo']}, pero en las fotos es maciza ({n['ciega']:.2f}; cristal {n['cristal']:.2f})")
        return si
    except Exception as e_: t.log(f"  puerta maciza: {type(e_).__name__} {e_}"); return False


def dos_de_verdad(a, b, acierto, trozos):
    """(29 dic) la luz aclara, oscurece o calienta un suelo, pero no convierte una madera naranja en un gris neutro: el salón de roble de 43649794 se quedaba con el gris de la cocina"""
    v = lambda c: (max(c) - min(c)) / max(1.0, max(c)); g, m = sorted((a, b), key=v); return bool(v(g) < 0.10 and v(m) > 0.40 and m[0] > m[1] > m[2] and min(g) > 60 and max(g) < 200 and acierto >= 0.90 and trozos >= 120)


def suelos_por_zonas(t, esc, cams):
    """(24 dic) la cocina con baldosa y el salón con tarima en la misma planta: cada suelo con lo suyo. El principal se queda en esc["suelo"] y el otro en esc["suelo"]["zonas"]"""
    import suelos as su, materiales as ma
    B = esc["medidas"]["caja"]; X = np.load(t.ruta("nube.npz"))["xyz"]; W, D = B["x1"] - B["x0"], B["y1"] - B["y0"]; ex, ey, up = np.eye(3); px = 100; im, cob = g.textura_nitida(cams, np.array([B["x0"], B["y0"], 0.0]), ex, ey, W, D, normal=up, px_m=px, max_cams=14, tapan=g.estorban(esc["objetos"]) if CFG.get("tapan_muebles", True) else None)
    if cob < 0.08: return
    v = g.ULTIMA_MASCARA.copy(); h, w = v.shape; li = ma.suelo_libre(X, B, v, px)
    if B.get("muros"):
        from PIL import ImageDraw
        z_ = Image.new("L", (w, h), 0); ImageDraw.Draw(z_).polygon([((q[0] - B["x0"]) * px, h - (q[1] - B["y0"]) * px) for q in B["muros"]], fill=1); li &= np.asarray(z_, bool)
    for o in esc["objetos"]:
        if o["tipo"] in ("lampara_techo", "cuadro"): continue
        for b in g.cajas_de(o):
            E = np.array([esquina_mundo(b, sx * b["sx"] / 2, sy * b["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]) - [B["x0"], B["y0"]]; (x0, y0), (x1, y1) = E.min(0) - 0.04, E.max(0) + 0.04; li[max(0, int(h - y1 * px)):max(0, int(h - y0 * px)), max(0, int(x0 * px)):max(0, int(x1 * px))] = False
    so_ = ma.al_sol(im, li, px) if CFG.get("suelo_sin_sol", True) else None
    if so_ is not None: li &= ~so_
    r = su.partir(im, li, px)
    if not r and CFG.get("suelos_por_material", True) and li.sum() > 4.0 * px * px and W * D > 12:      # (25 dic) por el color no siempre se sabe (la pizarra bajo la bombilla es tan parda como la tarima): palmo a palmo, mirando de qué es
        try:
            m_ = su.partir_por_material(su.de_que_es_cada_trozo(cams, B, li, px))
            if m_: r = dict(m_, rect=su.afinar_linea(im, li, px, m_["rect"]), distancia=f"de {m_['fuera']} a {m_['dentro']}", salto=None)
        except Exception as e_: t.log(f"suelos por lo que son: {e_}")
    if not r: return
    q = r["rect"]; z = tuple(None if k is None else round(float(k + B[o_]), 3) for k, o_ in zip(q, ("x0", "x0", "y0", "y0"))); t.log(f"dos suelos: el otro ocupa {z} (acierta {100 * r['acierto']:.0f} % de {r['trozos']} trozos; cambia {r['distancia']}, junto a la línea {r['salto']})"); S2 = dict(tipo=esc["suelo"].get("tipo"), color=esc["suelo"].get("color")); copia = dict(esc["suelo"])
    yy, xx = np.mgrid[0:h, 0:w]; X_, Y_ = B["x0"] + (xx + .5) / px, B["y0"] + (h - yy - .5) / px

    def mirar(z):
        """cada zona, con su color y su material"""
        en = np.ones((h, w), bool)
        for k, A_, sg in ((z[0], X_, 1), (z[1], X_, -1), (z[2], Y_, 1), (z[3], Y_, -1)): en &= True if k is None else sg * (A_ - k) > 0
        for m_, S_ in ((li & en, S2), (li & ~en, esc["suelo"])):                   # el color de cada zona, de todos sus trozos libres: si luego no hay ninguno grande para mirar de cerca, vale este (antes las dos zonas salían con el mismo)
            if m_.sum() > 0.15 * px * px: S_["color"] = color_medio(im[m_]); S_["_n"] = int(m_.sum() / (0.35 * px) ** 2); S_.pop("_toda", None)
        suelo_de_verdad(t, esc, cams, zona=(z, True), S=S2, suf="2"); suelo_de_verdad(t, esc, cams, zona=(z, False))
    mirar(z)
    ig_ = su.misma_pieza(esc["suelo"], S2) if CFG.get("misma_pieza", True) else None
    if ig_:
        t.log("  las tablas de uno miden y van giradas como las baldosas del otro: es el mismo suelo de baldosa")
        if ig_ is S2: S2 = dict(S2); esc["suelo"].clear(); esc["suelo"].update(S2)
        return
    if CFG.get("moqueta_entera", True) and misma_moqueta(copia, esc["suelo"], S2):
        t.log(f"  de pared a pared es la misma moqueta (una zona parecía {esc['suelo']['tipo']} a {esc['suelo'].get('_nota', 0):.2f}; la otra, {S2['tipo']} {S2['color']}): es la luz de la ventana"); esc["suelo"].clear(); esc["suelo"].update(copia); return
    c1, c2 = np.array(esc["suelo"]["color"], float), np.array(S2["color"], float)
    if esc["suelo"]["tipo"] == S2["tipo"] and CFG.get("gris_y_madera", True) and dos_de_verdad(c1, c2, r["acierto"], r["trozos"]):
        t.log(f"  uno es gris y el otro de madera ({c1.astype(int).tolist()} y {c2.astype(int).tolist()}): son dos suelos"); Z_ = np.load(t.ruta("nube.npz"))
        try:                                                                  # (30 dic) la línea, con los colores de la nube: el reflejo de la ventana en la madera la llevaba al otro lado del salón
            ta = []
            for o in esc["objetos"]:
                if o["tipo"] in ("lampara_techo", "cuadro"): continue
                for b in g.cajas_de(o): E = np.array([esquina_mundo(b, sx * b["sx"] / 2, sy * b["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]); ta.append((E[:, 0].min() - 0.04, E[:, 0].max() + 0.04, E[:, 1].min() - 0.04, E[:, 1].max() + 0.04))
            pu, z2, ac = su.linea_gris_y_madera(Z_["xyz"], Z_["n"], Z_["rgb"], B, ta)
            if z2 and ac > pu(z) + 0.08: t.log(f"  por la nube se parten en {z2} ({100 * ac:.0f} %; donde estaba, {100 * pu(z):.0f} %)"); z = z2; S2.clear(); S2.update(tipo=copia.get("tipo"), color=copia.get("color")); esc["suelo"].clear(); esc["suelo"].update(copia); mirar(z)
        except Exception as e_: t.log(f"  la línea por la nube: {e_}")
        esc["suelo"]["zonas"] = [dict(S2, rect=list(z), seguro=True)]; return      # (30 dic) salía sin guardar el segundo
    if esc["suelo"]["tipo"] == S2["tipo"] and (S2["tipo"] != "pieza" or np.abs(c1 - c2).max() < 26): cz_ = color_de_las_dos(copia["color"], c1, c2) if CFG.get("suelo_de_sus_zonas", True) else copia["color"]; esc["suelo"].clear(); esc["suelo"].update(copia); t.log(f"  mirados de cerca son el mismo suelo ({S2['tipo']} {c1.astype(int).tolist()} y {c2.astype(int).tolist()}): cambia la luz, no el suelo" + (f"; de color, el de las dos: {copia['color']} → {cz_}" if list(cz_) != list(copia["color"]) else "")); esc["suelo"]["color"] = cz_; return      # (24 dic) dos tarimas distintas pegadas casi no existen; la misma con sol y con bombilla, en todas las casas
    if esc["suelo"]["tipo"] == S2["tipo"]:
        p2, p1 = paredes_de_zona(t, esc, z); lz = solo_es_la_luz(c1, c2, p1, p2); t.log(f"  suelo {c1.astype(int).tolist()} y {c2.astype(int).tolist()}; paredes {None if p1 is None else p1.astype(int).tolist()} y {None if p2 is None else p2.astype(int).tolist()}: " + ("el mismo suelo con otra luz" if lz else "son dos"))
        if lz:                                                                # manda la zona con la luz más blanca
            if c2[2] / max(1, c2[0]) > c1[2] / max(1, c1[0]): su_ = dict(S2); esc["suelo"].clear(); esc["suelo"].update(su_)
            return
    esc["suelo"]["zonas"] = [dict(S2, rect=list(z))]


_PLANTA_SUELO = {}


def suelo_de_verdad(t, esc, cams, zona=None, S=None, suf=""):
    """zona: ((x0, x1, y0, y1), dentro o fuera) para mirar solo esa parte; S: dónde dejar el resultado (por defecto, esc["suelo"])"""
    import suelos as su, materiales as ma, catalogo, cocina
    S = esc["suelo"] if S is None else S; pz_ = S.get("pieza") or {}
    if pz_.get("img") == "suelo_pieza.png" and pz_.get("parecido", 0) > 0.5 and np.asarray(Image.open(t.ruta("texturas", "suelo_pieza.png")).convert("RGB")).reshape(-1, 3).astype(float).std(0).mean() > 20: t.log("suelo de verdad: baldosa con dibujo (hidráulica), se queda la suya, sacada de la foto"); return      # (24 dic) el catálogo no tiene su dibujo: se cambiaba por un terrazo
    B = esc["medidas"]["caja"]; X = np.load(t.ruta("nube.npz"))["xyz"]; W, D = B["x1"] - B["x0"], B["y1"] - B["y0"]; ex, ey, up = np.eye(3); px = 360
    AL_ = [(np.array([o["caja"]["cx"], o["caja"]["cy"]]), o["caja"]) for o in esc["objetos"] if o["tipo"] == "alfombra" and o.get("desde_fotos")]
    def en_alfombra(p):
        for c0_, b in AL_:
            d = np.asarray(p)[:2] - c0_; c_, s_ = math.cos(b["yaw"]), math.sin(b["yaw"])
            if abs(d @ [c_, s_]) < b["sx"] / 2 + 0.06 and abs(d @ [-s_, c_]) < b["sy"] / 2 + 0.06: return True
        return False
    F = su.fotos_de_suelo(cams, X, B, dentro=(lambda p: (not B.get("muros") or a_pared(p, B) > 0.05) and not en_alfombra(p) and (zona is None or en_zona(p, zona[0]) == zona[1])) if B.get("muros") or AL_ or zona else None)
    if not F: return
    k_ = (id(esc), px, len(esc["objetos"]), round(B["x0"], 3), round(B["y1"], 3))      # (24 dic) con dos suelos se miraba tres veces la misma planta: dos minutos cada una
    if k_ not in _PLANTA_SUELO:
        im, cob = g.textura_nitida(cams, np.array([B["x0"], B["y0"], 0.0]), ex, ey, W, D, normal=up, px_m=px, max_cams=14, tapan=g.estorban(esc["objetos"]) if CFG.get("tapan_muebles", True) else None); v = g.ULTIMA_MASCARA.copy(); h, w = v.shape; li = ma.suelo_libre(X, B, v, px)
        if B.get("muros"):
            from PIL import ImageDraw
            z = Image.new("L", (w, h), 0); ImageDraw.Draw(z).polygon([((q[0] - B["x0"]) * px, h - (q[1] - B["y0"]) * px) for q in B["muros"]], fill=1); li &= np.asarray(z, bool)
        for o in esc["objetos"]:                                                  # ni alfombras ni debajo de los muebles
            if o["tipo"] in ("lampara_techo", "cuadro"): continue
            for b in g.cajas_de(o):
                E = np.array([esquina_mundo(b, sx * b["sx"] / 2, sy * b["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]) - [B["x0"], B["y0"]]; (x0, y0), (x1, y1) = E.min(0), E.max(0); li[max(0, int(h - y1 * px)):max(0, int(h - y0 * px)), max(0, int(x0 * px)):max(0, int(x1 * px))] = False
        va = li.copy() if not CFG.get("rejilla_suelo", True) else v & (np.asarray(z, bool) if B.get("muros") else True)      # todo el suelo que se ve entre los muebles
        for o in esc["objetos"] if CFG.get("rejilla_suelo", True) else []:
            if o["tipo"] in ("lampara_techo", "cuadro", "cortina", "tele") or o["caja"]["z0"] > 0.5: continue
            for b in g.cajas_de(o): E = np.array([esquina_mundo(b, sx * b["sx"] / 2, sy * b["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]) - [B["x0"], B["y0"]]; (x0, y0), (x1, y1) = E.min(0), E.max(0); va[max(0, int(h - y1 * px)):max(0, int(h - y0 * px)), max(0, int(x0 * px)):max(0, int(x1 * px))] = False
        if CFG.get("suelo_como_nube", True): li &= ma.como_la_nube(im, X, np.load(t.ruta("nube.npz"))["rgb"], B, px)
        _PLANTA_SUELO.clear(); _PLANTA_SUELO[k_] = (im, cob, v, h, w, li, va)
    im, cob, v, h, w, li, va = _PLANTA_SUELO[k_]; li = li.copy()
    so_ = ma.al_sol(im, li, px) if CFG.get("suelo_sin_sol", True) else None      # (25 dic) sin lo que quema el sol de la ventana
    if so_ is not None: li &= ~so_
    if zona:                                                                  # solo esa parte, con 5 cm de margen
        z_ = np.zeros((h, w), bool); q_ = [None if k is None else k - B[o_] for k, o_ in zip(zona[0], ("x0", "x0", "y0", "y0"))]; m_ = 0.05 if zona[1] else -0.05; a_, b_, c_, d_ = (0 if q_[0] is None else int((q_[0] + m_) * px), w if q_[1] is None else int((q_[1] - m_) * px), 0 if q_[2] is None else int((q_[2] + m_) * px), h if q_[3] is None else int((q_[3] - m_) * px)); z_[max(0, h - d_):max(0, h - c_), max(0, a_):max(0, b_)] = True; li &= z_ if zona[1] else ~z_
    T, n = ma.mejores_trozos(im, li, px, manda=True); col = S.get("color")
    P = su.tipo_de_suelo(F, T, px)
    ho_ = any(o["tipo"] in ("cama", "sofa") for o in esc["objetos"])         # (29 dic) un dormitorio o un salón: cemento a 0,37 y moqueta a 0,18 era una moqueta clara
    if CFG.get("moqueta_mirada", True) and max(P, key=P.get) in ("cemento", "vinilo") and (not suf or ho_):
        q_ = su.con_la_habitacion([c for c, _ in F])                         # (29 dic)
        if q_ and (q_["moqueta"] >= 0.85 or ho_ and q_["moqueta"] >= 0.70 and P["moqueta"] >= 0.12 and max(P.values()) < 0.6): t.log(f"suelo: parecía {max(P, key=P.get)}, pero en las fotos enteras es moqueta ({q_['moqueta']:.2f})"); P = {k_: (1.0 if k_ == "moqueta" else 0.0) for k_ in P}
    if AL_: P["moqueta"] *= 0.5                                              # una alfombra con su borde encima: debajo casi nunca hay moqueta, y es la alfombra lo que el modelo está viendo
    tipo = max(P, key=P.get)
    if T:                                                                     # el color, del material que más se repite (sin lo más oscuro, que es sombra)
        c_ = color_medio(np.concatenate([z.reshape(-1, 3) for z in T])); TO_ = (S.get("_toda") if CFG.get("suelo_toda", True) else None) or S.get("color"); col = color_del_suelo(TO_, S.get("_n", 0), c_)
        if list(col) != list(c_): t.log(f"suelo: de cerca {c_}, pero en toda la casa es {[int(v) for v in TO_]} ({S['_n']} trozos): {col}")
    r = cocina.rejilla(im, li, px, dmin=0.14, dmax=0.75) if li.mean() > 0.05 else None
    tb_ = None; P0_ = None
    if CFG.get("rejilla_suelo", True):                                        # (25 dic) las juntas a cualquier ángulo, por ventanas (suelos.juntas_suelo)
        try: ju_ = su.juntas_suelo(im, li, px, visto=va & (z_ if zona and zona[1] else ~z_ if zona else True))
        except Exception as e_: ju_ = None; t.log(f"juntas del suelo: {type(e_).__name__} {e_}")
        r2, tb_ = (ju_["rejilla"], ju_["tablas"]) if ju_ else (None, None)
        if tb_ and not su.tablas_creibles(tb_, P): t.log(f"juntas del suelo: rayas cada {100 * tb_['ancho']:.0f} cm a {tb_['giro']:.0f}°, pero flojas ({tb_['fuerza']:.2f}) y no parece madera: no cuentan"); tb_ = None
        if tb_ and CFG.get("baldosa_clara", True) and su.es_baldosa_aunque_rayas(P): t.log(f"juntas del suelo: rayas cada {100 * tb_['ancho']:.0f} cm a {tb_['giro']:.0f}°, pero en las fotos es baldosa ({P['baldosa']:.2f}; tarima {P['tarima']:.2f}): son sus juntas, no tablas"); tb_ = None
        if tb_ and CFG.get("espiga_mirada", True) and tb_["fuerza"] < 0.10 and P["espiga"] >= 0.35 and P["espiga"] > P["tarima"]: t.log(f"juntas del suelo: rayas flojas ({tb_['fuerza']:.2f}) en un suelo que en las fotos es de espiga ({P['espiga']:.2f}; tarima {P['tarima']:.2f}): no son tablas"); tb_ = None      # (29 dic) las tablillas de la espiga, a 45°, también dejan rayas
        if r2 and r2["claridad"] < 0.07 and P["baldosa"] + P["marmol"] + P["terrazo"] < 0.25: t.log(f"juntas del suelo: algo se repite cada {100 * r2['ancho']:.0f} × {100 * r2['alto']:.0f} cm, pero flojo ({r2['claridad']:.3f}) y no parece baldosa: no cuenta"); r2 = None
        if r2: t.log(f"juntas del suelo: piezas de {100 * r2['ancho']:.0f} × {100 * r2['alto']:.0f} cm" + (f", a {abs(r2['giro']):.0f}°" if r2["giro"] else "") + f", junta de {1000 * r2['grueso']:.0f} mm {r2['junta']} en {r2['color']} (se repite {r2['claridad']:.3f}, {r2['sobre_ruido']:.0f} veces el ruido, {r2['ventanas']} ventanas)" + ("" if r is None else f"; antes {100 * r['ancho']:.0f} × {100 * r['alto']:.0f}")); r = dict(r2, claridad=1.0)
        elif tb_: t.log(f"juntas del suelo: tablas de {100 * tb_['ancho']:.0f} cm a {tb_['giro']:.0f}° ({tb_['fuerza']:.2f})"); r = None
        if r2 and CFG.get("juntas_de_cerca", True):                           # (25 dic) cuánto destacan y qué grueso tienen, foto a foto: en la planta cosida de muchas fotos se emborronan
            try:
                import juntas_cerca
                j_ = juntas_cerca.medir(cams, B, va & (z_ if zona and zona[1] else ~z_ if zona else True), px, r2)
                if j_: t.log(f"  de cerca, la junta es de {1000 * j_['grueso']:.0f} mm y {j_['junta']} ({j_['perfiles']} vistas en {j_['fotos']} fotos; × {j_['veces']})"); r.update(junta=j_["junta"], grueso=j_["grueso"])
            except Exception as e_: t.log(f"juntas de cerca: {type(e_).__name__} {e_}")
        if ju_ and not r2 and (tb_ or ju_["ventanas"] >= 6):                  # una baldosa sin una sola junta en metros de suelo no es baldosa; y si las rayas van en una sola dirección, son tablas
            antes = tipo; P0_ = dict(P); P = {k_: x * ({"baldosa": 0.15, "tarima": 4.0, "vinilo": 0.6, "moqueta": 0.4, "cemento": 0.4}.get(k_, 1.0) if tb_ else 0.5 if k_ == "baldosa" else 1.0) for k_, x in P.items()}; n_ = sum(P.values()); P = {k_: x / n_ for k_, x in P.items()}; tipo = max(P, key=P.get)
            if tipo != antes: t.log(f"suelo: parecía {antes}, pero {'las juntas son de tablas' if tb_ else 'no tiene juntas'}: {tipo}"); r = None
    if CFG.get("moqueta_sin_juntas", True) and tipo in ("tarima", "baldosa") and not tb_ and not r and max(P.values()) < 0.62:      # (31 dic) unas tablas dudosas y sin una sola junta
        q_ = su.con_la_habitacion([c for c, _ in F])
        if zona and esc["suelo"].get("moqueta_vista"): t.log(f"suelo: esta zona parecía {tipo} ({P[tipo]:.2f}), pero la casa entera es de moqueta"); tipo = "moqueta"; P = {k_: (1.0 if k_ == "moqueta" else 0.0) for k_ in P}      # (31 dic) 42446595: acertaba con todo el suelo y, al mirarlo por zonas, volvía a poner tablas
        elif su.es_moqueta_sin_juntas(P, q_): t.log(f"suelo: parecía {tipo} ({P[tipo]:.2f}), pero sin juntas y en las fotos enteras es moqueta ({q_['moqueta']:.2f})"); S["moqueta_vista"] = True; tipo = "moqueta"; P = {k_: (1.0 if k_ == "moqueta" else 0.0) for k_ in P}
    if CFG.get("moqueta_dudosa", True) and tipo != "moqueta" and not r and (not tb_ or tb_["fuerza"] < 0.15) and max((P0_ or P).values()) < 0.62:      # (31 dic) una moqueta clara y pisada salía de mármol: ninguna nota pasaba de 0,28. En 57 casas, con la habitación entera delante, las de madera no pasan de 0,75 y las moquetas no bajan de 0,90
        q_ = su.con_la_habitacion([c for c, _ in F])
        if q_ and q_["moqueta"] >= (0.80 if (P0_ or P).get("moqueta", 0) >= 0.10 else 0.85): t.log(f"suelo: parecía {tipo}, pero sin nada claro ({P[tipo]:.2f}), y en las fotos enteras es moqueta ({q_['moqueta']:.2f})"); S["moqueta_vista"] = True; tb_ = None; tipo = "moqueta"; P = {k_: (1.0 if k_ == "moqueta" else 0.0) for k_ in P}
    if r and r["claridad"] > 0.62 and tipo in ("moqueta", "vinilo", "cemento", "marmol", "terrazo"): t.log(f"suelo: parecía {tipo}, pero tiene juntas cada {r['ancho']:.2f} × {r['alto']:.2f} m: baldosa"); tipo = "baldosa"
    if tb_ and tb_.get("color") and tipo in ("tarima", "espiga") and (not col or min(col) > 180 and max(col) - min(col) < 0.13 * max(col) and sum(tb_["color"]) < 0.82 * sum(col)): t.log(f"suelo: color de las tablas, donde se ven ({100 * tb_['parte']:.0f} % del suelo mirado): {tb_['color']}; antes {col}"); col = list(tb_["color"])
    S.pop("pieza", None); S.pop("_n", None); S.pop("_toda", None); S.update(tipo=tipo, color=col or [170, 160, 145], _nota=round(float(P.get(tipo, 0)), 2)); inf = ""
    if tipo in ("baldosa", "marmol", "terrazo"):
        c = catalogo.elegir(T, px, ("marmol", "piedra", "cemento", "terrazo") if tipo == "baldosa" else (tipo,)) if T else []; gr = float(np.median([ma.grano(z, px)[0] for z in T])) if T else 0.0; di = None
        fz = 1.0; m_ = catalogo.primero(c) if c and (gr > 1.6 or tipo != "baldosa") else None
        if m_: di = np.asarray(Image.open(m_[1]["color"]).convert("RGB").resize((int(catalogo.lista()[m_[0]]["m"] * 420),) * 2)); inf = m_[0]; fz = 1.0 if tipo != "baldosa" or gr > 5 else float(np.clip(gr / max(1.0, catalogo.lista()[m_[0]].get("grano", gr)), 0.2, 1.0)); inf += "" if fz >= 1 else f" (se nota × {fz:.2f}; grano {gr:.1f})"
        if m_ and r and CFG.get("dibujo_en_baldosa", True):                   # (25 dic) sin contar las juntas
            f2_ = catalogo.rebaja_en_baldosa(T, px, r["ancho"], r["alto"], dict(m_[1], m=catalogo.lista()[m_[0]]["m"]))
            if f2_ is not None and f2_ < fz: t.log(f"  dentro de cada baldosa el dibujo se nota × {f2_:.2f} (con las juntas parecía × {fz:.2f})"); fz = f2_
        an, al = (r["ancho"], r["alto"]) if r else (0.6, 0.6); ju = r["junta"] if r else [int(x * 0.94) for x in S["color"]]      # (24 dic) si no se le han visto las juntas es que casi no se notan: ni pequeñas ni marcadas
        S["baldosa"] = dict(an=float(an), al=float(al), junta=ju, dibujo=m_[0] if di is not None else None, fuerza=fz, **({k_: r[k_] for k_ in ("giro", "grueso", "varia") if k_ in r} if r else {})); S["color"] = r["color"] if r and "varia" in r else S["color"]
        if r and "signo" in r and CFG.get("baldosa_con_sus_piezas", True):    # (25 dic) la pizarra y el barro no están en el catálogo: con las baldosas que se ven enteras se monta el suelo
            try:
                import baldosa_real as br
                q_ = br.piezas(im, li, px, r, visto=va & (z_ if zona and zona[1] else ~z_ if zona else True) & (~so_ if so_ is not None else True))
                if q_ and len(q_[0]) >= 8: n_ = f"suelo_piezas{suf}.png"; br.guardar(q_[0], t.ruta("texturas", n_)); S["baldosa"]["piezas"] = dict(img=n_, n=len(q_[0])); inf += f"; montado con {len(q_[0])} baldosas suyas (de {q_[2]['vistas']} vistas enteras)"
                elif q_: t.log(f"  baldosas enteras a la vista: {len(q_[0])}, pocas para montar el suelo con ellas")
            except Exception as e_: t.log(f"baldosas suyas: {type(e_).__name__} {e_}")
            try: S["baldosa"]["mate"] = br.aspereza([Image.open(os.path.join(c_.dir_fotos, c_.nombre)).convert("RGB").crop([int(v_) for v_ in r_]) for c_, r_ in F if r_[2] - r_[0] > 40 and r_[3] - r_[1] > 40]); inf += f", aspereza {S['baldosa']['mate']}"
            except Exception as e_: t.log(f"brillo del suelo: {type(e_).__name__} {e_}")
        pintar_suelo(t, S, suf); inf += f" {100 * an:.0f} × {100 * al:.0f} cm" + ("" if r else " (medida supuesta)")
    else:
        tp = {"tarima": ("tarima",), "espiga": ("espiga",), "moqueta": ("moqueta",), "vinilo": ("vinilo", "piedra"), "cemento": ("cemento",)}[tipo]; c = catalogo.elegir(T, px, tp, sin=("Carpet001", "Carpet013", "Carpet015"), color=S["color"] if tipo in ("tarima", "espiga") else None) if T else []
        k = c[0][0] if c else {"tarima": "laminate_floor_02", "espiga": "herringbone_parquet", "moqueta": "Carpet012", "vinilo": "Terrazzo019M", "cemento": "Concrete042A"}[tipo]; m_ = catalogo.primero(c or [(k, 0.0)]); k, M_ = m_ if m_ else (k, {}); inf = k + (f" ({dict(c)[k]:.2f})" if c and k in dict(c) else "") + ("" if m_ else " (sin poder bajarlo)")
        if M_.get("color"):
            S["material"] = dict(M_, id=k); S["giro"] = 0.0
            if tipo == "tarima": a_, cl = su.direccion(im, li, px); a_ = a_ if cl > 1.6 else 0.0; a_ = 90 * round(a_ / 90) if abs(a_ - 90 * round(a_ / 90)) < 12 else a_; a_, cl = (tb_["giro"], max(cl, 2.0)) if tb_ else (a_, cl); S["giro"] = float(a_ - (90 if catalogo.lista()[k]["veta"] == "v" else 0)); inf += f", tablas a {a_:.0f}°"
            if tipo == "tarima" and cl > 1.6 and T and CFG.get("tablas_a_medida", True):      # (24 dic) si se ven las juntas, el suelo se monta con tablas de su ancho y con su cambio de tono (tablas.py)
                try:
                    import tablas
                    q_ = tablas.medir(im, li, px, a_) or (dict(ancho=tb_["ancho"], tono=0.05, destaca=6.0) if tb_ else None); c2 = catalogo.primero(catalogo.elegir(T, px, ("chapa",), color=S["color"])) if q_ else None
                    if c2:
                        A_, N_, la_ = tablas.pintar(q_["ancho"], q_["tono"], dict(c2[1], veta=catalogo.lista()[c2[0]]["veta"]), contraste=catalogo.contraste(T, px, c2[1]), ag=tablas.aguas(T, px, c2[1])); r1, r2 = t.ruta("texturas", f"suelo_tablas{suf}.jpg"), t.ruta("texturas", f"suelo_tablas{suf}_n.png"); Image.fromarray(A_).save(r1, quality=94); Image.fromarray(N_).save(r2)
                        S["material"] = dict(color=os.path.abspath(r1), normal=os.path.abspath(r2), media=[int(x) for x in A_.reshape(-1, 3).mean(0)], m=la_, id=f"tablas de {c2[0]}"); S["giro"] = float(a_); S["tablas"] = q_; inf += f"; tablas de {100 * q_['ancho']:.0f} cm (destaca {q_['destaca']:.0f}, tono ± {100 * q_['tono']:.0f} %), montadas con {c2[0]}"
                    else: inf += "; sin juntas claras" if not q_ else ""
                except Exception as e_: t.log(f"tablas a medida: {e_}")
            if tipo in ("tarima", "espiga") and T and CFG.get("damero", True):
                try:                                                          # (30 dic) el parquet de cuadros
                    import damero
                    si_, no_ = damero.es(su.fotos_de_suelo(cams, X, B, n=8, dentro=(lambda p: en_zona(p, zona[0]) == zona[1]) if zona else None))
                    if si_:
                        q_ = damero.medir(im, li, px) or dict(lado=0.15, giro=0.0, fuerza=0.0); c2 = catalogo.primero(catalogo.elegir(T, px, ("chapa",), color=S["color"]))
                        if c2:
                            A_, N_, la_ = damero.pintar(q_["lado"], 0.10, dict(c2[1], veta=catalogo.lista()[c2[0]]["veta"])); r1, r2 = t.ruta("texturas", f"suelo_damero{suf}.jpg"), t.ruta("texturas", f"suelo_damero{suf}_n.png"); Image.fromarray(A_).save(r1, quality=94); Image.fromarray(N_).save(r2); S.pop("tablas", None)
                            S["material"] = dict(color=os.path.abspath(r1), normal=os.path.abspath(r2), media=[int(x) for x in A_.reshape(-1, 3).mean(0)], m=la_, id=f"damero de {c2[0]}"); S["giro"] = float(q_["giro"]); inf += f"; es parquet de cuadros (damero {no_['damero']:.2f}, espiga {no_['espiga']:.2f}) de {100 * q_['lado']:.1f} cm a {q_['giro']:.0f}° (fuerza {q_['fuerza']:.2f}), con {c2[0]}"
                except Exception as e_: t.log(f"damero: {type(e_).__name__} {e_}")
    S.pop("aguas", None)
    if tipo == "moqueta" and CFG.get("aguas", True):
        try:
            import aguas
            aguas.suelo(t, S, cams, np.array([B["x0"], B["y0"], 0.0]), ex, ey, W, D, im, li, px, suf)
        except Exception as e_: t.log(f"aguas del suelo: {e_}")
    t.log(f"suelo de verdad{' de la zona ' + suf if suf else ''}: {tipo} {S['color']}, {inf} | {len(F)} fotos: " + ", ".join(f"{k} {x:.2f}" for k, x in sorted(P.items(), key=lambda q: -q[1])[:4]))


def lados_vistos(t, esc, cams):
    """(24 dic) el color de los costados, de la foto: muchos muebles de cocina tienen el frente de madera y el casco blanco"""
    B = esc["medidas"]["caja"]
    for o in esc["objetos"]:
        if o["tipo"] not in ("armario", "mueble_bajo", "estanteria") or not o.get("frente") or o.get("balda"): continue
        b = o["caja"]; V = []
        for k in ("x0", "x1") if o["frente"][0] == "y" else ("y0", "y1"):
            c = g.cara(b, k); cen = np.array(c[0]) + np.array(c[1]) * c[3] / 2
            if a_pared(cen[:2], B) < 0.12 or c[3] < 0.15: continue
            im, cob = g.textura_nitida(cams, *c[:5], normal=c[5], px_m=150, max_cams=5)
            if cob < 0.55: continue
            h, w = im.shape[:2]; m = g.ULTIMA_MASCARA[h // 6:h - h // 6, w // 6:w - w // 6]; q = im[h // 6:h - h // 6, w // 6:w - w // 6][m].astype(float)
            if len(q) < 200: continue
            c_ = np.median(q, 0)
            if np.median(np.abs(q - c_).max(1)) < 14: V.append((len(q), c_))    # liso: es el costado y no un montón de cosas
        if not V: continue
        c_ = max(V, key=lambda v: v[0])[1]; f = np.array(o.get("color_frente") or o["color"], float); g_ = o.get("_gan"); c_ = juntos(c_ * (np.array(g_) if g_ is not None else 1))
        if not es_de_madera(c_) and es_de_madera(f) and max(c_) - min(c_) < 0.24 * max(c_) and max(c_) > 0.55 * max(f): o["color_lados"] = [int(v) for v in c_]; o["casco"] = True; t.log(f"{o.get('nombre')}: costado visto {o['color_lados']}, distinto del frente")
        elif es_de_madera(c_) or np.abs(c_ - f).max() < 45: o["_costado_igual"] = True
    CO_ = [o for o in esc["objetos"] if o.get("casco")]
    for o in esc["objetos"] if CO_ and esc.get("encimeras") else []:          # los demás muebles de esa cocina, con el mismo casco (salvo que se haya visto su costado de madera)
        if o["tipo"] not in ("armario", "mueble_bajo") or o.get("casco") or o.pop("_costado_igual", False) or not o.get("color_frente"): continue
        q = min(CO_, key=lambda q: np.abs(np.array(q["color_frente"], float) - o["color_frente"]).max())
        if np.abs(np.array(q["color_frente"], float) - o["color_frente"]).max() < 30 and es_de_madera(o["color_frente"]): o["color_lados"] = list(q["color_lados"]); o["casco"] = True; t.log(f"{o.get('nombre')}: costados como los de {q.get('nombre')}")
    for o in esc["objetos"]: o.pop("_costado_igual", None)


def pintar_suelo(t, S, suf=""):
    """la textura de baldosa, con los colores que tengan en este momento (se repite al final, cuando ya está igualada la luz)"""
    import suelos as su, catalogo
    q = S["baldosa"]
    if q.get("piezas"):                                                       # (25 dic) con sus propias baldosas, sacadas de las fotos
        import baldosa_real as br
        A, wa, ha = br.pintar(br.leer(t.ruta("texturas", q["piezas"]["img"]), q["piezas"]["n"]), S["color"], q["junta"], q["an"], q["al"], q.get("grueso", 0.0044)); Image.fromarray(A).save(t.ruta("texturas", f"suelo_baldosa{suf}.png")); S.update(tipo="pieza", pieza=dict(img=f"suelo_baldosa{suf}.png", ancho=wa, alto=ha, giro=float(q.get("giro", 0.0)), an=q["an"], al=q["al"], grueso=q.get("grueso", 0.0044), **(dict(mate=q["mate"]) if q.get("mate") is not None else {}))); return
    di = np.asarray(Image.open(catalogo.material(q["dibujo"])["color"]).convert("RGB").resize((int(catalogo.lista()[q["dibujo"]]["m"] * 420),) * 2)) if q.get("dibujo") else None
    A, wa, ha = su.pintar_baldosa(q["an"], q["al"], S["color"], q["junta"], di, fuerza=q.get("fuerza", 1.0), grueso=q.get("grueso", 0.0044), varia=q.get("varia", 0.012)); Image.fromarray(A).save(t.ruta("texturas", f"suelo_baldosa{suf}.png")); S.update(tipo="pieza", pieza=dict(img=f"suelo_baldosa{suf}.png", ancho=wa, alto=ha, giro=float(q.get("giro", 0.0)), an=q["an"], al=q["al"], grueso=q.get("grueso", 0.0044), **(dict(mate=q["mate"]) if q.get("mate") is not None else {})))


def chapas(t, esc):
    """(24 dic) cada mueble de madera, con la chapa del catálogo que más se parece a la suya (los del mismo color llevan la misma)"""
    import catalogo, materiales as ma
    Gr = []
    for o in esc["objetos"]:
        fr = (o.get("texturas") or {}).get(o.get("frente")); P = [p for p in o.get("paneles") or [] if p.get("madera") and p["tipo"] != "hueco"]
        if not fr or not P or not (o.get("madera") or o.get("con_marco")): continue
        if not os.path.exists(t.ruta("texturas", fr)): t.log(f"  {o.get('nombre')}: sin la foto de su frente, va sin chapa propia"); continue      # (31 dic) uno sin foto tumbaba el paso de toda la casa
        im = np.asarray(Image.open(t.ruta("texturas", fr)).convert("RGB")); h, w = im.shape[:2]; li = np.zeros((h, w), bool); W_ = w / 400
        for p in P:                                                           # dentro de cada hoja, sin los bordes ni los tiradores
            x0, x1, y0, y1 = int(p["u0"] * w) + 10, int(p["u1"] * w) - 10, int((1 - p["v1"]) * h) + 10, int((1 - p["v0"]) * h) - 10
            if x1 - x0 < 40 or y1 - y0 < 40: continue
            li[y0:y1, x0:x1] = True
            for tu, tv, hor, lg in p.get("tiradores") or []: cx, cy = p["u0"] * w + tu * (p["u1"] - p["u0"]) * w, (1 - (p["v0"] + tv * (p["v1"] - p["v0"]))) * h; a, b = (lg * 230, 26) if hor else (26, lg * 230); li[max(0, int(cy - b)):int(cy + b), max(0, int(cx - a)):int(cx + a)] = False
        T, _ = ma.mejores_trozos(im, li, 400, lados=(0.35, 0.25, 0.17), n=3)
        if not T: continue
        c = np.array(o.get("color_frente") or o["color"], float); q = next((q for q in Gr if np.abs(q["c"] - c).max() < 30), None)
        if q is None: q = dict(c=c, T=[], O=[]); Gr.append(q)
        q["T"] += T; q["O"].append(o)
    for q in Gr:
        c = catalogo.elegir(q["T"][:8], 400, ("chapa",), color=q["c"])
        if not c: continue
        k = c[0][0]; esc.setdefault("materiales", {})
        for v in (True, False): esc["materiales"][f"cat:{k}|{'v' if v else 'h'}"] = catalogo.material(k, vertical=v)
        q["f"] = round(catalogo.contraste(q["T"], 400, esc["materiales"][f"cat:{k}|h"]), 2) if CFG.get("veta_como_foto", True) else 1.0
        for v in "vh": esc["materiales"][f"cat:{k}|{v}"]["contraste"] = q["f"]
        for o in q["O"]: o["chapa"] = k
        t.log(f"madera: {len(q['O'])} mueble(s) de {k} " + ", ".join(f"{a} {b:.2f}" for a, b in c[:4]) + f"; vetas al {100 * q['f']:.0f} %")
    if Gr:                                                                    # lo que es de ese mismo color sin foto de frente (un lateral, una balda), igual
        for o in esc["objetos"]:
            if o.get("chapa") or not o.get("color"): continue
            q = min(Gr, key=lambda q: np.abs(q["c"] - np.array(o.get("color_frente") or o["color"], float)).max())
            if q["O"][0].get("chapa") and np.abs(q["c"] - np.array(o.get("color_frente") or o["color"], float)).max() < 28: o["chapa"] = q["O"][0]["chapa"]


def franja_es_luz(franjas_, paredes, tope=0.13):
    """(24 dic) los colores de la franja de arriba, comparados con los de TODAS las paredes: si son los mismos, no hay dos pinturas; es que arriba da más (o menos) luz que abajo"""
    if not paredes: return False
    a, b = np.log(np.maximum(np.median(np.array(franjas_, float), 0), 8)), np.log(np.maximum(np.median(np.array(paredes, float), 0), 8)); return bool(np.abs(a - b).max() < tope)


def techo_blanco(techo, paredes):
    """(24 dic) el techo casi siempre es blanco, pero en las fotos sale gris porque solo le llega la luz que rebota; y si se dibuja gris, en el dibujo se oscurece dos veces. techo: el color medido; paredes: los suyos (ya corregidos)
    → su color, o None si de verdad es de otro (mucho más oscuro que las paredes, o de madera)"""
    c = np.array(techo, float); p = max((sum(q) / 3 for q in paredes), default=0.0); cr = (c.max() - c.min()) / max(1.0, c.max())
    if c.mean() < 120 or p and c.mean() < 0.62 * p or cr > (0.24 if c[0] >= c[2] else 0.10): return None
    m = c / c.mean(); return [int(v) for v in np.clip(230 * (1 + 0.25 * (m - 1)), 0, 240)]


def paredes_por_rodapie(paredes, zocalos, blanco=232.0, minimo=0.8, techo=None):
    """(24 dic) de qué claridad es de verdad la pintura: el rodapié blanco y la pared de encima reciben la misma luz, así que lo que se llevan entre los dos no depende de la exposición de la foto. Una pared crema a contraluz
    salía gris (179) con el rodapié casi igual de claro que ella (× 0,97): es casi tan blanca como él. Solo aclara → [(antes, después, cuánto rodapié se vio)]"""
    G, out = {}, []
    for w in paredes:
        if w.get("color_liso"): G.setdefault(tuple(w["color_liso"]), []).append(w)
    for c, L in G.items():
        R = [r for r in zocalos if r.get("claro") and any(r.get("pared") == w["nombre"] for w in L)]; la = sum(r["largo"] for r in R)
        ot = {r["pared"] for r in R if r["claro"] >= 2.5}; cl = [r for r in R if r["claro"] < 1.6 and r["pared"] not in ot]
        if ot and sum(r["largo"] for r in cl) >= minimo:                      # (1 ene) contra su mismo rodapié unas salen igual de claras y otras, la tercera parte: son dos pinturas. Las oscuras no cuentan para la clara (40958748: seis paredes blancas salían grises)
            R = cl; la = sum(r["largo"] for r in R)
        for w in L:                                                           # (2 ene) aunque no se viera el rodapié de ninguna clara: solo cuenta si otra pared se confirma oscura (la negra corta de 40958748 salía blanca)
            if w["nombre"] in ot: w["_otra_pintura"] = True
        if la < minimo: continue
        o = sorted(R, key=lambda r: r["claro"]); ac = np.cumsum([r["largo"] for r in o]); k = o[int(np.searchsorted(ac, ac[-1] / 2))]["claro"]; a = np.array(c, float); me = float(np.clip(blanco / k, 90, 236))
        if techo: me = min(me, 1.15 * blanco * float(np.median([techo[w["nombre"]] for w in L if w["nombre"] in techo] or [9])))      # (25 dic) ni más clara, comparada con el techo, de lo que se ve: el rodapié de un comedor, medio tapado y a la sombra, hacía casi blanca una pared verde
        f = min(1.6, me / max(1.0, a.mean()))
        if not 0.75 < k < 2.2 or f < 1.10: continue
        z = np.minimum(a * f, 246); n = tuple(int(v) for v in z)
        for w in L: w["color_liso"] = list(n)
        out.append((c, n, la, k))
    return out


def techo(t, esc, cams):
    B, H = esc["medidas"]["caja"], esc["medidas"]["alto"]; im, cob = g.textura_nitida(cams, np.array([B["x0"], B["y1"], H]), np.eye(3)[0], -np.eye(3)[1], B["x1"] - B["x0"], B["y1"] - B["y0"], normal=-np.eye(3)[2], px_m=160, max_cams=10)
    col, inf = pared_lisa(im, [], px=160, vista=g.ULTIMA_MASCARA) if cob > 0.03 else ([], "sin ver")
    if col: esc["techo"]["_medido"] = col
    if col is not None: esc["techo"]["color_liso"] = [int(min(250, 0.5 * c + 0.5 * m)) for c, m in zip(col, [max(sum(col) / 3, 205)] * 3)] if col else [236, 235, 232]
    t.log(f"techo: {esc['techo'].get('color_liso', 'con su textura')} ({inf})")


def mesita_de_la_lampara(objs, o):
    """(25 dic) una lámpara de mesa a la altura de una mesilla y sin mueble debajo: la mesilla está, pero la tapa la cama y no se detectó. Antes la lámpara bajaba hasta el suelo y salía de pie. → la mesilla, o None"""
    b = o["caja"]; al = b["z1"] - b["z0"]
    if not (0.38 < b["z0"] < 0.95 and 0.18 < al < 0.80 and b["z1"] < 1.50): return None
    d = lambda q: math.hypot(max(0, abs((b["cx"] - q["cx"]) * math.cos(q["yaw"]) + (b["cy"] - q["cy"]) * math.sin(q["yaw"])) - q["sx"] / 2), max(0, abs(-(b["cx"] - q["cx"]) * math.sin(q["yaw"]) + (b["cy"] - q["cy"]) * math.cos(q["yaw"])) - q["sy"] / 2))
    A = sorted((q for q in objs if q["tipo"] in ("cama", "sofa", "sillon")), key=lambda q: d(q["caja"])); ca = A[0] if A and d(A[0]["caja"]) < 0.8 else None
    if ca is None or any(q is not o and q["tipo"] in ("mesita", "mesa", "mueble_bajo", "armario", "estanteria", "cama") and q["caja"]["z0"] < 0.4 and d(q["caja"]) < 0.02 for q in objs): return None
    s = 0.40; h = max(0.05, d(ca["caja"])); s = float(np.clip(2 * h, 0.28, s)) if h < 0.5 * s else s; M = [q["color"] for q in objs if q["tipo"] in ("armario", "mueble_bajo", "mesa", "mesita", "cama") and q.get("color") and es_de_madera(q["color"])]
    c = (ca.get("cama") or {}).get("color_base"); c = list(c) if c and es_de_madera(c) else [int(v) for v in np.median(M, 0)] if M else [168, 122, 78]
    return dict(id=max([q["id"] for q in objs] + [-1]) + 1, tipo="mesita", nombre="mesilla de la lámpara", confianza=0.5, detecciones=1, puntos=0, desde_fotos=True, votos_tipo={}, color=c, color_tablero=list(c), caja=dict(cx=b["cx"], cy=b["cy"], sx=s, sy=s, yaw=float(ca["caja"]["yaw"]), z0=0.0, z1=float(np.clip(b["z0"], 0.42, 0.75))))


def mesillas_que_faltan(t, esc):
    """(25 dic) lo mismo con las que se han buscado en las fotos (de_pie.py): una lámpara de un metro, junto a la cama y sin que se le vea la base, no es de pie: está en su mesilla, a la altura de la otra si hay dos"""
    objs = esc["objetos"]; B = [o["base"] for o in objs if o["tipo"] == "lampara_pie" and 0.38 < (o.get("base") or 0) < 0.95]; n = 0
    for o in [o for o in objs if o["tipo"] == "lampara_pie" and o.get("base_tapada") and not o.get("base")]:
        b = o["caja"]
        if not 0.75 < b["z1"] < 1.35: continue
        z = float(np.median(B)) if B and 0.25 < b["z1"] - float(np.median(B)) < 0.80 else float(np.clip(b["z1"] - 0.45, 0.42, 0.75)); en = [q["caja"]["z1"] for q in objs if q["tipo"] in ("mueble_bajo", "mesita", "mesa", "estanteria") and abs((b["cx"] - q["caja"]["cx"]) * math.cos(q["caja"]["yaw"]) + (b["cy"] - q["caja"]["cy"]) * math.sin(q["caja"]["yaw"])) < q["caja"]["sx"] / 2 + 0.10 and abs(-(b["cx"] - q["caja"]["cx"]) * math.sin(q["caja"]["yaw"]) + (b["cy"] - q["caja"]["cy"]) * math.cos(q["caja"]["yaw"])) < q["caja"]["sy"] / 2 + 0.10 and 0.25 < b["z1"] - q["caja"]["z1"] < 0.85]
        m = None if en else mesita_de_la_lampara(objs, dict(o, caja=dict(b, z0=z)))
        if m: objs.append(m); z = m["caja"]["z1"]
        elif en: z = max(en)
        else: continue
        o["base"] = z; b["z0"] = z; o["nombre"] = "lámpara de mesa"; n += 1; t.log(f"lámpara de mesa: encima de {'un mueble' if en else 'una mesilla que no se veía'}, a {z:.2f} m")
    return n


def lamparas(t, esc):
    """una lámpara que acaba lejos del techo no cuelga de él: es de pie o está encima de un mueble. Y dos en el mismo sitio son una"""
    H = esc["medidas"]["alto"]; objs = esc["objetos"]; L = [o for o in objs if o["tipo"] in ("lampara_techo", "lampara_pie")]; fuera = []
    for o in L:
        b = o["caja"]
        te_ = techos_bajos.alto_en(esc, b["cx"], b["cy"])
        alta_ = CFG.get("lampara_alta", True) and b["z0"] > 1.55 and not any(q["tipo"] in ("armario", "estanteria", "mueble_bajo", "electrodomestico") and abs(q["caja"]["z1"] - b["z0"]) < 0.30 and math.hypot(q["caja"]["cx"] - b["cx"], q["caja"]["cy"] - b["cy"]) < max(q["caja"]["sx"], q["caja"]["sy"]) / 2 + 0.15 for q in objs)      # (31 dic) a más de metro y medio del suelo y sin nada debajo, cuelga: bajo un techo inclinado mal medido salía con un palo hasta el suelo
        if o["tipo"] == "lampara_techo" and not alta_ and (b["z1"] < te_ - 0.75 or esc.get("techo_inclinado") and b["z1"] < min(1.7, te_ - 0.15)): o["tipo"] = "lampara_pie"; o["nombre"] = "lámpara de mesa" if b["z0"] > 0.35 else "lámpara de pie"
        if o["tipo"] != "lampara_pie": continue
        o["base"] = 0.0
        if b["z0"] > 0.35:
            for q in objs:                                                    # de qué mueble es la tapa donde se apoya
                c = q["caja"]; dx, dy = b["cx"] - c["cx"], b["cy"] - c["cy"]; co, si = math.cos(c["yaw"]), math.sin(c["yaw"])
                if q is not o and q["tipo"] in ("mueble_bajo", "mesa", "mesita", "estanteria", "armario") and abs(dx * co + dy * si) < c["sx"] / 2 + 0.15 and abs(-dx * si + dy * co) < c["sy"] / 2 + 0.15 and abs(c["z1"] - b["z0"]) < 0.35: o["base"] = float(c["z1"])
    if CFG.get("mesilla_de_lampara", True):
        for o in L:
            m = mesita_de_la_lampara(objs, o) if o["tipo"] == "lampara_pie" and not o.get("base") else None
            if m: objs.append(m); o["base"] = m["caja"]["z1"]; o["nombre"] = "lámpara de mesa"; t.log(f"{o['nombre']}: encima de una mesilla que no se veía, a {m['caja']['z1']:.2f} m")
    for i, o in enumerate(L):
        for q in L[i + 1:]:
            a, c = o["caja"], q["caja"]
            if o["tipo"] == q["tipo"] == "lampara_pie" and math.hypot(a["cx"] - c["cx"], a["cy"] - c["cy"]) < 0.32 and abs(o["base"] - q["base"]) < 0.3: fuera.append(o if a["z1"] < c["z1"] else q)
    objs[:] = [o for o in objs if not any(o is f for f in fuera)]
    if L: t.log(f"lámparas: {sum(o['tipo'] == 'lampara_techo' for o in objs)} de techo, {sum(o['tipo'] == 'lampara_pie' for o in objs)} de pie o de mesa" + (f" ({len(fuera)} repetidas)" if fuera else ""))


LAMPARAS = {"plafon": ["a flush mount ceiling light"], "panel": ["a flat square LED ceiling panel light"], "pantalla": ["a pendant lamp with a fabric shade", "a pendant lamp with a drum lampshade"], "cupula": ["a pendant lamp with a metal dome shade", "a bell shaped metal pendant light"], "jaula": ["a pendant lamp made of a black wire cage", "a geometric metal wire pendant light"], "globo": ["a glass globe pendant lamp"], "farol": ["a paper lantern lamp"], "arana": ["a crystal chandelier with candle arms"], "cesta": ["a round crystal bead basket chandelier", "a glowing crystal bowl ceiling lamp"],
            "brazos": ["a chandelier with several arms and small lampshades"], "ventilador": ["a ceiling fan with lights"], "focos": ["a bar of ceiling spotlights"], "tulipas": ["a ceiling lamp with several glass shades on a bar"]}
CUERPOS = {"tripode": ["a tripod floor lamp with three legs"], "cristal": ["a lamp with a crystal glass stem"], "metal": ["a lamp with a thin metal pole"], "madera": ["a lamp with a wooden base"], "ceramica": ["a lamp with a ceramic base"]}
PANTALLAS = {"recta": ["a lamp with a cylindrical drum shade"], "conica": ["a lamp with a conical shade"]}
CUADRADA = {"redonda": ["a lamp with a round cylindrical drum shade", "a lamp with a round conical shade"], "cuadrada": ["a lamp with a square box shaped shade with flat sides", "a lamp with a rectangular paper shade"], "otro": ["a lamp with a metal dome shade", "an adjustable desk lamp", "a lamp without a shade", "a wall", "a vase"]}


def pantallas_cuadradas(t, objs, cams, X, notas=None):
    """(31 dic, Pol) la pantalla cuadrada, de papel o de tela, salía redonda. Mirando la parte de arriba con lo de alrededor: en 60 lámparas, solo pasan las cuadradas (cuatro, en 47334148 y 42899220)"""
    import plantas, verificador
    n = 0
    for o in objs:
        if o["tipo"] != "lampara_pie": continue
        F = [f[1].convert("RGB") for f in verificador.recortes(cams, dict(o, caja=dict(o["caja"], z0=o["caja"]["z1"] - 0.42)), X, n=4)] if notas is None else [None]
        p = notas(o) if notas else plantas._notas(verificador._siglip(), F, CUADRADA) if F else None
        if p and p["cuadrada"] >= 0.60 and p["cuadrada"] > 3 * p["redonda"]: o["pantalla"] = "cuadrada"; n += 1; t.log(f"{o.get('nombre')}: la pantalla es cuadrada ({p['cuadrada']:.2f})")
    return n



DE_DONDE = {"cuelga": ["a pendant lamp hanging from the ceiling on a cord", "a hanging glass pendant light"], "mesa": ["a table lamp standing on a piece of furniture"], "pie": ["a floor lamp standing on the floor"], "aplique": ["a wall lamp"]}


def las_que_cuelgan(t, objs, H):
    """(24 dic) una lámpara colgada encima de la isla se tomaba por una de mesa puesta encima: SigLIP dice de dónde sale"""
    import plantas, verificador
    for o in objs:
        r = t.ruta("recortes", "obj%02d.jpg" % o["id"]); b = o["caja"]
        if o["tipo"] != "lampara_pie" or b["z1"] < 1.45 or b["z1"] < 0.62 * H or not os.path.exists(r): continue
        d = plantas._notas(verificador._siglip(), [Image.open(r).convert("RGB")], DE_DONDE)
        if d["cuelga"] > 0.62: z0 = float(max(b["z0"], b["z1"] - 0.42)); o.update(tipo="lampara_techo", nombre="lámpara de techo", cuelga=round(H - z0, 2), caja=dict(b, z0=z0, z1=float(H))); o.pop("base", None); t.log(f"lámpara de pie o de mesa: cuelga del techo ({d['cuelga']:.2f}), {H - z0:.2f} m")


TONO_PANTALLA = {"oscura": ["a lamp with a black lampshade", "a lamp with a dark lampshade"], "clara": ["a lamp with a white lampshade", "a lamp with a cream or beige lampshade", "a lamp with a glowing lampshade that is switched on"], "color": ["a lamp with a brightly coloured lampshade"], "metal": ["a metal lamp without a fabric shade"]}


def pantalla_oscura(Q, v):
    """(2 ene) una pantalla negra delante de unas persianas blancas salía blanca (45261598): se cogían sus puntos más claros, que eran de la persiana. Q: colores de la pantalla; v: cuánto dicen las fotos que es oscura → el color de lo oscuro, o None si no lo hay"""
    l = Q.mean(1); m = l <= np.percentile(l, 45); c = np.median(Q[m], 0); return [int(x) for x in c] if v > 0.6 and m.sum() >= 15 and c.mean() < 95 else None


def estilos_lampara(t, objs, X=None, C=None, IX=None):
    """(24 dic) qué lámpara es: de techo (plafón, pantalla, globo, araña, brazos, ventilador, focos, tulipas) y, en las de pie y de mesa, de qué es el cuerpo y cómo es la pantalla. Y el color de la pantalla, solo de la pantalla"""
    import torch, verificador
    L = [o for o in objs if o["tipo"] in ("lampara_techo", "lampara_pie")]; PAN_ = {}
    for o in L:                                                               # la pantalla de una de pie es el tercio de arriba; casi todas son claras y con luz: el gris o el beige es sombra
        if o["tipo"] != "lampara_pie" or IX is None or str(o["id"]) not in IX.files: continue
        P, Q = X[IX[str(o["id"])]], C[IX[str(o["id"])]].astype(float); b = o["caja"]; h = b["z1"] - o.get("base", 0.0); m = P[:, 2] > b["z1"] - min(0.32, 0.42 * h if h < 0.8 else 0.22 * h)
        if m.sum() < 40: continue
        l_ = Q[m].mean(1); c = np.median(Q[m][(l_ >= np.percentile(l_, 55)) & (l_ <= np.percentile(l_, 95))], 0) * np.array(o.get("_gan") if o.get("_gan") is not None else 1.0)
        if max(c) - min(c) < 0.34 * max(c) and c[0] >= c[2] - 6 and c.mean() > 105: c = np.array(tono([int(v) for v in c], 0.35), float); c = c * min(2.2, max(1.0, 232 / c.max()))
        o["color"] = [int(v) for v in juntos(c)]; PAN_[id(o)] = Q[m] * np.array(o.get("_gan") if o.get("_gan") is not None else 1.0)
    L = [o for o in L if os.path.exists(t.ruta("recortes", "obj%02d.jpg" % o["id"]))]
    if not L: return
    M = verificador._siglip(); I = [Image.open(t.ruta("recortes", "obj%02d.jpg" % o["id"])).convert("RGB") for o in L]; ALL = [(g_, k, x) for g_, T in (("t", LAMPARAS), ("c", CUERPOS), ("p", PANTALLAS), ("o", TONO_PANTALLA)) for k, v in T.items() for x in v]
    with torch.no_grad(): z = M["sm"](input_ids=M["sp"](text=[f"This is a photo of {x}." for *_, x in ALL], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"]), **M["sp"](images=I, return_tensors="pt").to(M["sdev"])).logits_per_image.cpu().numpy().astype(float)
    def mejor(f, g_, sin=()):
        J = [i for i, q in enumerate(ALL) if q[0] == g_ and q[1] not in sin]; p = np.exp(f[J] - f[J].max()); p /= p.sum(); d = {}
        for i, v in zip(J, p): d[ALL[i][1]] = d.get(ALL[i][1], 0) + float(v)
        k = max(d, key=d.get); return k, d[k]
    for o, f in zip(L, z):
        if o["tipo"] == "lampara_techo" and o.get("cuelga", 0) > 0.4: k, v = mejor(f, "t", ("plafon", "focos")); o["estilo"] = k; t.log(f"{o.get('nombre')}: cuelga {o['cuelga']:.2f} m, {k} ({v:.2f})")      # (24 dic) lo que cuelga medio metro no es un plafón
        elif o["tipo"] == "lampara_techo": k, v = mejor(f, "t"); o["estilo"] = k if v > 0.34 else "tulipas" if k in ("focos", "brazos") else "plafon"; t.log(f"{o.get('nombre')}: {o['estilo']} ({v:.2f})")
        else: (k, v), (p, w) = mejor(f, "c"), mejor(f, "p"); o["cuerpo"] = k if v > 0.4 else "metal"; o["pantalla"] = p; (q, r) = mejor(f, "o"); n_ = pantalla_oscura(PAN_[id(o)], r) if q == "oscura" and id(o) in PAN_ else None; o["color"] = n_ or o["color"]; t.log(f"{o.get('nombre')}: cuerpo de {o['cuerpo']} ({v:.2f}), pantalla {p} ({w:.2f}), {q} ({r:.2f}) {o['color']}")


def al_ras(esc):
    """un mueble casi paralelo a la pared está pegado a ella; el giro de unos grados es error de medida"""
    B = esc["medidas"]["caja"]
    for o in esc["objetos"]:
        if o["tipo"] not in ("mueble_bajo", "armario", "estanteria", "electrodomestico", "cama", "radiador"): continue
        b = o["caja"]; k = round(b["yaw"] / (math.pi / 2)); d = b["yaw"] - k * math.pi / 2
        if o["tipo"] == "mueble_bajo" and min(b["sx"], b["sy"]) > 0.62 and b["z1"] < 0.8 and max(b["sx"], b["sy"]) > 1.0:   # aparador bajo de 80 cm de fondo: la caja cogió lo de delante; se queda contra su pared
            q = "sx" if b["sx"] < b["sy"] else "sy"; b[q] = 0.48
            pega = True
        else: pega = False
        if B.get("muros"):                                                    # (24 dic) con la planta real: derecho, sin meterse en la pared y arrimado si se quedaba a un palmo
            import habitacion
            if abs(d) <= math.radians(16) and a_pared((b["cx"], b["cy"]), B) <= 0.5 * max(b["sx"], b["sy"]) + 0.4: b["yaw"] = k * math.pi / 2
            habitacion.meter(b, B["muros"], pegar=0.0 if o["tipo"] == "cama" else 0.22, frente_fijo=o["tipo"] in ("armario", "mueble_bajo", "estanteria", "electrodomestico")); continue
        if abs(d) > math.radians(16) or (abs(d) < 1e-3 and not pega) or a_pared((b["cx"], b["cy"]), B) > 0.5 * max(b["sx"], b["sy"]) + 0.3: continue
        b["yaw"] = k * math.pi / 2; ex, ey = (b["sx"], b["sy"]) if k % 2 == 0 else (b["sy"], b["sx"])
        b["cx"] = float(np.clip(b["cx"], B["x0"] + ex / 2, B["x1"] - ex / 2)) if ex < B["x1"] - B["x0"] else b["cx"]; b["cy"] = float(np.clip(b["cy"], B["y0"] + ey / 2, B["y1"] - ey / 2)) if ey < B["y1"] - B["y0"] else b["cy"]
        if pega:
            D_ = {"x0": b["cx"] - ex / 2 - B["x0"], "x1": B["x1"] - b["cx"] - ex / 2, "y0": b["cy"] - ey / 2 - B["y0"], "y1": B["y1"] - b["cy"] - ey / 2}; k_ = min(("y0", "y1") if ex > ey else ("x0", "x1"), key=D_.get); b["c" + k_[0]] += (D_[k_] - 0.01) * (1 if k_[1] == "1" else -1)


def tono(c, k):
    """quita color de bombilla: acerca el tono a su gris (k = cuánto color queda)"""
    m = sum(c) / 3; return [int(min(255, max(0, m + (v - m) * k))) for v in c]


def tele_en_su_plano(cams, o, a, eu, nor, H, P=None):
    """(24 dic) una tele con brazo, girada en un rincón o encima de un mueble está separada de la pared: medida en la foto de la pared sale más grande y torcida. Se endereza en su propio plano y se mide ahí → True si la cambia"""
    b = o["caja"]; c = np.array([b["cx"], b["cy"]]); C_ = np.array([q.C[:2] for q in cams]); ej = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]) if b["sx"] >= b["sy"] else np.array([-math.sin(b["yaw"]), math.cos(b["yaw"])])
    if abs(ej @ eu) > 0.97: ej = np.array(eu)                                  # paralela a la pared; si no, con su giro
    elif ej @ eu < 0: ej = -ej
    n = np.array([ej[1], -ej[0]]); n = n if np.median((C_ - c) @ n) > 0 else -n; ej = np.array([-n[1], n[0]]); d = 0.0
    if P is not None and len(P) > 60: w_ = (P[:, :2] - c) @ n; k = (P[:, 2] > b["z0"] + 0.1) & (P[:, 2] < b["z1"] - 0.02) & (np.abs((P[:, :2] - c) @ ej) < 0.6 * max(b["sx"], b["sy"])) & (np.abs(w_) < 0.5); d = float(np.clip(np.percentile(w_[k], 70), -0.15, 0.3)) if k.sum() > 40 else d
    sep = float((c + n * d - a) @ nor)
    if sep < 0.10: return False
    m, r = 0.40, max(b["sx"], b["sy"]) / 2; z0, z1 = max(0.05, b["z0"] - 0.35), min(H - 0.05, b["z1"] + 0.35); an = 2 * (r + m); p0 = c + n * d - ej * (r + m); im, v = g.textura_nitida(cams, np.array([*p0, z0]), np.array([*ej, 0.0]), np.array([0, 0, 1.0]), an, z1 - z0, normal=np.array([*n, 0.0]), px_m=220, max_cams=6)
    if v < 0.4: return False
    K = []
    for et, s, u0, u1, v0, v1 in cajas_en_frente(Image.fromarray(im), ("a television. a computer monitor.",)):
        w, h = (u1 - u0) * an, (v1 - v0) * (z1 - z0); cu, cz = (u0 + u1) / 2 * an, z0 + (v0 + v1) / 2 * (z1 - z0)
        if s > 0.38 and 1.35 < w / max(0.05, h) < 2.45 and 0.3 < w < 2.2 and abs(cu - r - m) < 0.3 + 0.3 * r and abs(cz - (b["z0"] + b["z1"]) / 2) < 0.3 and not (u0 < 0.01 or u1 > 0.99): K.append((s, w, h, cu, cz))
    if not K: return False
    s, w, h, cu, cz = max(K); p = p0 + ej * cu; b.update(cx=float(p[0]), cy=float(p[1]), sx=float(w), sy=0.06, yaw=float(math.atan2(ej[1], ej[0])), z0=float(cz - h / 2), z1=float(cz + h / 2)); o["separada"] = round(sep, 2); return True


def losa_de_chimenea(cams, a, eu, nor, q, X=None, N=None):
    """(24 dic) la losa de delante del fuego: hasta dónde llega, de qué color es y si levanta del suelo. Antes salía siempre negra. → dict(color, fondo, alto) o None si el suelo sigue igual"""
    F0, F1, px = 0.18, 1.15, 100; W = q["u1"] - q["u0"] - 0.10
    im, v = g.textura_nitida(cams, np.array([*(a + eu * (q["u0"] + 0.05) + nor * F1), 0.02]), np.array([*eu, 0.0]), np.array([*(-nor), 0.0]), W, F1 - F0, normal=np.array([0, 0, 1.0]), px_m=px, max_cams=8)   # fila 0 = pegado al fuego
    if v < 0.35: return None
    M = g.ULTIMA_MASCARA; L = np.array([np.median(im[i][M[i]], 0) if M[i].mean() > 0.3 else [np.nan] * 3 for i in range(len(im))], float); ok = np.isfinite(L[:, 0]); fin = ok & (np.arange(len(L)) > 0.78 * len(L))
    if fin.sum() < 6 or ok[:int(0.35 * px)].sum() < 8: return None
    ini = ok & (np.arange(len(L)) < 0.22 * px); su, lo = np.median(L[fin], 0), np.median(L[ini], 0) if ini.sum() > 5 else np.zeros(3)
    if np.abs(lo - su).max() < 24 or ini.sum() <= 5: return None
    d = np.where(ok, np.abs(L - lo).sum(1) - np.abs(L - su).sum(1), np.nan); k = np.array([np.nanmedian(d[max(0, i - 2):i + 3]) if ok[max(0, i - 2):i + 3].any() else 1.0 for i in range(len(d))]) < 0      # a cuál se parece más cada franja: a la losa o al suelo
    if k[:int(0.25 * px)].mean() < 0.6: return None
    k[:int(np.argmax(k))] = True; n = int(np.argmin(k)) if not k.all() else len(k)      # (pegado al fuego está la sombra o la rejilla)
    if k[n:n + 8].mean() > 0.6: n += 8 if k[n + 8:].all() or not k[n + 8:].any() else int(np.argmin(k[n + 8:])) + 8                      # un brillo o una junta no la acaban
    fo = F0 + n / px
    if not 0.26 < fo < 0.95: return None
    c = np.median(im[2:max(3, n - 3)][M[2:max(3, n - 3)]], 0); al = 0.02
    if X is not None and N is not None:
        r = X[:, :2] - a; u, w = r @ eu, r @ nor; m = (u > q["u0"] + 0.1) & (u < q["u1"] - 0.1) & (w > F0 + 0.04) & (w < fo - 0.04) & (N[:, 2] > 0.85) & (X[:, 2] > -0.03) & (X[:, 2] < 0.4)
        if m.sum() > 40: al = float(np.clip(np.median(X[m, 2]), 0.012, 0.35))
    return dict(color=[int(x) for x in c], fondo=round(float(fo), 3), alto=round(al, 3))


def con_su_forma(t, cams, w, c, recorte, f):
    """(26 dic) un espejo en arco, octogonal o veneciano, con el contorno que tiene (contornos.py) → ¿se ha puesto?"""
    import comprobar, contornos
    m, px = 0.12, 400; im, v = recorte(c, m, px)
    if v < 0.55: return False
    p = contornos.del_espejo(im, px, m, g.ULTIMA_MASCARA.copy())
    if not p: t.log(f"  espejo {f[0]} ({f[1]:.2f}): no se le distingue otra forma"); return False
    Q = comprobar.marco_espejo(cams, w, c); que = Q[0] if Q else "sin"; an = 0.0 if que == "sin" else 0.075 if que == "espejo" else 0.04; k = min(an, 0.22 * max(b for _, b in p["puntos"])); de = contornos.marco_de(p, k) if an else None
    c.update(u0=float(c["u0"] - m + p["centro"] - max(b for _, b in p["puntos"])), u1=float(c["u0"] - m + p["centro"] + max(b for _, b in p["puntos"])), z0=float(c["z0"] - m + p["z0"]), z1=float(c["z0"] - m + p["z0"] + p["alto"]), forma="contorno", marco=list(comprobar.DE_MARCO[que]), marco_que=que, marco_metal=que in ("dorado", "plateado", "espejo"), marco_ancho=round(k, 3))
    c["contorno"] = dict(centro=round((c["u0"] + c["u1"]) / 2, 4), z0=round(c["z0"], 4), fuera=[(round(a * p["alto"], 4), b) for a, b in p["puntos"]], dentro=de, de_espejo=que == "espejo")
    t.log(f"  espejo {f[0]} ({f[1]:.2f}) de {c['u1'] - c['u0']:.2f} × {c['z1'] - c['z0']:.2f} m, con su forma: {len(p['puntos'])} puntos, los dos lados casan {p['igual']:.2f}, llena {p['lleno']:.2f}; marco {que}"); return True


def tinte_de_la_luz(c):
    """el rodapié, que es blanco, delata de qué color es la luz de las fotos → ganancia por canal que lo deja neutro (sin cambiar la claridad), o None"""
    c = np.array(c, float); k = (c.max() - c.min()) / max(1.0, c.max())
    if not 0.05 < k < 0.30 or not c[0] >= c[1] - 2 >= c[2] - 4: return None   # solo luz cálida de bombilla; más color que eso ya no es blanco
    g_ = (c.mean() / c) ** 0.9; return g_ / float(g_ @ [0.3, 0.59, 0.11])


def misma_pintura(paredes):
    """cada pared sale con la luz que le da: las que casi coinciden en tono y claridad son la misma pintura; la de otro color (la de acento) se queda como está"""
    L = [w for w in paredes if w.get("color_liso")]
    if len(L) < 2: return
    C = np.array([w["color_liso"] for w in L], float); T = C / np.maximum(1, C.sum(1, keepdims=True)); m = np.median(C, 0); tm = np.median(T, 0)
    ig = (np.abs(T - tm).max(1) < 0.045) & (C.sum(1) > m.sum() / 1.25) & (C.sum(1) < m.sum() * 1.25)
    if ig.sum() < 2: return
    G = C[ig]; c = [int(v) for v in G[np.argmin(np.abs(G - np.median(G, 0)).sum(1))]]   # la pared más parecida a la mediana (no una mezcla, que cambia el matiz)
    for w, k in zip(L, ig):
        if k: w["color_liso"] = list(c)


def es_la_misma_pintura(a, b, viveza=2.3):
    """dos paredes medidas en las fotos, ¿son el mismo color con otra luz? (24 dic) La cámara del móvil da más contraste a lo oscuro: la misma pintura en sombra sale más oscura
    Y más viva (el mismo matiz «estirado», hasta el doble). Otro matiz, o una pared viva junto a una casi blanca, ya es otra pintura"""
    a, b = (np.maximum(np.array(q, float), 6) for q in (a, b)); a, b = (a, b) if a.sum() >= b.sum() else (b, a); la, lb = np.log(a), np.log(b); xa, xb = la - la.mean(), lb - lb.mean(); razon = float(la.mean() - lb.mean())
    if np.abs(xa).max() < 0.075 and np.abs(xb).max() < 0.13: return razon < 0.36 and np.abs(xb - xa).max() < 0.08
    k = float(xb @ xa) / max(1e-6, float(xa @ xa)); return 0.5 < k < viveza and np.abs(xb - k * xa).max() < 0.085 and razon < 0.75


def solo_la_bombilla(a, b, luz):
    """(25 dic) de noche, la pared de detrás de la lámpara sale amarilla y la de enfrente gris, y es la misma pintura: ¿se diferencian solo en lo que tira a bombilla? luz: por cuánto se han multiplicado las fotos de la casa"""
    if max(a[2] / max(1, a[0]), b[2] / max(1, b[0])) > 1.03: return False     # una azul no es la beige con otra bombilla
    a, b = (np.log(np.maximum(np.array(q, float), 6)) for q in (a, b)); r = abs(float(a.mean() - b.mean())); d = (a - a.mean()) - (b - b.mean()); u = -np.log(np.maximum(np.array(luz, float), 0.05)); u = u - u.mean(); n = float(np.linalg.norm(u))
    if n < 0.15: return False
    u = u / n; k = float(d @ u); return abs(k) < 0.95 and float(np.abs(d - k * u).max()) < 0.22 and r < 0.75


def repartir_pinturas(paredes, largo, luz=None):
    """paredes con «_crudo» (el color tal cual en las fotos): las de la misma pintura se quedan con el de la pared más corriente del grupo; las que no se ven, con el del grupo más grande"""
    for w in paredes:
        if w.get("_crudo"): w["_visto"] = list(w["_crudo"])                   # (1 ene) lo que se ve en esa pared, antes de igualarla con las demás: con eso se compara la cortina (cortinas.es_la_pared)
    L = [w for w in paredes if w.get("_crudo")]; G = []
    for w in sorted(L, key=lambda w: -largo(w)):
        g_ = next((g_ for g_ in G if es_la_misma_pintura(g_[0]["_crudo"], w["_crudo"]) or luz and solo_la_bombilla(g_[0]["_crudo"], w["_crudo"], luz)), None)
        if g_: g_.append(w)
        else: G.append([w])
    for g_ in G:
        o_ = sorted([w for w in g_ if max(w["_crudo"]) < 247] or g_, key=lambda w: sum(w["_crudo"])); ac = np.cumsum([largo(w) for w in o_]); c = list(o_[int(np.searchsorted(ac, ac[-1] * float(CFG.get("pintura_clara", 0.66))))]["_crudo"])      # (24 dic) la misma pintura en la pared en sombra sale más oscura: manda una bien iluminada, sin llegar a la quemada
        if len(g_) > 1:                                                       # la claridad, de la bien iluminada; el matiz, de todas (una sola pared coge el azul de la ventana o el naranja de la bombilla)
            X_ = np.log(np.maximum(np.array([w["_crudo"] for w in g_], float), 6)); X_ -= X_.mean(1, keepdims=True); m_ = np.average(X_, axis=0, weights=[max(0.2, largo(w)) for w in g_]); l_ = float(np.log(np.maximum(np.array(c, float), 6)).mean()); c = [int(min(252, v)) for v in np.exp(l_ + m_)]
        for w in g_: w["_crudo"] = list(c); w["color_liso"] = pintura(c)
    if len(G) > 1:                                                            # (24 dic) un trozo corto de pared (la jamba de un mirador, un rincón) a contraluz sale mucho más oscuro: con el mismo matiz, es la pintura de las demás
        P_ = max(G, key=lambda g_: sum(largo(w) for w in g_)); mz = lambda c: (lambda l_: l_ - l_.mean())(np.log(np.maximum(np.array(c, float), 6)))
        for g_ in G:
            ju_ = lambda w: any(paredes[(paredes.index(w) + k) % len(paredes)].get("ventanas") for k in (-1, 1)) and largo(w) < 2.2      # la que hace esquina con el ventanal: la cámara la ve a contraluz
            if g_ is P_ or sum(g_[0]["_crudo"]) > sum(P_[0]["_crudo"]) or not (sum(largo(w) for w in g_) <= 1.3 or all(ju_(w) for w in g_)): continue
            a_, b_ = mz(P_[0]["_crudo"]), mz(g_[0]["_crudo"])
            if np.abs(b_).max() < 0.22 and np.abs(a_ - b_).max() < 0.16:
                for w in g_: w["_crudo"] = list(P_[0]["_crudo"]); w["color_liso"] = pintura(w["_crudo"])
    if G:
        g0 = max(G, key=lambda g_: sum(largo(w) for w in g_)); cl_ = [g_ for g_ in G if g_ is not g0 and len(g_) > 1 and sum(g_[0]["_crudo"]) > 1.5 * sum(g0[0]["_crudo"]) and sum(largo(w) for w in g_) > 0.5 * sum(largo(w) for w in g0)]
        if len(g0) == 1 and cl_: g0 = max(cl_, key=lambda g_: sum(largo(w) for w in g_))      # (1 ene) una sola pared oscura, aunque sea la más larga, no es la pintura de la casa si otras dos o más salen claras: cinco que no se veían salían marrones (47430402)
        c = g0[0]["_crudo"]
        for w in paredes:
            if w.get("color_liso") and not w.get("_crudo"): w["_crudo"] = list(c); w["color_liso"] = pintura(c)
    return len(G)


def juntos(c, tope=250):
    """(2 ene) si un color se pasa de claro, baja entero: recortar solo el rojo lo vuelve amarillo o verde"""
    c = np.maximum(np.asarray(c, float), 0); m = c.max(-1, keepdims=True); return c * np.minimum(1.0, tope / np.maximum(m, 1.0))


def subir(c, f):
    """un color más claro (o más oscuro) sin cambiarle el tono: (25 dic) recortando cada canal por su lado, unas sillas verde menta (232, 242, 232) × 1,16 acababan blancas"""
    f = min(f, 248 / max(1.0, max(c))) if f > 1 else f; return [int(v * f) for v in c]


def sin_tono_de_bombilla(c, luz):
    """aplica la ganancia de la luz sin pasarse: lo que ya era neutro o azul se deja, y lo cálido como mucho llega a gris"""
    c = np.array(c, float)
    if c[2] >= c[0] - 3: return [float(v) for v in c]
    d = c * np.array(luz)
    if d[2] > d[0]: d = np.full(3, float(d @ [0.3, 0.59, 0.11]))              # se pasaba al azul: gris de la misma claridad
    if d[0] >= d[2]: d[1] = d[2] + float(np.clip((c[1] - c[2]) / max(1.0, c[0] - c[2]), 0, 1)) * (d[0] - d[2])   # mismo matiz, menos intenso: ni verdoso ni rosado
    return [float(v) for v in d]


def rodapie_como_la_pared(R):
    """(31 dic) R: el rodapié de cada pared en las fotos sueltas (blancos.rodapie_y_pared). ¿Sale igual de tostado que su pared y no más oscuro en la mayoría? Un naranja medido en un palmo (la madera de una escalera, 42445670) no es el rodapié de la casa"""
    p = [r["largo"] * min(12, r["fotos"]) for r in R]; si = [r["tinte"] < 1.12 and r["claro"] > 0.78 for r in R]; return sum(si) >= 2 and sum(q for q, s in zip(p, si) if s) > 0.7 * sum(p)


_PASO_PARED = {}


def seguir_paredes(t, esc, paso):
    """(31 dic) deja en el registro de qué color va cada pared después de cada paso, solo si ha cambiado: para saber cuál le quita (o le pone) color"""
    for w in esc["paredes"]:
        c = [int(v) for v in w["color_liso"]] if w.get("color_liso") else None
        if _PASO_PARED.get(w["nombre"]) != c: t.log(f"COLOR {paso}: {w['nombre']} {_PASO_PARED.get(w['nombre'])} -> {c}"); _PASO_PARED[w["nombre"]] = c


LUZ_TECHO = [None]


def luz_del_techo(c):
    """(25 dic) el techo, que casi siempre es blanco, dice de qué color es la luz de la casa → entre cuánto hay que dividir cada canal, o None si no se puede decir (no se ve, está a oscuras o de verdad es de color)"""
    if not c: return None
    c = np.array(c, float); cr = (c.max() - c.min()) / max(1.0, c.max())
    if c.mean() < 115 or cr > 0.34 or not c[0] >= c[1] - 3 >= c[2] - 6: return None
    return (c / float(c @ [0.3, 0.59, 0.11])) ** 0.8


def pintura(c):
    """color de pintura visto con luz de casa: los tonos cálidos salen siempre más anaranjados de lo que son. (25 dic) Pero una bombilla solo tira a naranja: un granate o un verde salvia son la pintura, y antes salían marrón y crema"""
    r_, g_, b_ = c; L = LUZ_TECHO[0]
    if not r_ >= b_: return list(c)
    if L is not None:                                                         # lo mismo, visto con la luz que delata el techo
        d = np.array(c, float) / L
        if d[2] > d[0]:                                                       # se pasa al azul: era gris o blanca. (29 dic) Salvo un morado o un malva: ahí el verde se queda muy por debajo de los otros dos
            lu = float(np.array(c, float) @ [0.3, 0.59, 0.11])
            if d[1] < 0.80 * d[0] and CFG.get("morados", True): return [int(min(250, v)) for v in d * lu / max(1.0, float(d @ [0.3, 0.59, 0.11]))]
            return [int(min(250, lu))] * 3
    else: d = np.array(c, float)
    cr = float((d.max() - d.min()) / max(1.0, d.max())); h = float((d[1] - d[2]) / max(1.0, d[0] - d[2])) if d[0] - d[2] > 3 else 1.0; bom = float(np.interp(h, (0.12, 0.30, 0.80, 1.05), (0, 1, 1, 0))) * float(np.interp(cr, (0.62, 0.80), (1, 0)))      # 1: el matiz de una bombilla; 0: no lo puede dar la luz (otro matiz, o demasiado vivo)
    k0 = 0.45 if min(c) > 135 and max(c) > 185 else 0.40 if sum(c) < 3 * 112 else 0.58; k1 = float(np.interp(cr, (0.08, 0.17, 0.60), (0.45, 0.92, 1.0))) if L is not None else float(np.interp(cr, (0.20, 0.36, 0.60), (0.45, 0.80, 1.0)))
    if L is None and d[1] > d[0] - 0.25 * (d[0] - d[2]) and cr < 0.2: d[1] = d[0] - 0.25 * (d[0] - d[2]); bom = 1.0      # un amarillo apenas verdoso, sin techo con que comparar: es la cámara
    return tono([float(v) for v in d], bom * k0 + (1 - bom) * k1)


def color_de_encimera(c, que=None):
    """(24 dic) si no es de madera, lo tostado es la bombilla; y una gris o negra con luz de bombilla sale verdosa"""
    c = tono(c, 0.5) if que in ("liso", "piedra") else list(c); return tono(c, 0.3) if max(c) - min(c) < 0.24 * max(c) and max(c) < 150 else c


def maderas_a_juego(t, objs):
    """los muebles de la misma madera salen cada uno con el tono de su foto: se agrupan por matiz y se quedan con el del grupo; dentro de un mueble, todas las hojas iguales"""
    for o in objs:                                                            # dentro del mismo mueble las hojas son iguales: las oscuras están en sombra
        H_ = [p for p in o.get("paneles") or [] if p.get("color") and p["tipo"] != "hueco"]
        if len(H_) < 2: continue
        C_ = np.array([p["color"] for p in H_], float); T_ = C_ / np.maximum(1, C_.sum(1, keepdims=True)); w_ = np.array([(p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) for p in H_]); k = int(np.argmax(w_)); ig = (np.abs(T_ - T_[k]).max(1) < 0.055) & (C_.sum(1) > 0.4 * C_[k].sum()) & (C_.sum(1) < 1.6 * C_[k].sum())
        if ig.sum() > 1:
            c = [int(v) for v in np.percentile(C_[ig], 60, axis=0)]; li_ = [1.0 if p.get("revuelto", 0) < 22 else 0.25 for p in H_]; md_ = sum(w * l * (1 if p.get("madera") else -1) for p, w, l, q in zip(H_, w_, li_, ig) if q) > 0      # ¿es de madera? lo dicen las hojas que se ven limpias
            for p, q in zip(H_, ig):
                if q: p["color"] = list(c); p["madera"] = bool(md_)
    M_ = []
    for o in objs:
        if o["tipo"] not in ("armario", "mueble_bajo", "estanteria", "mesa", "mesita", "silla"): continue
        for p in o.get("paneles") or []:
            if p.get("color") and p["tipo"] != "hueco" and not o.get("_pintado") and (p.get("madera") or o.get("madera")): M_.append(((p["u1"] - p["u0"]) * (p["v1"] - p["v0"]), o, p, "color"))
        for q, w_ in (("color_tapa", 0.6), ("color_lados", 0.5), ("color_frente", 0.3), ("color_tablero", 0.6)):
            if o.get(q) and not (o.get("_pintado") and q != "color_tapa"): M_.append((w_, o, o, q))
        if o["tipo"] == "silla" and CFG.get("sillas_forradas", True) and (o.get("material") == "piel" or o.get("estilo") in ("moderna", "oficina", "tapizada", "butaca", "puf")): continue      # (29 dic) unas sillas de terciopelo naranja contaban como madera: ellas y la mesa de nogal salían del mismo tostado claro
        if o["tipo"] in ("mesa", "mesita", "silla") and o.get("estilo") != "tapizada" and o.get("color") and not o.get("lacada"): M_.append((0.6, o, o, "color"))
        for c in (o.get("cajones") or {}).get("cuerpos", []):
            for p in c["paneles"]:
                if p.get("color"): M_.append((0.5 * (c["u1"] - c["u0"]), o, p, "color"))
    ma = lambda c: max(c) > 75 and c[0] >= c[1] >= c[2] and 0.12 * max(c) < c[0] - c[2] and c[1] - c[2] >= 0.22 * (c[0] - c[2])
    M_ = [x for x in M_ if ma(x[2][x[3]])]; grupos = []
    for x in sorted(M_, key=lambda x: -x[0]):                                 # por matiz y claridad: roble claro con roble claro, nogal con nogal
        c = np.array(x[2][x[3]], float); f = (c / c.sum() * 3, math.log(c.mean()))
        es_ = 0.28 if x[1].get("_tapa_vista") and x[3] == "color_tablero" else 0.55 if x[1]["tipo"] in ("mesa", "mesita", "silla") else 1.0      # (24 dic) una mesa suelta no tiene por qué ser de la madera del armario: solo si casi coinciden
        g_ = next((g_ for g_ in grupos if np.abs(f[0] - g_["f"][0]).max() < 0.17 * min(es_, g_["es"]) and abs(f[1] - g_["f"][1]) < 0.42 * min(es_, g_["es"])), None)
        if g_: g_["x"].append(x)
        else: grupos.append(dict(f=f, x=[x], es=es_))
    for g_ in grupos:
        if len(g_["x"]) < 2: continue
        C_ = np.array([x[2][x[3]] for x in g_["x"]], float); w_ = np.array([x[0] for x in g_["x"]]); sat = (C_.max(1) - C_.min(1)) / C_.max(1); i_ = np.argsort(-sat)[:max(1, len(C_) // 2)]
        h_ = 0.5 * np.average(C_[i_] / C_[i_].sum(1, keepdims=True), axis=0, weights=w_[i_]) + 0.5 * np.average(C_ / C_.sum(1, keepdims=True), axis=0, weights=w_); L_ = float(np.sort(C_.sum(1))[int(0.6 * (len(C_) - 1))]); c = [int(min(245, v)) for v in h_ * L_]   # el matiz, de los más limpios (la luz fría lava el color)
        for x in g_["x"]: x[2][x[3]] = list(c)
        t.log(f"madera a juego: {len(set(x[1]['id'] for x in g_['x']))} muebles → {c}")


def pintura_a_juego(t, objs, cuanto=0.75):
    """(26 dic) los muebles pintados de una habitación suelen ser del mismo bote. Cada uno se mide con la luz que le toca (al lado de la ventana, en un rincón, con el reflejo del cielo en la tapa), y un juego de dormitorio gris azulado salía de cinco grises, del casi negro al claro
    → cuántos se han igualado. Solo si son tres o más del mismo tono, ni blancos ni de madera; los de cocina ya van a juego"""
    S, D = [], []
    for o in objs:
        if o["tipo"] not in ("armario", "mueble_bajo", "mesita", "estanteria", "cama") or o.get("bajo_encimera") or o.get("de_cocina") or o.get("isla") or o.get("encastrado"): continue
        b, d = o["caja"], o.get("cama") or {}; k = (d.get("color_armazon") or (d.get("cabecero") or {}).get("color") if (d.get("cabecero") or {}).get("tipo") in ("barrotes", "madera", "rejilla") or d.get("clase") in ("madera", "barrotes") else None) if o["tipo"] == "cama" else None if o.get("madera") else o.get("color_frente") or o.get("color_lados") or o["color"]
        os_ = not k and o["tipo"] != "cama" and max(o.get("color_frente") or o["color"]) < 62      # tan a oscuras, lo de «madera» no se sabe
        if os_: k = o.get("color_frente") or o["color"]
        if not k: continue
        c = np.maximum(np.array(k, float), 4); l = float(c.mean())
        if not (18 if os_ else 26) < l < 150: continue
        q = np.log(c + 8); (D if os_ else S).append(dict(o=o, c=c, l=math.log(l), t=q - q.mean(), w=math.sqrt(max(b["sx"], b["sy"]) * (b["z1"] - b["z0"]) if o["tipo"] != "cama" else 0.8), med=sorted((b["sx"], b["sy"])) + [b["z1"] - b["z0"]]))
    if len(S) < 3: return 0
    gem = lambda a, b: a["o"]["tipo"] == b["o"]["tipo"] and all(abs(x - y) < 0.09 * max(x, y) for x, y in zip(a["med"], b["med"]))      # dos mesillas iguales son del mismo color, aunque una esté a oscuras
    G = max(([b for b in S if np.abs(a["t"] - b["t"]).max() < 0.17 and abs(a["l"] - b["l"]) < 0.62] for a in S), key=lambda g: sum(x["w"] for x in g))
    if len(G) < 3: return 0
    G += [x for x in S + D if not any(x is y for y in G) and any(gem(x, y) for y in G)]
    def media(v, w): i = np.argsort(v); ac = np.cumsum(np.array(w)[i]); return float(np.array(v)[i][int(np.searchsorted(ac, 0.5 * ac[-1]))])
    w = [x["w"] for x in G]; m = np.array([media([math.log(x["c"][k]) for x in G], w) for k in range(3)])
    if max(np.exp(m)) - min(np.exp(m)) > 0.42 * max(np.exp(m)): return 0      # eso es madera sin barnizar o un color vivo: no se toca
    for x in G:
        o = x["o"]; n = np.exp((1 - cuanto) * np.log(x["c"]) + cuanto * m); r = n / x["c"]; f = lambda c: [int(v) for v in np.clip(np.array(c, float) * r, 0, 248)]; cerca = lambda c: np.abs(np.log(np.maximum(np.array(c, float), 4) / x["c"])).max() < 0.75
        if o["tipo"] == "cama":
            d = o["cama"]
            for q in (d, d.get("cabecero") or {}, d.get("piecero_visto") or {}):
                for k in ("color_armazon", "color_cabecero", "color"):
                    if q.get(k) and cerca(q[k]): q[k] = [int(v) for v in n]
            continue
        for k in ("color", "color_frente", "color_lados", "color_tapa"):
            if o.get(k) and cerca(o[k]): o[k] = [int(v) for v in n] if k != "color_tapa" else [int(v) for v in np.exp(0.5 * np.log(np.maximum(np.array(o[k], float), 4)) + 0.5 * np.log(n))] if not cerca(o[k]) else [int(v) for v in n]
        for p in o.get("paneles") or []:
            if p.get("color") and p["tipo"] != "hueco" and cerca(p["color"]): p["color"] = [int(v) for v in n]; p["madera"] = False
        o["madera"] = False
    t.log(f"pintura a juego: {len(G)} muebles ({', '.join(str([int(v) for v in x['c']]) for x in G)}) → {[int(v) for v in np.exp(m)]}"); return len(G)


def aparatos_colgados(t, esc):
    """(24 dic) la caldera, el microondas o la campana los llama «armario»: se mira su frente de cerca y, si lo son, se dibujan con su foto"""
    if not esc.get("encimeras") or not CFG.get("aparato_con_foto", True): return
    for o in esc["objetos"]:
        fr = (o.get("texturas") or {}).get(o.get("frente"))
        if o["tipo"] not in ("armario", "mueble_bajo", "estanteria") or o["caja"]["z0"] < 0.9 or not fr or max(o["caja"]["sx"], o["caja"]["sy"]) > 1.1: continue
        import verificador as ve
        f_ = Image.open(t.ruta("texturas", fr)).convert("RGB"); q_, p_ = ve.elegir([[f_, f_]], {"caldera": "a gas boiler with a control panel", "calentador": "a water heater", "microondas": "a microwave oven", "campana": "a kitchen range hood", "mueble": "a wooden kitchen cabinet door", "mueble2": "a white kitchen cabinet door", "abierto": "open kitchen shelves", "pared": "a plain wall"})
        if q_ in ("caldera", "calentador", "microondas", "campana") and p_ > 0.55: c0 = [int(v) for v in np.median(np.asarray(f_).reshape(-1, 3), 0)]; o.update(tipo="electrodomestico", estilo=q_, foto_aparato=fr, color=c0); o.pop("paneles", None); t.log(f"{o.get('nombre')}: es {q_} ({p_:.2f}), con su foto")


def cocina_a_juego(t, esc):
    """(24 dic) los muebles de una misma cocina llevan el mismo frente: el de abajo está en sombra y con luz de bombilla y salía naranja al lado del de arriba"""
    if not esc.get("encimeras"): return
    O = [o for o in esc["objetos"] if o["tipo"] in ("armario", "mueble_bajo") and (o.get("bajo_encimera") or o.get("isla") or o.get("de_cocina") or o["caja"]["z0"] > 0.9) and o.get("paneles")]; P = [(o, p) for o in O for p in o["paneles"] if p.get("color") and p["tipo"] in ("puerta", "cajon")]
    if len(O) < 2 or len(P) < 3: return
    C = np.array([p["color"] for _, p in P], float); T = C / np.maximum(1, C.sum(1, keepdims=True)); A = np.array([(p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) * max(o["caja"]["sx"], o["caja"]["sy"]) * (o["caja"]["z1"] - o["caja"]["z0"]) for o, p in P]); mad = np.array([es_de_madera(c) for c in C]); quedan = np.ones(len(P), bool)
    ig_ = np.array([[np.abs(T[a] - T[b]).max() < 0.03 and 0.8 < C[a].sum() / max(1.0, C[b].sum()) < 1.25 or es_la_misma_pintura(C[a], C[b], 2.8) for b in range(len(P))] for a in range(len(P))])
    GR_ = []
    for _ in range(2):                                                        # dos grupos como mucho (los de abajo de un color y los de arriba de otro)
        if quedan.sum() < 3: break
        k0 = max(np.where(quedan)[0], key=lambda k: A[ig_[k] & quedan].sum()); ig = ig_[k0] & quedan
        if ig.sum() < 3 or A[ig].sum() < 0.3 * A.sum(): break
        quedan &= ~ig; L = C[ig].mean(1); i = np.argsort(L)[int(0.5 * len(L)):]; h = np.median(T[ig][i], 0); c = [int(v) for v in np.clip(h * 3 * np.percentile(L, 72), 0, 246)]; es_m = A[ig & mad].sum() > 0.3 * A[ig].sum()   # (la luz fría de la ventana lava el tono de la madera)
        if esc.get("cocina_acabado") in ("brillo", "mate"): es_m = False      # (24 dic) lo que dicen las fotos del conjunto manda: un lacado marrón no es nogal
        for k in np.where(ig)[0]: P[k][1]["color"] = list(c); P[k][1]["madera"] = bool(es_m)
        for o in O:
            if any(P[k][0] is o for k in np.where(ig)[0]):
                o["color_frente"] = list(c); o["madera"] = bool(es_m)
                if not o.get("casco"): o["color_lados"] = list(c)
                if o.get("color_tapa") and es_de_madera(o["color_tapa"]): o["color_tapa"] = list(c)
        GR_.append((c, bool(es_m), float(A[ig].sum()))); t.log(f"cocina a juego: {int(ig.sum())} frentes → {c}{' (madera)' if es_m else ''}")
    if not GR_: return
    for o in O:                                                               # los que no casan con ninguno: el mismo frente mal visto (en sombra, tapado…)
        k_ = [k for k in np.where(quedan)[0] if P[k][0] is o]
        if not k_ or A[k_].sum() < 0.5 * sum(A[k] for k in range(len(P)) if P[k][0] is o): continue
        c0 = np.average(C[k_], axis=0, weights=A[k_]); c, es_m, _ = min(GR_, key=lambda z: _parecido(z[0], c0))
        for k in k_: P[k][1]["color"] = list(c); P[k][1]["madera"] = es_m
        o["color_frente"] = list(c); o["madera"] = es_m; o["color_lados"] = list(c) if not o.get("casco") else o.get("color_lados"); t.log(f"  {o.get('nombre')}: se ve de otro color ({[int(v) for v in c0]}), pero es de la misma cocina")
    for o in esc["objetos"]:                                                  # y los que no tienen frente a la vista, igual que los demás
        if o["tipo"] not in ("armario", "mueble_bajo") or not (o.get("bajo_encimera") or o.get("isla") or o.get("de_cocina") or o["caja"]["z0"] > 0.9) or any(p.get("color") for p in o.get("paneles") or [] if p["tipo"] in ("puerta", "cajon")): continue
        for p in o.get("paneles") or []: p["color"] = list(GR_[0][0]); p["madera"] = GR_[0][1]
        o["color"], o["color_frente"], o["madera"] = list(GR_[0][0]), list(GR_[0][0]), GR_[0][1]


def luz_en(ims_, q, m=0.06):
    """claridad (percentil 90) de lo que se ve dentro de un hueco de la pared enderezada, o None"""
    im, v, px = ims_; h = im.shape[0]; z = (slice(max(0, int(h - (q["z1"] - m) * px)), int(h - (q["z0"] + m) * px)), slice(max(0, int((q["u0"] + m) * px)), int((q["u1"] - m) * px))); k = v[z]
    return (float(np.percentile(im[z].astype(float).mean(2)[k], 90)), [int(x) for x in np.percentile(im[z][k], 40, axis=0)]) if k.sum() > 400 else (None, None)


def paneles_oscuros(ims_, ven, de_dia=True):
    """(24 dic) por una ventana entra luz: si en la casa es de día, un rectángulo oscuro por todas partes no es una ventana, es un panel brillante (el de encima de los fuegos). Los marca y los devuelve"""
    F = []
    for q in ven:
        l_, c = luz_en(ims_, q)
        if l_ is None or not de_dia or q["voto"] >= 0.5 or l_ > 150 or q.get("visto"): continue      # (visto: ya se ha mirado en las fotos que es una ventana, de noche)
        q["_panel"] = True; F.append(dict(u0=float(q["u0"]), u1=float(q["u1"]), z0=float(q["z0"]), z1=float(q["z1"]), color=c))
    return F


def corrimiento(grande, px, pared, vista, p0, q, m, k, minimo=0.5, p=110):
    """(25 dic) cuánto está corrido un recorte nítido (sale de otra foto que la pared enderezada: si la pared se midió unos centímetros más acá o más allá, cae en otro sitio). grande: el trozo q con m + k metros de margen; pared: la pared enderezada, a p0 puntos por metro
    → (du, dz, parecido) en metros, o None si no se puede decir"""
    import cv2
    h0, w0 = pared.shape[:2]; u0, u1, z0, z1 = max(0.0, q["u0"] - m), min(w0 / p0, q["u1"] + m), max(0.0, q["z0"] - m), min(h0 / p0, q["z1"] + m); r = slice(int(round(h0 - z1 * p0)), int(round(h0 - z0 * p0))), slice(int(round(u0 * p0)), int(round(u1 * p0))); T, V = pared[r], vista[r]
    if min(T.shape[:2]) < 0.12 * p0 or V.mean() < 0.6: return None
    e = lambda I, f: cv2.GaussianBlur(cv2.resize(np.ascontiguousarray(I), None, fx=f, fy=f, interpolation=cv2.INTER_AREA), (0, 0), 1.0).astype(np.float32); T, B = e(T, p / p0), e(grande, p / px)
    if k <= 0:                                                                # sin margen de más: solo cuánto se parece tal como está
        y0, x0 = int(round((q["z1"] + m - z1) * p)), int(round((u0 - (q["u0"] - m)) * p)); B = B[y0:y0 + T.shape[0], x0:x0 + T.shape[1]]; T = T[:B.shape[0], :B.shape[1]]; return (0.0, 0.0, float(cv2.matchTemplate(B, T, cv2.TM_CCOEFF_NORMED)[0, 0])) if min(B.shape[:2]) > 8 else None
    if B.shape[0] <= T.shape[0] or B.shape[1] <= T.shape[1]: return None
    R = cv2.matchTemplate(B, T, cv2.TM_CCOEFF_NORMED); cy, cx = (q["z1"] + m + k - z1) * p, (u0 - (q["u0"] - m - k)) * p; yy, xx = np.mgrid[:R.shape[0], :R.shape[1]]; d = np.hypot(yy - cy, xx - cx); S = R - 0.12 * d / (k * p); S[d > 1.15 * k * p] = -9; y, x = np.unravel_index(int(S.argmax()), S.shape); v0 = float(R[min(R.shape[0] - 1, int(round(cy))), min(R.shape[1] - 1, int(round(cx)))])
    if R[y, x] < minimo or R[y, x] - v0 < 0.05 or d[y, x] < 0.012 * p: return 0.0, 0.0, v0
    return float(x - cx) / p, -float(y - cy) / p, float(R[y, x])


def color_de_cerco(im, v, px, q, fuera=True):
    """(24 dic) de qué color es el cerco de una puerta o de una ventana: la tira de 5 cm que la rodea (a los dos lados y arriba) → [r, g, b] o None si no se ve claro. Blanco roto si es claro: la foto lo coge en sombra"""
    from alfombras import _lab
    h, w = im.shape[:2]; T = []; a, b = (0.055, 0.012) if fuera else (-0.012, -0.05)
    for x0, x1, z0, z1 in ((q["u0"] - a, q["u0"] - b, q["z0"] + 0.3, q["z1"] - 0.1), (q["u1"] + b, q["u1"] + a, q["z0"] + 0.3, q["z1"] - 0.1), (q["u0"] + 0.05, q["u1"] - 0.05, q["z1"] + b, q["z1"] + a)):
        r = slice(max(0, int(h - z1 * px)), max(0, int(h - z0 * px))), slice(max(0, int(min(x0, x1) * px)), max(0, int(max(x0, x1) * px)))
        z, m = im[r], v[r]
        if m.size > 60 and m.mean() > 0.6: c = np.median(z[m], 0); T.append((c, float(np.median(np.abs(z[m] - c).max(1)))))
    T = [c for c, d in T if d < 26]
    if len(T) < 2: return None
    L = [_lab(c[None, None])[0, 0] for c in T]; P = [(float(np.abs(L[i] - L[j]).max()), i, j) for i in range(len(T)) for j in range(i)]; d, i, j = min(P)
    if d > 14: return None
    c = (T[i] + T[j]) / 2
    if not fuera and c.max() - c.min() < 0.3 * c.max():                       # (25 dic) a contraluz, el marco blanco de una ventana sale gris: igual que la pared de al lado
        A = [z[m] for x0, x1 in ((q["u0"] - 0.22, q["u0"] - 0.09), (q["u1"] + 0.09, q["u1"] + 0.22)) for r in [(slice(max(0, int(h - q["z1"] * px)), max(0, int(h - (q["z0"] + 0.1) * px))), slice(max(0, int(x0 * px)), max(0, int(x1 * px))))] for z, m in [(im[r], v[r])] if m.size > 60 and m.mean() > 0.5]
        if A and c.mean() > 0.68 * float(np.median(np.concatenate(A), 0).mean()): return [238, 237, 233]
    return [238, 237, 233] if c.min() > 128 and c.max() - c.min() < 0.3 * c.max() else [int(x) for x in c]


def tope_de_galeria(q, im, v, px):
    """el recuadro coge a veces la pared de encima: la galería acaba donde cambia el color"""
    from alfombras import _lab
    h = im.shape[0]; c0, c1 = int((q["u0"] + 0.15 * (q["u1"] - q["u0"])) * px), int((q["u1"] - 0.15 * (q["u1"] - q["u0"])) * px); r1, r0 = int(h - q["z0"] * px), max(0, int(h - q["z1"] * px)); L = _lab(im[r0:r1, c0:c1]); M = v[r0:r1, c0:c1]
    if min(L.shape[:2]) < 8: return q
    F = np.array([np.median(a[m], 0) if m.sum() > 5 else [np.nan] * 3 for a, m in zip(L, M)])[::-1]; n = max(4, int(0.16 * px)); b = np.nanmedian(F[int(0.03 * px):n], 0)                  # de abajo arriba
    d = np.abs(F - b) @ [0.7, 1.0, 1.0]; fin = len(d)
    for i in range(n, len(d) - 3):
        if np.nanmedian(d[i:i + max(3, int(0.03 * px))]) > 15: fin = i; break
    return dict(q, z1=float(q["z0"] + max(0.15, fin / px)))


def galeria_de_cortinas(t, esc, N, GA, ims):
    """(24 dic) la galería sigue por las paredes de al lado (un mirador) mientras haya cortinas suyas pegadas a la esquina"""
    W = esc["paredes"]; H = esc["medidas"]["alto"]; n = len(W); K = {w["nombre"]: k for k, w in enumerate(W)}; tramo = {}
    for w in W:
        a, b = np.array(w["a"], float), np.array(w["b"], float); L = float(np.hypot(*(b - a))); eu = (b - a) / L; nor = np.array([eu[1], -eu[0]]); T = []
        for o in N:
            p = np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a
            if abs(float(p @ nor) - 0.09) < 0.02 and abs(math.remainder(o["caja"]["yaw"] - math.atan2(eu[1], eu[0]), 2 * math.pi)) < 0.05 and -0.1 < p @ eu < L + 0.1: T.append((float(p @ eu) - o["caja"]["sx"] / 2, float(p @ eu) + o["caja"]["sx"] / 2, o))
        tramo[w["nombre"]] = (L, T)
    q = max(GA.values(), key=lambda q: q["voto"]); nom = next(k for k, v in GA.items() if v is q); im, v, px = ims[nom]; h_ = im.shape[0]; z = (slice(max(0, int(h_ - q["z1"] * px)), int(h_ - q["z0"] * px)), slice(int(max(0, q["u0"]) * px), int(q["u1"] * px))); m = v[z]
    if m.sum() < 50: return
    c_ = [int(x) for x in np.percentile(im[z][m], 65, axis=0)]; z0, z1 = float(q["z0"]), float(min(H - 0.01, max(q["z1"], q["z0"] + 0.22))); L, T = tramo[nom]; hechas = {nom: [0.0 if q["u0"] < 0.35 or T and min(x[0] for x in T) < 0.35 else max(0.0, q["u0"] - 0.05), L if q["u1"] > L - 0.45 or T and max(x[1] for x in T) > L - 0.35 else min(L, q["u1"] + 0.05)]}; suyas = [x[2] for x in T]
    for paso in (1, -1):
        k = K[nom]; ok = hechas[nom][1] >= L - 0.01 if paso == 1 else hechas[nom][0] <= 0.01
        while ok:
            k = (k + paso) % n; w = W[k]["nombre"]; Lk, Tk = tramo[w]
            if w in hechas: break
            toca = [x for x in Tk if (x[0] < 0.4 if paso == 1 else x[1] > Lk - 0.4)]
            if not toca: break
            todo = Lk < 1.0 or any((x[1] > Lk - 0.25 if paso == 1 else x[0] < 0.25) for x in Tk); f_ = max(x[1] for x in toca) + 0.04 if paso == 1 else min(x[0] for x in toca) - 0.04; hechas[w] = [0.0, Lk] if todo else ([0.0, float(min(Lk, f_))] if paso == 1 else [float(max(0.0, f_)), Lk]); suyas += [x[2] for x in (Tk if todo else toca)]; ok = todo and Lk < 1.0
    for w in W:
        if w["nombre"] in hechas and hechas[w["nombre"]][1] - hechas[w["nombre"]][0] > 0.12: w["galerias"] = [dict(u0=float(hechas[w["nombre"]][0]), u1=float(hechas[w["nombre"]][1]), z0=z0, z1=z1, color=c_)]
    for o in suyas: o["con_galeria"] = True; o["caja"]["z1"] = float(max(o["caja"]["z1"], z0 + 0.06))
    t.log(f"galería de las cortinas: {len(hechas)} pared(es), {z0:.2f}-{z1:.2f} m, color {c_}")


TELA = {"cortina": ["a fabric curtain hanging next to a window", "a curtain with folds"], "marco": ["a white window frame", "a window recess in a thick wall", "the side reveal of a window lit by daylight"], "cristal": ["a window pane with a view outside"], "pared": ["a plain wall"]}


def es_cortina(im, q, px, cams=None, caja=None, X=None):
    """(24 dic) el derrame de una ventana (la pared gruesa que la rodea, con la luz azulada del día) se tomaba por una cortina turquesa: se mira de frente y, si no lo parece, también en las fotos (7 cortinas y un derrame: 0,59-0,99 y 0,01)"""
    import plantas, verificador
    h, w = im.shape[:2]; z = im[max(0, int(h - q["z1"] * px)):int(h - q["z0"] * px), max(0, int((q["u0"] - 0.25) * px)):min(w, int((q["u1"] + 0.25) * px))]
    if min(z.shape[:2]) < 16: return 1.0
    M = verificador._siglip(); v = plantas._notas(M, [Image.fromarray(np.ascontiguousarray(z))], TELA)["cortina"]
    if v < 0.35 and caja is not None and X is not None:
        F = [f[1] for f in verificador.recortes(cams, dict(caja=caja), X, n=3, sin_puntos=True)]; v = max(v, plantas._notas(M, F, TELA)["cortina"]) if F else v
    return v


def aclarar(t, f, up_):
    """(25 dic) una foto que se dibuja tal cual (lo que se ve por los cristales de una puerta, la tela de una cortina) sube o baja con el blanco de la casa, como todos los colores"""
    r = t.ruta("texturas", f); A = np.asarray(Image.open(r).convert("RGB")).astype(np.float32); m = np.maximum(1.0, A.reshape(-1, 3).mean(0)); k = np.array(up_([float(v) for v in m]), np.float32) / m; z = Image.fromarray(np.clip(A * k, 0, 250).astype(np.uint8)); z.save(r, **({} if r.endswith("png") else dict(quality=93)))


def hojas_de_cortina(t, w, C, vista, AR):
    """(26 dic) cada recuadro que coge las dos hojas de una cortina abierta, en dos. AR: se apuntan las que siguen por encima de la ventana [(pared, recuadro, altura)]"""
    import cortinas
    im, v, px = vista; R = []
    for q in C:
        try: g_ = cortinas.abierta(im, v, px, q, w.get("ventanas"))
        except Exception as e_: g_ = None; t.log(f"cortina abierta: {type(e_).__name__} {e_}")
        if not g_: R.append(q); continue
        R += [dict(q, u0=a_, u1=b_, _de=id(q)) for a_, b_ in g_["hojas"]]; t.log(f"cortina de {q['u1'] - q['u0']:.2f} m en {w['nombre']}: abierta, dos hojas de " + " y ".join(f"{b_ - a_:.2f}" for a_, b_ in g_["hojas"]) + f" m; en medio se ve hasta {g_['z']:.2f} m (más claro × {math.exp(g_['claro']):.1f})")
        if q["z1"] - g_["z"] > 0.22: AR.append((w, q, g_["z"], g_["hojas"]))
    return R


def tela_de_arriba(t, w, q, z, vista, color, H, hojas=(), tela=None):
    """la tela que hay encima de la ventana, entre las dos hojas: la galería es la franja de arriba, de lado a lado; lo que queda debajo, un estor de la misma tela"""
    im, v, px = vista; h = im.shape[0]; z0, z1 = z - 0.10, min(H, q["z1"] + 0.12); x0, x1 = max(0, int((q["u0"] - 0.12) * px)), min(im.shape[1], int((q["u1"] + 0.12) * px)); c = np.ascontiguousarray(im[max(0, int(h - z1 * px)):int(h - z0 * px), x0:x1])
    if min(c.shape[:2]) < 30: return
    G = None
    for et, s, a, b, d, e in cajas_en_frente(Image.fromarray(c), ("window valance.", "pelmet. window cornice.", "roman blind. window valance.")):
        k0, k1 = z0 + d * (z1 - z0), z0 + e * (z1 - z0)
        if "blind" in et or s < 0.33 or (b - a) * (x1 - x0) / px < 0.78 * (q["u1"] - q["u0"]) or not 0.12 < k1 - k0 < min(0.65, 0.75 * (q["z1"] - z)) or k1 < q["z1"] - 0.18: continue
        if G is None or s > G[0]: G = (s, x0 / px + a * (x1 - x0) / px, x0 / px + b * (x1 - x0) / px, k0, k1)
    if G is None and len(hojas) == 2:                                         # (26 dic) por dónde dejan de verse los pliegues
        import cortinas
        g_ = cortinas.galeria(im, v, px, q, hojas); G = (1.0, q["u0"] - 0.03, q["u1"] + 0.03, *g_) if g_ else None
    co = [int(x) for x in color] if color else [int(x) for x in np.median(c.reshape(-1, 3), 0)]; to = q["z1"]
    def suya(nom, a, b, d, e, x0):                                            # el trozo de tela tal como está ahí, sin pliegues: mejor que el de la hoja
        if not tela: return None
        r = (slice(max(0, int(h - e * px)), int(h - d * px)), slice(max(0, int(a * px)), int(b * px))); z_, v_ = im[r].astype(np.float32), v[r]
        if min(z_.shape[:2]) < 24 or v_.mean() < 0.75: return tela
        l_ = z_.mean(2); z_ = np.clip(z_ * np.clip(np.array(co, np.float32) / np.maximum(np.median(z_[v_], 0), 5), 0.4, 3.0), 0, 248); z_[l_ > 3.0 * np.median(l_[v_]) + 12] = np.array(co, np.float32); f = f"{w['nombre']}_{nom}.jpg"; os.makedirs(t.ruta("texturas"), exist_ok=True); k_ = max(1.0, 300 / min(z_.shape[:2])); Image.fromarray(z_.astype(np.uint8)).resize((int(z_.shape[1] * k_), int(z_.shape[0] * k_)), Image.LANCZOS).save(t.ruta("texturas", f), quality=93); return dict(img=f, ancho=round(b - a, 3), alto=round(e - d, 3), x0=x0)
    if G and not w.get("galerias"):
        te_ = suya("galeria", q["u0"] + 0.02, q["u1"] - 0.02, G[3] + 0.02, G[4] - 0.03, 0.0); w["galerias"] = [dict(u0=round(max(0.0, G[1]), 3), u1=round(G[2], 3), z0=round(G[3], 3), z1=round(min(H - 0.01, G[4]), 3), color=co, **(dict(tela=te_) if te_ else {}))]; to = G[3]
    if to - z > 0.20:
        for n_, k in enumerate(w.get("ventanas") or []):
            if min(k["u1"], q["u1"]) - max(k["u0"], q["u0"]) > 0.6 * (k["u1"] - k["u0"]):
                a_, b_ = (hojas[0][1] + 0.03, hojas[1][0] - 0.03) if len(hojas) == 2 else (k["u0"] + 0.05, k["u1"] - 0.05); te_ = suya(f"estor{n_}", a_, b_, z + 0.10, to - 0.04, a_)
                k["_estor_visto"] = dict(clase="romano", u0=round(k["u0"], 3), u1=round(k["u1"], 3), z0=round(z, 3), z1=round(min(H, to + 0.04), 3), color=co, capas=int(np.clip(round((z - k["z0"]) / 0.25) + 1, 2, 4)), nota=1.0, voto=1.0, **(dict(tela=te_) if te_ else {}))
    t.log(f"  encima de esa ventana sigue la tela, de {z:.2f} a {q['z1']:.2f} m: " + (f"galería de {G[3]:.2f} a {G[4]:.2f} ({G[0]:.2f})" if G else "sin galería") + (f" y un estor hasta {z:.2f}" if to - z > 0.20 else ""))


def cortinas_vistas(t, esc, det, ims, cams=None, X=None):
    """(24 dic) cada cortina, donde se ve en la pared enderezada, con su ancho, su alto y su color. → True si se ha encontrado alguna"""
    H = esc["medidas"]["alto"]; N = []; GA = {}; AR = []; SU_ = {}
    if CFG.get("cortina_en_su_pared", True):
        import cortinas
        SU_ = cortinas.en_su_pared(esc["paredes"], H)
    for w in esc["paredes"]:
        a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"]) - a))); eu = (np.array(w["b"], float) - a) / L; nor = np.array([eu[1], -eu[0]]); C = []
        for q in sorted((det.get(w["nombre"]) or {}).get("cortina", []) + SU_.get(w["nombre"], []), key=lambda q: -q["voto"]):
            an, al = q["u1"] - q["u0"], q["z1"] - q["z0"]
            if 0.15 < al < max(0.6, 0.23 * H) and an > 1.3 * al and q["z0"] > 1.6 and q["voto"] >= 0.29 and q["lleno"] > 0.6 and w["nombre"] not in GA: GA[w["nombre"]] = tope_de_galeria(q, *ims[w["nombre"]])   # ancha, baja y arriba: es la galería que tapa el riel
            if q["voto"] < 0.3 or not 0.12 < an < 2.6 or al < 1.0 or an > 1.6 * al or q["z1"] < 1.7 or q["lleno"] < 0.5: continue
            if any(min(q["u1"], z["u1"]) - max(q["u0"], z["u0"]) > 0.4 * min(an, z["u1"] - z["u0"]) for z in C): continue
            C.append(q)
        if CFG.get("cortina_abierta", True) and C: C = hojas_de_cortina(t, w, C, ims[w["nombre"]], AR)
        for q in C:
            im, v, px = ims[w["nombre"]]; h_ = im.shape[0]; z = (slice(max(0, int(h_ - q["z1"] * px)), int(h_ - q["z0"] * px)), slice(max(0, int(q["u0"] * px)), int(q["u1"] * px))); m = v[z]; c_ = [int(x) for x in np.percentile(im[z][m], 72, axis=0)] if m.sum() > 50 else [200, 196, 188]; u = (q["u0"] + q["u1"]) / 2; p = a + eu * u + nor * 0.09   # (la mitad de la tela está en la sombra de sus pliegues)
            ca_ = dict(cx=float(p[0]), cy=float(p[1]), sx=float(q["u1"] - q["u0"]), sy=0.10, yaw=float(math.atan2(eu[1], eu[0])), z0=0.02 if q["z0"] < 0.45 else float(q["z0"]), z1=float(min(H - 0.05, q["z1"])))
            if cams is not None and CFG.get("cortina_mirada", True):
                try: v_ = es_cortina(im, q, px, cams, ca_, X)
                except Exception as e_: v_ = 1.0; t.log(f"cortina: {e_}")
                if v_ < 0.35: t.log(f"cortina de {q['u1'] - q['u0']:.2f} m en {w['nombre']}: de cerca no lo es ({v_:.2f})"); continue
            r_ = None
            if cams is not None and CFG.get("cortina_tela", True):
                try:
                    import cortinas
                    f_, _ = g.textura_nitida(cams, np.array([*(a + eu * q["u0"] + nor * 0.09), ca_["z0"]]), np.array([*eu, 0.0]), np.array([0.0, 0.0, 1.0]), ca_["sx"], ca_["z1"] - ca_["z0"], normal=np.array([*nor, 0.0]), px_m=260); r_ = cortinas.mirar(f_, g.ULTIMA_MASCARA.copy(), 260)
                    if r_ and r_["clase"] in ("lisa", "rayas", "estampada") and CFG.get("cortina_contraluz", True):
                        c0_ = list(r_["color"]); k_ = cortinas.a_contraluz(f_, r_, c_)
                        if k_ > 1 or c0_ != r_["color"]: t.log(f"  a contraluz: {c0_} → {r_['color']} (× {k_:.2f})")
                except Exception as e_: t.log(f"tela de la cortina: {e_}")
            if r_:
                t.log(f"cortina de {q['u1'] - q['u0']:.2f} m en {w['nombre']}: {r_['clase']} {r_['notas']}, color {c_} → {r_['color']}")
                if r_["clase"] in ("persiana", "otro") and q.get("pareja"): r_ = None      # (30 dic) la otra, tapada a medias por una planta: es cortina, y su tela, la de su hermana
                elif r_["clase"] in ("persiana", "otro"): continue              # un estor o la pared de al lado de la ventana
                if r_: c_ = r_["color"]
                if r_ and any(q is z for z in SU_.get(w["nombre"], [])) and (r_.get("recogida") or {}).get("z", 1) < 0.4: r_.pop("recogida")      # lo estrecho de abajo es el mueble que la tapa
            N.append(dict(tipo="cortina", nombre="cortina", confianza=round(q["voto"], 2), detecciones=1, puntos=0, color=c_, opaca=max(c_) - min(c_) > 34 or min(c_) < 178, texturas={}, desde_fotos=True, detras=1, caja=ca_, _tela=r_, _de=q.get("_de"), **({"recogida": r_["recogida"]} if r_ and r_.get("recogida") else {})))
    if not N: return False
    if min(o["caja"]["z0"] for o in N) < 0.1:                                 # si una llega al suelo, las demás también (a esas las tapa un mueble por abajo)
        for o in N: o["caja"]["z0"] = 0.02 if o["caja"]["z0"] < 1.0 else o["caja"]["z0"]
    if CFG.get("cortina_en_escalon", True) and len(N) > 1:                    # (25 dic) la que cae delante del escalón de un mirador
        try:
            import cortinas
            for o in [o for o in cortinas.unir_en_escalon(N) if any(o is q for q in N)]:
                b_ = o["caja"]; eu_ = np.array([math.cos(b_["yaw"]), math.sin(b_["yaw"]), 0.0]); r_ = None
                if cams is not None: f_, _ = g.textura_nitida(cams, np.array([b_["cx"], b_["cy"], b_["z0"]]) - eu_ * b_["sx"] / 2, eu_, np.array([0.0, 0.0, 1.0]), b_["sx"], b_["z1"] - b_["z0"], normal=np.array([eu_[1], -eu_[0], 0.0]), px_m=260); r_ = cortinas.mirar(f_, g.ULTIMA_MASCARA.copy(), 260)
                if r_ and r_["clase"] in ("lisa", "rayas", "estampada"): o["_tela"] = r_; o.update({"recogida": r_["recogida"]} if r_.get("recogida") else {})
                o.pop("_junta", None); t.log(f"cortina delante de un escalón de la pared: dos trozos que son una, de {b_['sx']:.2f} m" + (f", recogida a {r_['recogida']['z']:.2f} m" if r_ and r_.get("recogida") else ""))
        except Exception as e_: t.log(f"cortina en escalón: {type(e_).__name__} {e_}")
    if GA: galeria_de_cortinas(t, esc, N, GA, ims)
    if CFG.get("cortina_no_pared", True) and len(N) > 1:
        try:
            import cortinas
            def de_al_lado(o):
                def d_(w): a_, b_ = np.array(w["a"], float), np.array(w["b"], float); e_ = b_ - a_; p_ = np.array([o["caja"]["cx"], o["caja"]["cy"]]); return float(np.hypot(*(a_ + e_ * np.clip((p_ - a_) @ e_ / max(1e-9, e_ @ e_), 0, 1) - p_)))
                L_ = [w for w in esc["paredes"] if w.get("_visto") or w.get("_crudo") or w.get("color_liso")]; return [w.get("_visto") or w.get("_crudo") or w["color_liso"] for w in L_ if d_(w) < 0.4]
            cortinas.es_la_pared(t, N, de_al_lado)
        except Exception as e_: t.log(f"cortina o pared: {type(e_).__name__} {e_}")
    C_ = np.array([o["color"] for o in N], float); A_ = np.array([o["caja"]["sx"] * (o["caja"]["z1"] - o["caja"]["z0"]) for o in N]); X_ = np.log(np.maximum(C_, 8)); X_ = X_ - X_.mean(1, keepdims=True); m_ = np.median(X_, 0)
    if CFG.get("cortina_que_se_ve", True) and len(N) == 2 and np.abs(X_[0] - X_[1]).max() > 0.28:      # (29 dic) una granate y otra que casi era la pared (0,45 de «otra cosa») hacían la media: dos cortinas rosas
        import cortinas
        k_ = cortinas.la_buena(*[o.get("_tela") for o in N])
        if k_ is not None: t.log(f"cortinas: son la misma tela y una se ve mucho mejor: {N[1 - k_]['color']} → {N[k_]['color']}"); N[1 - k_]["color"] = list(N[k_]["color"]); N[1 - k_]["opaca"] = N[k_]["opaca"]; C_[1 - k_] = C_[k_]; X_[1 - k_] = X_[k_]; m_ = X_[k_]
    ig = np.abs(X_ - m_).max(1) < 0.28                                        # (24 dic) las de una habitación son de la misma tela: unas tienen la luz detrás y otras delante
    if ig.sum() > 1:
        L_ = C_.mean(1)[ig]; i_ = np.argsort(L_); ac = np.cumsum(A_[ig][i_]); l_ = L_[i_][int(np.searchsorted(ac, 0.6 * ac[-1]))]; h_ = np.exp(np.average(X_[ig], axis=0, weights=A_[ig])); c_ = [int(v) for v in np.clip(h_ / h_.mean() * l_, 0, 246)]
        for o, k in zip(N, ig):
            if k: o["color"] = list(c_); o["opaca"] = max(c_) - min(c_) > 34 or min(c_) < 178
        for w in esc["paredes"]:                                              # la galería va forrada de la misma tela, si es del mismo tono
            for q in w.get("galerias", []):
                x_ = np.log(np.maximum(np.array(q["color"], float), 8)); x_ = x_ - x_.mean()
                if np.abs(x_ - (np.log(np.maximum(np.array(c_, float), 8)) - np.log(np.maximum(np.array(c_, float), 8)).mean())).max() < 0.28: q["color"] = [int(v) for v in np.clip(np.array(c_, float) / np.mean(c_) * max(np.mean(q["color"]), 0.8 * np.mean(c_)), 0, 246)]
    if any(o.get("_tela") for o in N):
        import cortinas
        cortinas.misma_tela(t, N)
        if CFG.get("visillo_se_ve", True): cortinas.visillos(t, N)
    for w, q, z_, h_ in AR:                                                       # (26 dic) por encima de lo que se ve entre las dos hojas sigue la misma tela: un estor, una galería o los dos
        try:
            su_ = next((o for o in N if o.get("_de") == id(q) and (o.get("texturas") or {}).get("tela_cortina") and o.get("tela_m")), None); te_ = dict(img=su_["texturas"]["tela_cortina"], ancho=su_["tela_m"][1], alto=su_["tela_m"][3]) if su_ else None      # con el mismo dibujo que las hojas
            tela_de_arriba(t, w, q, z_, ims[w["nombre"]], next((o["color"] for o in N if o.get("_de") == id(q)), None), H, h_, te_)
            for o in N:                                                       # con galería, el riel no se ve y la tela sube por detrás de ella
                if o.get("_de") == id(q) and any(g_["z0"] < o["caja"]["z1"] for g_ in w.get("galerias") or []): o["con_galeria"] = True
        except Exception as e_: t.log(f"tela de encima de la ventana: {type(e_).__name__} {e_}")
    for o in N: o.pop("_de", None)
    for o in N: o.pop("_tela", None)
    sig = max([o["id"] for o in esc["objetos"]] + [-1]) + 1; quit_ = sum(o["tipo"] == "cortina" for o in esc["objetos"]); esc["objetos"][:] = [o for o in esc["objetos"] if o["tipo"] != "cortina"]
    for k, o in enumerate(N): o["id"] = sig + k; o["nombre"] += f" {k + 1}" if len(N) > 1 else ""
    esc["objetos"] += N; t.log(f"cortinas vistas en su pared: {len(N)} (antes {quit_}): " + ", ".join(f"{o['caja']['sx']:.2f} m" for o in N)); return True


def cortinas_en_su_ventana(t, esc):
    """una cortina va en una ventana. Las que hay cerca de una se centran en ella; las que se «ampliaron» por una pared clara sin ventana se quitan"""
    V = []
    for w in esc["paredes"]:
        a = np.array(w["a"], float); L = np.linalg.norm(np.array(w["b"]) - a); eu = (np.array(w["b"]) - a) / L
        V += [(a, eu, np.array([eu[1], -eu[0]]), L, v) for v in w.get("ventanas", [])]
    if not V: return
    H = esc["medidas"]["alto"]; quedan = []; puestas = {}
    for o in esc["objetos"]:
        if o["tipo"] != "cortina": quedan.append(o); continue
        b = o["caja"]; p = np.array([b["cx"], b["cy"]]); r = max(b["sx"], b["sy"]) / 2; mejor = None
        for i, (a, eu, nor, L, v) in enumerate(V):
            u, d = (p - a) @ eu, (p - a) @ nor; h = max(0, v["u0"] - u, u - v["u1"]) + max(0, d - 0.5)
            if h < 0.3 + min(r, 0.7) and (mejor is None or h < mejor[0]): mejor = (h, i, u)
        if mejor is None:
            if o.get("texturas", {}).get("tela") or r > 0.5: t.log(f"{o.get('nombre')}: sin ventana cerca, quitada"); continue
            quedan.append(o); continue
        puestas.setdefault(mejor[1], []).append(o)
    for i, os_ in puestas.items():                                            # una a cada lado de la ventana, recogidas, sin taparla
        if V[i][4].get("estor"): t.log(f"{os_[0].get('nombre')}: lo que se veía en esa ventana es un estor; fuera"); continue      # (25 dic) el detector llama «cortina» a un estor, y salían dos hasta el suelo que no existen
        a, eu, nor, L, v = V[i]; col = max(os_, key=lambda o: max(o["color"]) - min(o["color"])); an = float(np.clip((v["u1"] - v["u0"]) * 0.22, 0.22, 0.5)); sig = max([o["id"] for o in esc["objetos"]]) + 1
        for k, u in enumerate((v["u0"] - 0.02, v["u1"] + 0.02)):
            u = float(np.clip(u, an / 2 + 0.02, L - an / 2 - 0.02)); c = a + eu * u + nor * 0.09; o = os_[k] if k < len(os_) else json.loads(json.dumps({q_: x_ for q_, x_ in os_[0].items() if q_ != "_gan"}))
            if k >= len(os_): o["id"] = sig + 10 * i; o["nombre"] = os_[0].get("nombre", "cortina") + " (pareja)"
            o["color"] = tono(col["color"], 0.6) if sum(col["color"]) < 3 * 130 and col["color"][0] >= col["color"][1] >= col["color"][2] and max(col["color"]) - min(col["color"]) < 0.42 * max(col["color"]) else col["color"]; o.setdefault("texturas", {}).pop("tela", None); o["opaca"] = max(col["color"]) - min(col["color"]) > 30 or sum(col["color"]) / 3 < 150
            o["caja"] = dict(cx=float(c[0]), cy=float(c[1]), sx=an, sy=0.10, yaw=float(math.atan2(eu[1], eu[0])), z0=0.02 if v["z0"] < 1.2 else max(0.02, v["z0"] - 0.15), z1=float(min(H - 0.08, v["z1"] + 0.12))); quedan.append(o)
    esc["objetos"][:] = quedan


# ------------------------------------------------------------------ todo junto
def chimenea_es_radiador(q, tapa):
    """(25 dic) un acumulador eléctrico de metro y medio, con su salida de aire oscura arriba, también parece un hogar: si el recuadro es el del radiador (igual de alto y casi igual de ancho), no hay chimenea. tapa: lo que hay delante de la pared, (u0, u1, z0, z1, …, tipo), con cinco centímetros de margen"""
    for z in tapa:
        if z[5] != "radiador": continue
        s = min(q["u1"], z[1]) - max(q["u0"], z[0]); an = min(q["u1"] - q["u0"], z[1] - z[0])
        if s > 0.75 * an and abs(q["z1"] - (z[3] - 0.05)) < 0.15 and (q["u1"] - q["u0"]) < 1.5 * (z[1] - z[0]): return True
    return False


@a_salvo.pasos
def ejecutar(t, esc, cams, crudo):
    """modifica esc (lo llama etapa_escena antes de guardar)"""
    med = esc["medidas"]; B, H = med["caja"], med["alto"]; objs = esc["objetos"]; nube = np.load(t.ruta("nube.npz")); X, N, C = nube["xyz"], nube["n"], nube["rgb"]
    try: IX = np.load(t.ruta("objetos_idx.npz"))
    except Exception: IX = None
    if CFG.get("igualar_fotos", True):
        try:
            from scipy.spatial import cKDTree
            Pg, Cg = g.igualar_fotos(cams, X); A_ = cKDTree(Pg); G_ = np.array([c.gan for c in cams]); t.log(f"fotos igualadas: exposición entre {G_.mean(1).min():.2f} y {G_.mean(1).max():.2f}")
            for o in objs:                                                    # los colores sacados de la nube, a la misma exposición
                if IX is None or str(o["id"]) not in IX.files: continue
                I_ = IX[str(o["id"])]; I_ = I_[:: max(1, len(I_) // 400)]; d, k = A_.query(X[I_], distance_upper_bound=0.06); ok = np.isfinite(d)
                if ok.sum() < 15: continue
                f = np.full(3, float(np.clip(np.median(Cg[k[ok]].mean(1)) / max(8.0, float(np.median(C[I_][ok].astype(float).mean(1)))), 0.7, 1.7)))   # solo brillo: por canales, con pocos puntos, teñía
                for q in ("color", "color_tablero", "color_patas", "color_huella", "color_lados", "color_tapa"):
                    if o.get(q): o[q] = [int(min(255, v * w)) for v, w in zip(o[q], f)]
                if o.get("colores"): o["colores"] = [[int(min(255, v * w)) for v, w in zip(c, f)] for c in o["colores"]]
                o["_gan"] = f
        except Exception as e_: t.log(f"igualar fotos: {e_}")
    if CFG.get("radiador_repetido", True) and any(o["tipo"] == "radiador" for o in objs):      # (25 dic) el mueble bajo que es el propio radiador
        try:
            import radiadores
            radiadores.repetidos(t, objs, X, esc["paredes"])
        except Exception as e_: t.log(f"radiador repetido: {type(e_).__name__} {e_}")
    if CFG.get("hojas_de_paso", True):                                       # (26 dic) la hoja de cada puerta abierta, en el canto de su paso: la nube la mide y el detector casi nunca la marca
        try:
            import hojas
            hojas.poner(t, esc, cams, X.astype(float), N.astype(float))
        except Exception as e_: t.log(f"hojas de los pasos: {type(e_).__name__} {e_}")
    if CFG.get("vigas", True) and esc.get("techo_inclinado"):                 # (30 dic) una viga grande de madera pasaba por un techo inclinado (10°, 14 % de la planta), y con eso ni se buscaban las vigas
        try:
            import vigas
            if vigas.no_es_inclinado(esc["techo_inclinado"], lambda: vigas.hay(cams, esc["medidas"]["caja"], float(esc["medidas"]["alto"]))): t.log("el techo inclinado eran las vigas: es plano"); esc.pop("techo_inclinado")
        except Exception as e_: t.log(f"vigas o techo inclinado: {type(e_).__name__} {e_}")
    if CFG.get("techos_bajos", True) and not esc.get("techo_inclinado"):                                         # (25 dic) el dintel, la viga y el falso techo de la cocina
        try: techos_bajos.poner(t, esc, X.astype(float), N.astype(float), C)
        except Exception as e_: t.log(f"techos bajos: {e_}")
        if CFG.get("vigas", True):                                            # (30 dic)
            try:
                import vigas
                vigas.poner(t, esc, cams, X.astype(float), N.astype(float))
            except Exception as e_: t.log(f"vigas: {type(e_).__name__} {e_}")
    if CFG.get("huecos", True):                                               # (1 ene, Pol) el agujero del techo, el de la escalera y su barandilla de cristal
        try:
            import huecos
            huecos.poner(t, esc, X.astype(float), N.astype(float), cams)
        except Exception as e_: t.log(f"huecos: {type(e_).__name__} {e_}")
    al_ras(esc); lamparas(t, esc)
    if CFG.get("lamparas_techo", True):                                       # (24 dic) las que cuelgan del techo casi nunca se enfocan: se buscan aparte
        try:
            import techos
            techos.poner(t, esc, cams, cajas_en_foto)
        except Exception as e_: t.log(f"lámparas del techo: {e_}")
    if CFG.get("segunda_opinion", True) and CFG.get("menudo", True):         # (25 dic) el inodoro que se ve en las fotos y no salió
        try:
            import segunda_opinion
            segunda_opinion.inodoros(t, esc, cams)
        except Exception as e_: t.log(f"inodoros vistos: {type(e_).__name__} {e_}")
    if CFG.get("de_pie", True):                                              # y las de pie, las plantas grandes, cestas, papeleras y cuadros apoyados en el suelo
        try:
            vi_ = False
            if CFG.get("lamparas_vistas", True) and CFG.get("menudo", True):  # (25 dic) las lámparas, seguidas de foto en foto; lo demás del suelo lo encuentra cosas.py, también en sesenta fotos
                try:
                    import lamparas_vistas
                    lamparas_vistas.poner(t, esc, cams); esc["_de_pie"] = []; vi_ = True
                    import comprobar
                    comprobar.objetos(t, objs, cams, solo=("lampara_pie",))
                    if CFG.get("luz_bajo_mueble", True): lamparas_vistas.bajo_mueble(t, esc, cams, comprobar.objetos.fuera)
                except Exception as e_: t.log(f"lámparas vistas: {type(e_).__name__} {e_}")
            if not vi_:
                import de_pie
                de_pie.poner(t, esc, cams, cajas_en_foto)
            if CFG.get("mesilla_de_lampara", True): mesillas_que_faltan(t, esc)
        except Exception as e_: t.log(f"de pie en el suelo: {e_}")
    objs = esc["objetos"]
    pts = lambda o: X[IX[str(o["id"])]] if IX is not None and str(o["id"]) in IX.files else None
    est = {}
    if CFG.get("detalle_estilos", True):
        try: est = estilos_clip(t, objs, cams, X)
        except Exception as e_: t.log(f"estilos: {e_}")
        try:
            import neveras
            neveras.unir(t, objs, est)
        except Exception as e_: t.log(f"nevera partida: {e_}")
    if CFG.get("mesas_que_no", True):                                         # (25 dic) antes de mirar los frentes: una estantería baja o el mueble de la tele, tomados por una mesa
        try:
            import mesas
            mesas.son_muebles(t, objs, cams, X)
        except Exception as e_: t.log(f"mesas que son muebles: {type(e_).__name__} {e_}")
    if CFG.get("escaleras_de_verdad", True):                                  # (29 dic) antes que nada: lo que no es, que no estorbe a los demás
        try:
            import segunda_opinion
            segunda_opinion.escaleras_de_verdad(t, objs, cams, X)
        except Exception as e_: t.log(f"escaleras: {type(e_).__name__} {e_}")
    if CFG.get("armario_partido", True) and not any(o.get("bajo_encimera") for o in objs) and not any(o["tipo"] == "electrodomestico" for o in objs):
        try:
            import cocina
            cocina.armario_partido(t, objs)
        except Exception as e_: t.log(f"armario partido: {type(e_).__name__} {e_}")
    if CFG.get("sillas_vistas", True):
        try:
            import sillas
            sillas.poner(t, objs, cams, X)                                    # (24 dic) qué silla es, mirando a la vez las de la misma mesa
        except Exception as e_: t.log(f"sillas: {e_}")
    if CFG.get("inclinados", True):                                          # (25 dic, Pol) el pupitre y el secreter: la tapa inclinada
        try:
            import inclinados
            inclinados.poner(t, objs, cams, X, N)
        except Exception as e_: t.log(f"tapas inclinadas: {e_}")
    if CFG.get("lamparas_estilo", True):
        try: las_que_cuelgan(t, objs, H)
        except Exception as e_: t.log(f"lámparas que cuelgan: {e_}")
        try:
            estilos_lampara(t, objs, X, C, IX)
            if CFG.get("pantalla_cuadrada", True): pantallas_cuadradas(t, objs, cams, X)
        except Exception as e_: t.log(f"lámparas: {e_}")
    if CFG.get("piel_o_tela", True):
        try: de_que_es(t, objs)
        except Exception as e_: t.log(f"piel o tela: {e_}")
        try:
            import pieles
            pieles.poner(t, objs, cams, X, IX)                                # de la piel, el color que tiene cuando no brilla
        except Exception as e_: t.log(f"piel sin brillos: {e_}")
    if CFG.get("sofa_medido", True):
        import sofas
        try: sofas.preparar(t, objs, X, IX, cams)                             # (24 dic) lado largo, respaldo y chaise longue
        except Exception as e_: t.log(f"sofás: {e_}")
        for o in objs:
            if o["tipo"] in ("sofa", "sillon"):
                try:
                    if len(o.get("partes") or []) < 2: sofas.medir(t, o, cams)
                except Exception as e_: t.log(f"sofá: {e_}")
                if CFG.get("sofa_estilo", True):
                    try: sofas.estilo(t, o, cams, X)
                    except Exception as e_: t.log(f"estilo del sofá: {e_}")
    if CFG.get("cojines_reales", True):
        try:
            import cojines
            cojines.poner(t, objs, cams, X, cajas_en_frente)
        except Exception as e_: t.log(f"cojines: {e_}")
    if CFG.get("piano_de_pared", True):
        try:
            import segunda_opinion
            segunda_opinion.piano_de_pared(t, objs, cams, X)
        except Exception as e_: t.log(f"piano de pared: {type(e_).__name__} {e_}")
    if CFG.get("cocina", True):
        import cocina
        if CFG.get("poster_no_tele", True):
            try:
                import segunda_opinion
                segunda_opinion.poster_no_tele(t, objs, cams, X)
            except Exception as e_: t.log(f"tele o póster: {e_}")
        if CFG.get("nevera_partida", True):
            try: cocina.nevera_partida(t, objs, est)
            except Exception as e_: t.log(f"nevera partida: {e_}")
        try: cocina.aparatos(t, objs, cams, cajas_en_frente, cara_frente, B)
        except Exception as e_: t.log(f"aparatos: {e_}")
        if CFG.get("segunda_opinion", True) and CFG.get("menudo", True) and any(o["tipo"] == "electrodomestico" for o in objs):
            try:
                import segunda_opinion
                segunda_opinion.aparatos(t, objs, cams)
                segunda_opinion.acabados(t, objs, cams, X)
                if CFG.get("lavadora_carga", True): segunda_opinion.carga(t, objs, cams, X)
            except Exception as e_: t.log(f"segunda opinión de los aparatos: {type(e_).__name__} {e_}")
        FOTOFR = {id(o): dict(o["caja"]) for o in objs}                       # la foto del frente se saca donde se midió el mueble, no donde queda alineado
        if CFG.get("filas_de_cocina", True):                                  # (30 dic, Pol) la fila entera de muebles, no los trozos que dio el detector
            try:
                import filas
                filas.completar(t, esc["objetos"], esc["paredes"], np.load(t.ruta("nube.npz"))["xyz"].astype(float))
            except Exception as e_: t.log(f"filas de la cocina: {type(e_).__name__} {e_}")
        if CFG.get("bano_repetidos", True):
            try:
                import banos
                banos.repetidos(t, esc)
            except Exception as e_: t.log(f"baño repetido: {type(e_).__name__} {e_}")
        try: cocina.encimeras(t, esc, cams, cajas_en_frente)
        except Exception as e_:
            import traceback; t.log("encimeras: " + traceback.format_exc())
        if CFG.get("islas", True):
            try: cocina.islas(t, esc, cams, X, N, color_de_tapa, C)
            except Exception as e_: t.log(f"islas: {e_}")
            if CFG.get("fregadero_de_isla", True):
                try: cocina.fregadero_de_isla(t, objs)
                except Exception as e_: t.log(f"fregadero de la isla: {type(e_).__name__} {e_}")
    else: FOTOFR = {}
    if CFG.get("lavadora_de_bano", True):
        try:
            import segunda_opinion
            for n_, a_ in segunda_opinion.del_bano(esc, est): t.log(f"{n_}: parecía {a_}, pero en un baño es la lavadora")
        except Exception as e_: t.log(f"aparatos del baño: {type(e_).__name__} {e_}")
    coc = sorted((o for o in objs if o["tipo"] == "electrodomestico" and o["caja"]["z1"] < 1.4), key=lambda o: (o.get("estilo") not in ("horno", "cocina"), -max(est.get(o["id"], {}).get("cocina", 0), est.get(o["id"], {}).get("horno", 0)))); hay = 0
    for o in coc:                                                             # en una cocina hay un horno; los demás aparatos bajos son lavadora, secadora o lavavajillas
        if o.get("estilo") in ("horno", "cocina"): hay = 1; continue
        d_ = est.get(o["id"])
        if d_ and not o.get("estilo"):
            if hay: est[o["id"]] = {k: v for k, v in d_.items() if k in ("lavadora", "lavavajillas")}
            elif max(d_, key=d_.get) in ("horno", "cocina"): hay = 1
    rehacer, hechos_ = [], set()
    for o in frentes.con_repaso(objs, rehacer):
        b = o["caja"]; tp = o["tipo"]; hechos_.add(id(o))
        if tp == "cama" and o.get("cuna"):
            import cunas
            cunas.detalle(t, o, X, N, C); o["cama"]["color_colcha"] = [int(v) for v in juntos(np.multiply(o["cama"]["color_colcha"], o.get("_gan", (1, 1, 1))))]; continue
        if tp == "cama":
            Ip_ = IX[str(o["id"])] if IX is not None and str(o["id"]) in IX.files else None; o["frente"], o["cama"] = detalle_cama(o, X, N, C, B, Ip_, esc["paredes"])
            if o["cama"].pop("_vuelta", None): t.log(f"cama: tenía los pies contra la pared: la cabecera va ahí, pies hacia {o['frente']}")
            if CFG.get("almohadas_reales", True) and Ip_ is not None:
                try:
                    import camas
                    camas.poner(t, o, cams, X[Ip_].astype(float), C[Ip_], cajas_en_frente)
                    if CFG.get("almohadas_tapadas", True) and camas.tapadas(o["cama"]): t.log(f"cama: las almohadas van debajo de la colcha (bulto de {o['cama']['bulto']['alto']:.2f} m); lo de encima son {len(o['cama']['cojines_encima'])} cojín(es)")
                except Exception as e_: t.log(f"almohadas: {e_}")
            if CFG.get("cama_clase", True):
                try:
                    import camas
                    camas.clase(t, o, cams, X)
                except Exception as e_: t.log(f"clase de cama: {e_}")
            if CFG.get("cabeceros", True):                                    # (25 dic) el cabecero, mirando su plano en las fotos: uno tapizado, pegado a la pared, no se veía en la nube
                try:
                    import cabeceros
                    cabeceros.poner(t, o, cams, cajas_en_frente)
                except Exception as e_: t.log(f"cabecero: {type(e_).__name__} {e_}")
            if CFG.get("pieceros", True):                                     # (26 dic) y el piecero
                try:
                    import pieceros
                    pieceros.poner(t, o, cams, X, C)
                except Exception as e_: t.log(f"piecero: {type(e_).__name__} {e_}")
            ex, ey = b["sx"] / 2, b["sy"] / 2; c_, s_ = math.cos(b["yaw"]), math.sin(b["yaw"])
            arriba_ = lambda: g.textura_nitida(cams, np.array([*esquina_mundo(b, -ex, -ey), o["cama"].get("alto_colchon", 0.5) + 0.03]), np.array([c_, s_, 0.0]), np.array([-s_, c_, 0.0]), b["sx"], b["sy"], normal=np.array([0, 0, 1.0]), px_m=300, max_cams=8, tapan=(brazos_de_cama(o) + g.estorban([q for q in objs if q["caja"]["z1"] > o["cama"].get("alto_colchon", 0.5) + 0.1], menos=(o,))) if CFG.get("tapan_muebles", True) else None)
            im, cob = arriba_()
            if cob > 0.3 and CFG.get("sin_quemar", True) and any(np.abs(np.asarray(getattr(q_, "gan", 1.0)) - 1).max() > 0.02 for q_ in cams):      # (25 dic) al igualar las fotos entre sí, una colcha clara se pasaba de blanco y se daba por quemada: su dibujo se coge de las fotos tal cual
                try:
                    import camas
                    M0_ = g.ULTIMA_MASCARA.copy()
                    if camas.quemada(im, M0_) > 0.06:
                        GA_ = [q_.gan for q_ in cams]
                        try:
                            for q_ in cams: q_.gan = np.ones(3, np.float32)
                            i2_, _ = arriba_(); M2_ = g.ULTIMA_MASCARA.copy()
                        finally:
                            for q_, w_ in zip(cams, GA_): q_.gan = w_
                        if camas.quemada(i2_, M2_) < 0.06:
                            m1_, m2_ = np.median(im[M0_], 0), np.median(i2_[M2_], 0); k_ = float(min(m1_.mean() / max(1.0, m2_.mean()), 240 / max(1.0, m2_.max()))); im = np.clip(i2_.astype(np.float32) * k_, 0, 252).astype(np.uint8); g.ULTIMA_MASCARA = M2_; t.log(f"colcha: clara, no quemada: {[int(v_) for v_ in m2_]} en la foto → {[int(v_ * k_) for v_ in m2_]}")
                        else: g.ULTIMA_MASCARA = M0_
                    else: g.ULTIMA_MASCARA = M0_
                except Exception as e_: t.log(f"colcha sin quemar: {type(e_).__name__} {e_}")
            if cob > 0.3:   # la colcha lleva su dibujo real; la foto está en ejes de la caja y hay que girarla a los de la cama
                k = {"y0": 0, "x0": 1, "y1": 2, "x1": 3}[o["frente"]]; im, v = np.rot90(im, k=k), np.rot90(g.ULTIMA_MASCARA, k=k); hh, ww = im.shape[:2]; lim = None
                if CFG.get("colcha_limpia", True):
                    try:
                        import camas
                        v2 = v.copy(); v2[:int((0.42 if (o["cama"].get("almohadas") is None or o["cama"]["almohadas"]) else 0.04) * 300)] = False; lim = camas.colcha_limpia(im, v2, 300, o["cama"].get("color_brazos"))      # (donde van las almohadas no)
                    except Exception as e_: t.log(f"colcha: {e_}")
                if lim: im = lim[0]; o["cama"]["colcha_m"] = [round(float(x), 3) for x in lim[1:]]; o["cama"]["color_colcha"] = [int(x) for x in np.median(im.reshape(-1, 3), 0)]; t.log(f"colcha: trozo limpio de {lim[3]:.2f} × {lim[4]:.2f} m")
                elif cob > 0.6: q = (int(0.30 * hh), int(0.97 * hh), int(0.12 * ww), int(0.88 * ww)); im, v = im[q[0]:q[1], q[2]:q[3]], v[q[0]:q[1], q[2]:q[3]]; o["cama"]["uv"] = [0.12, 0.88, 0.03, 0.70]; q = im[v]; o["cama"]["color_colcha"] = [int(x) for x in np.median(q, 0)]
                qm_ = 0.0 if lim else camas.quemada(im, v if v.shape == im.shape[:2] else np.ones(im.shape[:2], bool)) if CFG.get("colcha_limpia", True) else 0.0
                if qm_ > 0.06: t.log(f"colcha: la foto está quemada ({qm_:.0%}): lisa, sin dibujo"); o["cama"].pop("uv", None); o["cama"].pop("colcha_m", None); o["cama"]["color_colcha"] = [int(min(240, v_)) for v_ in o["cama"].get("color_colcha", (236, 234, 230))]
                elif lim or cob > 0.6: Image.fromarray(np.ascontiguousarray(im)).save(t.ruta("texturas", f"obj{o['id']}_colcha.jpg"), quality=92); o.setdefault("texturas", {})["colcha"] = f"obj{o['id']}_colcha.jpg"
            for q in ("color_almohada", "color_base", "color_brazos"):
                if q in o["cama"]: o["cama"][q] = [int(v) for v in juntos(np.multiply(o["cama"][q], o.get("_gan", (1, 1, 1))), 255)]
            if CFG.get("ropa_de_cama", True):
                try:
                    import camas
                    camas.ropa(t, o, cams, X)
                    if CFG.get("colcha_arrugada", True):
                        import plantas, verificador as ve_
                        F_ = [f[0] for f in ve_.recortes(cams, o, X, n=3)]
                        if F_: o["cama"]["arrugada"] = camas.arrugada(plantas._notas(ve_._siglip(), F_, camas.ARRUGAS)); t.log(f"colcha: arrugada {o['cama']['arrugada']}")
                    if CFG.get("relieve_de_cama", True):
                        r_ = camas.relieve(o, X)
                        if r_: o["cama"]["relieve"] = r_; q_ = np.array(r_["z"]); t.log(f"colcha: con su forma medida, de {q_.min():.2f} a {q_.max():.2f} m sobre el colchón")
                        if r_ and CFG.get("cama_de_la_foto", True):
                            f_ = camas.foto_entera(t, o, cams, objs)
                            if f_: t.log(f"colcha: la de la foto, entera ({f_:.0%} a la vista)")
                    if CFG.get("tono_de_colcha", True) and not (o.get("texturas") or {}).get("colcha"):
                        c_ = camas.tono_de_la_colcha(o, cams)
                        if c_:
                            v_ = o["cama"]["color_colcha"]; o["cama"]["color_colcha"] = c_; t.log(f"colcha: de frente se ve {c_}, no {v_}")
                            for a_ in o["cama"].get("almohadas") or []:       # y las almohadas de su mismo tono
                                if a_.get("color") and np.abs(np.log(np.maximum(np.array(a_["color"], float), 4) / np.maximum(np.array(v_, float), 4))).max() < 0.35: a_["color"] = [int(min(246, x * n_ / max(4, w_))) for x, n_, w_ in zip(a_["color"], c_, v_)]
                except Exception as e_: t.log(f"ropa de cama: {e_}")
            t.log(f"cama: pies hacia {o['frente']}, {o['cama']}"); continue
        if not o.get("bajo_encimera") and not o.get("encastrado"):
            o["frente"] = cara_frente(b, B, rumbos=o.get("rumbos") if tp in ("armario", "mueble_bajo", "estanteria", "electrodomestico") else None, tipo=tp)
            if o.get("rumbos") and tp in ("armario", "mueble_bajo", "estanteria", "electrodomestico") and o["frente"] != cara_frente(b, B): t.log(f"{o.get('nombre')}: por la pared miraría a {cara_frente(b, B)}, pero en las fotos se le ve el frente en {o['frente']}")
        if o.get("estilo") and tp == "electrodomestico": continue             # ya se sabe qué es por su foto
        if tp in ESTILOS and not o.get("sin_puntos"):                         # (la mesa sin puntos ya viene con su estilo: cristal)
            if not o.pop("_silla", False) and not o.pop("_baja", False) and not o.get("rampa"): o["estilo"] = decidir_estilo(o, est.get(o["id"]), pts(o)); t.log(f"{o.get('nombre', tp)}: estilo {o['estilo']} {({k: round(v, 2) for k, v in est.get(o['id'], {}).items()})}")
            if o.get("estilo") is None: o.pop("estilo", None)
            if tp == "silla" and CFG.get("silla_por_partes", True) and pts(o) is not None:
                I_ = IX[str(o["id"])]; e_ = o.get("estilo"); k_ = colores_silla(o, X[I_], C[I_].astype(float), o.get("_gan"))
                if k_ is not None: t.log(f"  colores: asiento {o['color']}, patas {o.get('color_patas')}" + ("; no es toda de madera: tapizada" if o.get("estilo") != e_ else ""))
        if tp == "mesa" and CFG.get("cajones_mesa", True) and o.get("estilo") in ("escritorio", None) and 0.6 < b["z1"] < 0.95 and max(b["sx"], b["sy"]) > 0.75:   # (24 dic) los cajones del escritorio
            try:
                fr_ = o.get("frente") or cara_frente(b, B); c_ = g.cara(dict(b, z0=0.0), fr_); i_, co_ = g.textura_nitida(cams, *c_[:5], normal=c_[5], px_m=400); q_ = cajones_de_mesa(i_, b["sx"] if fr_[0] == "y" else b["sy"], b["z1"]) if co_ > 0.4 else None
                if q_ and CFG.get("mantel_sin_cajones", True):
                    import mesas, verificador
                    fa_, va_ = mesas.con_faldon([f[0] for f in verificador.recortes(cams, o, X, n=4)])
                    if fa_: q_ = None; t.log(f"  {o.get('nombre')}: lleva un mantel que cuelga ({va_:.2f}): lo de debajo no son cajones")
                if q_: o["cajones"] = q_; o["estilo"] = "escritorio"; o["frente"] = fr_; t.log(f"  escritorio con {len(q_['cuerpos'])} cajonera(s) y {len(q_['sueltos'])} cajón(es) bajo el tablero")
            except Exception as e_: t.log(f"cajones: {e_}")
        if o.get("estilo") == "arcon":                                        # (25 dic) sin puertas ni cajones: su color y la talla del frente
            try:
                fr_ = o.get("frente") or cara_frente(b, B); o["frente"] = fr_; c_ = g.cara(dict(b, z0=0.0), fr_); i_, co_ = g.textura_nitida(cams, *c_[:5], normal=c_[5], px_m=400)
                if co_ > 0.55: n_ = f"obj{o['id']}_frente.jpg"; Image.fromarray(i_).save(t.ruta("texturas", n_), quality=92); o.setdefault("texturas", {})[fr_] = n_; o["color"] = [int(v) for v in np.median(i_[g.ULTIMA_MASCARA], 0)]
                t.log(f"{o.get('nombre')}: arcón, frente {fr_} visto {co_:.0%}")
            except Exception as e_: t.log(f"arcón: {e_}")
            continue
        if CFG.get("detalle_paneles", True) and (tp in ("armario", "mueble_bajo", "estanteria") and not o.get("balda") or (tp == "mesita" and o.get("estilo") == "cajonera")):
            if CFG.get("mueble_entero", True) and tp in ("armario", "estanteria") and not o.get("bajo_encimera") and not o.get("encastrado") and not esc.get("encimeras") and not o.get("_entero"):
                try: frentes.crecer(t, o, cams, o["frente"], H, objs, cajas_en_frente, X)
                except Exception as e_: t.log(f"mueble entero: {e_}")
                if tp == "armario" and CFG.get("armario_de_lado", True):
                    try: frentes.de_lado(t, o, cams, o["frente"], H, objs, B, cajas_en_frente)
                    except Exception as e_: t.log(f"armario de lado: {type(e_).__name__} {e_}")
                o["_entero"] = True
            fr = o["frente"]; an = b["sx"] if fr[0] == "y" else b["sy"]; al = b["z1"] - b["z0"]; bf = b
            if o.get("bajo_encimera") and id(o) in FOTOFR and not o.get("frente_medido"): bf = dict(b); vi_ = FOTOFR[id(o)]; Q_ = np.array([esquina_mundo(vi_, sx * vi_["sx"] / 2, sy * vi_["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]); nf = np.array([math.sin(b["yaw"]), -math.cos(b["yaw"])]); dl = float((Q_ @ nf).max() - (np.array([b["cx"], b["cy"]]) @ nf + b["sy"] / 2)); bf["cx"] += float(nf[0] * np.clip(dl, -0.3, 0.3)); bf["cy"] += float(nf[1] * np.clip(dl, -0.3, 0.3))   # mismo ancho, en el plano donde se vio
            c = g.cara(bf, fr); img, cob = g.textura_nitida(cams, *c[:5], normal=c[5], px_m=400); P = None
            if cob > 0.45:
                nom = f"obj{o['id']}_frente.jpg"; Image.fromarray(img).save(t.ruta("texturas", nom), quality=93); o.setdefault("texturas", {})[fr] = nom; P, u0, u1 = frente_de_foto(img, an, al, sin_lo_de_delante(g.ULTIMA_MASCARA.copy(), o, objs, c))
                ES_ = []
                if tp == "armario" and al > 1.25 and CFG.get("frente_espejo", True):       # (24 dic) armario de correderas con espejos: lo que se ve en él es la habitación, no sus puertas
                    try: ES_ = frentes.espejos(cajas_en_frente(Image.fromarray(img), ("mirror. sliding mirror door.",)), an, al)
                    except Exception as e_: t.log(f"espejos: {e_}")
                    if ES_ and CFG.get("espejo_liso", True) and frentes.liso_de_color(img, ES_): t.log(f"{o.get('nombre')}: parecía de espejo, pero es todo de un color vivo: puertas pintadas"); ES_ = []
                    if ES_ and CFG.get("espejo_mirado", True):
                        v_ = frentes.es_espejo(img, ES_); e_ = frentes.es_espejo(img, [(0.0, 1.0, 0.0, 1.0)]) if v_ >= 0.5 else 1.0
                        if e_ < 0.35: t.log(f"{o.get('nombre')}: un trozo parecía espejo ({v_:.2f}), pero el frente entero no ({e_:.2f})"); ES_ = []; v_ = 1.0      # (30 dic) un armario azul de brillo reflejaba la habitación entera
                        if v_ < 0.5: t.log(f"{o.get('nombre')}: parecía de espejo, pero de cerca no lo es ({v_:.2f})"); ES_ = []
                    if ES_ and sum(q[1] - q[0] for q in ES_) > 0.4:
                        k_ = max(len(ES_), round(an / 0.95)); P = [dict(u0=i / k_, u1=(i + 1) / k_, v0=0.0, v1=1.0, tipo="espejo", color=[200, 204, 204], tirador=False) for i in range(k_)]; u0, u1 = 0.0, 1.0; hj_ = frentes.hojas_de_espejo(img, ES_, an, al) if CFG.get("perfil_espejo", True) else None
                        if hj_: P, u0, u1 = hj_; k_ = len(P); me_ = ", ".join(f"{(p_['u1'] - p_['u0']) * an * (u1 - u0):.2f}" for p_ in P); t.log(f"{o.get('nombre')}: hojas de {me_} m, con perfil {P[0]['perfil']['que']} {P[0]['perfil']['color']}")
                        o["color"] = o["color_lados"] = [196, 197, 196]; o["madera"] = False; t.log(f"{o.get('nombre')}: {k_} puertas de espejo")
                    else: ES_ = []
                if tp != "estanteria" and not ES_ and CFG.get("frente_dino", True):
                    try: fd = frente_dino(img, an, al, P)
                    except Exception as e_: fd = None; t.log(f"frente: {e_}")
                    if fd:
                        P, u0, u1 = fd["paneles"], fd["u0"], fd["u1"]; o["con_marco"] = True
                        if fd["tapa"]: o["color_tapa"] = fd["tapa"]
                        if 0.5 < fd["v1"] < 0.9 and not o.get("bajo_encimera") and b["z0"] < 0.8: b["z1"] = float(b["z0"] + al * fd["v1"])
                if not P and tp in ("armario", "mueble_bajo", "mesita") and not ES_ and CFG.get("hojas_por_tiradores", True):
                    try:
                        P, tv_ = frentes.por_tiradores(img, tiradores_dino(img, an, al), an, al)
                        if P: u0, u1 = 0.0, 1.0; t.log(f"{o.get('nombre')}: sin juntas a la vista, pero con {len(tv_)} tiradores: {', '.join(p_['tipo'] for p_ in P)}")
                    except Exception as e_: t.log(f"hojas por sus tiradores: {type(e_).__name__} {e_}")
                if P and not ES_ and CFG.get("espejos_en_puertas", True) and tp in ("armario", "mueble_bajo"):      # (30 dic) puertas con el espejo solo arriba
                    try:
                        n_ = frentes.puertas_con_espejo([dict(p_, u0=u0 + p_["u0"] * (u1 - u0), u1=u0 + p_["u1"] * (u1 - u0)) for p_ in P], img, P, an, al)
                        if n_: o["madera"] = o.get("madera") or False; t.log(f"{o.get('nombre')}: {n_} puertas con espejo, {P[0]['_dentro']}; hueco {next(p_['cristal'] for p_ in P if p_.get('espejo_dentro'))}")
                        for p_ in P: p_.pop("_dentro", None)
                    except Exception as e_: t.log(f"puertas con espejo: {type(e_).__name__} {e_}")
                if o.get("_hojas_espejo") and P: P = frentes.con_espejos([dict(p_, u0=u0 + p_["u0"] * (u1 - u0), u1=u0 + p_["u1"] * (u1 - u0)) for p_ in P], o["_hojas_espejo"], an); u0, u1 = 0.0, 1.0
                if o.get("bajo_encimera"): u0, u1 = 0.0, 1.0                  # su ancho ya está decidido por los vecinos
                if tp == "estanteria": u0, u1 = 0.0, 1.0
                if tp == "estanteria" and CFG.get("frente_dino", True):
                    try: fe = estanteria_dino(img, an, al)
                    except Exception as e_: fe = None; t.log(f"estantería: {e_}")
                    if fe:
                        P, u0, u1 = fe["paneles"], fe["u0"], fe["u1"]
                        if fe["v1"] < 1: b["z1"] = float(b["z0"] + al * fe["v1"]); img = img[int((1 - fe["v1"]) * img.shape[0]):]; al *= fe["v1"]; Image.fromarray(img).save(t.ruta("texturas", nom), quality=93)
                if (u0 > 0.01 or u1 < 0.99) and P and tp in ("armario", "mueble_bajo", "mesita") and not o.get("bajo_encimera") and CFG.get("hasta_el_canto", True):
                    v0_, v1_ = frentes.hasta_el_canto(img, u0, u1, an)
                    if v1_ - v0_ > u1 - u0 + 0.01:
                        k0_, k1_ = (u0 - v0_) / (v1_ - v0_), (u1 - v0_) / (v1_ - v0_); t.log(f"{o.get('nombre', tp)}: a los lados sigue siendo él: {an * (u1 - u0):.2f} → {an * (v1_ - v0_):.2f} m")
                        P = [dict(p_, u0=k0_ + p_["u0"] * (k1_ - k0_), u1=k0_ + p_["u1"] * (k1_ - k0_)) for p_ in P]; u0, u1 = v0_, v1_
                if (u0 > 0.01 or u1 < 0.99):            # la caja cogía algo de al lado: se queda en el mueble
                    viejo_ = dict(b)
                    e = (c[1] * ((u0 + u1) / 2 - 0.5) * an)[:2]; b["cx"], b["cy"] = float(b["cx"] + e[0]), float(b["cy"] + e[1]); b["sx" if fr[0] == "y" else "sy"] = float(an * (u1 - u0)); img = img[:, int(u0 * img.shape[1]):int(u1 * img.shape[1])]; Image.fromarray(img).save(t.ruta("texturas", nom), quality=93)
                    t.log(f"{o.get('nombre', tp)}: ancho {an:.2f} → {an * (u1 - u0):.2f} m")
                    if CFG.get("frente_dos_veces", True) and tp != "estanteria" and u1 - u0 < 0.88 and P and not o.get("bajo_encimera"):      # (25 dic) recortado lo de al lado, se vuelve a mirar: una mesilla de dos cajones salía con una puerta
                        try:
                            f2_ = frente_dino(img, an * (u1 - u0), al)
                            if f2_ and len(f2_["paneles"]) > len(P): P = f2_["paneles"]; t.log(f"  mirado otra vez, ya sin lo de al lado: {', '.join(p['tipo'] for p in P)}")
                        except Exception as e_: t.log(f"frente otra vez: {e_}")
                    if CFG.get("dar_al_vecino", True) and not o.get("bajo_encimera"): rehacer += [q for q in frentes.dar_al_vecino(o, viejo_, objs, t) if id(q) in hechos_]
                a_ = img.astype(np.float32); o["color_frente"] = [int(v) for v in np.median(a_.reshape(-1, 3), 0)]
            if o.get("sin_puntos") and o.get("bajo_encimera") and an < 0.45 and P: P = [dict(P[0], u0=0.0, u1=1.0, v0=0.0, v1=1.0, tipo="puerta")]      # (24 dic) el remate de un rincón es una pieza: tan de lado, el detector ve seis puertas
            if P and cob > 0.45 and CFG.get("columna_entera", True) and (o.get("saliente") or o.get("de_cocina")) and not any(p["tipo"] in ("hueco", "espejo") for p in P):
                n_ = len(P); P = frentes.columna(img, P, b["sx"] if fr[0] == "y" else b["sy"], al)
                if len(P) != n_: t.log(f"  columna: {n_} → {len(P)} puerta(s), por las juntas que se ven de lado a lado")
            MV_ = None
            if P and cob > 0.45 and CFG.get("marco_visto", True) and tp in ("armario", "mueble_bajo", "mesita") and not o.get("bajo_encimera") and not o.get("isla"):      # (25 dic) los cajones metidos en su marco, con los montantes que bajan y son las patas
                try:
                    import marcos
                    an_ = b["sx"] if fr[0] == "y" else b["sy"]; MV_ = marcos.mirar(img, P, an_, al)
                    if MV_:
                        img, P, k_ = marcos.aplicar(o, img, P, an_, al, MV_)
                        if k_: e = (c[1] * ((k_[0] + k_[1]) / 2 - 0.5) * an_)[:2]; b["cx"], b["cy"] = float(b["cx"] + e[0]), float(b["cy"] + e[1]); b["sx" if fr[0] == "y" else "sy"] = float(an_ * (k_[1] - k_[0])); Image.fromarray(img).save(t.ruta("texturas", nom), quality=93)
                        t.log(f"{o.get('nombre', tp)}: con marco a la vista, montantes de {100 * MV_['izq']:.0f} y {100 * MV_['der']:.0f} cm" + (f"; ancho {an_:.2f} → {b['sx'] if fr[0] == 'y' else b['sy']:.2f} m" if k_ else ""))
                except Exception as e_: t.log(f"marco: {type(e_).__name__} {e_}")
            if P and cob > 0.45 and CFG.get("tiradores_foto", True) and any(p["tipo"] in ("puerta", "cajon", "cristal") for p in P):   # (24 dic) los tiradores, donde están y con su forma
                try:
                    an_ = b["sx"] if fr[0] == "y" else b["sy"]; TI_ = tiradores_dino(img, an_, al)
                    if CFG.get("partir_hojas", True):                         # (24 dic) dos tiradores juntos en medio son dos puertas; uno encima de otro, dos cajones
                        TI_ = frentes.juntar(TI_, frentes.tiradores_vistos(img, P, an_, al), P, an_, al); P, n_ = frentes.partir(P, TI_, an_, al)
                        if n_: t.log(f"  hojas partidas por sus tiradores: {n_}")
                    if CFG.get("alinear_hojas", True): frentes.alinear(P, an_, al, canto=not MV_)
                    if frentes.colores_parejos(P): t.log("  hoja con el color estropeado: como sus hermanas")
                    fo_ = poner_tiradores(P, TI_, an_, al)
                except Exception as e_: fo_ = None; t.log(f"tiradores: {e_}")
                if fo_: o["_tir_vistos"] = len(TI_); o["tirador"] = fo_; t.log(f"  tiradores en {fo_}: {len(TI_)} vistos")
                if fo_ and CFG.get("tiradores_color", True):                  # (25 dic) y de qué son
                    try:
                        tq_ = frentes.tono_del_tirador(img, TI_, an_, al, o.get("color_frente") or o["color"])
                        if tq_: o["tirador_de"] = tq_[0]; t.log(f"  de qué son: {tq_[0]} {tq_[1]} ({tq_[2]})")
                    except Exception as e_: t.log(f"color de los tiradores: {type(e_).__name__} {e_}")
            if tp == "estanteria" and not (P and any(p["tipo"] == "hueco" for p in P)): n = max(2, round(al / 0.36)); P = [dict(u0=0, u1=1, v0=i / n, v1=(i + 1) / n, tipo="hueco") for i in range(n)]
            if tp == "mesita" and P is None: P = [dict(u0=0, u1=1, v0=i / 2, v1=(i + 1) / 2, tipo="cajon") for i in range(2)]
            if P and cob > 0.45 and CFG.get("sin_agujeros", True) and tp in ("armario", "mueble_bajo", "mesita"):      # (26 dic) una cómoda con un cajón de menos enseñaba un agujero negro
                an_ = b["sx"] if fr[0] == "y" else b["sy"]; P, n_ = frentes.sin_agujeros(P, an_, al, img, frentes.aparatos_en(o, objs, fr, an_, al))
                if n_: t.log(f"  trozos del frente sin hoja, tapados: {n_} ({', '.join(p_['tipo'] for p_ in P)})")
            if tp == "estanteria" and P and CFG.get("estanteria_ordenada", True):
                n_ = len(P); P = frentes.estanteria_ordenada(P, b["sx"] if fr[0] == "y" else b["sy"], al)
                if len(P) != n_: t.log(f"  {o.get('nombre')}: montantes y baldas de lado a lado, {n_} trozos → {len(P)}")
            if tp in ("armario", "mueble_bajo") and P and CFG.get("estanteria_ordenada", True):
                n_ = P; P = frentes.libreria_con_cajones(P, b["sx"] if fr[0] == "y" else b["sy"], al)
                if P is not n_: t.log(f"  {o.get('nombre')}: librería con cajones: {sum(p['tipo'] == 'hueco' for p in n_)} huecos sueltos → {sum(p['tipo'] == 'hueco' for p in P)} estantes en orden")
            if P:
                o["paneles"] = P; fr_ = [p for p in P if p["tipo"] != "hueco"]
                if cob > 0.45 and CFG.get("hilo_madera", True):               # (25 dic) en los cajones la veta va tumbada, salvo que se vea de pie
                    for p in P:
                        if p["tipo"] == "cajon" and p.get("madera") and frentes.hilo(img[int((1 - p["v1"]) * img.shape[0]):int((1 - p["v0"]) * img.shape[0]), int(p["u0"] * img.shape[1]):int(p["u1"] * img.shape[1])]) > 0.5: p["veta_de_pie"] = True
                if fr_: o["madera"] = sum((p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) * (1 if p.get("madera") else -1) for p in fr_) > 0
                if any(p["tipo"] == "hueco" for p in P) and cob > 0.45:       # el cuerpo de una estantería: el color de los cantos entre estantes
                    h_, w_ = img.shape[:2]; k = 4; T_ = []
                    for p in P:
                        if p["tipo"] != "hueco": continue
                        r0, r1, c0, c1 = int((1 - p["v1"]) * h_), int((1 - p["v0"]) * h_), int(p["u0"] * w_), int(p["u1"] * w_)
                        for q in (img[max(0, r0 - k):r0 + k, c0:c1], img[max(0, r1 - k):r1 + k, c0:c1], img[r0:r1, max(0, c0 - k):c0 + k], img[r0:r1, max(0, c1 - k):c1 + k]): T_.append(q.reshape(-1, 3))
                    o["color_lados"] = color_de_cantos(np.concatenate(T_).astype(float))
            if P and cob > 0.45 and CFG.get("dos_tonos", True) and tp in ("armario", "mueble_bajo", "mesita"):      # (29 dic) hojas de un color con listones de otro
                try:
                    import dos_tonos
                    dt_ = dos_tonos.medir(img, P, b["sx"] if fr[0] == "y" else b["sy"], al)
                    if dt_:
                        o["dos_tonos"] = {"color": dt_["color"]}
                        for p, l_ in zip(P, dt_["listones"]):
                            if l_: p["listones"] = l_
                        if dt_["pomo"]: o["tirador"], o["tirador_de"] = "pomo", "listones"
                        t.log(f"  {o.get('nombre')}: de dos tonos, con listones {dt_['color']} alrededor de las hojas ({dt_['lados']} lados)" + ("; los pomos, iguales" if dt_["pomo"] else ""))
                    elif CFG.get("del_juego", True):
                        dt_ = dos_tonos.medir(img, P, b["sx"] if fr[0] == "y" else b["sy"], al, flojo=True)
                        if dt_: o["_tono_flojo"] = dt_
                except Exception as e_: t.log(f"dos tonos: {type(e_).__name__} {e_}")
            t.log(f"{o.get('nombre', tp)}: frente {fr}, vista {cob:.0%}, " + (", ".join(p["tipo"] for p in P) if P else "sin juntas claras"))
    if CFG.get("butaca_brazos", True):
        if CFG.get("piel_o_tela", True):
            try: de_que_es(t, objs, ("silla",))
            except Exception as e_: t.log(f"piel o tela: {e_}")
            try:
                import pieles
                pieles.poner(t, objs, cams, X, IX)
            except Exception as e_: t.log(f"piel sin brillos: {e_}")
        try: con_o_sin_brazos(t, objs)
        except Exception as e_: t.log(f"brazos: {e_}")
    if CFG.get("color_por_nombre", True):                                     # (25 dic) el color de sillas y sofás, por su nombre y en los puntos de las fotos que son de ese color
        try:
            import colores_vistos
            colores_vistos.poner(t, objs, cams, X)
        except Exception as e_: t.log(f"color por su nombre: {e_}")
    if CFG.get("respaldos", True) and sum(o["tipo"] == "silla" for o in objs) >= 3:      # (30 dic) metidas debajo de la mesa, su recorte es casi todo mesa y suelo
        try:
            import respaldos
            respaldos.poner(t, objs, cams, X, cajas_en_foto)
        except Exception as e_: t.log(f"respaldos: {type(e_).__name__} {e_}")
    if CFG.get("asiento_visto", True) and any(o["tipo"] == "silla" for o in objs):
        try:
            import asiento_visto
            asiento_visto.poner(t, objs, X, N, C)
        except Exception as e_: t.log(f"asiento visto: {type(e_).__name__} {e_}")
    if CFG.get("telas", True):
        try:
            import telas
            telas.poner(t, objs, cams, X, IX, cajas_en_foto)
            if CFG.get("asientos", True): telas.asientos(t, objs, cams, X)    # (25 dic) la de las sillas de madera con el asiento tapizado
        except Exception as e_: t.log(f"telas: {e_}")
        if CFG.get("blandura", True):
            try:
                import blandura
                blandura.poner(t, objs, cams, X)
                if CFG.get("sofa_de_la_foto", True): blandura.su_tela(t, objs, cams, X)
            except Exception as e_: t.log(f"blandura: {type(e_).__name__} {e_}")
        if CFG.get("asiento_foto", True):
            try:
                import asiento_foto
                asiento_foto.poner(t, objs, cams, X)
            except Exception as e_: t.log(f"asiento de la foto: {type(e_).__name__} {e_}")
        if CFG.get("tapiceria", True):                                        # (31 dic) de qué va forrado cada asiento y qué costuras lleva
            try:
                import tapiceria
                tapiceria.poner(t, objs, cams, X)
            except Exception as e_: t.log(f"tapicería: {type(e_).__name__} {e_}")
        if CFG.get("telas_de_cuadros", True):
            try:
                import telas_cuadros
                telas_cuadros.poner(t, objs, cams, X)
            except Exception as e_: t.log(f"telas de cuadros: {type(e_).__name__} {e_}")
    MA_ = [o for o in objs if o.get("con_marco")]
    for o in MA_:                                                             # muebles leídos hoja a hoja: el cuerpo es del color de sus hojas
        c_ = [p["color"] for p in o.get("paneles") or [] if p.get("color") and p["tipo"] != "hueco"]
        if c_: o["color_lados"] = o["color_frente"] = [int(v) for v in np.median(c_, 0)]
    if any(o.get("dos_tonos") for o in objs):
        import dos_tonos
        try: dos_tonos.del_juego(objs, t.log)
        except Exception as e_: t.log(f"del mismo juego: {type(e_).__name__} {e_}")
        dos_tonos.cuerpos(objs)
    for o in objs: o.pop("_tono_flojo", None)
    for o in objs:                                                            # (24 dic) la tapa, mirada desde arriba: el color que más se repite (encima hay cosas)
        if o["tipo"] not in ("mueble_bajo", "armario") or o.get("bajo_encimera") or o.get("isla") or o.get("color_tapa") or not o.get("color_frente") or not 0.3 < o["caja"]["z1"] < 1.35: continue
        try: c_ = color_de_tapa(cams, o)
        except Exception as e_: t.log(f"tapa: {e_}"); continue
        if c_:
            import tapas
            if tapas.chillon(c_) and not tapas.chillon(o["color_frente"]): t.log(f"{o.get('nombre', o['tipo'])}: de arriba sale {c_}; son cosas puestas encima, la tapa como el resto"); continue
        if c_ and (es_de_madera(c_) and not es_de_madera(o["color_frente"]) or _parecido(c_, o["color_frente"]) > 60 and not es_de_madera(o["color_frente"])): o["color_tapa"] = c_; t.log(f"{o.get('nombre', o['tipo'])}: tapa de otro color {c_}")
    if CFG.get("escalera_clase", True) and any(o["tipo"] == "escalera" for o in objs):
        try:
            import escaleras
            escaleras.poner(t, objs, cams, X)
        except Exception as e_: t.log(f"escalera: {e_}")
    if CFG.get("mesas_vistas", True):                                         # (24 dic) redonda o de esquinas, de cristal, madera, piedra…
        try:
            import mesas
            mesas.poner(t, objs, cams, X, IX)
            if CFG.get("que_madera", True): mesas.que_madera(t, objs, cams, X)
            if CFG.get("puf_macizo", True):
                import sillas
                sillas.pufs_dobles(t, objs)
            if CFG.get("sillas_en_redondo", True):
                import sillas
                sillas.en_redondo(t, objs)
        except Exception as e_: t.log(f"mesas: {e_}")
    if CFG.get("asientos_a_rayas", True):                                     # (25 dic) sofás, sillones y pufs a rayas, con el asiento enderezado
        try:
            import rayas_asiento
            rayas_asiento.poner(t, objs, cams, X)
        except Exception as e_: t.log(f"asientos a rayas: {type(e_).__name__} {e_}")
    for o in objs if CFG.get("tablero_visto", True) else []:                  # (24 dic) el tablero de una mesa llena de cosas salía del color de las cosas: también se mira desde arriba
        if o["tipo"] not in ("mesa", "mesita") or o.get("estilo") in ("cristal", "tv_cristal") or o.get("paneles") or not 0.25 < o["caja"]["z1"] < 1.2: continue
        try: c_ = color_de_tapa(cams, o)
        except Exception as e_: t.log(f"tablero: {e_}"); continue
        a_ = o.get("color_tablero") or o["color"]
        if c_ and o.get("_madera", 0.0) > 0.5 and es_de_madera(a_) and not es_de_madera(c_) and max(c_) - min(c_) > 0.5 * max(c_): t.log(f"{o.get('nombre', o['tipo'])}: lo que se ve encima {c_} son cosas de colores, no el tablero de madera"); c_ = None      # (25 dic) unas notas amarillas pintaban de verde lima la mesa entera
        if c_: o["_tapa_vista"] = True
        if c_ and _parecido(c_, a_) > 40: o["color_tablero"] = c_; t.log(f"{o.get('nombre', o['tipo'])}: tablero {c_} (parecía {[int(v) for v in a_]})")
    if CFG.get("tablero_madera", True) and C is not None:                     # (25 dic) la madera que asoma entre los papeles, o debajo del brillo
        import tapas
        for o in objs:
            if o["tipo"] not in ("mesa", "mesita") or o.get("estilo") in ("cristal", "tv_cristal", "puf") or o.get("paneles") or o.get("tablero_que") in ("mantel", "blanco"): continue
            try: c_ = tapas.color_de_madera(o, X, C, o.get("_madera", 0.0), o.get("_era_cristal", False))
            except Exception as e_: t.log(f"madera de la tapa: {type(e_).__name__} {e_}"); continue
            if c_: t.log(f"{o.get('nombre', o['tipo'])}: se le ve la madera, {c_} (tenía {[int(v) for v in (o.get('color_tablero') or o['color'])]}{'; parecía de cristal' if o.get('_era_cristal') else ''})"); o["color_tablero"] = c_; o.pop("tablero_que", None)
    if CFG.get("mantel_dibujo", True):                                        # (24 dic) el dibujo del mantel, sacado de la foto
        try:
            import tableros
            tableros.poner(t, objs, cams)
        except Exception as e_: t.log(f"dibujo del tablero: {e_}")
    if CFG.get("tapas_de_mesa", True):                                        # (25 dic) la forma de la tapa: esquinas redondeadas, ovalada
        try:
            import tapas
            tapas.poner(t, objs, cams, X)
        except Exception as e_: t.log(f"tapas: {type(e_).__name__} {e_}")
    if CFG.get("patas_reales", True):                                         # (24 dic) las patas de las mesas: de qué son y qué forma tienen
        try:
            import patas
            patas.poner(t, objs, cams, X, C)
        except Exception as e_: t.log(f"patas: {e_}")
    if CFG.get("madera_de_silla", True) and C is not None:                    # (25 dic) el armazón de las sillas, por lo que asoma por encima de la mesa
        try:
            import sillas
            sillas.color_de_la_madera(t, objs, X, C, esc["paredes"])
            if CFG.get("silla_pastel", True):                                 # (26 dic) las pintadas de verde menta o azul claro salían blancas
                try:
                    for n_, (p_, c_) in sillas.pastel(objs, cams, X).items(): t.log(f"  {n_} silla(s) pintadas de un tono pastel ({p_}): {c_} en las fotos")
                except Exception as e_: t.log(f"  sillas de tono pastel: {type(e_).__name__} {e_}")
            if CFG.get("tablillas", True): sillas.tablillas(t, objs, cams, X)
            if CFG.get("asiento_aparte", True):
                for k_, (c_, q_, n_) in sillas.asiento_aparte(objs, X, C).items(): t.log(f"sillas del juego {k_}: el asiento es de {q_}, {[int(v) for v in c_]} ({n_} puntos)")
            for o in objs: o.pop("_p_tela", None)
        except Exception as e_: t.log(f"madera de las sillas: {type(e_).__name__} {e_}")
    try:                                                                      # (25 dic) las de colegio: de qué color es su armazón de tubo
        import sillas
        sillas.color_del_tubo(t, objs, cams, X)
    except Exception as e_: t.log(f"armazón de las sillas: {e_}")
    for o in MA_:                                                             # dos muebles a juego: si en uno no se ve la tapa, la del otro
        if o.get("color_tapa") and es_de_madera(o["color_tapa"]): continue
        q = next((q for q in MA_ if q is not o and q.get("color_tapa") and _parecido(tono(q["color_lados"], 0), tono(o["color_lados"], 0)) < 45 and not es_de_madera(o["color_lados"]) and not es_de_madera(q["color_lados"])), None)
        if q: o["color_tapa"] = list(q["color_tapa"])
        else: o.pop("color_tapa", None)
    for o in MA_:                                                             # dos muebles a juego (mismo color, los dos de puertas con marco): el mismo tirador
        for q in MA_:
            if q is not o and o.get("tirador") and q.get("tirador") and o["tirador"] != q["tirador"] and "pomo" in (o["tirador"], q["tirador"]) and not o.get("bajo_encimera") and _parecido(tono(q["color_lados"], 0), tono(o["color_lados"], 0)) < 45: frentes.tiradores_a_juego(o, q)
    if CFG.get("huecos_cerrados", True):                                      # (31 dic)
        try:
            import huecos_cerrados
            huecos_cerrados.poner(t, objs, lambda f: np.asarray(Image.open(t.ruta("texturas", f)).convert("RGB")) if os.path.exists(t.ruta("texturas", f)) else None, cocina=bool(esc.get("encimeras")))
        except Exception as e_: t.log(f"huecos cerrados: {type(e_).__name__} {e_}")
    if CFG.get("cocina_estilo", True) and esc.get("encimeras"):
        try: cocina.estilo(t, esc, cams, X)
        except Exception as e_: t.log(f"estilo de la cocina: {e_}")
    fo_ = [o["tirador"] for o in objs if o.get("tirador")]                    # los muebles de una misma cocina llevan el mismo tirador
    td_ = [o["tirador_de"] for o in objs if o.get("tirador_de") and (o.get("bajo_encimera") or o.get("de_cocina"))]
    if len(td_) > 1:                                                          # y del mismo metal
        kd_ = max(set(td_), key=td_.count)
        for o in objs:
            if o.get("bajo_encimera") or o.get("de_cocina") or (o["tipo"] == "armario" and o["caja"]["z0"] > 0.9): o["tirador_de"] = kd_
    if fo_ and sum(bool(o.get("bajo_encimera")) for o in objs) > 1: k_ = max(set(fo_), key=fo_.count); [o.update(tirador=k_) for o in objs if not o.get("sin_tirador") and (o.get("tirador") or o.get("bajo_encimera") or o.get("de_cocina") or (o["tipo"] == "armario" and o["caja"]["z0"] > 0.9))]
    if CFG.get("muebles_claros", True):
        try:
            import blancos
            blancos.poner(t, esc, cams, X, IX)
            if CFG.get("blancos_repaso", True): blancos.repaso(t, esc, cams=cams, X=X)
        except Exception as e_: t.log(f"muebles claros: {e_}")
    if CFG.get("bases", True):                                               # (25 dic) con patas, con los pies recortados o hasta el suelo
        try:
            import bases
            bases.poner(t, objs, cams)
        except Exception as e_: t.log(f"cómo se apoyan los muebles: {type(e_).__name__} {e_}")
    if CFG.get("debajo_de_los_muebles", True):                               # (30 dic, Pol) las patas de los muebles bajos y lo que une las de las mesas
        try:
            import debajo
            debajo.poner(t, objs, cams, X, N)
        except Exception as e_: t.log(f"debajo de los muebles: {type(e_).__name__} {e_}")
    if any(o_.get("hornos") for o_ in objs):
        import cocina
        cocina.limpiar_columnas(objs)
    if CFG.get("hoja_abierta", True):                                         # (26 dic) la puerta que está abierta, con su estilo, sus cristales y su color
        import puertas
        for o_ in objs:
            if o_["tipo"] == "puerta" and o_.get("abierta"):
                try: puertas.hoja_abierta(t, o_, cams, cajas_en_frente, X=X)
                except Exception as e_: t.log(f"hoja abierta: {type(e_).__name__} {e_}")
    maderas_a_juego(t, objs)
    if CFG.get("pintura_a_juego", True): pintura_a_juego(t, objs)             # (26 dic)
    try: aparatos_colgados(t, esc)
    except Exception as e_: t.log(f"aparatos colgados: {e_}")
    if CFG.get("campanas", True) and esc.get("encimeras"):                    # (24 dic) la campana de encima de la placa y si la placa es de gas
        try:
            import campanas
            campanas.poner(t, esc, cams, X, cajas_en_frente)
        except Exception as e_: t.log(f"campanas: {e_}")
    if CFG.get("cocina_a_juego", True): cocina_a_juego(t, esc)
    if CFG.get("cocina_de_color", True) and cams is not None:
        try:
            import cocina
            cocina.cocina_de_color(t, esc, cams, X)
        except Exception as e_: t.log(f"cocina de color: {type(e_).__name__} {e_}")
    if CFG.get("lados_vistos", True):
        try: lados_vistos(t, esc, cams)
        except Exception as e_: t.log(f"costados: {e_}")
    if CFG.get("chapas", True):
        try: chapas(t, esc)
        except Exception as e_:
            import traceback; t.log("chapas: " + traceback.format_exc())
    if CFG.get("pino_con_nudos", True):                                       # (1 ene)
        try:
            import pino
            pino.poner(t, esc, cams, X)
        except Exception as e_: t.log(f"pino con nudos: {type(e_).__name__} {e_}")
    # paredes
    TAPAS = {}; zocalos = []; RF_ = []; mesa_sin_cajonera(t, objs); ims, PX = {}, 160
    for w in esc["paredes"]:                                                  # cada pared enderezada y nítida
        a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"]) - a))); eu = (np.array(w["b"]) - a) / L
        im, _ = g.textura_nitida(cams, np.array([*a, 0.0]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), L, H, normal=np.array([eu[1], -eu[0], 0.0]), px_m=PX, max_cams=10); ims[w["nombre"]] = (im, g.ULTIMA_MASCARA if _ else np.zeros(im.shape[:2], bool), PX)
    det = {}
    if CFG.get("detalle_huecos", True):
        try: det = detectar_en_paredes(t, sin_corregir(cams, esc, H, ims, PX) if CFG.get("huecos_en_crudas", True) else ims)
        except Exception as e_: t.log(f"huecos: {e_}")
    TP_ = {}
    if CFG.get("puertas_fotos", True) and det:                                # (24 dic) las puertas que no salen en la pared enderezada se ven a la primera en las fotos sueltas
        try:
            import puertas_fotos
            TP_ = puertas_fotos.poner(t, esc, cams, det, objs, cajas_en_foto)
        except Exception as e_: t.log(f"puertas en las fotos: {e_}")
    if CFG.get("paredes_vistas", True) and CFG.get("menudo", True):           # (25 dic) los cuadros, espejos y radiadores que se ven en las fotos y en la pared enderezada no
        try:
            import paredes_vistas, menudo
            D_ = menudo.mirar(t, cams); paredes_vistas.cuadros(t, esc, cams, D_, det); paredes_vistas.radiadores(t, esc, cams, D_)
        except Exception as e_: t.log(f"paredes vistas: {type(e_).__name__} {e_}")
    if CFG.get("alicatado", True):                                            # (25 dic) paredes de azulejo, enteras o a media altura
        try:
            import alicatado
            alicatado.poner(t, esc, cams, det)
            if CFG.get("azulejo_por_fotos", True):                            # (25 dic) el liso de un baño pequeño, palmo a palmo en las fotos
                import azulejo_fotos
                if CFG.get("azulejo_comprobado", True): azulejo_fotos.comprobar(t, esc, cams)      # (26 dic)
                azulejo_fotos.poner(t, esc, cams)
        except Exception as e_: t.log(f"azulejo de las paredes: {e_}")
    if CFG.get("piedra", True):                                               # (25 dic) paredes de piedra o de ladrillo a la vista: llevan su foto, no una pintura
        try:
            import piedra
            piedra.poner(t, esc, cams, {n_: q_ for n_, q_ in ims.items() if not next((w_ for w_ in esc["paredes"] if w_["nombre"] == n_), {}).get("alicatado")}, det)
        except Exception as e_: t.log(f"pared de piedra: {type(e_).__name__} {e_}")
    de_dia = any((luz_en(ims[n_], q)[0] or 0) > 190 for n_, h_ in det.items() if n_ in ims for q in h_.get("ventana", []) if q["voto"] >= 0.3)
    AGUAS, PAREDES, PAPELES = {}, {}, {}
    VISTAS_ = None
    for w in esc["paredes"]:
        h, L = det.get(w["nombre"], {k: [] for k in HUECOS}), float(np.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1]))
        a = np.array(w["a"], float); eu = (np.array(w["b"], float) - a) / L; nor = np.array([eu[1], -eu[0]]); e3, n3, up = np.array([*eu, 0.0]), np.array([*nor, 0.0]), np.array([0, 0, 1.0]); tapa = []
        for o in objs:
            bx = o["caja"]; E = np.array([esquina_mundo(bx, sx * bx["sx"] / 2, sy * bx["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]); d = (E - a) @ nor; u = (E - a) @ eu
            if d.min() < 0.9 and u.max() > 0 and u.min() < L and (o["tipo"] not in ("cuadro", "puerta", "alfombra", "lampara_techo") or o.get("de_paso")): tapa.append((max(0, u.min() - 0.05), min(L, u.max() + 0.05), max(0, bx["z0"] - 0.05), bx["z1"] + 0.05, d.min(), o["tipo"]))
        for c in h["cuadro"]:                                                  # apoyado en un mueble o metido en él: no está colgado
            m_, z_ = (c["u0"] + c["u1"]) / 2, c["z0"] + 0.04
            if any(q[0] < m_ < q[1] and q[2] < z_ < q[3] and q[4] < 0.45 and q[5] not in ("cortina", "lampara_pie", "planta", "silla", "radiador") for q in tapa): c["lleno"] = 0      # (24 dic) una lámpara o una planta delante no lo sujetan
        for o in objs:                                                        # la tele mide lo que mide en la pared enderezada (el detector solo coge un trozo y la mancha oscura coge de más)
            if o["tipo"] != "tele" or o.get("tele_levantada"): continue        # la levantada ya viene medida foto a foto: a 6 cm de su sitio; en la pared, a 17
            bx = o["caja"]; p = np.array([bx["cx"], bx["cy"]]); d, u = (p - a) @ nor, (p - a) @ eu; r = max(bx["sx"], bx["sy"]) / 2
            q = [q for q in h.get("tele", []) if d < 0.6 and q["u0"] - 0.1 < u + r and q["u1"] + 0.1 > u - r and 0.35 < q["u1"] - q["u0"] < 2.3 and 1.2 < (q["u1"] - q["u0"]) / max(0.05, q["z1"] - q["z0"]) < 2.7]
            if q:
                q = max(q, key=lambda q: q["voto"]); c = a + eu * (q["u0"] + q["u1"]) / 2 + nor * max(d, 0.06); viejo = 2 * r; o["medida_en_pared"] = True
                bx.update(cx=float(c[0]), cy=float(c[1]), sx=float(q["u1"] - q["u0"]), sy=0.06, yaw=float(math.atan2(eu[1], eu[0])), z0=float(q["z0"]), z1=float(q["z1"])); t.log(f"tele medida en la pared enderezada: {viejo:.2f} → {bx['sx']:.2f} m")
            if CFG.get("tele_su_plano", True) and d < 1.1 and -0.1 < u < L + 0.1 and not o.get("_plano"):
                try:
                    viejo = (bx["sx"], bx["z1"] - bx["z0"]); I_ = X[IX[str(o["id"])]] if IX is not None and str(o["id"]) in IX.files else None
                    if tele_en_su_plano(cams, o, a, eu, nor, H, I_): o["_plano"] = o["medida_en_pared"] = True; t.log(f"tele a {o['separada']:.2f} m de la pared, medida en su plano: {viejo[0]:.2f} × {viejo[1]:.2f} → {bx['sx']:.2f} × {bx['z1'] - bx['z0']:.2f} m")
                except Exception as e_: t.log(f"tele en su plano: {e_}")
        espejos_del_detector(h, w, X, a, eu, nor, H, t)
        ven, pue, cua = elegir_huecos(h, L, H, []); bien = []
        if CFG.get("aclarar_huecos", True):
            try:
                import comprobar
                ven, pue = aclarar_huecos(h, ven, pue, cua, L, H, lambda q: comprobar.que_hueco(cams, w, q), lambda m: t.log(f"{w['nombre']}: {m}"))
            except Exception as e_: t.log(f"huecos dudosos: {e_}")
        detras = lambda q: any(z[5] in ("armario", "estanteria", "electrodomestico") and z[3] - z[2] > 1.0 and max(0, min(q["u1"], z[1]) - max(q["u0"], z[0])) * max(0, min(q["z1"], z[3]) - max(q["z0"], z[2])) > 0.7 * (q["u1"] - q["u0"]) * (q["z1"] - q["z0"]) for z in tapa)
        n_ = len(ven) + len(pue) + len(cua); ven, pue, cua = [q for q in ven if not detras(q)], [q for q in pue if not detras(q)], [q for q in cua if not detras(q)]      # (24 dic) detrás de un armario no hay ventanas: era su espejo o sus puertas
        if len(ven) + len(pue) + len(cua) < n_: t.log(f"{w['nombre']}: {n_ - len(ven) - len(pue) - len(cua)} hueco(s) que eran el frente de un armario")
        if CFG.get("prueba_sin_ventanas"): ven = []                           # (solo para probar lo de abajo)
        if CFG.get("ventanas_vistas", True):                                  # (29 dic) y las que se ven en las fotos sueltas y en la pared enderezada no: el ventanal de un mirador
            try:
                if VISTAS_ is None:
                    import ventanas_vistas
                    def en_foto_(i_): w_, h_ = i_.size; return [(u0 * w_, (1 - v1) * h_, u1 * w_, (1 - v0) * h_, s_) for _, s_, u0, u1, v0, v1 in cajas_en_frente(i_, ("window.",), lado=480)]
                    VISTAS_ = ventanas_vistas.buscar(t, cams, esc["paredes"], H, en_foto_)
                import ventanas_vistas
                ven = ventanas_vistas.juntar(t, w, ven, pue + list(w.get("vanos") or []), VISTAS_.get(w["nombre"], []), cams, cua)
            except Exception as e_: VISTAS_ = VISTAS_ or {}; t.log(f"ventanas vistas: {type(e_).__name__} {e_}")
        if CFG.get("ventana_en_fotos", True):                                 # (24 dic) ¿es una ventana o un espejo?
            import comprobar
            for q in list(ven):
                try: p_ = comprobar.que_ventana(cams, w, q)
                except Exception as e_: p_ = None; t.log(f"ventana: {e_}")
                if not p_ or p_["ventana"] > 0.35 or q["z0"] < 0.05: continue
                k_ = max(p_, key=p_.get); t.log(f"{w['nombre']}: la ventana de {q['u1'] - q['u0']:.2f} × {q['z1'] - q['z0']:.2f} m no lo es, en las fotos se ve {k_} ({p_[k_]:.2f}; ventana {p_['ventana']:.2f})"); ven = [z for z in ven if z is not q]
                if k_ in ("espejo", "cuadro") and p_[k_] > 0.5: cua.append(dict(q, espejo=k_ == "espejo"))
            if CFG.get("cristaleras_de_verdad", True) and any(q["z0"] < 0.25 for q in ven):      # (25 dic) y las que llegan al suelo: ¿cristalera, paso abierto, puerta, cortina, mampara?
                try:
                    import cristaleras
                    ven, pue = cristaleras.aclarar(w, ven, pue, lambda q: cristaleras.preguntar(cams, w, q), t.log)
                except Exception as e_: t.log(f"cristaleras: {type(e_).__name__} {e_}")
            if CFG.get("cristalera_entera", True):                            # (29 dic) la de tres hojas, que salía a trozos
                try:
                    import cristaleras
                    ven, pue = cristaleras.unir(w, ven, pue, lambda q: cristaleras.preguntar_hojas(cams, w, q), t.log)
                except Exception as e_: t.log(f"cristalera entera: {type(e_).__name__} {e_}")
        if CFG.get("puertas_dobles", True) and w["nombre"] in ims:            # (30 dic) dos hojas de 80 cm: por ancha, se tiraba entera
            try:
                import puertas_dobles, verificador, plantas
                D_ = []
                for o in objs:
                    Q_ = np.array([esquina_mundo(o["caja"], sx * o["caja"]["sx"] / 2, sy * o["caja"]["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)]) - a
                    if abs(Q_ @ nor).min() < 0.6: D_.append((float((Q_ @ eu).min()), float((Q_ @ eu).max()), o["tipo"]))
                ven, pue = puertas_dobles.mirar(w, h, ven, pue, ims[w["nombre"]][0], PX, H, D_, lambda im_, C_: plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(im_))], C_), t.log)
            except Exception as e_: t.log(f"puertas dobles: {type(e_).__name__} {e_}")
        w["paneles"] = paneles_oscuros(ims[w["nombre"]], ven, de_dia); ven = [q for q in ven if not q.get("_panel")]

        def recorte(q, m=0.0, px=500):                                         # foto nítida solo de ese trozo de pared, con su parte vista
            im, _ = g.textura_nitida(cams, np.array([*(a + eu * (q["u0"] - m)), q["z0"] - m]), e3, up, q["u1"] - q["u0"] + 2 * m, q["z1"] - q["z0"] + 2 * m, normal=n3, px_m=px); return im, float(g.ULTIMA_MASCARA.mean()) if _ else 0.0
        def en_su_sitio(q, m=0.0, px=500, k=0.22):                            # (25 dic) lo mismo, pero donde se ve en la pared enderezada: un cuadro salía cortado por un lado y con un trozo de pared por el otro
            im, v = recorte(q, m, px)
            if not CFG.get("recorte_en_su_sitio", True) or v <= 0: return im, v
            V0 = g.ULTIMA_MASCARA.copy()
            try:
                s_ = corrimiento(im, px, ims[w["nombre"]][0], ims[w["nombre"]][1], PX, q, m, 0.0)
                if s_ is None or s_[2] > 0.85: return im, v
                G_, vg = recorte(q, m + k, px); VG = g.ULTIMA_MASCARA.copy(); c_ = corrimiento(G_, px, ims[w["nombre"]][0], ims[w["nombre"]][1], PX, q, m, k) if vg > 0.3 else None      # (con más margen se elige otra foto: a veces ya cae en su sitio)
                if c_ and c_[2] > max(0.5, s_[2] + 0.05):
                    y, x = int(round((k - c_[1]) * px)), int(round((k + c_[0]) * px)); y, x = max(0, min(y, G_.shape[0] - im.shape[0])), max(0, min(x, G_.shape[1] - im.shape[1])); I2, V2 = G_[y:y + im.shape[0], x:x + im.shape[1]].copy(), VG[y:y + im.shape[0], x:x + im.shape[1]].copy()
                    if I2.shape == im.shape and V2.mean() > 0.6 * V0.mean(): t.log(f"  {w['nombre']}: recorte corrido, puesto en su sitio ({s_[2]:.2f} → {c_[2]:.2f})"); g.ULTIMA_MASCARA = V2; return I2, float(V2.mean())
            except Exception as e_: t.log(f"recorte: {e_}")
            g.ULTIMA_MASCARA = V0; return im, v
        no_p = []
        for k_p, q in enumerate(pue):
            im, v = recorte(dict(q, u0=q["u0"] + 0.1, u1=q["u1"] - 0.1, z0=0.3), px=150)
            if v > 0.3: q["color"] = [int(x) for x in np.median(im.reshape(-1, 3), 0)]
            if CFG.get("puerta_real", True):
                try:
                    import puertas
                    if CFG.get("puerta_cantos", True) and not q.get("hoja"):                        # (25 dic) la hoja, de canto a canto
                        i0, v0 = en_su_sitio(q, 0.2, 220)
                        if v0 > 0.4:
                            j_ = int(0.2 * 220); m0 = g.ULTIMA_MASCARA[:-j_].copy(); d0, d1, dz = puertas.cantos(i0[:-j_], m0, 220, 0.2, q["u1"] - q["u0"], q["z1"])
                            if abs(d0) + abs(d1) + abs(dz) > 0.015: t.log(f"  puerta de {q['u1'] - q['u0']:.2f} × {q['z1']:.2f} m → {q['u1'] + d1 - q['u0'] - d0:.2f} × {q['z1'] + dz:.2f}, por sus cantos"); q["u0"], q["u1"], q["z1"] = float(q["u0"] + d0), float(q["u1"] + d1), float(q["z1"] + dz)
                    im, v = en_su_sitio(q, px=220); vi_ = g.ULTIMA_MASCARA.copy() if v > 0 else np.zeros(im.shape[:2], bool)
                    fi_ = np.where(vi_.mean(1) > 0.5)[0]
                    if v > 0.4 and len(fi_) > 0.45 * len(vi_):
                        z_ = im[fi_[0]:fi_[-1] + 1]
                        e_ = None
                        if CFG.get("puerta_que_es", True) and not q.get("hoja"):                    # (25 dic) un hueco por el que se ve la habitación de al lado no es una puerta de cristal, ni un trozo de pared con su moldura
                            e_ = puertas.que_es(z_)
                            if e_["abierta"] > 0.6 or e_["pared"] > 0.6 and e_["puerta"] < 0.25:
                                no_p.append(q); t.log(f"{w['nombre']}: la puerta de {q['u0']:.2f} a {q['u1']:.2f} m es {'un paso abierto' if e_['abierta'] > 0.6 else 'pared'} (puerta {e_['puerta']:.2f}, paso {e_['abierta']:.2f}, pared {e_['pared']:.2f})")
                                if e_["abierta"] > 0.6: w.setdefault("vanos", []).append(dict(u0=q["u0"], u1=q["u1"], z1=q["z1"]))
                                continue
                        q["estilo"], s_ = puertas.estilo(np.ascontiguousarray(z_)); q["estilo"] = q["estilo"] if s_ > 0.45 else "plafones"; q["estilo"] = "plafones" if puerta_ciega(t, q, w, cams) else q["estilo"]; h_ = puertas.manilla(np.ascontiguousarray(im), q["u1"] - q["u0"], q["z1"], cajas_en_frente)
                        c_ = puertas.color(im, vi_, q["estilo"])
                        if CFG.get("puerta_blanca", True) and not (c_ and min(c_) > 200): c_ = puertas.pintura(z_, c_)
                        if CFG.get("puerta_a_medida", True):                  # (25 dic) sus cristales y sus plafones, los que son y donde están
                            cr_ = puertas.cristales(im, vi_, 220) if q["estilo"] in ("media", "cristalera") else []
                            if CFG.get("rejilla_de_cristales", True) and q["estilo"] in ("media", "cristalera") and sum((z[1] - z[0]) * (z[3] - z[2]) for z in cr_) < 0.15 * (q["u1"] - q["u0"]) * q["z1"]: cr_ = puertas.rejilla_de_cristales(im, vi_, 220) or cr_      # (26 dic) por sus listones, cuando el color no basta
                            pl_ = puertas.plafones(im, vi_, 220, min(z[2] for z in cr_) - 0.02 if cr_ else None) if q["estilo"] == "plafones" or cr_ and min(z[2] for z in cr_) > 0.43 else []
                            if CFG.get("reparto_de_hoja", True):              # (26 dic) la hoja entera de una vez: filas y columnas
                                import repartos
                                r_ = repartos.hoja(im, vi_, 220, q["estilo"])
                                if r_: cr_, pl_ = r_
                                elif q["estilo"] == "plafones" and (not pl_ or len({(z[2], z[3]) for z in pl_}) > 4): pl_ = repartos.tipicos(q["u1"] - q["u0"], q["z1"])
                            if cr_: q["cristales"] = cr_; q["foto"] = f"{w['nombre']}_puerta{k_p}.jpg"; Image.fromarray(im).save(t.ruta("texturas", q["foto"]), quality=93)
                            if pl_: q["plafones"] = pl_
                            if cr_ or pl_: t.log(f"  puerta: {len(cr_)} cristales y {len(pl_)} plafones, a su medida")
                        ce_ = color_de_cerco(ims[w["nombre"]][0], ims[w["nombre"]][1], PX, dict(q, z0=0.0))
                        if CFG.get("cerco_mirado", True) and not (ce_ and min(ce_) > 200):
                            iw_, vw_ = ims[w["nombre"]][:2]; r_ = slice(max(0, int(iw_.shape[0] - (q["z1"] + 0.22) * PX)), iw_.shape[0]), slice(max(0, int((q["u0"] - 0.28) * PX)), int((q["u1"] + 0.28) * PX))
                            if vw_[r_].mean() > 0.4: ce_ = puertas.cerco(iw_[r_], ce_)[0]
                        if ce_: q["cerco"] = ce_
                        if h_: q["manilla"] = h_
                        if q.get("hoja"): q["manilla"] = puertas_dobles.tirador(im, q["u1"] - q["u0"], q["z1"], q["hoja"], cajas_en_frente) or dict(h_ or dict(tipo="palanca", z=1.02), lado=int(q["hoja"] == "izq"))      # en las dobles, siempre hacia el medio
                        if c_: q["color"] = c_
                        t.log(f"puerta en {w['nombre']}: {q['estilo']} ({s_:.2f}), color {q.get('color')}, " + (f"{h_['tipo']} a la {'derecha' if h_['lado'] else 'izquierda'} a {h_['z']:.2f} m" if h_ else "sin manilla a la vista") + (f"; puerta {e_['puerta']:.2f}, paso {e_['abierta']:.2f}, pared {e_['pared']:.2f}" if e_ else ""))
                    else:                                                     # en la pared casi no se ve: tal como sale en la foto donde se encontró
                        z_ = next((z for (n_, u_), z in TP_.items() if n_ == w["nombre"] and abs(u_ - (q["u0"] + q["u1"]) / 2) < 0.2), None)
                        if z_ is not None and min(z_.shape[:2]) >= 24:
                            q["estilo"], s_ = puertas.estilo(np.ascontiguousarray(z_)); q["estilo"] = q["estilo"] if s_ > 0.45 else "plafones"; q["estilo"] = "plafones" if puerta_ciega(t, q, w, cams) else q["estilo"]; c_ = puertas.color(z_, np.ones(z_.shape[:2], bool), q["estilo"])
                            if c_: q["color"] = c_
                            t.log(f"puerta en {w['nombre']}: {q['estilo']} ({s_:.2f}), color {q.get('color')}, vista en una foto suelta")
                except Exception as e_: t.log(f"puerta: {e_}")
        pue = [q for q in pue if not any(q is z for z in no_p)]
        if any(q.get("hoja") for q in pue):
            import puertas_dobles
            puertas_dobles.hermanar(pue)
        for k, c in enumerate(cua):
            dudoso = c["voto"] < float(CFG.get("cuadro_voto", 0.3))
            if dudoso and (c["u1"] - c["u0"] < 0.25 or c["z1"] - c["z0"] < 0.25 or c["z0"] < 0.7): continue
            if c.get("espejo") and CFG.get("espejo_redondo", True):           # (25 dic) redondo u ovalado: su aro y su cristal. Buscarle cuatro lados lo hacía desaparecer
                try:
                    import comprobar
                    f_ = comprobar.forma_espejo(cams, w, c)
                    if f_ and f_[0] in ("arco", "octogonal", "adornado") and CFG.get("espejo_con_su_forma", True) and con_su_forma(t, cams, w, c, recorte, f_): bien.append(c); continue      # (26 dic) en arco, octogonal, veneciano…
                    if f_ and f_[0] in ("redondo", "ovalado") and f_[1] > 0.45:
                        c["forma"] = f_[0]; r_, v = recorte(c, 0.07); A_ = cuadros.aro(r_, 500, 0.07, g.ULTIMA_MASCARA.copy()) if f_[0] == "redondo" and v > 0.35 else None; c.update(marco=A_["color"], marco_ancho=round(A_["ancho"], 3), marco_metal=False) if A_ else None; Q_ = comprobar.marco_espejo(cams, w, c)
                        if Q_ and Q_[1] > 0.4:                                # de qué es el aro: medido, si es de ese color; si no (cogía la pared de al lado), el corriente
                            m_ = np.array(c.get("marco") or [0, 0, 0], float); d_ = np.array(comprobar.DE_MARCO[Q_[0]], float); t_ = lambda x: x / max(1.0, x.sum()); c["marco_que"] = Q_[0]; c["marco_metal"] = Q_[0] in ("dorado", "plateado")
                            if not A_ or np.abs(t_(m_) - t_(d_)).max() > 0.07 or abs(m_.sum() - d_.sum()) > 260: c["marco"] = [int(v) for v in d_]
                            c.setdefault("marco_ancho", 0.012 if Q_[0] == "sin" else 0.045)
                        t.log(f"  espejo {f_[0]} ({f_[1]:.2f}) de {c['u1'] - c['u0']:.2f} × {c['z1'] - c['z0']:.2f} m" + (f", aro de {100 * A_['ancho']:.1f} cm {A_['color']}" if A_ else "")); bien.append(c); continue
                except Exception as e__: t.log(f"forma del espejo: {e__}")
            im, v = en_su_sitio(c, 0.07); r_ = im; vi_ = g.ULTIMA_MASCARA.copy(); r = cuadros.separar(im, 500, 0.07, vi_) if v > 0.6 else None
            if dudoso and (r is None or cuadros.como_la_pared(np.median(np.asarray(r["lamina"]).reshape(-1, 3), 0), r_, vi_, 500, 0.07) and np.asarray(r["lamina"]).reshape(-1, 3).std(0).mean() < 22): continue      # con pocos votos, solo si se le ven los cuatro lados y no es un trozo de pared
   # (24 dic) borde exacto, enderezado, y el marco separado de la lámina
            if r: c["u0"] += r["du0"]; c["u1"] += r["du1"]; c["z0"] += r["dz0"]; c["z1"] += r["dz1"]; im, M_ = r["lamina"], r["marco"]
            else:
                r = ajustar_cuadro(im, vi_, 500, 0.07) if v > 0.6 else None
                if r is None: continue
                im = r[0]; c["u0"] += r[1]; c["u1"] += r[2]; c["z0"] += r[3]; c["z1"] += r[4]; M_ = cuadros.marco(im, 500) if min(im.shape[:2]) >= 50 else None
                if M_:
                    d_ = int(M_["ancho"] * 500) + 1; im = im[d_:-d_, d_:-d_]
                    if cuadros.como_la_pared(M_["color"], r_, vi_, 500, 0.07):
                        e_ = M_["ancho"]; c["u0"] += e_; c["u1"] -= e_; c["z0"] += e_; c["z1"] -= e_; im = np.ascontiguousarray(im); M2 = cuadros.marco(im, 500) if min(im.shape[:2]) >= 60 else None; M_ = dict(ancho=0.012, color=[42, 40, 38], metal=False)      # lo de alrededor era pared: un cartel con su perfil fino…
                        if M2 and not cuadros.como_la_pared(M2["color"], r_, vi_, 500, 0.07): d_ = int(M2["ancho"] * 500) + 1; im = im[d_:-d_, d_:-d_]; M_ = M2      # …o, justo dentro, su marco de verdad
            if min(im.shape[:2]) < 50: continue
            c["textura"] = f"{w['nombre']}_cuadro{k}.jpg"; Image.fromarray(np.ascontiguousarray(im)).save(t.ruta("texturas", c["textura"]), quality=94); bien.append(c)
            c["_anillo"] = cuadros.anillo(r_, vi_, 500, 0.07)
            if M_: c.update(marco=M_["color"], marco_ancho=round(M_["ancho"], 3), marco_metal=M_["metal"])
            else: c["lienzo"] = True
            if CFG.get("espejo_en_fotos", True) and not c.get("espejo"):
                try:
                    import comprobar
                    e_ = comprobar.es_espejo(cams, w, c)
                    if e_ is not None and e_ > 0.6: c["espejo"] = True; t.log(f"  parecía un cuadro, pero en las fotos es un espejo ({e_:.2f})")
                except Exception as e__: t.log(f"espejo: {e__}")
            if CFG.get("espejo_con_marco", True) and c.get("espejo") and not c.get("forma") and (not M_ or M_["ancho"] < 0.03):      # (25 dic) el marco del espejo: casi siempre se señala el cristal
                try:
                    r5_, v5_ = recorte(c, 0.26, 300); f_ = cuadros.marco_por_fuera(r5_, g.ULTIMA_MASCARA.copy(), 300, 0.26) if v5_ > 0.5 else None
                    if f_: c["u0"] += f_["du0"]; c["u1"] += f_["du1"]; c["z0"] += f_["dz0"]; c["z1"] += f_["dz1"]; M_ = dict(ancho=f_["ancho"], color=f_["color"], metal=False); t.log(f"  el marco del espejo, de {100 * f_['ancho']:.0f} cm {f_['color']} (nota {f_['nota']}, {len(f_['lados'])} lados)")
                    elif not M_:
                        import comprobar
                        Q_ = comprobar.marco_espejo(cams, w, c)
                        if Q_ and Q_[0] != "sin" and Q_[1] > 0.5: M_ = dict(ancho=0.06 if Q_[0] == "dorado" else 0.04, color=list(comprobar.DE_MARCO[Q_[0]]), metal=Q_[0] in ("dorado", "plateado")); t.log(f"  el marco del espejo parece {Q_[0]} ({Q_[1]:.2f})")
                    if M_: c.update(marco=M_["color"], marco_ancho=round(M_["ancho"], 3), marco_metal=M_["metal"]); c.pop("lienzo", None)
                except Exception as e__: t.log(f"  marco del espejo: {type(e__).__name__} {e__}")
            c["espejo"] = bool(c.get("espejo")); t.log(f"  {'espejo' if c['espejo'] else 'cuadro'} de {c['u1'] - c['u0']:.2f} × {c['z1'] - c['z0']:.2f} m, " + (f"marco de {100 * M_['ancho']:.1f} cm {M_['color']}{' metálico' if M_['metal'] else ''}" if M_ else "sin marco"))
        for k, q in enumerate(ven):                                           # lo que se ve por la ventana: su foto, si se vio casi entera
            im, v = recorte(q, px=450)
            c_ = color_de_cerco(ims[w["nombre"]][0], ims[w["nombre"]][1], PX, q, fuera=False)
            if c_: q["cerco"] = c_
            if v > 0.68 and CFG.get("vista_ventana", True): q["foto"] = f"{w['nombre']}_ventana{k}.jpg"; Image.fromarray(im).save(t.ruta("texturas", q["foto"]), quality=93)
        cuadros.a_juego(bien)
        chi = []; ch_ = h.get("chimenea", [])
        if CFG.get("chimenea_en_saliente", True) and not any(q["voto"] >= 0.38 for q in ch_):
            try:
                import salientes, chimeneas
                if any(esc["paredes"][s_["frente"]] is w for s_ in salientes.buscar(esc["paredes"])):
                    L_ = float(np.hypot(*(np.array(w["b"], float) - np.array(w["a"], float)))); im_, v_ = recorte(dict(u0=0.0, u1=L_, z0=0.0, z1=2.0), px=300); q_ = chimeneas.en_el_saliente(cajas_en_frente(Image.fromarray(im_), ("fireplace. mantelpiece.",)), L_, 2.0) if v_ > 0.5 else None
                    if q_: ch_ = list(ch_) + [q_]; t.log(f"{w['nombre']}: en el frente del saliente se ve una chimenea, de {q_['u0']:.2f} a {q_['u1']:.2f} m y {q_['z1']:.2f} de alto")
            except Exception as e_: t.log(f"chimenea en el saliente: {type(e_).__name__} {e_}")
        if CFG.get("chimenea_grande", True) and not any(q["voto"] >= 0.38 for q in ch_) and w["nombre"] in ims:      # (30 dic) las antiguas, preguntando solo por ellas y solo donde el muro se hunde
            try:
                import chimeneas
                Lw_ = float(np.hypot(*(np.array(w["b"], float) - np.array(w["a"], float))))
                if Lw_ > 1.4 and chimeneas.hundido(X, a, eu[:2], nor[:2], Lw_): C_ = [q for q in chimeneas.preguntar(ims[w["nombre"]][0], Lw_, H, cajas_en_frente) if not (q["u1"] - q["u0"] < 2.2 and q["z1"] < 1.7)]; ch_ = list(ch_) + C_; t.log(f"{w['nombre']}: el muro se hunde por abajo; ¿chimenea? {', '.join(format(q['voto'], '.2f') for q in C_) or 'no'}")
            except Exception as e_: t.log(f"chimenea antigua: {type(e_).__name__} {e_}")
        if CFG.get("chimenea_por_fotos", True) and not any(q["voto"] >= 0.38 for q in ch_):      # (1 ene) la de piedra con su estufa se perdía: se pregunta a las fotos tal cual, justo donde el muro se hunde
            try:
                import chimeneas
                Lw_ = float(np.hypot(*(np.array(w["b"], float) - np.array(w["a"], float)))); q_ = chimeneas.por_fotos(X, a, eu[:2], nor[:2], Lw_, cams, recorte, cajas_en_frente)
                if q_: ch_ = [q_]; t.log(f"{w['nombre']}: donde el muro se hunde, las fotos dicen chimenea ({q_['nota']:.2f}): de {q_['u0']:.2f} a {q_['u1']:.2f} m y {q_['z1']:.2f} de alto")
            except Exception as e_: t.log(f"chimenea por las fotos: {type(e_).__name__} {e_}")
        for q in ch_:                                                          # (24 dic) varios recuadros uno dentro de otro (el marco, el hueco, la rejilla) dicen lo mismo: suman
            den = [z for z in ch_ if z is not q and z["voto"] >= 0.29 and max(0, min(q["u1"], z["u1"]) - max(q["u0"], z["u0"])) * max(0, min(q["z1"], z["z1"]) - max(q["z0"], z["z0"])) > 0.8 * (z["u1"] - z["u0"]) * (z["z1"] - z["z0"])]
            if len(den) >= 2 and q["voto"] >= 0.3: q["voto"] = max(q["voto"], min(0.6, 1 - (1 - q["voto"]) * 0.88 ** len(den)))
        for q in sorted(ch_, key=lambda q: -q["voto"]):    # solo si se ve bien, llega al suelo y tiene medida de chimenea
            gr_ = False
            if CFG.get("chimenea_grande", True) and not chi and not (q["u1"] - q["u0"] < 2.2 and q["z1"] < 1.7):
                import chimeneas
                gr_ = chimeneas.grande(q, X, a, eu[:2], nor[:2])
                if gr_: t.log(f"{w['nombre']}: chimenea de las grandes, {q['u1'] - q['u0']:.2f} × {q['z1']:.2f} m; la boca, de {q['boca'][0]:.2f} a {q['boca'][1]:.2f} m y {q['boca'][2]:.2f} de alto")
            if not gr_ and (q["voto"] < 0.38 or not (0.7 < q["u1"] - q["u0"] < 2.2 and 0.6 < q["z1"] < 1.7 and q["z0"] < 0.35) or q["lleno"] < 0.55 or chi): continue
            tv_ = sum(max(0.0, min(q["u1"], z[1]) - max(q["u0"], z[0])) * max(0.0, min(q["z1"], z[3]) - max(0.0, z[2])) for z in tapa if z[5] == "tele") / max(0.05, (q["u1"] - q["u0"]) * q["z1"])
            if tv_ > 0.30: t.log(f"{w['nombre']}: la «chimenea» es la tele con su mueble ({100 * tv_:.0f} % tapada por ella)"); continue      # (25 dic) la pantalla negra parecía el hogar
            if chimenea_es_radiador(q, tapa): t.log(f"{w['nombre']}: la «chimenea» de {q['u1'] - q['u0']:.2f} × {q['z1']:.2f} m es el radiador"); continue      # (25 dic)
            if CFG.get("chimenea_en_saliente", True) and any(z["z0"] > 0.6 and min(q["u1"], z["u1"]) - max(q["u0"], z["u0"]) > 0.7 * (q["u1"] - q["u0"]) for z in ven): t.log(f"{w['nombre']}: la «chimenea» de {q['u1'] - q['u0']:.2f} × {q['z1']:.2f} m está debajo de una ventana: es el hueco del radiador"); continue      # (29 dic) en 29 chimeneas, ninguna
            q["z0"] = 0.0; im, v = recorte(q, px=400)
            if v < (0.35 if gr_ else 0.5): continue
            if gr_ and q.get("viga"): q["viga"]["color"] = chimeneas.color_de_viga(cams, a, eu[:2], nor[:2], q["viga"])
            q["textura"] = f"{w['nombre']}_chimenea.jpg"; Image.fromarray(im).save(t.ruta("texturas", q["textura"]), quality=94); bd = max(4, int(0.08 * im.shape[1])); q["color"] = tono([int(x) for x in np.percentile(im[int(0.05 * im.shape[0]):int(0.16 * im.shape[0]), im.shape[1] // 4:-im.shape[1] // 4].reshape(-1, 3), 60, axis=0)], 0.5); chi.append(q); t.log(f"chimenea en {w['nombre']}: {q['u1'] - q['u0']:.2f} × {q['z1']:.2f} m")
            try:
                q["losa"] = losa_de_chimenea(cams, a, eu, nor, q, X, N); lo_ = q["losa"]; t.log(f"  losa de {lo_['fondo']:.2f} m, {lo_['alto'] * 100:.0f} cm de alto, color {lo_['color']}" if lo_ else "  sin losa delante")
                if lo_ and CFG.get("losa_de_azulejo", True): import chimeneas; chimeneas.losa(t, q, cams, a, eu, nor)
            except Exception as e_: t.log(f"  losa: {type(e_).__name__} {e_}")
            if CFG.get("chimenea_obra", True):                                # (24 dic) la de obra es un hueco con su viga y su estufa, no un mueble con una foto
                try:
                    import chimeneas
                    im_, vi_, px_ = ims[w["nombre"]]; f_ = np.arange(im_.shape[0])[:, None] < im_.shape[0] - (q["z1"] + 0.15) * px_; pa_ = np.median(im_[vi_ & f_], 0) if (vi_ & f_).sum() > 400 else np.array([205, 200, 190])
                    chimeneas.mirar(t, q, im, im_, vi_, px_, pa_, X, a, eu, nor, cajas_en_frente)
                    if q.get("ladrillo"): L_, an_, al_ = chimeneas.dibujar_ladrillo(q["color_dentro"]); n_ = f"{w['nombre']}_ladrillo.png"; Image.fromarray(L_).save(t.ruta("texturas", n_)); q["ladrillo_img"] = dict(img=n_, ancho=an_, alto=al_)
                except Exception as e_: t.log(f"  chimenea de obra: {e_}")
            if CFG.get("chimenea_mueble", True) and not q.get("hueco"):       # (25 dic) el mueble con su relieve, y el hogar dentro
                try:
                    import chimeneas
                    im_, vi_, px_ = ims[w["nombre"]]; f_ = np.arange(im_.shape[0])[:, None] < im_.shape[0] - (q["z1"] + 0.35) * px_; pa_ = np.median(im_[vi_ & f_], 0) if (vi_ & f_).sum() > 400 else np.array([205, 200, 190]); m_ = chimeneas.mueble(t, q, im_, vi_, px_, pa_, w.get("color_liso"), X, a, eu, nor, cajas_en_frente)
                    if m_:
                        fo_, v_ = recorte(dict(u0=m_["h0"], u1=m_["h1"], z0=0.0, z1=m_["hz"]), px=480); m_["foto"] = f"{w['nombre']}_hogar.jpg"; Image.fromarray(fo_).save(t.ruta("texturas", m_["foto"]), quality=94)
                        if m_["que"] == "ladrillo": L_, an_, al_ = chimeneas.dibujar_ladrillo(m_["color"]); n_ = f"{w['nombre']}_ladrillo.png"; Image.fromarray(L_).save(t.ruta("texturas", n_)); m_["ladrillo_img"] = dict(img=n_, ancho=an_, alto=al_)
                        q.update(u0=m_["u0"], u1=m_["u1"], z1=m_["z1"])
                        if v_ < 0.4: q.pop("mueble")
                except Exception as e_: q.pop("mueble", None); t.log(f"  mueble de la chimenea: {type(e_).__name__} {e_}")
        w["chimeneas"] = chi
        for q in [q for q in chi if q.get("mueble")]:                         # lo que está de pie en su repisa (marcos, tarjetas) no cuelga de la pared: lo pone cosas.py, con su bulto
            de_ = [c for c in bien if c["u0"] > q["u0"] - 0.12 and c["u1"] < q["u1"] + 0.12 and c["z0"] < q["z1"] + 0.07 and (c["z1"] - c["z0"] < 0.42 and c["u1"] - c["u0"] < 0.45 or c["z1"] < q["z1"] + 0.05)]
            if de_: t.log(f"  en la repisa de la chimenea, de pie: {len(de_)} cuadro(s) que parecían colgados"); bien[:] = [c for c in bien if not any(c is d for d in de_)]
        cua = bien; vas = []; pisa_ = lambda a_, b_: min(a_["u1"], b_["u1"]) - max(a_["u0"], b_["u0"])
        for k, q in enumerate(w.get("vanos") or []):                          # (24 dic) paso abierto a otra habitación: hueco con lo que se ve detrás; si ahí hay una cristalera, es la ventana
            if CFG.get("paso_afinado", True):                                 # (26 dic) por dónde se pasa de verdad
                try:
                    import pasos
                    f_ = pasos.afinar(q, cams, a, eu, nor, float(np.hypot(*(np.array(w["b"], float) - a))))
                    if f_ and 0.5 < f_[1] - f_[0] < 2.8 and abs(f_[0] - q["u0"]) < 0.36 and abs(f_[1] - q["u1"]) < 0.36:
                        if max(abs(f_[0] - q["u0"]), abs(f_[1] - q["u1"])) > 0.05: t.log(f"  paso de {w['nombre']}: de {q['u0']:.2f}-{q['u1']:.2f} a {max(0.0, f_[0]):.2f}-{f_[1]:.2f} m, por donde siguen las líneas de vista")
                        q["u0"], q["u1"] = max(0.0, f_[0]), f_[1]
                except Exception as e_: t.log(f"  paso: {type(e_).__name__} {e_}")
            if any(pisa_(q, z) > 0.6 * min(q["u1"] - q["u0"], z["u1"] - z["u0"]) for z in vas): t.log(f"  paso de {w['nombre']} repetido: fuera"); continue      # (26 dic) la misma puerta, dos veces
            an_ = q["u1"] - q["u0"]
            if any(pisa_(q, z) > 0.35 * an_ and z["z0"] < 0.6 for z in ven): continue
            if CFG.get("paso_en_ventana", True) and any(pisa_(q, z) > 0.9 * an_ and z["z0"] > 0.6 and z["u1"] - z["u0"] > an_ + 0.4 for z in ven): t.log(f"  paso de {w['nombre']}, de {q['u0']:.2f} a {q['u1']:.2f} m: está dentro de una ventana (lo de detrás es la calle): fuera"); continue      # (29 dic)
            if any(pisa_(q, z) > 0.5 * min(an_, z["u1"] - z["u0"]) for z in pue): pue = [z for z in pue if pisa_(q, z) <= 0.5 * min(an_, z["u1"] - z["u0"])]
            ven = [z for z in ven if pisa_(q, z) < 0.6 * (z["u1"] - z["u0"])]; cua = [z for z in cua if pisa_(q, z) < 0.4 * (z["u1"] - z["u0"])]; im, v = recorte(dict(q, z0=0.0), px=300)
            if v > 0.45: q["foto"] = f"{w['nombre']}_paso{k}.jpg"; Image.fromarray(im).save(t.ruta("texturas", q["foto"]), quality=92)
            if CFG.get("cuarto_de_detras", True):                             # (26 dic) y lo de detrás, con su fondo donde está
                try:
                    import pasos
                    pasos.poner(t, w, q, cams, X, N, H, k, med.get("planta"))
                except Exception as e_: t.log(f"  detrás del paso: {type(e_).__name__} {e_}")
            if an_ < 1.35:
                c_ = color_de_cerco(ims[w["nombre"]][0], ims[w["nombre"]][1], PX, dict(q, z0=0.0))
                if CFG.get("cerco_mirado", True):                             # (26 dic) y lo que se ve: blanco, de madera, o ninguno
                    try:
                        import puertas
                        iw_, vw_ = ims[w["nombre"]][:2]; r_ = slice(max(0, int(iw_.shape[0] - (q["z1"] + 0.22) * PX)), iw_.shape[0]), slice(max(0, int((q["u0"] - 0.28) * PX)), int((q["u1"] + 0.28) * PX))
                        if vw_[r_].mean() > 0.4:
                            v_ = c_; c_, si_ = puertas.cerco(iw_[r_], c_)
                            if not si_: q["sin_cerco"] = True
                            if c_ != v_ or not si_: t.log(f"  cerco del paso de {w['nombre']}: " + (f"blanco, no {v_}" if si_ else "no lleva"))
                    except Exception as e_: t.log(f"  cerco: {type(e_).__name__} {e_}")
                if c_: q["cerco"] = c_
            vas.append(q); t.log(f"paso abierto en {w['nombre']}: {an_:.2f} m de ancho, {q['z1']:.2f} de alto, visto {v:.0%}")
        if w.get("espejos"): vas = [q for q in vas if not any(pisa_(q, z) > 0.5 * (q["u1"] - q["u0"]) for z in w["espejos"])]; ven = [z for z in ven if not any(pisa_(z, q) > 0.5 * (z["u1"] - z["u0"]) for q in w["espejos"])]; cua = [z for z in cua if not any(pisa_(z, q) > 0.5 * (z["u1"] - z["u0"]) for q in w["espejos"])]; pue = [z for z in pue if not any(pisa_(z, q) > 0.5 * (z["u1"] - z["u0"]) for q in w["espejos"])]
        w["vanos"] = vas; pasos = [dict(q, z0=0.0) for q in vas + w.get("espejos", [])]; w["ventanas"], w["puertas"], w["cuadros"] = ven, pue, cua
        for o in objs:                                                        # (24 dic) un rectángulo oscuro dentro de una ventana es un estor bajado, no una tele
            if o["tipo"] != "tele" or not o.get("desde_fotos"): continue
            p = np.array([o["caja"]["cx"], o["caja"]["cy"]]); d, u, zc = (p - a) @ nor, (p - a) @ eu, (o["caja"]["z0"] + o["caja"]["z1"]) / 2
            if abs(d) < 0.45 and any(q["u0"] - 0.05 < u < q["u1"] + 0.05 and q["z0"] - 0.05 < zc < q["z1"] + 0.1 for q in ven): o["_estor"] = True; t.log(f"tele en {w['nombre']}: está dentro de una ventana, es un estor; fuera")
        for o in objs:                                                        # la puerta o el cuadro ya están en su pared
            if o["tipo"] not in ("puerta", "cuadro"): continue
            p = np.array([o["caja"]["cx"], o["caja"]["cy"]]); d, u = (p - a) @ nor, (p - a) @ eu
            if not o.get("de_paso") and d < 0.45 and any(q["u0"] - 0.2 < u < q["u1"] + 0.2 for q in (pue if o["tipo"] == "puerta" else cua)): o["en_pared"] = True
        if CFG.get("pared_lisa", True):
            im, vista, _ = ims[w["nombre"]]; EN_ = [q for q in esc.get("encimeras", []) if q["pared"] == w["nombre"]]; tapa = tapa + [(q["u0"] - 0.05, q["u1"] + 0.05, 0.0, (q["azulejo"]["z1"] if q.get("azulejo") else q["z"] + 0.55) + 0.06, 0.0, "encimera") for q in EN_] + [(q["u0"], q["u1"], 0.0, q["z1"] + 0.03, 0.0, "azulejo") for q in [w.get("alicatado")] if q]
            col, inf = pared_lisa(im, [q[:4] for q in tapa] + [(q["u0"] - 0.08, q["u1"] + 0.08, q["z0"] - 0.05, q["z1"] + 0.08) for q in ven + pue + cua + pasos + chi + h["cuadro"]], px=160, vista=vista)
            if col is None and CFG.get("pared_del_cabecero", True) and any(q[5] == "cama" for q in tapa):
                if sin_la_cama(im, tapa, ven + pue + cua + pasos + chi + h["cuadro"], L, H, vista) is not None: col = []; t.log(f"{w['nombre']}: el dibujo era del cabecero y de los cuadros; lo que queda libre no basta para decir que lo tenga la pared")
            if col is None and w.get("alicatado"): col = []                   # lo que asoma por encima del azulejo es pintura, aunque no se vea bien
            if col is None and CFG.get("pared_con_dibujo", True):             # (24 dic) se dibuja con su foto solo si de verdad tiene papel, ladrillo o madera: la pared de una cocina, llena de cosas, salía con una franja marrón
                try:
                    import comprobar
                    p_ = comprobar.pared_con_dibujo(cams, w, H)
                    if p_ is not None and p_ < 0.5 and CFG.get("pizarra", True):
                        z_ = comprobar.es_pizarra(im, vista)
                        if z_ > 0.8: p_ = z_; t.log(f"{w['nombre']}: es una pizarra ({z_:.2f}), se dibuja con su foto")
                    if p_ is not None and p_ < 0.5: col = []; t.log(f"{w['nombre']}: parecía tener dibujo, pero en las fotos es una pared lisa con cosas delante ({p_:.2f})")
                except Exception as e_: t.log(f"pared con dibujo: {e_}")
            if w.get("piedra") and w["piedra"]["u1"] - w["piedra"]["u0"] > 0.8 * L: col = []      # (25 dic) no tiene pintura que medir
            w["_lisa"] = col
            if col and not EN_: rod, w["franja"] = franjas(im, vista, [q[:4] for q in tapa] + [(q["u0"] - 0.1, q["u1"] + 0.1, q["z0"] - 0.1, q["z1"] + 0.1) for q in ven + pue + cua + pasos], H, 160); zocalos += [dict(rod, pared=w["nombre"])] if rod else []
            if CFG.get("baldosa_real", True) and not any(p_.get("alicatado") for p_ in esc["paredes"]) and any(o["tipo"] in ("inodoro", "lavabo", "banera", "electrodomestico") for o in objs) and not any(q["pared"] == w["nombre"] for q in esc.get("encimeras", [])):   # baño o cocina: azulejo
                try:
                    import baldosas
                    i2, _c = g.textura_nitida(cams, np.array([*a, 0.0]), e3, up, L, H, normal=n3, px_m=360, max_cams=10); v2 = g.ULTIMA_MASCARA.copy() if _c else np.zeros(i2.shape[:2], bool); h2 = v2.shape[0]
                    for q in tapa: v2[max(0, int(h2 - q[3] * 360)):max(0, int(h2 - q[2] * 360)), int(q[0] * 360):int(q[1] * 360)] = False
                    for q in ven + pue + cua + pasos: v2[max(0, int(h2 - (q["z1"] + 0.05) * 360)):max(0, int(h2 - (q["z0"] - 0.05) * 360)), max(0, int((q["u0"] - 0.05) * 360)):int((q["u1"] + 0.05) * 360)] = False
                    pz = baldosas.pieza(i2, v2, 360, dmin=0.05, dmax=0.7, minimo=0.6)
                    if pz and pz.get("acuerdo", 1.0) < 0.30: t.log(f"{w['nombre']}: algo se repite, pero sus {pz.get('piezas')} trozos no se parecen entre sí ({pz['acuerdo']}): no es azulejo"); pz = None      # (26 dic) el cristal rugoso de una puerta empapelaba la pared entera de rayas grises
                    if pz and not pz["giro"]: im_ = pz.pop("textura"); n_ = f"{w['nombre']}_pieza.png"; Image.fromarray(im_).save(t.ruta("texturas", n_)); w["pieza"] = dict(pz, img=n_); t.log(f"azulejo en {w['nombre']}: {pz}")
                except Exception as e_: t.log(f"azulejo: {e_}")
            if True:                                                          # dónde está libre esta pared, para mirar luego si su pintura tiene dibujo y si la recorre una moldura
                li_ = vista.copy(); h_ = li_.shape[0]; z_ = lambda v_: int(np.clip(h_ - v_ * 160, 0, h_))
                fu_ = lambda q: (q["u0"] - 0.12, q["u1"] + 0.12, q["z0"] - 0.12, q["z1"] + 0.12)
                for q in [q[:4] for q in tapa if q[5] != "cortina" or q[3] > 1.2] + [fu_(q) for q in ven + pue + cua + pasos + chi]: li_[z_(q[3]):z_(max(0, q[2])), max(0, int(q[0] * 160)):max(0, int(q[1] * 160))] = False
                if w.get("piedra"): li_[:, max(0, int((w["piedra"]["u0"] - 0.05) * 160)):int((w["piedra"]["u1"] + 0.05) * 160)] = False
                if CFG.get("papel_crecido", True) and not w.get("piedra"):    # (26 dic) hasta el canto de las cosas, por donde sigue siendo del mismo color
                    pe_ = vista.copy()
                    for q in [q[:4] for q in tapa if q[5] not in ("lampara_pie", "planta", "cortina") or q[5] == "cortina" and q[3] > 1.2] + [(q["u0"], q["u1"], q["z0"], q["z1"]) for q in ven + pue + cua + pasos + chi]: pe_[z_(q[3]):z_(max(0, q[2])), max(0, int(q[0] * 160)):max(0, int(q[1] * 160))] = False
                    try:
                        import papel
                        lp_ = papel.crecer(im, li_, pe_, 160)
                    except Exception as e_: lp_ = li_; t.log(f"papel, por el color: {type(e_).__name__} {e_}")
                else: lp_ = li_
                PAPELES[w["nombre"]] = (im, lp_.copy(), 160)                  # (25 dic) para el papel pintado, sin quitar lo que solo parece un cuadro o un espejo: sus pájaros y sus flores también lo parecen
                for q in [fu_(q) for q in h["cuadro"] + h["ventana"] + h["puerta"] + h["espejo"]]: li_[z_(q[3]):z_(max(0, q[2])), max(0, int(q[0] * 160)):max(0, int(q[1] * 160))] = False
                PAREDES[w["nombre"]] = (im, li_.copy(), 160)
            if col and CFG.get("aguas", True):
                li_[z_((rod or {}).get("alto", 0.12) + 0.05 if not EN_ else 0.15):] = False
                if w.get("franja"): li_[:z_(w["franja"]["z"] - 0.1)] = False
                li_[:, :int(0.06 * 160)] = False; li_[:, -int(0.06 * 160):] = False; AGUAS[w["nombre"]] = (im, li_, 160)
            t.log(f"{w['nombre']}: {'pintada ' + str(col) if col else ('casi no se ve' if col == [] else 'con su textura')} ({inf})")
        t.log(f"{w['nombre']}: {len(ven)} ventana(s), {len(pue)} puerta(s), {len(cua)} cuadro(s)"); TAPAS[w["nombre"]] = [tuple(float(k) for k in q[:4]) for q in tapa] + [(q["u0"], q["u1"], q.get("z0", 0.0), q["z1"]) for q in ven + pue + cua + pasos]
    if CFG.get("chimenea_mueble", True):                                      # (25 dic) la jamba de la chimenea con cosas encima parecía una lámpara de pie
        for w in esc["paredes"]:
            a_ = np.array(w["a"], float); e_ = np.array(w["b"], float) - a_; e_ = e_ / max(1e-6, np.hypot(*e_)); n_ = np.array([e_[1], -e_[0]])
            for q in [q for q in w.get("chimeneas") or [] if q.get("mueble")]:
                fu_ = [o for o in objs if o["tipo"] in ("lampara_pie", "columna") and o["caja"]["z0"] < 0.12 and q["u0"] - 0.03 < (np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a_) @ e_ < q["u1"] + 0.03 and -0.2 < (np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a_) @ n_ < q["mueble"]["saca"] + 0.16]
                if fu_: t.log("  era la jamba de la chimenea: " + ", ".join(o.get("nombre", o["tipo"]) for o in fu_)); objs[:] = [o for o in objs if not any(o is f_ for f_ in fu_)]
    if CFG.get("muretes", True):                                              # (24 dic) la pared adelantada con su repisa de debajo de una ventana
        try:
            import muretes
            nb_ = np.load(t.ruta("nube.npz")); muretes.poner(t, esc, nb_["xyz"], nb_["n"], cams)
        except Exception as e_: t.log(f"muretes: {e_}")
    if CFG.get("detalles_pared", True):                                       # (24 dic) apliques, interruptores, enchufes, termostato, reloj
        try:
            import detalles_pared
            detalles_pared.poner(t, esc, cams, TAPAS, cajas_en_foto, ims=ims)
        except Exception as e_: t.log(f"cosas pequeñas de la pared: {e_}")
        if CFG.get("adornos_pared", True) and ims:                            # (25 dic) un abanico, un plato, una corona: lo que cuelga y no es un rectángulo
            try:
                import adornos_pared
                def trozo_(n, u0, u1, z0, z1, p_):
                    w_ = next(q for q in esc["paredes"] if q["nombre"] == n); a_, b_ = np.array(w_["a"], float), np.array(w_["b"], float); e_ = (b_ - a_) / max(1e-6, float(np.hypot(*(b_ - a_)))); i_, c_ = g.textura_nitida(cams, np.array([*(a_ + e_ * u0), z0]), np.array([*e_, 0.0]), np.array([0, 0, 1.0]), u1 - u0, z1 - z0, normal=np.array([e_[1], -e_[0], 0.0]), px_m=p_, max_cams=8); return i_, g.ULTIMA_MASCARA.copy() if c_ else np.zeros(i_.shape[:2], bool)
                adornos_pared.poner(t, esc, ims, TAPAS, trozo_, cajas_en_frente)
            except Exception as e_: t.log(f"adornos de pared: {type(e_).__name__} {e_}")
        if CFG.get("enchufes_vistos", True) and CFG.get("menudo", True):      # (25 dic) y los enchufes que se ven en las demás fotos
            try:
                import paredes_vistas, menudo
                paredes_vistas.enchufes(t, esc, cams, menudo.mirar(t, cams), TAPAS)
            except Exception as e_: t.log(f"enchufes vistos: {type(e_).__name__} {e_}")
    if CFG.get("comprobar", True):                                            # (24 dic) lo inventado, fuera; y las lámparas de pared, a la pared
        try:
            import comprobar
            comprobar.lamparas_de_pared(t, esc, cams); objs = esc["objetos"]
        except Exception as e_: t.log(f"apliques: {e_}")
    if any(o.get("_estor") for o in objs): objs[:] = [o for o in objs if not o.get("_estor")]
    if CFG.get("pared_en_fotos", True):                                       # (24 dic) la pared que no enseña ningún trozo limpio en su foto enderezada
        import blancos
        for w in esc["paredes"]:
            if w.get("_lisa") != [] or math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1]) < 1.0: continue
            try: r_ = blancos.color_en_fotos(esc, cams, w)
            except Exception as e_: r_ = None; t.log(f"color de {w['nombre']}: {e_}")
            if r_: w["_lisa"] = r_[0]; t.log(f"{w['nombre']}: su color, de las fotos sueltas: {r_[0]} ({r_[1]:.1f} m² vistos)")
    try: techo(t, esc, cams)                                                  # (25 dic) antes que las paredes: su color dice con qué luz se han visto
    except Exception as e_: t.log(f"techo: {e_}")
    LUZ_TECHO[0] = luz_del_techo(esc["techo"].get("_medido")) if CFG.get("luz_del_techo", True) else None
    for o in objs:                                                            # (25 dic) las sillas pintadas, sin el color de la luz
        cr_, pa_ = o.pop("_pin_crudo", None), o.pop("_pastel", None)
        if not cr_ or (LUZ_TECHO[0] is None or not CFG.get("silla_sin_luz", True)) and not pa_: continue
        import sillas
        k_ = sillas.pintura_con_luz(cr_, LUZ_TECHO[0]) if LUZ_TECHO[0] is not None and CFG.get("silla_sin_luz", True) else list(o["color_patas"]); k_ = sillas.con_tono(k_, pa_) if pa_ else k_; t.log(f"{o.get('nombre')}: pintada de {k_} sin la luz de la casa (antes {o['color_patas']})"); o["color"] = list(k_) if o["color"] == o["color_patas"] else o["color"]; o["color_patas"] = k_
    _PASO_PARED.clear(); conocidas = [w["_lisa"] for w in esc["paredes"] if w.get("_lisa")]; t.log("COLOR crudo: " + "; ".join(f"{w['nombre']} {[int(v) for v in w['_lisa']]}" for w in esc["paredes"] if w.get("_lisa")) + f"; techo {esc['techo'].get('_medido')}"); json.dump(dict(paredes={w["nombre"]: [float(v) for v in w["_lisa"]] for w in esc["paredes"] if w.get("_lisa")}, techo=esc["techo"].get("_medido"), luz=esc.get("luz_fotos")), open(t.ruta("color_crudo.json"), "w"), default=lambda v: np.asarray(v).tolist())
    for w in esc["paredes"]:
        c = w.pop("_lisa", None)
        if c: w["color_liso"] = pintura(c); w["_crudo"] = list(c)
        elif c == [] and conocidas: w["color_liso"] = [int(v) for v in np.median(conocidas, 0)]
    seguir_paredes(t, esc, "pintura")
    if CFG.get("papel_pintado", True) and PAREDES:                            # (25 dic) papel pintado de verdad: su pieza entera, en su sitio
        try:
            import papel

            def nitida_(n, p_):
                w_ = next(q for q in esc["paredes"] if q["nombre"] == n); a_, b_ = np.array(w_["a"], float), np.array(w_["b"], float); L_ = float(np.hypot(*(b_ - a_))); e_ = (b_ - a_) / L_; i_, c_ = g.textura_nitida(cams, np.array([*a_, 0.0]), np.array([*e_, 0.0]), np.array([0, 0, 1.0]), L_, H, normal=np.array([e_[1], -e_[0], 0.0]), px_m=p_, max_cams=10); return i_, g.ULTIMA_MASCARA.copy() if c_ else np.zeros(i_.shape[:2], bool)
            if CFG.get("paredes_a_rayas", True):                              # (25 dic) a rayas de arriba abajo: papel o pintura
                try:
                    import rayas
                    rayas.poner(t, esc, PAPELES, pintura)
                except Exception as e_: t.log(f"paredes a rayas: {e_}")
            RAY_ = {w["nombre"] for w in esc["paredes"] if w.get("papel")}; papel.poner(t, esc, {n: q for n, q in PAPELES.items() if n not in RAY_}, cams, nitida_, pintura); [AGUAS.pop(w["nombre"], None) for w in esc["paredes"] if w.get("papel")]
            if CFG.get("papel_con_retales", True):                            # (29 dic) y al que no se le encuentra la pieza
                try: papel.con_retales(t, esc, PAPELES, cams, nitida_, pintura); [AGUAS.pop(w["nombre"], None) for w in esc["paredes"] if w.get("papel")]
                except Exception as e_: t.log(f"papel con retales: {type(e_).__name__} {e_}")
        except Exception as e_: t.log(f"papel pintado: {e_}")
    ENC_ = {q["pared"] for q in esc.get("encimeras", [])}                    # (24 dic) en la pared de la encimera apenas asoma pintura (azulejo, un panel oscuro, sombra de los muebles): cuenta menos
    CR0_ = {w["nombre"]: list(w["_crudo"]) for w in esc["paredes"] if w.get("_crudo")}
    if CFG.get("repartir_pinturas", True): repartir_pinturas(esc["paredes"], lambda w: math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1]) * (0.3 if w["nombre"] in ENC_ else 1.0), esc.get("luz_fotos"))
    seguir_paredes(t, esc, "repartir_pinturas")
    RZ_ = {w["nombre"]: sum(w["_crudo"]) / max(1.0, sum(esc["techo"]["_medido"])) for w in esc["paredes"] if w.get("_crudo")} if LUZ_TECHO[0] is not None else {}
    if LUZ_TECHO[0] is not None: t.log(f"luz de la casa, por el techo {[int(v) for v in esc['techo']['_medido']]}: × {np.round(LUZ_TECHO[0], 2).tolist()}; paredes " + ", ".join(sorted({str(w['color_liso']) for w in esc['paredes'] if w.get('color_liso')})))
    if zocalos:                                                               # (24 dic) casi todos son blancos o de madera: uno negruzco visto en un palmo de pared es la sombra de abajo
        cl_ = [r for r in zocalos if sum(r["color"]) > 3 * 105 or es_de_madera(r["color"])]; os_ = [r for r in zocalos if not any(r is q for q in cl_)]
        if os_ and sum(r["largo"] for r in os_) < max(1.6, 1.5 * sum(r["largo"] for r in cl_)): t.log(f"rodapié oscuro visto en {sum(r['largo'] for r in os_):.1f} m: es sombra, no cuenta"); zocalos = cl_
    if zocalos:
        esc["rodapie"] = dict(alto=float(np.median([r["alto"] for r in zocalos])), color=[int(v) for v in np.median([r["color"] for r in zocalos], 0)]); V_ = [r for r in zocalos if r.get("tinte")]; RF_ = []
        if CFG.get("rodapie_en_fotos", True):                                 # (24 dic) en las fotos sueltas se ve mucho más rodapié que en la pared enderezada
            try:
                import blancos
                RF_ = [r for r in blancos.rodapie_y_pared(esc, cams, X) if r["fotos"] >= 5]
                if RF_: V_ = [q for r in RF_ for q in [r] * max(1, int(round(r["largo"] * min(12, r["fotos"]) / 4)))]; t.log("rodapié en las fotos: " + "; ".join(f"{r['pared']} × {r['claro']:.2f} su pared (tinte {r['tinte']:.2f}; {r['largo']:.1f} m, {r['fotos']} fotos)" for r in RF_))
            except Exception as e_: RF_ = []; t.log(f"rodapié en las fotos: {e_}")
        cr_ = lambda c: (max(c) - min(c)) / max(1.0, max(c))
        if CFG.get("rodapie_por_mayoria", True) and RF_ and rodapie_como_la_pared(RF_) and cr_(esc["rodapie"]["color"]) >= 0.5: t.log(f"rodapié {esc['rodapie']['color']}: en las fotos sale del color de su pared o más claro en casi todas: pintado de blanco"); esc["rodapie"]["color"] = [234, 232, 227]
        if V_ and cr_(esc["rodapie"]["color"]) < 0.5 and rodapie_pintado(float(np.median([r["tinte"] for r in V_])), float(np.median([r["claro"] for r in V_]))) and (es_de_madera(esc["rodapie"]["color"]) or max(esc["rodapie"]["color"]) < 235): t.log(f"rodapié {esc['rodapie']['color']}: junto a su pared sale × {np.median([r['claro'] for r in V_]):.2f} y no más tostado ({np.median([r['tinte'] for r in V_]):.2f}): pintado de blanco"); esc["rodapie"]["color"] = [234, 232, 227]
        t.log(f"rodapié: {esc['rodapie']}")
        c = esc["rodapie"]["color"]; pd_ = [sum(w["color_liso"]) / 3 for w in esc["paredes"] if w.get("color_liso")]
        if max(c) - min(c) < 0.24 * max(c) and pd_ and sum(c) / 3 > np.median(pd_) + 12: esc["_luz"] = tinte_de_la_luz(c); esc["rodapie"]["color"] = [222, 220, 215]   # gris claro junto a una pared más oscura: es blanco en sombra
        elif max(c) - min(c) < 0.36 * max(c) and c[0] >= c[1] >= c[2] and pd_ and sum(c) / 3 > np.median(pd_) + 8 and sum(c) / 3 > 118: k_ = tono(c, 0.45); esc["rodapie"]["color"] = [int(min(245, v * 224 / max(k_))) for v in k_]; t.log(f"  rodapié claro con luz de bombilla: {esc['rodapie']['color']}")      # más claro que la pared y amarillento: pintura blanca o crema a la sombra y con luz cálida, no madera
        else:                                                                 # (24 dic) pardo a la sombra o con el reflejo de una moqueta roja: si las puertas, los cercos o las molduras de la casa son blancos, el rodapié también
            bl_ = sum(1 for w in esc["paredes"] for q in (w.get("puertas") or []) if min(q.get("color") or [0]) > 212) + sum(1 for w in esc["paredes"] for q in (w.get("ventanas") or []) if min(q.get("cerco") or [0]) > 212)
            if bl_ and not es_de_madera(c) and max(c) - min(c) < 0.33 * max(c) and sum(c) / 3 > 92: esc["rodapie"]["color"] = [233, 231, 226]; t.log(f"  rodapié blanco a la sombra ({bl_} puertas o cercos blancos)")
    if CFG.get("molduras", True) and PAREDES:
        try:
            import molduras
            M_, ro_ = molduras.poner(t, esc, PAREDES, H)
            for m_ in M_:                                                     # casi siempre van pintadas como el rodapié; si son de madera, de madera
                c_ = m_.pop("color", None)
                if m_.pop("oscura", False) and c_: m_["liston"] = [int(v_) for v_ in c_]; continue      # tira negra o de color, lisa
                if c_ and es_de_madera(c_) and max(c_) - min(c_) > 0.42 * max(c_): m_["madera"] = c_
            if ro_ and ro_["largo"] > 0.75:                                   # el canto del rodapié, visto como una raya seguida
                if esc.get("rodapie") and 0.09 < ro_["alto"] < 0.30 and ro_["alto"] > 1.4 * esc["rodapie"]["alto"]: esc["rodapie"]["alto"] = ro_["alto"]; t.log(f"rodapié alto, de {100 * ro_['alto']:.0f} cm")
                if not esc.get("rodapie"): esc["rodapie"] = dict(alto=ro_["alto"], color=[236, 235, 231]); t.log(f"rodapié de {100 * ro_['alto']:.0f} cm")
            if CFG.get("comprobar", True):
                import comprobar
                comprobar.molduras(t, esc, cams); M_ = esc.get("molduras") or []
            if esc.get("rodapie"): esc["rodapie"]["alto"] = max(esc["rodapie"]["alto"], 0.14 if any(m_["tipo"] in ("media", "alta") for m_ in M_) else 0.07)      # con molduras en la pared el rodapié nunca es una tira de 5 cm
        except Exception as e_: t.log(f"molduras: {e_}")
    if CFG.get("rodapie_alto_visto", True):                                  # (24 dic) su altura, con todos los trozos de pared de todas las fotos: en 42899714 salía de 23 cm y es de 14
        try:
            import blancos
            p_, n_ = blancos.perfil_de_abajo(esc, cams, X); r_ = blancos.escalon(p_) if p_ is not None and n_ >= 40 else None
            if r_ and esc.get("rodapie") and abs(r_[0] - esc["rodapie"]["alto"]) > 0.012: t.log(f"rodapié de {100 * r_[0]:.0f} cm (× {1 + r_[1]:.2f} la pared, {n_} trozos); había {100 * esc['rodapie']['alto']:.0f}"); esc["rodapie"]["alto"] = round(r_[0], 3)
            elif not r_ and p_ is not None and n_ >= 40 and (esc.get("rodapie") or {}).get("alto", 0) > 0.24:      # muy alto y en las fotos no se le ve el borde: es la sombra del suelo en la pared
                q_ = blancos.escalon(p_, 0.015, 22); t.log(f"rodapié de {100 * esc['rodapie']['alto']:.0f} cm sin borde a la vista ({n_} trozos): se queda en {100 * (q_[0] if q_ else 0.12):.0f}"); esc["rodapie"]["alto"] = round(q_[0], 3) if q_ else 0.12
            elif r_ and not esc.get("rodapie") and r_[1] > 0.08: esc["rodapie"] = dict(alto=round(r_[0], 3), color=[236, 235, 231]); t.log(f"rodapié de {100 * r_[0]:.0f} cm (× {1 + r_[1]:.2f} la pared, {n_} trozos)")
        except Exception as e_: t.log(f"altura del rodapié: {e_}")
    fr_ = [w["franja"] for w in esc["paredes"] if w.get("franja")]
    if len(fr_) >= 2: m_ = float(np.median([f["z"] for f in fr_])); fr_ = [f for f in fr_ if abs(f["z"] - m_) < 0.15]
    if len(fr_) >= 2 and H - float(np.median([f["z"] for f in fr_])) < 0.25:      # (24 dic) una franja de un palmo pegada al techo no es pintura: es el techo, que está un poco más bajo de lo calculado
        t.log(f"pared a dos colores desde {np.median([f['z'] for f in fr_]):.2f} m, con el techo a {H:.2f}: es el propio techo, no cuenta"); fr_ = []
        for m_ in [m_ for m_ in esc.get("molduras") or [] if m_["tipo"] == "techo"]: esc["molduras"].remove(m_)
    if len(fr_) >= 2 and franja_es_luz([f["color"] for f in fr_], [w.get("_crudo") or w["color_liso"] for w in esc["paredes"] if w.get("color_liso")]):
        t.log(f"pared a dos colores desde {np.median([f['z'] for f in fr_]):.2f} m, {[int(v) for v in np.median([f['color'] for f in fr_], 0)]}: es la misma pintura con otra luz, no cuenta"); fr_ = []
    if len(fr_) >= 2 and CFG.get("franja_en_fotos", True):                   # (24 dic) se inventaba una raya blanca a media pared en 6 de cada 13 casas: la costura entre dos fotos con distinta luz
        import blancos
        z_ = float(np.median([f["z"] for f in fr_])); s_ = blancos.salto_en(esc, cams, z_)
        if s_ is None or not blancos.es_salto(s_): t.log(f"pared a dos colores desde {z_:.2f} m: en las fotos sueltas no se ve el cambio ({s_}), no cuenta"); fr_ = []
        else: t.log(f"pared a dos colores desde {z_:.2f} m: comprobado en las fotos ({s_})")
    if len(fr_) < 2:
        for w in esc["paredes"]: w.pop("franja", None)
    else:                                                         # la franja alta da la vuelta a toda la habitación
        F = dict(z=float(np.median([f["z"] for f in fr_])), color=[int(v) for v in np.median([f["color"] for f in fr_], 0)]); t.log(f"pared a dos colores desde {F['z']:.2f} m: {F['color']}")
        for w in esc["paredes"]: w["franja"] = dict(F, color=pintura(F["color"]), _crudo=list(F["color"]))
    cv_ = CFG.get("cortinas_vistas", True) and cortinas_vistas(t, esc, det, ims, cams, X)
    if CFG.get("estores", True) and any(w.get("ventanas") for w in esc["paredes"]):
        try:
            import estores
            estores.poner(t, esc, cams, cajas_en_frente)
        except Exception as e_: t.log(f"estores: {e_}")
    if not cv_: cortinas_en_su_ventana(t, esc)
    if CFG.get("tela_de_las_sueltas", True) and any(o["tipo"] == "cortina" and not o.get("desde_fotos") for o in esc["objetos"]):
        try:
            import cortinas
            cortinas.tela_de_las_sueltas(t, esc["objetos"], cams)
        except Exception as e_: t.log(f"tela de las cortinas sueltas: {type(e_).__name__} {e_}")
    objs = esc["objetos"]
    for f in (suelo,):
        try: f(t, esc, cams)
        except Exception as e_: t.log(f"{f.__name__}: {e_}")
    if CFG.get("nevera_real", True):
        try:
            import neveras
            neveras.poner(t, objs, cams, cajas_en_frente)
        except Exception as e_: t.log(f"neveras: {e_}")
    if CFG.get("radiadores", True):
        try:
            import radiadores
            radiadores.poner(t, esc, cams, X, cajas_en_foto)
        except Exception as e_: t.log(f"radiadores: {e_}")
    if CFG.get("hojas_de_paso", True):                                       # los pasos que han salido al mirar las paredes, y la puerta «cerrada» que era esta misma hoja apoyada en la pared
        try:
            import hojas
            if hojas.poner(t, esc, cams, X.astype(float), N.astype(float)) and CFG.get("hoja_abierta", True):
                import puertas
                for o_ in objs:
                    if o_.get("de_paso") and not o_.get("hoja"): puertas.hoja_abierta(t, o_, cams, cajas_en_frente, X=X)
            hojas.repetidas(t, esc)
        except Exception as e_: t.log(f"hojas de los pasos: {type(e_).__name__} {e_}")
    if CFG.get("banos", True) and any(o["tipo"] in ("inodoro", "lavabo", "banera") for o in objs):      # (25 dic) de qué clase es cada pieza del baño, y la ducha de cristales
        try:
            import banos
            banos.poner(t, esc, cams, cajas_en_foto, X)
        except Exception as e_: t.log(f"baño: {e_}")
        if CFG.get("ducha_alicatada", True):
            try:
                import ducha_alicatada
                ducha_alicatada.poner(t, esc, cams)
            except Exception as e_: t.log(f"ducha alicatada: {type(e_).__name__} {e_}")
    if CFG.get("especies", True):
        try:
            import plantas
            plantas.poner(t, esc, cams, X)
        except Exception as e_: t.log(f"qué planta es: {e_}")
    if CFG.get("cosas_encima", True):
        try:
            import cosas
            AL_ = []
            if CFG.get("altavoces", True):                                    # (25 dic) la «tele» de treinta centímetros de la mesilla
                try:
                    import segunda_opinion
                    AL_ = segunda_opinion.altavoces(t, esc, cams, X)
                except Exception as e_: t.log(f"altavoces: {type(e_).__name__} {e_}")
            if CFG.get("baldas_en_la_pared", True):                           # (29 dic) las baldas, para que los libros y las cajas tengan dónde apoyarse
                try:
                    import baldas
                    baldas.poner(t, esc, cams, X, cajas_en_frente)
                except Exception as e_: t.log(f"baldas: {type(e_).__name__} {e_}")
            cosas.poner(t, esc, cams, cajas_en_frente)
            if AL_: segunda_opinion.poner_altavoces(t, esc, cams, AL_)
            if CFG.get("tapas_de_mesa", True):                                # (25 dic) y su foto, quitando lo que tiene encima: los tablones, el ganchillo
                import tapas
                tapas.fotos(t, esc, cams, X)
                if CFG.get("camino_de_mesa", True):
                    import mesas
                    C_ = np.load(t.ruta("nube.npz"))["rgb"]
                    if len(C_) == len(X): mesas.camino_de_mesa(t, esc["objetos"], cams, X, C_)
        except Exception as e_:
            import traceback; t.log("cosas: " + traceback.format_exc())
    # el hueco de una puerta abierta da «columnas» falsas (el canto de la hoja, el marco)
    P_ = [(np.array(w["a"], float), (np.array(w["b"], float) - w["a"]) / np.hypot(*(np.array(w["b"], float) - w["a"])), q) for w in esc["paredes"] for q in w.get("puertas", [])]
    def junto_a_puerta(o):
        p = np.array([o["caja"]["cx"], o["caja"]["cy"]]); return any(q["u0"] - 0.45 < (p - a) @ eu < q["u1"] + 0.45 and (p - a) @ np.array([eu[1], -eu[0]]) < 0.5 for a, eu, q in P_)
    VE = [(np.array(w["a"], float), (np.array(w["b"], float) - w["a"]) / np.hypot(*(np.array(w["b"], float) - w["a"])), q) for w in esc["paredes"] for q in w.get("ventanas", [])]
    def en_ventana(o):
        p = np.array([o["caja"]["cx"], o["caja"]["cy"]]); return any(q["u0"] < (p - a) @ eu < q["u1"] and (p - a) @ np.array([eu[1], -eu[0]]) < 0.7 for a, eu, q in VE)
    def no_pintada(o):                                                        # se mira su cara más ancha: si no es lisa y del tono de alguna pared, no es una columna
        if not conocidas: return False
        fr = cara_frente(o["caja"], B); c = g.cara(o["caja"], fr); im, cob = g.textura_nitida(cams, *c[:5], normal=c[5], px_m=120); v = g.ULTIMA_MASCARA
        if cob < 0.25: return False
        q = im[v].astype(float); m_ = np.median(q, 0); return float(np.percentile(np.abs(q - m_).mean(1), 70)) > 24 or min(np.abs(m_ - c_).mean() for c_ in conocidas) > 45
    def es_la_pared(o):                                                       # (24 dic) sobresale menos de un palmo de la pared en la que está metida: es la propia pared, medida con unos centímetros de error
        b = o["caja"]; E_ = np.array([esquina_mundo(b, sx * b["sx"] / 2, sy * b["sy"] / 2) for sx in (-1, 1) for sy in (-1, 1)])
        for w in esc["paredes"]:
            a_ = np.array(w["a"], float); v_ = np.array(w["b"], float) - a_; L_ = float(np.hypot(*v_)); u_ = v_ / L_; d_ = (E_ - a_) @ np.array([u_[1], -u_[0]]); x_ = (E_ - a_) @ u_
            if d_.min() < 0.05 and d_.max() < 0.12 and x_.min() > -0.15 and x_.max() < L_ + 0.15: return True
        return False
    fuera = [o for o in objs if o.get("columna", o.get("nombre") == "columna") and not o.get("tabique") and (junto_a_puerta(o) or en_ventana(o) or no_pintada(o) or es_la_pared(o))]; objs[:] = [o for o in objs if not any(o is f for f in fuera)]
    for o in objs:
        if (o.get("columna") or o.get("nombre") == "columna") and conocidas:
            
            def a_muro(w): a_, b_ = np.array(w["a"], float), np.array(w["b"], float); e_ = b_ - a_; k_ = np.clip((np.array([o["caja"]["cx"], o["caja"]["cy"]]) - a_) @ e_ / max(1e-9, e_ @ e_), 0, 1); return float(np.hypot(*(a_ + e_ * k_ - [o["caja"]["cx"], o["caja"]["cy"]])))
            w = min(esc["paredes"], key=a_muro); w = w if w.get("color_liso") else None
            if w: o["texturas"] = {}; o["pintada_como"] = w["nombre"]
    if fuera: t.log(f"columnas falsas (puerta, ventana o no son pared): {len(fuera)}")
    # las paredes de un tono parecido son la misma pintura (la cámara cambia la exposición de una a otra): vale el color de la más clara
    lis = [w for w in esc["paredes"] if w.get("color_liso")]
    if len(lis) > 1:
        M = max((w["color_liso"] for w in lis), key=sum)
        for w in lis:
            c = np.array(w["color_liso"], float); k = c * (sum(M) / max(1.0, c.sum()))
            if np.abs(c - M).mean() < 55 and np.abs(k - M).max() < 24: w["color_liso"] = list(M)
    TECHO_ME = esc["techo"].get("_medido")
    seguir_paredes(t, esc, "igualar parecidas")
    ref = [w["color_liso"] for w in lis if sum(w["color_liso"]) > 3 * 178] or ([esc["techo"].pop("_medido")] if esc["techo"].get("_medido") else [])
    bl_ = max(ref, key=sum) if ref else None; oscura = bool(lis) and max(sum(w["color_liso"]) for w in lis) < 3 * 165 and not (bl_ and max(sum(w["color_liso"]) for w in lis) > 0.74 * sum(bl_))   # paredes oscuras: se quedan oscuras. (24 dic) si el techo blanco sale igual de apagado, no es la pared: es que hay poca luz
    luz = esc.pop("_luz", None)
    if luz is not None and CFG.get("balance_de_blancos", True):               # (23 dic noche) bombillas: se quita su tono a todo lo medido; la madera, a medias (es cálida de por sí)
        for w in esc["paredes"]:
            if w.get("color_liso") and w.get("_crudo"): w["color_liso"] = list(w["_crudo"])
            if (w.get("franja") or {}).get("_crudo"): w["franja"]["color"] = tono(w["franja"]["_crudo"], 0.5)   # pintura clara junto al techo: recibe de lleno la bombilla
        wb_ = lambda c: sin_tono_de_bombilla(c, luz ** 0.4 if es_de_madera(c) else luz); t.log(f"luz de las fotos: ganancia {np.round(luz, 2).tolist()}")
    else: wb_ = lambda c: c
    for w in esc["paredes"]: w.pop("_crudo", None); (w.get("franja") or {}).pop("_crudo", None)
    if luz is not None and not ref: ref = [[226, 226, 226]]
    seguir_paredes(t, esc, "luz de las fotos")
    if ref:                                                                   # la pintura más clara (o el techo, si las paredes son oscuras) marca el blanco de la casa: todo sube o baja con ella
        M = max(ref, key=sum); f = float(np.clip(226.0 / max(M), 0.85, 1.0 if oscura else 1.35)); up_ = lambda c: subir(wb_(c), f)
        for w in esc["paredes"]:
            if w.get("color_liso"): w["color_liso"] = up_(w["color_liso"])
            if w.get("franja"): w["franja"]["color"] = up_(w["franja"]["color"])
            for q in w.get("galerias", []) + (w.get("paneles") or []): q["color"] = up_(q["color"])
            for q in w.get("estores") or []:
                if min(q["color"]) < 228: q["color"] = up_(q["color"])        # (el blanco de una persiana ya es blanco)
            for q in w.get("puertas", []):
                q["color"] = up_(q.get("color", (226, 224, 220)))
                if q.get("cerco"): q["cerco"] = up_(q["cerco"])
                if q.get("foto"): aclarar(t, q["foto"], up_)
            for q in w.get("vanos") or []:                                    # (26 dic) y lo que se ve por la puerta
                if q.get("cerco") and min(q["cerco"]) < 225: c_ = up_(q["cerco"]); q["cerco"] = [238, 237, 233] if min(c_) > 128 and max(c_) - min(c_) < 0.3 * max(c_) else c_
                D_ = q.get("detras")
                if D_:
                    for f_ in D_["img"].values(): aclarar(t, f_, up_)
                    D_["color"] = {k_: up_(c_) for k_, c_ in D_["color"].items()}
        for q in esc.get("encimeras", []): q["color"] = color_de_encimera(up_(q["color"]), q.get("que"))
        for o in objs:
            if o.get("isla") and esc.get("encimeras"): o["isla"].update(color=list(esc["encimeras"][0]["color"]), que=esc["encimeras"][0].get("que"))
        for q in esc.get("cosas") or []:
            for k_ in ("color", "maceta"):
                if q.get(k_): q[k_] = up_(q[k_])
        if (esc.get("rodapie") or {}).get("color"): esc["rodapie"]["color"] = subir(esc["rodapie"]["color"], f)
        fr_ = lambda S, c: tono(c, 0.72) if S.get("baldosa") and c[0] >= c[1] >= c[2] else c      # una baldosa clara con luz de bombilla no es naranja
        if esc["suelo"].get("color"): esc["suelo"]["color"] = fr_(esc["suelo"], up_(esc["suelo"]["color"]))
        if esc["suelo"].get("baldosa"): esc["suelo"]["baldosa"]["junta"] = fr_(esc["suelo"], up_(esc["suelo"]["baldosa"]["junta"])); pintar_suelo(t, esc["suelo"])
        for z_ in esc["suelo"].get("zonas") or []:
            z_["color"] = fr_(z_, up_(z_["color"]))
            if z_.get("baldosa"): z_["baldosa"]["junta"] = fr_(z_, up_(z_["baldosa"]["junta"])); pintar_suelo(t, z_, "2")
        for q in esc.get("encimeras", []):
            if q.get("frente_liso"): q["frente_liso"]["color"] = tono(up_(q["frente_liso"]["color"]), 0.45)
        AL_ = {}
        for w in esc["paredes"]:                                              # el azulejo sube o baja con el blanco de la casa, como lo demás
            q = w.get("alicatado")
            if not q or q.get("al_blanco"): continue                       # (el que ya se ha llevado al blanco pieza a pieza, azulejo_dibujo.py, está bien como está)
            if q["img"] not in AL_:
                k_ = np.array(up_(q["color"]), float) / np.maximum(1, np.array(q["color"], float)); r_ = t.ruta("texturas", q["img"]); Image.fromarray(np.clip(np.asarray(Image.open(r_).convert("RGB")).astype(float) * k_, 0, 250).astype(np.uint8)).save(r_); AL_[q["img"]] = True
            q["color"], q["junta"] = up_(q["color"]), up_(q["junta"])
        if any(q.get("azulejo") for q in esc.get("encimeras", [])):
            import cocina
            az_ = next(q["azulejo"] for q in esc["encimeras"] if q.get("azulejo")); az_ = dict(az_, color=up_(az_["color"]), junta=up_(az_["junta"])); Image.fromarray(cocina.pintar_azulejo(az_)).save(t.ruta("texturas", az_["img"]))
            for q in esc["encimeras"]:
                if q.get("azulejo"): q["azulejo"].update(color=az_["color"], junta=az_["junta"])
        for f_ in {o["texturas"]["tela_cortina"] for o in objs if (o.get("texturas") or {}).get("tela_cortina")}: aclarar(t, f_, up_)
        for f_ in {q["img"] for o in objs for q in (o.get("cama") or {}).get("almohadas") or [] if q.get("img")}: aclarar(t, f_, up_)
        for o in objs:
            for q in ("color", "color_tablero", "color_patas", "color_huella", "color_lados", "color_tapa", "color_frente"):
                if o.get(q): o[q] = up_(o[q])
            for p in o.get("paneles") or []:
                if p.get("color"): p["color"] = up_(p["color"])
            if o.get("acabado") in ("brillo", "mate"):                        # (24 dic) lacado, no madera: lo tostado de un color oscuro o de un blanco es la luz
                lq_ = lambda c: tono(c, 0.45 if sum(c) < 345 or min(c) > 150 else 0.75) if c[0] >= c[1] >= c[2] else c
                if o.get("color_frente") and min(o["color_frente"]) > 150: o["_sin_lavar"] = dict(color_frente=list(o["color_frente"]), color=list(o.get("color") or o["color_frente"]), color_lados=list(o.get("color_lados") or o["color_frente"]), paneles=[list(p["color"]) if p.get("color") else None for p in o.get("paneles") or []])      # (31 dic) por si luego resulta que la cocina es crema (cocina.de_color_crema)
                for q in ("color", "color_lados", "color_frente"):
                    if o.get(q): o[q] = lq_(o[q])
                for p in o.get("paneles") or []:
                    if p.get("color"): p["color"] = lq_(p["color"])
            if o.get("colores"): o["colores"] = [up_(c) for c in o["colores"]]
            for q in o.get("cojines") or []: q["color"] = up_(q["color"])
            for c in (o.get("cajones") or {}).get("cuerpos", []):
                for p in c["paneles"]:
                    if p.get("color"): p["color"] = up_(p["color"])
            for q in (o.get("cama") or {}).get("almohadas") or []: q["color"] = up_(q["color"])
            if (o.get("cama") or {}).get("color_cabecero"): o["cama"]["color_cabecero"] = up_(o["cama"]["color_cabecero"])
            for q in ("color_almohada", "color_base", "color_colcha", "color_brazos"):
                if (o.get("cama") or {}).get(q): o["cama"][q] = up_(o["cama"][q])
        t.log(f"blanco de la casa: × {f:.2f}")
    if zocalos: t.log("rodapiés vistos: " + "; ".join(f"{r['pared']} {r['largo']:.2f} m {r['color']}" + (f" (× {r['claro']:.2f} su pared, tinte {r['tinte']:.2f})" if r.get("claro") else " (sin comparar)") for r in zocalos))
    CP0_ = {w["nombre"]: list(w["color_liso"]) for w in esc["paredes"] if w.get("color_liso")}
    seguir_paredes(t, esc, "blanco de la casa")
    if os.path.exists(t.ruta("color_crudo.json")): c_ = json.load(open(t.ruta("color_crudo.json"))); c_["antes"] = CP0_; json.dump(c_, open(t.ruta("color_crudo.json"), "w"))
    ZB_ = False
    if CFG.get("zocalo_de_baldosa", True) and zocalos and esc.get("rodapie"):
        try:
            import suelo_blanco
            ZB_ = suelo_blanco.zocalo_de_baldosa(zocalos, esc["suelo"], [S_["color"] for S_ in [esc["suelo"]] + (esc["suelo"].get("zonas") or []) if S_.get("color")])
            if ZB_: esc["rodapie"]["color"] = [int(v * 0.6) for v in esc["suelo"]["color"]]; t.log("el rodapié es de la misma baldosa que el suelo, no madera pintada de blanco")      # (oscuro hasta que se sepa el color del suelo: así nadie lo toma por blanco)
        except Exception as e_: t.log(f"zócalo de baldosa: {type(e_).__name__} {e_}")
    if CFG.get("pared_por_rodapie", True) and zocalos and min((esc.get("rodapie") or {}).get("color") or [0]) > 200:
        for a_, b_, la_, k_ in paredes_por_rodapie(esc["paredes"], RF_ or zocalos, techo=RZ_): t.log(f"pared {list(a_)}: junto a su rodapié blanco ({la_:.1f} m) sale × {1 / k_:.2f}: su color de verdad es {list(b_)}")
    if zocalos and esc.get("rodapie") and es_de_madera(esc["rodapie"]["color"]) and min(esc["rodapie"]["color"]) < 190:
        c_ = rodapie_de_madera(zocalos, esc["paredes"])
        if c_: t.log(f"rodapié de madera: {esc['rodapie']['color']} → {c_}, por lo que se aparta de su pared"); esc["rodapie"]["color"] = c_
    if CFG.get("techo_blanco", True) and esc["techo"].get("color_liso") and TECHO_ME:
        n_ = techo_blanco(TECHO_ME, [w["color_liso"] for w in esc["paredes"] if w.get("color_liso")])
        if n_: t.log(f"techo {esc['techo']['color_liso']} (en las fotos {list(TECHO_ME)}): blanco, {n_}"); esc["techo"]["color_liso"] = n_
    if CFG.get("pared_blanco", True):                                         # (25 dic) y con el radiador o el cerco de la puerta, que son blancos y tienen su misma luz
        try:
            import pared_blanco
            if not (CFG.get("pintura_oscura", True) and pared_blanco.oscuras(t, esc, cams)) and not (CFG.get("no_tan_clara", True) and pared_blanco.no_tan_clara(t, esc, cams)): pared_blanco.aplicar(t, esc, cams, techo=TECHO_ME)
            if CFG.get("pintura_clara_igual", True): pared_blanco.claras(t, esc, cams)
            if CFG.get("blanca_como_su_rodapie", True): pared_blanco.blanca_como_su_rodapie(t, esc, cams)
            if CFG.get("oscura_con_brillo", True): [AGUAS.pop(n_, None) for n_ in pared_blanco.oscura_con_brillo(t, esc, cams)]
            if CFG.get("muebles_y_blanco", True): pared_blanco.muebles(t, esc, cams, X, IX)
            if CFG.get("suelo_blanco", True):                                 # (25 dic) y el suelo, con el rodapié
                import suelo_blanco
                suelo_blanco.aplicar(t, esc, cams, techo=TECHO_ME)
        except Exception as e_: t.log(f"pared junto a lo blanco: {type(e_).__name__} {e_}")
    seguir_paredes(t, esc, "rodapie y blanco de al lado")
    if ZB_:
        try:
            S_ = esc["suelo"]; Z_ = S_.get("zonas") or []
            if len(Z_) == 1 and Z_[0].get("baldosa") and suelo_blanco.zocalo_de_baldosa(zocalos, S_, [Z_[0]["color"]]): S_.pop("zonas"); t.log("  y los dos suelos, del mismo tono que el zócalo, son uno solo")
            n_ = suelo_blanco.tono_por_su_zocalo(zocalos, S_["color"], next((w["color_liso"] for w in esc["paredes"] if w["nombre"] == max(zocalos, key=lambda z: z["largo"])["pared"]), None))
            if n_ != [int(v) for v in S_["color"]]: k_ = np.array(n_, float) / np.maximum(3, np.array(S_["color"], float)); t.log(f"  suelo {[int(v) for v in S_['color']]} → {n_}, con el tono de su zócalo junto a la pared blanca"); S_["color"] = n_; S_["baldosa"]["junta"] = [int(v) for v in np.clip(np.array(S_["baldosa"]["junta"], float) * k_, 0, 248)]; pintar_suelo(t, S_)
        except Exception as e_: t.log(f"suelo con su zócalo: {type(e_).__name__} {e_}")
        esc["rodapie"].update(color=[int(v) for v in esc["suelo"]["color"]], baldosa=True)
    if CFG.get("pared_por_techo", True):
        try:
            import pared_blanco
            pared_blanco.por_el_techo(t, esc, CR0_, TECHO_ME, CP0_)
        except Exception as e_: t.log(f"pared por el techo: {type(e_).__name__} {e_}")
    seguir_paredes(t, esc, "techo blanco")
    misma_pintura(esc["paredes"])
    X_f = np.load(t.ruta("nube.npz"))["xyz"].astype(float)                    # (30 dic) estos van al final: necesitan las encimeras, los frentes y las ventanas ya puestos (estaban al principio y en la ronda 16 no hacían nada)
    if CFG.get("encimeras_de_madera", True):                                  # (31 dic) va ANTES de quitar los reflejos (muebles_claros), que por eso se salta las de madera
        try:
            import cocina as co_
            co_.encimeras_de_madera(t, esc, cams, X_f)
        except Exception as e_: t.log(f"encimeras de madera: {type(e_).__name__} {e_}")
    if CFG.get("filetes", True):
        try:
            import filetes
            filetes.poner(t, esc["objetos"], lambda f: np.asarray(Image.open(t.ruta("texturas", f)).convert("RGB")) if os.path.exists(t.ruta("texturas", f)) else None)
        except Exception as e_: t.log(f"filetes: {type(e_).__name__} {e_}")
    if CFG.get("empotrados", True):                                           # (31 dic, Pol) armarios metidos en la pared, con su hueco
        try:
            import empotrados
            z_ = np.load(t.ruta("nube.npz")); empotrados.poner(t, esc, z_["xyz"].astype(float), z_["rgb"])
        except Exception as e_: t.log(f"empotrados: {type(e_).__name__} {e_}")
    if CFG.get("puertas_lamas", True):
        try:
            import puertas_lamas
            puertas_lamas.poner(t, esc["objetos"], lambda f: np.asarray(Image.open(t.ruta("texturas", f)).convert("RGB")) if os.path.exists(t.ruta("texturas", f)) else None)
        except Exception as e_: t.log(f"puertas de lamas: {type(e_).__name__} {e_}")
    if CFG.get("silla_de_malla", True):
        try:
            import sillas
            sillas.de_malla(t, esc["objetos"], cams, X_f)
        except Exception as e_: t.log(f"sillas de malla: {type(e_).__name__} {e_}")
    if CFG.get("cocina_crema", True) and esc.get("encimeras"):
        try:
            import cocina as co_
            co_.de_color_crema(t, esc["objetos"], cams, X_f); co_.fregaderos(t, esc, cams, X_f); co_.su_mueble(esc["objetos"])
        except Exception as e_: t.log(f"cocina crema: {type(e_).__name__} {e_}")
    if CFG.get("espejados", True):                                            # (30 dic) la cajonera de frentes de espejo
        try:
            import espejados
            espejados.poner(t, esc["objetos"], cams, X_f)
        except Exception as e_: t.log(f"espejados: {type(e_).__name__} {e_}")
    if CFG.get("acento_oscuro", True):
        try:
            import pared_blanco
            ac_ = pared_blanco.acento_oscuro(t, esc, cams); ac_ += pared_blanco.las_otras_oscuras(t, esc, ac_); [AGUAS.pop(n_, None) for n_ in ac_]
        except Exception as e_: t.log(f"pared de acento: {type(e_).__name__} {e_}")
    if CFG.get("muebles_claros", True):
        try:
            import blancos
            blancos.rematar(t, esc)
            import mesas
            mesas.rematar(t, objs)
            if CFG.get("tapa_sin_reflejo", True):                             # (30 dic)
                import tapas
                tapas.sin_reflejo(t, objs, cams, X_f)
            if esc.get("luz_fotos"):
                import luz
                luz.maderas(t, objs)
            if CFG.get("encimera_sin_reflejos", True) and esc.get("encimeras") and not esc["encimeras"][0].get("negra") and not all(q.get("que") == "madera" and q.get("medido") for q in esc["encimeras"]):
                n_ = np.load(t.ruta("nube.npz")); c_ = blancos.encimera_sin_reflejos(t, esc, cams, n_["xyz"], n_["n"])
                if c_:
                    t.log(f"encimera {esc['encimeras'][0]['color']}: sin los reflejos es más oscura: {c_}")
                    for q in esc["encimeras"]:
                        if q.get("que") != "madera" or not CFG.get("encimeras_de_madera", True): q["color"] = list(c_)      # (31 dic) la que se miró sola y es de madera ya tiene su color: aquí volvía a salir verdosa (47334597, ronda 17)
                    for o in objs:
                        if o.get("isla"): o["isla"]["color"] = list(c_)
        except Exception as e_: t.log(f"muebles claros: {e_}")
    EN_ = {q["pared"] for q in esc.get("encimeras", [])}; otras = [w for w in esc["paredes"] if w["nombre"] not in EN_ and w.get("color_liso")]
    if EN_ and otras:                                                         # en la pared de la encimera apenas asoma pintura entre muebles, azulejo y campana: si sale mucho más oscura que las demás, es que no era pintura
        lg = lambda w: math.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1]); ref_ = max(otras, key=lg)["color_liso"]
        for w in esc["paredes"]:
            if w["nombre"] in EN_ and w.get("color_liso") and (sum(w["color_liso"]) < 0.8 * sum(ref_) or lg(w) < 0.8): w["color_liso"] = list(ref_)
    for o in objs:
        w = next((w for w in esc["paredes"] if w["nombre"] == o.get("pintada_como")), None)
        if w: o["color"] = list(w["color_liso"]); o["franja"] = w.get("franja")
        if o["tipo"] in ("silla", "sofa", "sillon") and o.get("color") and o["color"][2] > o["color"][0] and max(o["color"]) - min(o["color"]) < 0.2 * max(o["color"]): o["color"] = tono(o["color"], 0.35)   # gris azulado por la luz de la ventana
    for o in objs:
        if o["tipo"] == "electrodomestico" and o.get("color") and max(o["color"]) - min(o["color"]) < 0.45 * max(o["color"]): o["color"] = tono(o["color"], 0.25)
        if o["tipo"] == "radiador" and o.get("color") and max(o["color"]) - min(o["color"]) < 0.42 * max(o["color"]) and sum(o["color"]) > 170: o["color"] = [238, 237, 233]      # (24 dic) debajo de la ventana y a contraluz sale gris o verdoso; casi todos son blancos
    if CFG.get("sillas_vistas", True):
        try:
            import sillas
            n_ = sillas.a_juego(objs)
            if n_: t.log(f"sillas a juego: {n_} con el color de las demás")
        except Exception as e_: t.log(f"sillas a juego: {e_}")
        for o in objs: o.pop("_juego", None); o.pop("_silla", None); o.pop("_tapiceria", None); o.pop("_sin_lavar", None)
    for tp in ("silla", "sofa", "sillon"):                                    # dos iguales de tamaño y tono parecido son del mismo juego
        G_ = [o for o in objs if o["tipo"] == tp and o.get("color")]
        if len(G_) > 1:
            m_ = np.median([o["color"] for o in G_], 0); d0 = sorted((G_[0]["caja"]["sx"], G_[0]["caja"]["sy"]))
            for o in G_:
                d_ = sorted((o["caja"]["sx"], o["caja"]["sy"])); c_ = np.array(o["color"], float); k_ = c_ * (m_.sum() / max(1.0, c_.sum()))
                if max(abs(a - b) for a, b in zip(d_, d0)) < 0.25 and np.abs(k_ - m_).max() < 16 and np.abs(c_ - m_).mean() < 34: o["color"] = [int(v) for v in m_]
    esc.pop("_de_pie", None)
    if CFG.get("cuadros_luz", True):
        try:
            n_ = cuadros.a_la_luz(esc["paredes"], lambda f: t.ruta("texturas", f))
            if n_: t.log(f"cuadros: {n_} llevados a la luz de su pared")
            if any(w.get("adornos") for w in esc["paredes"]):
                import adornos_pared
                adornos_pared.a_la_luz(esc["paredes"], lambda f: t.ruta("texturas", f))
        except Exception as e_: t.log(f"luz de los cuadros: {e_}")
    for w in esc["paredes"]:
        for c in (w.get("cuadros") or []) + (w.get("adornos") or []): c.pop("_anillo", None)
    if AGUAS and CFG.get("aguas", True):                                      # (24 dic) estucados, esponjados y papeles lisos: su dibujo suave encima del color
        try:
            import aguas
            aguas.sin_cabeceros(esc, AGUAS); aguas.paredes(t, esc, cams, AGUAS)
        except Exception as e_: t.log(f"aguas: {e_}")
    esc["techo"].pop("_medido", None)
    if CFG.get("comprobar", True):                                            # lo que ha añadido el detalle (lámparas del techo, cortinas, alfombras, radiadores): ¿está?
        try:
            import comprobar
            comprobar.objetos(t, objs, cams, suelo=esc["suelo"].get("tipo"))
        except Exception as e_: t.log(f"comprobar: {e_}")
    if CFG.get("alfombra_de_verdad", True):
        try:
            import alfombras
            for o in [o for o in objs if alfombras.como_la_moqueta(o, esc["suelo"])]: objs[:] = [q for q in objs if q is not o]; t.log(f"{o.get('nombre')}: del color de la moqueta ({o['color']} y {esc['suelo']['color']}) y sin dibujo: es la moqueta, fuera")
        except Exception as e_: t.log(f"alfombra y moqueta: {e_}")
    if CFG.get("puertas_de_mueble", True):
        try:
            import sitio
            objs[:] = sitio.puertas_de_mueble(t, objs)
        except Exception as e_: t.log(f"puertas de mueble: {type(e_).__name__} {e_}")
    if CFG.get("en_su_sitio", True):                                          # (29 dic) lo que la vista atraviesa no está ahí: las cortinas, en sus hojas de verdad; y los muebles macizos cruzados, donde topa la vista
        try:
            import sitio
            R_ = sitio.rayos(cams)
            if len(R_[0]) > 5000 and CFG.get("brazos_de_verdad", True): sitio.brazos(t, objs, sitio.rayos(cams, 90, 60, 45))
            if len(R_[0]) > 5000: objs[:] = sitio.a_su_sitio(t, sitio.cortinas(t, objs, R_), R_, (esc.get("medidas") or {}).get("espejos"))
        except Exception as e_: t.log(f"en su sitio: {type(e_).__name__} {e_}")
    if CFG.get("cortina_delante", True) and any(o["tipo"] == "radiador" for o in objs):
        import sitio
        sitio.cortina_delante(t, objs)
    if CFG.get("sofa_medido", True) and any(o["tipo"] in ("sofa", "sillon") for o in objs):      # (29 dic) el asiento y los brazos, a su altura de verdad
        try:
            import sofa_medido
            sofa_medido.poner(t, objs, np.load(t.ruta("nube.npz"))["xyz"])
        except Exception as e_: t.log(f"sofá medido: {type(e_).__name__} {e_}")
    if CFG.get("sin_dueno", True):
        try:
            import sitio, sin_dueno
            R_ = sitio.rayos(cams, 90); M_ = esc.get("medidas") or {}
            if len(R_[0]) > 5000 and CFG.get("sigue_detras", True): sin_dueno.seguir_paredes(t, objs, R_, esc["paredes"], float(M_.get("alto") or 2.5))
            if len(R_[0]) > 5000: sin_dueno.poner(t, objs, R_, cams, [(w["a"], w["b"]) for w in esc["paredes"]], M_.get("planta"), M_.get("alto") or 2.5, sin_dueno.TARDE)
        except Exception as e_: t.log(f"sin dueño: {type(e_).__name__} {e_}")
    if CFG.get("sofa_de_esquina", True):                                      # (30 dic)
        try:
            import sofas_esquina
            sofas_esquina.poner(t, objs, cams, X)
        except Exception as e_: t.log(f"sofá de esquina: {type(e_).__name__} {e_}")
    if CFG.get("sillas_donde_se_vieron", True):                               # (30 dic, Pol: «no se acaban de poner bien ajustadas a la mesa»)
        try:
            import sillas_sitio
            sillas_sitio.poner(t, objs, esc["medidas"]["caja"].get("muros"), esc.get("cosas"))
        except Exception as e_: t.log(f"sillas donde se vieron: {type(e_).__name__} {e_}")
    if CFG.get("sillas_con_aire", True):
        try:
            import sillas
            sillas.con_aire(t, objs)
        except Exception as e_: t.log(f"sillas con aire: {e_}")
    if CFG.get("choques", True):                                              # (24 dic, Pol: «papeleras atravesando objetos») nada atraviesa nada
        try:
            import choques
            from techos import dentro as dentro_
            choques.separar(t, esc, lambda x, y: dentro_((x, y), esc["medidas"]["caja"], 0.0))
        except Exception as e_: t.log(f"choques: {e_}")
    if CFG.get("toallas", True) and CFG.get("menudo", True):                  # (25 dic) toallas y paños colgados: del radiador, del horno, de la bañera o de un gancho
        try:
            import toallas
            toallas.poner(t, esc, cams)
        except Exception as e_: t.log(f"toallas: {type(e_).__name__} {e_}")
    if CFG.get("lampara_encendida", True):                                    # (26 dic) de día, casi todas están apagadas
        try:
            import lamparas_vistas
            lamparas_vistas.encender(t, objs, cams)
        except Exception as e_: t.log(f"lámparas encendidas: {type(e_).__name__} {e_}")
    for w in esc["paredes"]:                                                  # (25 dic) el cerco de una puerta o de un paso va casi siempre como el rodapié: puertas de roble con el cerco blanco
        for q in (w.get("puertas") or []) + (w.get("vanos") or []):
            if not q.get("cerco") and (esc.get("rodapie") or {}).get("color"): q["cerco"] = list(esc["rodapie"]["color"])
            c_ = q.get("cerco")
            if c_ and CFG.get("cerco_pintado", True) and min(c_) > 140 and 22 < max(c_) - min(c_) < 0.20 * max(c_): q["cerco"] = [238, 237, 233]; t.log(f"cerco de {w['nombre']}: {c_} es pintura blanca con luz cálida, no madera")      # (29 dic) la madera más clara tiene el doble de color
    if CFG.get("madera_creible", True):                                       # (29 dic) con la luz amarilla de un pasillo, el cerco blanco salía dorado, y la tarima de pino, amarilla limón
        try:
            import luz
            es_bl = lambda c: bool(c) and min(c) > 205 and max(c) - min(c) < 30; ro_ = (esc.get("rodapie") or {}).get("color")
            for w in esc["paredes"]:
                for q in w.get("vanos") or []:
                    h_ = next((o for o in objs if o["tipo"] == "puerta" and o.get("de_paso") == w["nombre"]), None)
                    if q.get("cerco") and h_ and es_bl(h_.get("color")) and es_bl(ro_) and max(q["cerco"]) > 180 and max(q["cerco"]) - min(q["cerco"]) > 60: t.log(f"cerco del paso de {w['nombre']}: blanco como su hoja y el rodapié, no {q['cerco']}"); q["cerco"] = list(ro_)
            s_ = esc["suelo"]
            if s_.get("tipo") in ("tarima", "espiga", "laminado") and s_.get("color"):
                c_ = luz.madera_creible(s_["color"], 46.0)
                if list(c_) != list(s_["color"][:3]): t.log(f"suelo: no hay madera tan amarilla como {s_['color']}: {c_}"); s_["color"] = list(c_)
        except Exception as e_: t.log(f"madera creíble: {type(e_).__name__} {e_}")
    for o in objs:                                                            # (25 dic) lo que no está dibujado donde se vio: para comparar colores con las fotos no sirve (calibrar.py)
        v_, b_ = o.get("caja_vista"), o["caja"]; o.pop("movido", None)
        if v_ and math.hypot(v_["cx"] - b_["cx"], v_["cy"] - b_["cy"]) > 0.10: o["movido"] = True
    for o in objs: [o.pop(q, None) for q in ("_gan", "_miradas", "_sin_brillo", "_plano", "_tapa_vista", "_razon", "_entero", "_hojas_espejo", "_madera", "_pintado", "_era_cristal", "_tir_vistos", "caja_vista", "comprobado", "rumbos")]
    if esc.get("techos_bajos") or esc.get("techo_inclinado"): techos_bajos.acomodar(t, esc)
    if CFG.get("banera_arrimada", True):                                      # (1 ene) la exenta, sin atravesar la pared
        try:
            import banos
            for o in objs:
                if o["tipo"] == "banera" and not o.get("encastrado") and (o.get("estilo") == "exenta" or CFG.get("banera_estirada", False)):      # estirar la de obra no sube el parecido: apagado
                    q_ = banos.arrimar(o, esc["paredes"])
                    if q_: t.log(f"bañera {q_}")
        except Exception as e_: t.log(f"bañera arrimada: {type(e_).__name__} {e_}")
    if CFG.get("azulejo_corriente", True):                                    # (1 ene) el baño de azulejo sin juntas a la vista no va liso como si fuera pintura
        try:
            import azulejo_fotos
            azulejo_fotos.corriente(t, esc, cams)
        except Exception as e_: t.log(f"azulejo corriente: {type(e_).__name__} {e_}")
    t.mensaje(f"Detalle: {sum(len(w.get('ventanas', [])) for w in esc['paredes'])} ventanas, {sum(len(w.get('puertas', [])) for w in esc['paredes'])} puertas, {sum(len(w.get('cuadros', [])) for w in esc['paredes'])} cuadros, {len(lis)} paredes lisas")
    return esc
