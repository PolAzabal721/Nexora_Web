"""(25 dic) La tela de cada cortina. Se les sacaba un color contando también la ventana y la pared que asoman por los lados (una pareja amarilla con hojas salía una rosa y otra marrón; una gris oscura, blanca) y
el dibujo se perdía. Ahora: su silueta, qué clase de tela es (lisa, de rayas o cuadros, estampada, visillo) y, si tiene dibujo, el trozo más grande y limpio sin la sombra de los pliegues."""
import math, os
import numpy as np
from PIL import Image
from comun import CFG

TELA = {"lisa": ["a plain solid color curtain", "an opaque curtain in one single color"], "rayas": ["a curtain with horizontal stripes", "a plaid checkered curtain"], "estampada": ["a curtain with a floral pattern", "a curtain with a leaf print pattern"],
        "visillo": ["a sheer white translucent curtain", "a thin net curtain"], "persiana": ["venetian blinds on a window", "a roller blind"], "otro": ["a wall next to a window", "an open window", "a towel"]}


def sin_pliegues(im, M, px):
    """la tela sin las sombras de los pliegues, que van de arriba abajo: cada columna se iguala con las de al lado por tramos largos"""
    from scipy import ndimage
    A = np.log(im.astype(np.float32) + 8); L = A.mean(-1); m = M.astype(np.float32); s = (0.17 * px, 0.006 * px); S = ndimage.gaussian_filter(L * m, s) / np.maximum(ndimage.gaussian_filter(m, s), 1e-3); return A - np.where(M, S, 0)[..., None] + np.median(S[M])


def rayas(A, M, px):
    """cuánto cambia la claridad de una altura a otra, lo mismo a lo ancho de toda la cortina: 0,29 en las de cuadros; 0,05-0,11 en las lisas"""
    b = max(2, int(.025 * px)); R = [float(np.median(A[i:i + b].mean(-1)[M[i:i + b]])) for i in range(0, A.shape[0] - b, b) if M[i:i + b].mean() > 0.4]; return float(np.std(R)) if len(R) > 8 else 0.0


ALZAPANO = {"si": ["a curtain tied back to the side with a fabric tieback", "a curtain held open by a tieback"], "no": ["a curtain hanging straight down", "a long straight curtain next to a window"]}


def recogida(M, px, nota=None):
    """(25 dic) ¿va recogida a un lado con su alzapaños? En la silueta, a media altura se estrecha de golpe y vuelve a abrirse, y un canto va recto (el de la pared). nota: lo que parece en la foto, de 0 a 1 → dict(z (parte del alto, desde abajo), ancho (parte del ancho en ese sitio), lado (-1: sujeta a la izquierda; 1, a la derecha)) o None"""
    h, w = M.shape; b = max(2, int(0.03 * px)); I, D, Z = [], [], []
    for y in range(0, h - b, b):
        c = np.where(M[y:y + b].mean(0) > 0.5)[0]
        if len(c) > 0.06 * w: I.append(c.min()); D.append(c.max() + 1); Z.append(1 - (y + b / 2) / h)
    if len(Z) < 14: return None
    I, D, Z = np.array(I, float), np.array(D, float), np.array(Z); an = D - I; an = np.convolve(np.pad(an, 1, mode="edge"), [1 / 3] * 3, "valid"); ar, me = an[(Z > 0.72) & (Z < 0.97)], (Z > 0.22) & (Z < 0.68)
    if len(ar) < 2 or me.sum() < 4: return None
    k = np.where(me)[0][int(an[me].argmin())]; arriba = float(np.median(ar)); q = float(an[k] / max(1.0, arriba)); lado = -1 if I[Z > 0.3].std() < D[Z > 0.3].std() else 1
    if q > (0.62 if (nota or 0) > 0.6 else 0.42) or nota is not None and nota < 0.35: return None
    return dict(z=round(float(np.clip(Z[k], 0.30, 0.62)), 3), ancho=round(float(np.clip(an[k] / w, 0.18, 0.6)), 3), lado=lado)


def con_dibujo(A, M, px):
    """(29 dic) por columnas, dónde está la tela estampada: la pared lisa de al lado, que se cuela en la silueta, no tiene dibujo → máscara (todo, si no está claro)"""
    from scipy import ndimage
    L = A.mean(-1); m = M.astype(np.float32); s = (0.05 * px, 0.05 * px); d = np.abs(L - ndimage.gaussian_filter(L * m, s) / np.maximum(ndimage.gaussian_filter(m, s), 1e-3)) * m
    c = d.sum(0) / np.maximum(1, m.sum(0)); c[m.mean(0) < 0.2] = 0; c = ndimage.uniform_filter1d(c, max(3, int(0.05 * px)), mode="nearest"); ok = c > 0.5 * np.percentile(c, 80); R = np.zeros(M.shape, bool)
    if ok.mean() < 0.3: return ~R
    l, n = ndimage.label(ok); k = 1 + int(np.argmax([(l == i).sum() for i in range(1, n + 1)])); R[:, l == k] = True; return R


def mirar(im, vista, px, notas=None, silueta=None, visto=None):
    """im: la cortina de frente (con lo que asoma alrededor); vista: lo que se ve de verdad → dict(clase, notas, color, cubre, foto, trozo) o None. foto y trozo [u0, z0, ancho, alto], solo si tiene dibujo"""
    from camas import mayor_rectangulo
    from scipy import ndimage
    im = np.ascontiguousarray(im); h, w = im.shape[:2]
    if min(h, w) < 12 or vista.mean() < 0.2: return None
    if notas is None:
        import plantas, verificador
        notas = plantas._notas(verificador._siglip(), [Image.fromarray(im)], TELA)
    if silueta is None:
        import telas
        silueta = lambda z: telas.silueta(z, (1, 1, z.shape[1] - 2, z.shape[0] - 2))
    try: M = silueta(im) & vista
    except Exception: M = vista
    if M.mean() < 0.25 * vista.mean() or M.sum() < 200: M = vista.copy()
    if M.sum() < 200: return None
    A = sin_pliegues(im, M, px); ra = rayas(A, M, px); k = "rayas" if notas["rayas"] > 0.6 and ra > 0.15 else "estampada" if notas["estampada"] > 0.5 else "visillo" if notas["visillo"] > 0.6 else "persiana" if notas["persiana"] > 0.55 else "otro" if notas["otro"] > 0.75 else "lisa"
    q = im[M].astype(float); c = q / np.maximum(1, q.sum(1, keepdims=True)); md = np.median(c, 0); z = np.abs(c - md).max(1) < 0.045; q = q[z] if z.sum() > 0.3 * len(z) else q; out = dict(clase=k, notas={a: round(float(b), 2) for a, b in notas.items()}, rayas=round(ra, 2), color=[int(v) for v in np.percentile(q, 66, axis=0)], cubre=float(M.mean()))
    if k in ("lisa", "rayas", "estampada") and CFG.get("alzapanos", True):
        try:
            if visto is None:
                import plantas, verificador
                visto = plantas._notas(verificador._siglip(), [Image.fromarray(im)], ALZAPANO)["si"]
            r_ = recogida(M, px, visto)
            if r_ is None and visto > 0.80:                                   # se ve que va recogida, pero la silueta se lleva también la ventana: junta contra el lado contrario a la luz, a la altura de siempre
                a_ = im[int(0.40 * h):int(0.72 * h)].astype(float).mean((0, 2)); r_ = dict(z=0.45, ancho=0.36, lado=-1 if a_[:w // 3].mean() < a_[-(w // 3):].mean() else 1)
            if r_: out["recogida"] = r_
        except Exception: pass
    if k in ("rayas", "estampada"):
        ra_ = M & (np.abs(ndimage.median_filter(A, (5, 5, 1)) - np.median(A[M], 0)).max(-1) > 1.0)      # (26 dic) el brillo de la ventana y la pared que asoman por el canto no son tela: salían repetidos por toda la cortina
        M2 = M & ~ndimage.binary_dilation(ra_, iterations=2) if CFG.get("tela_sin_raros", True) and 0 < ra_.sum() < 0.2 * M.sum() else M
        if CFG.get("cortina_de_flores", True) and k == "estampada": co_ = con_dibujo(A, M, px); M2 = M2 & co_; Md = M & co_
        else: Md = M
        n = max(1, int(.012 * px)); tr_ = lambda m, k: [q * n for q in mayor_rectangulo(ndimage.binary_erosion(ndimage.binary_closing(m, iterations=k), iterations=2)[::n, ::n])]; f0, f1, c0, c1 = tr_(M2, 2 if M2 is M else 1)
        if CFG.get("cortina_de_flores", True) and k == "estampada" and (c1 - c0 < .10 * px or f1 - f0 < .35 * px):      # (29 dic) en una de flores sobre fondo claro, las hojas negras contaban como «lo que asoma» y no quedaba trozo limpio: salía lisa y de color madera
            f0, f1, c0, c1 = tr_(ndimage.uniform_filter(Md.astype(np.float32), (max(3, int(.12 * px)), max(3, int(.05 * px)))) > 0.62, 1)
        if c1 - c0 < .10 * px or f1 - f0 < .35 * px: out["clase"] = "lisa"; return out
        T = A[f0:f1, c0:c1]
        if k == "rayas": T = np.repeat(np.median(T, 1, keepdims=True), max(8, int(.05 * px)), 1)      # las rayas, rectas: en los pliegues van dobladas
        out["foto"] = np.clip(np.exp(T) - 8, 0, 255).astype(np.uint8); out["trozo"] = [round(c0 / px, 3), round((h - f1) / px, 3), round((c1 - c0) / px, 3), round((f1 - f0) / px, 3)]; out["color"] = [int(v) for v in np.percentile(out["foto"].reshape(-1, 3), 60, axis=0)]
    return out


CLARO = {"white": 95, "off-white": 92, "cream": 88, "beige": 80, "gold": 70, "light yellow": 88, "yellow": 82, "orange": 66, "brown": 42, "dark brown": 28, "olive green": 50, "sage green": 70, "green": 50, "dark green": 30, "light grey": 80, "grey": 58, "dark grey": 34, "black": 16, "light blue": 80, "blue": 45, "navy blue": 24, "pink": 78, "red": 42, "burgundy": 28, "purple": 40}


def la_buena(a, b, falta=0.35):
    """dos hojas de colores muy distintos: ¿cuál es de verdad la cortina? a, b: lo que dio mirar(). Es la que se reconoce como tela mucho mejor que la otra → 0, 1 o None"""
    n = [sum((q.get("notas") or {}).get(k, 0) for k in ("lisa", "rayas", "estampada")) if q else 0.0 for q in (a, b)]
    if max(n) < 0.75 or abs(n[0] - n[1]) < falta: return None
    return int(n[1] > n[0])


def a_contraluz(im, r, medido, notas=None):
    """(25 dic) una cortina tiene siempre la ventana detrás: en el vídeo sale más oscura de lo que es (una dorada clara, marrón). r: lo que dio mirar(); medido: su color en la pared, donde le da la luz. SigLIP dice de qué color la ve («a beige curtain»):
    se aclara hasta lo medido y, si aún queda lejos de como se diría, algo más → por cuánto se ha multiplicado"""
    from colores_vistos import lab
    if notas is None:
        import plantas, verificador
        notas = plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(im))], {k: [f"a {k} curtain", f"{k} curtains next to a window"] for k in CLARO})
    c = np.maximum(np.array(r["color"], float), 3); m = np.maximum(np.array(medido, float), 3); w = np.array([notas[k] for k in CLARO]) ** 1.5; Lt = float((w * np.array(list(CLARO.values()), float)).sum() / max(1e-9, w.sum())); k = max(1.0, min(1.9, m.mean() / c.mean()))
    if CFG.get("cortina_oscura", True) and k > 1.0:                           # (25 dic) unas ciruela oscuras se aclaraban casi al doble porque lo medido en su sitio era la pared: si no es del mismo tono, no es ella; y nunca más claras de lo que se dice que son
        x, y = np.log(c + 6), np.log(m + 6); d = float(np.abs((x - x.mean()) - (y - y.mean())).max()); k = k ** float(np.clip((0.17 - d) / 0.08, 0, 1))
        while k > 1.02 and float(lab(np.clip(c * k, 0, 255))[0]) > Lt + 4: k *= 0.95
        k = max(1.0, k)
    L = float(lab(np.clip(c * k, 0, 255))[0]); Y = lambda l: ((l + 16) / 116) ** 3; k *= float(np.clip((Y(Lt - 6) / Y(L)) ** (0.6 / 2.2), 1.0, 1.6)) if Lt - 6 > L else 1.0; k = min(k, 243 / c.max())
    if k < 1.04: r["color"] = sin_naranja(sin_azul(r["color"], notas), notas) if r.get("foto") is None else r["color"]; return 1.0
    r["color"] = [int(v) for v in np.clip(c * k, 0, 246)]; r["color"] = sin_naranja(sin_azul(r["color"], notas), notas) if r.get("foto") is None else r["color"]
    if r.get("foto") is not None: r["foto"] = np.clip(r["foto"].astype(np.float32) * k, 0, 248).astype(np.uint8)
    return k


NEUTROS, AZULES = ("white", "off-white", "light grey", "grey", "dark grey", "black"), ("blue", "light blue", "navy blue")


def sin_azul(c, notas, fuerza=0.88):
    """(25 dic) delante de la ventana, una tela gris o blanca coge el azul de la calle: en el vídeo, con la cámara puesta a la luz de dentro, unas lamas grises salían (153, 225, 246). notas: de qué color dice SigLIP que son (CLARO). Si dice gris o blanco, casi sin tono; si dice azul, se queda"""
    c = np.array(c, float)
    if c[2] < c[0] * 1.03: return [int(v) for v in c]                         # no tira a azul: no es la calle
    s = max(1e-9, sum(notas.values())); q = float(np.clip((sum(notas[k] for k in NEUTROS) - 1.3 * sum(notas[k] for k in AZULES)) / s / 0.45, 0, 1)) * fuerza; l = float(c @ [0.3, 0.59, 0.11]); return [int(round(v)) for v in np.clip(l + (c - l) * (1 - q), 0, 248)]


PALIDAS = {"white": .05, "off-white": .09, "cream": .18, "beige": .28, "light yellow": .34, "light grey": .05, "grey": .06}


def sin_naranja(c, notas, aire=0.12):
    """(2 ene) lo mismo del otro lado: unas cortinas crema salían naranjas en dos de tres casas nuevas (47430074, 47895824). Con la ventana detrás, la luz cruza la tela y vuelve, y de la bombilla coge aún más. notas: de qué color dice la foto que son. Si dice sobre todo blanco, crema, beis o gris, no puede tener mucho más color que eso ("aire": lo que pone la bombilla, que se quita luego); si dice dorada, naranja o marrón, se queda"""
    c = np.array(c, float); s = max(1e-9, sum(notas.values())); p = sum(notas.get(k, 0) for k in PALIDAS) / s
    if not c[0] >= c[1] >= c[2] or p < 0.5: return [int(v) for v in c]
    v = (c[0] - c[2]) / max(c[0], 1.0); tope = sum(notas.get(k, 0) * q for k, q in PALIDAS.items()) / max(p * s, 1e-9) + aire
    if v <= tope: return [int(x) for x in c]
    f = float(np.clip((p - 0.5) / 0.2, 0, 1)); l = float(c @ [0.3, 0.59, 0.11]); d = c - l; q = tope * l / max(d[0] - d[2] - tope * d[0], 1e-6); q = 1 - f * (1 - min(1.0, q)); return [int(round(x)) for x in np.clip(l + d * q, 0, 246)]


def _tono(c):
    x = np.log(np.maximum(np.array(c, float), 8)); return x - x.mean()


def es_la_pared(t, N, liso):
    """(1 ene) N: las cortinas con su "_tela"; liso(o): el color de la pared que tiene al lado, sin corregir. Una tira estrecha en la que SigLIP no ve tela y que tiene el color de la pared es la cortina, medida donde ya no está:
    una verde azulada salía naranja junto a dos bien medidas (42446595) → lleva el color de la que mejor se ve. → cuántas"""
    nt = lambda o: (o.get("_tela") or {}).get("notas") or {}; te = lambda o: sum(nt(o).get(k, 0) for k in ("lisa", "rayas", "estampada", "visillo"))
    B = [o for o in N if te(o) >= 0.85 and (o.get("_tela") or {}).get("clase") not in (None, "otro", "persiana")]; n = 0
    if not B: return 0
    m = max(B, key=lambda o: te(o) * min(o["caja"]["sx"], 1.0))
    for o in N:
        if any(o is b for b in B) or not nt(o) or te(o) > 0.5: continue
        p = liso(o); c = np.array((o.get("_tela") or {}).get("color") or o["color"], float); p = [p] if p is not None and len(p) and np.ndim(p[0]) == 0 else list(p or [])      # en un rincón hay dos paredes: vale cualquiera
        if p: t.log(f"cortina de {o['caja']['sx']:.2f} m sin tela clara ({te(o):.2f}): {[int(v) for v in c]}; paredes de al lado {[[int(v) for v in q] for q in p]}")
        if not p or min(np.abs(c - np.array(q, float)).max() for q in p) > 22 or np.abs(c - np.array(m["color"], float)).max() < 40: continue
        t.log(f"cortina de {o['caja']['sx']:.2f} m: {[int(v) for v in c]} es el color de la pared de al lado, no el de una tela: como la otra, {m['color']}"); o["color"] = list(m["color"]); o["opaca"] = m.get("opaca"); o["_tela"] = None; n += 1
    return n


def misma_tela(t, N):
    """si alguna tiene dibujo, la que mejor se ve hace de muestra para las que son de la misma tela: mismo dibujo y a la misma altura. N: las cortinas, con lo que dijo mirar() en "_tela" → cuántas van con dibujo"""
    D = [o for o in N if (o.get("_tela") or {}).get("foto") is not None]
    if not D: return 0
    m = max(D, key=lambda o: o["_tela"]["trozo"][2] * o["_tela"]["trozo"][3]); q = m["_tela"]; al = m["caja"]["z1"] - m["caja"]["z0"]; f = "cortina_tela.png"; Image.fromarray(q["foto"]).save(t.ruta("texturas", f)); n = 0; u0, z0, an, h = q["trozo"]
    for o in N:
        k = (o.get("_tela") or {}).get("clase")
        if o is m or k in ("rayas", "estampada") or k != "visillo" and np.abs(_tono(o["color"]) - _tono(q["color"])).max() < 0.28: o.setdefault("texturas", {})["tela_cortina"] = f; o["tela_m"] = [round(float(v), 3) for v in (u0, an, al - z0 - h, h)]; o["color"] = list(q["color"]); o["opaca"] = True; o["tela_clase"] = q["clase"]; n += 1      # [desde la izquierda, ancho, desde arriba, alto] del trozo de muestra
    t.log(f"cortinas con dibujo ({q['clase']}): {n}, con un trozo de {an:.2f} × {h:.2f} m"); return n


def visillos(t, N):
    """(29 dic) el que es un visillo se queda marcado y blanco: a contraluz coge el tono de la pared y de la calle → cuántos"""
    n = 0
    for o in N:
        q = o.get("_tela") or {}
        if q.get("clase") != "visillo" or q.get("notas", {}).get("visillo", 0) < 0.6 or (o.get("texturas") or {}).get("tela_cortina"): continue
        c = np.maximum(8.0, np.array(o["color"], float)); c = 236 * (c / c.mean()) ** 0.25; o["color"] = [int(v) for v in np.clip(c, 0, 246)]; o["visillo"] = True; o["opaca"] = False; n += 1
    if n: t.log(f"{n} visillo(s): se ve la ventana a través")
    return n


def unir_en_escalon(N, hueco=0.24, fondo=0.34, tope=1.5):
    """(25 dic) una cortina que cae delante del escalón de un mirador se veía a trozos, uno en cada pared, y salían dos tiras con un hueco entre medias: es una sola, colgada delante. N: cortinas (objetos) → las que resultan de juntar, ya puestas en N"""
    U = []; f = lambda o: (np.array([math.cos(o["caja"]["yaw"]), math.sin(o["caja"]["yaw"])]), np.array([o["caja"]["cx"], o["caja"]["cy"]]))
    while True:
        par = None
        for i, a in enumerate(N):
            for b in N[i + 1:]:
                (ea, pa), (eb, pb) = f(a), f(b)
                if float(ea @ eb) < 0.97: continue
                n = np.array([ea[1], -ea[0]]); d = pb - pa; du, dn = float(d @ ea), float(d @ n); g_ = abs(du) - (a["caja"]["sx"] + b["caja"]["sx"]) / 2; an = g_ + a["caja"]["sx"] + b["caja"]["sx"]      # n: hacia la habitación
                if 0.06 < abs(dn) < fondo and -0.15 < g_ < hueco and an < tope and min(a["caja"]["sx"], b["caja"]["sx"]) < 0.36 and abs(a["caja"]["z1"] - b["caja"]["z1"]) < 0.5: par = (a, b, ea, pa, du, dn); break
            if par: break
        if not par: return U
        a, b, e, pa, du, dn = par; de = b if dn > 0 else a; n = np.array([e[1], -e[0]]); q = pa + n * max(0.0, dn); u0, u1 = min(-a["caja"]["sx"] / 2, du - b["caja"]["sx"] / 2), max(a["caja"]["sx"] / 2, du + b["caja"]["sx"] / 2); c = q + e * (u0 + u1) / 2; gr = a if a["caja"]["sx"] >= b["caja"]["sx"] else b; o = dict(gr); o["caja"] = dict(gr["caja"], cx=float(c[0]), cy=float(c[1]), sx=float(u1 - u0), z0=min(a["caja"]["z0"], b["caja"]["z0"]), z1=max(a["caja"]["z1"], b["caja"]["z1"])); o.pop("recogida", None); o["_junta"] = True; N[:] = [x for x in N if x is not a and x is not b] + [o]; U.append(o)


def abierta(im, vista, px, q, ventanas=()):
    """(26 dic) el recuadro «cortina» suele coger las dos hojas y la ventana de en medio: salía una sola cortina cerrada de dos metros tapando la ventana. im: la pared enderezada; q: su recuadro (metros). Se mira, columna a columna, dónde sigue habiendo tela en la mitad de abajo
    → dict(hojas=[(u0, u1), (u0, u1)], z=hasta dónde sube lo que se ve entre las dos) o None si va cerrada (o no se distingue de la pared)"""
    from scipy import ndimage
    h = im.shape[0]; x0, x1 = max(0, int(q["u0"] * px)), min(im.shape[1], int(q["u1"] * px)); al = q["z1"] - q["z0"]; an = (x1 - x0) / px; F = lambda z: int(np.clip(h - z * px, 0, h))
    if an < 0.75 or al < 1.1: return None
    Z, V = im[F(q["z1"]):F(q["z0"]), x0:x1].astype(np.float32), vista[F(q["z1"]):F(q["z0"]), x0:x1]; n, w = V.shape; b = max(3, int(0.16 * an * px)); lab = np.log(Z + 10); lu = lab.mean(2); cr = lab - lu[..., None]; ab = slice(int(0.42 * n), int(0.88 * n)); L = []
    for s in (slice(int(0.02 * px), b), slice(w - b, w - int(0.02 * px))):      # la tela es lo de los dos extremos, y es la misma
        m = V[ab, s]
        if m.mean() < 0.4: return None
        L.append((np.median(cr[ab, s][m], 0), float(np.median(lu[ab, s][m])), float(np.percentile(lu[ab, s][m], 92))))
    if np.abs(L[0][0] - L[1][0]).max() > 0.22 or abs(L[0][1] - L[1][1]) > 0.9: return None
    c, l, tope = (L[0][0] + L[1][0]) / 2, (L[0][1] + L[1][1]) / 2, max(L[0][2], L[1][2]); T = (np.abs(cr - c).max(2) < 0.20) & (lu < max(l + 0.55, tope + 0.18)) & (lu > l - 1.4); T = ndimage.median_filter(T.astype(np.uint8), 5).astype(bool); f = np.array([T[ab, x][V[ab, x]].mean() if V[ab, x].mean() > 0.25 else np.nan for x in range(w)])
    if np.isnan(f).mean() > 0.4: return None
    f = np.interp(np.arange(w), np.flatnonzero(~np.isnan(f)), f[~np.isnan(f)]); f = ndimage.uniform_filter1d(f, max(3, int(0.04 * px))); o = ndimage.binary_closing(np.pad(f < 0.42, 3), iterations=max(1, int(0.03 * px)))[3:-3]; E, k = ndimage.label(o)
    if not k: return None
    R = [(int(z[0].start), int(z[0].stop)) for z in ndimage.find_objects(E)]; a, d = max(R, key=lambda r: r[1] - r[0])
    if (d - a) / px < max(0.30, 0.22 * an) or a / px < 0.09 or (w - d) / px < 0.09 or f[:a].mean() < 0.55 or f[d:].mean() < 0.55: return None
    me = V[ab, a:d]; claro = float(np.median(lu[ab, a:d][me])) - l if me.any() else 0.0; ven = any(min(v["u1"], q["u0"] + d / px) - max(v["u0"], q["u0"] + a / px) > 0.5 * (d - a) / px for v in ventanas or ())
    if claro < (0.18 if ven else 0.45): return None                            # entre las dos se ve la ventana (o la pared clara de debajo)
    r = ~T[:, a + (d - a) // 5:d - (d - a) // 5]; r = np.array([r[y][V[y, a + (d - a) // 5:d - (d - a) // 5]].mean() if V[y, a + (d - a) // 5:d - (d - a) // 5].any() else np.nan for y in range(n)]); r = np.where(np.isnan(r), 1.0, r); y = int(0.55 * n)
    while y > 0 and np.mean(r[max(0, y - int(0.06 * px)):y]) > 0.5: y -= 1
    return dict(hojas=[(float(q["u0"]), round(float(q["u0"] + a / px), 3)), (round(float(q["u0"] + d / px), 3), float(q["u1"]))], z=round(float(q["z1"] - y / px), 3), claro=round(claro, 2))


def galeria(im, vista, px, q, hojas):
    """(26 dic) la galería (la tabla forrada que tapa el riel) se distingue porque ahí la tela no hace pliegues: de lado a lado, la claridad casi no cambia; debajo, cambia tres o cuatro veces más. Tiene que pasar a la misma altura en las dos hojas → (abajo, arriba) en metros, o None"""
    from scipy import ndimage
    h = im.shape[0]; F = lambda z: int(np.clip(h - z * px, 0, h)); Lu = np.log(im.astype(np.float32).mean(2) + 8); r0, r1 = F(q["z1"] - 0.03), F(q["z1"] - 1.15); Z = []
    for a, b in hojas:
        z = Lu[r0:r1, int((a + 0.03) * px):int((b - 0.03) * px)]; v = vista[r0:r1, int((a + 0.03) * px):int((b - 0.03) * px)]
        if z.shape[1] < 0.12 * px or v.mean() < 0.5: return None
        p = np.abs(np.diff(ndimage.uniform_filter1d(z, max(3, int(0.06 * px)), axis=0), axis=1)); p = ndimage.uniform_filter1d(np.median(p, 1) * 0.5 + p.mean(1) * 0.5, max(3, int(0.03 * px))); ab = float(np.median(p[int(0.62 * len(p)):]))
        if ab < 0.02: return None                                              # una tela lisa y sin pliegues: no se puede saber
        o = p < 0.5 * ab; k = int(0.06 * px)                                   # (arriba del todo puede asomar la pared)
        if o[k:k + int(0.08 * px)].mean() < 0.8: return None
        i = k
        while i < len(o) and o[i:i + max(2, int(0.02 * px))].any(): i += 1
        Z.append(q["z1"] - 0.03 - i / px)
    return (round(float(np.mean(Z)), 3), round(float(q["z1"]), 3)) if abs(Z[0] - Z[1]) < 0.09 and 0.12 < q["z1"] - np.mean(Z) < 0.75 else None


def en_su_pared(paredes, H):
    """(30 dic) la cortina que cuelga por delante del hueco de la ventana parece un trozo de pared que sale 30 cm; al mirarlo como ventana, «es cortina» (41392198). → {pared: [recuadro]}, y si al otro lado del hueco hay otro trozo igual, también"""
    import math
    S = {}; L = lambda w: math.dist(w["a"], w["b"])
    for w in paredes:
        q = w.pop("_cortina", None)
        if not q: continue
        l = L(w); corta = l < 0.95; u0, u1 = (0.0, l) if corta and q["u1"] - q["u0"] > 0.5 * l else (q["u0"], q["u1"]); S[w["nombre"]] = [dict(u0=float(u0), u1=float(u1), z0=0.0, z1=float(min(H - 0.03, max(q["z1"], 1.9))), voto=0.6, lleno=1.0)]
        if not corta: continue
        e = (np.array(w["b"], float) - w["a"]) / l; n = np.array([e[1], -e[0]])
        for v in paredes:
            lv = L(v)
            if v is w or not 0.25 < lv < 0.95 or v["nombre"] in S or v.get("ventanas") or v.get("puertas"): continue
            ev = (np.array(v["b"], float) - v["a"]) / lv; d = (np.array(v["a"], float) + v["b"]) / 2 - (np.array(w["a"], float) + w["b"]) / 2
            if ev @ e < 0.98 or abs(d @ n) > 0.15 or not 1.0 < abs(d @ e) < 4.5: continue
            m = (np.array(w["a"], float) + w["b"]) / 2 + d / 2      # entre las dos, una ventana metida en su hueco
            if any(p.get("ventanas") and 0.10 < -((np.array(p["a"], float) - m) @ n) < 0.8 and abs(((np.array(p["b"], float) - p["a"]) / max(1e-6, L(p))) @ e) > 0.98 for p in paredes): S[v["nombre"]] = [dict(u0=0.0, u1=float(lv), z0=0.0, z1=S[w["nombre"]][0]["z1"], voto=0.55, lleno=1.0, pareja=True)]
    return S


def tela_de_las_sueltas(t, objs, cams, mirar_=None):
    """(30 dic) las que solo encontró el detector de muebles (no se vieron en la pared enderezada) se quedaban con el color de su nube, sin mirar la tela: unas de flores salían lisas y pardas → cuántas llevan ya su tela"""
    import math
    import geometria as g
    N = [o for o in objs if o["tipo"] == "cortina" and not (o.get("texturas") or {}).get("tela_cortina") and not o.get("desde_fotos")]; ce = np.mean([np.asarray(c.C)[:2] for c in cams], 0); V = []
    for o in N:
        b = o["caja"]; a = b["yaw"] + (0.0 if b["sx"] >= b["sy"] else math.pi / 2); an, g_ = max(b["sx"], b["sy"]), min(b["sx"], b["sy"]); e = np.array([math.cos(a), math.sin(a)]); n = np.array([e[1], -e[0]]); p = np.array([b["cx"], b["cy"]])
        if (ce - p) @ n < 0: e, n = -e, -n                                     # de frente, mirando desde la sala
        if an > 2.8 or b["z1"] - b["z0"] < 0.8: continue
        if mirar_: r = mirar_(o)
        else: q = p + n * g_ / 2 - e * an / 2; f, _ = g.textura_nitida(cams, np.array([*q, b["z0"]]), np.array([*e, 0.0]), np.array([0.0, 0.0, 1.0]), an, b["z1"] - b["z0"], normal=np.array([*n, 0.0]), px_m=260); r = mirar(f, g.ULTIMA_MASCARA.copy(), 260)
        if r: t.log(f"{o.get('nombre')}: su tela, de cerca, {r['clase']} {r['notas']}, color {[int(v) for v in o['color']]} → {r['color']}")
        if not r or r["clase"] not in ("lisa", "rayas", "estampada", "visillo") or max(r["notas"].get(k, 0) for k in ("lisa", "rayas", "estampada", "visillo")) < 0.48: continue
        o["_tela"] = r; o["color"] = list(r["color"]); V.append(o)
    P = [o for o in N if o not in V]                                          # la pareja que no se ve es de la misma tela
    if V and P: m = max(V, key=lambda o: o["_tela"]["cubre"]); [p.update(_tela=m["_tela"], color=list(m["color"])) for p in P if "(pareja)" in str(p.get("nombre")) or "(pareja)" in str(m.get("nombre"))]
    L = [o for o in N if o.get("_tela")]
    if L: misma_tela(t, L); visillos(t, L)
    for o in N: o.pop("_tela", None)
    return len(L)
