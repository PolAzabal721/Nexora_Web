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
        n = max(1, int(.012 * px)); f0, f1, c0, c1 = mayor_rectangulo(ndimage.binary_erosion(ndimage.binary_closing(M, iterations=2), iterations=2)[::n, ::n]); f0, f1, c0, c1 = f0 * n, f1 * n, c0 * n, c1 * n
        if c1 - c0 < .10 * px or f1 - f0 < .35 * px: out["clase"] = "lisa"; return out
        T = A[f0:f1, c0:c1]
        if k == "rayas": T = np.repeat(np.median(T, 1, keepdims=True), max(8, int(.05 * px)), 1)      # las rayas, rectas: en los pliegues van dobladas
        out["foto"] = np.clip(np.exp(T) - 8, 0, 255).astype(np.uint8); out["trozo"] = [round(c0 / px, 3), round((h - f1) / px, 3), round((c1 - c0) / px, 3), round((f1 - f0) / px, 3)]; out["color"] = [int(v) for v in np.percentile(out["foto"].reshape(-1, 3), 60, axis=0)]
    return out


CLARO = {"white": 95, "off-white": 92, "cream": 88, "beige": 80, "gold": 70, "light yellow": 88, "yellow": 82, "orange": 66, "brown": 42, "dark brown": 28, "olive green": 50, "sage green": 70, "green": 50, "dark green": 30, "light grey": 80, "grey": 58, "dark grey": 34, "black": 16, "light blue": 80, "blue": 45, "navy blue": 24, "pink": 78, "red": 42, "burgundy": 28, "purple": 40}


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
    if k < 1.04: r["color"] = sin_azul(r["color"], notas) if r.get("foto") is None else r["color"]; return 1.0
    r["color"] = [int(v) for v in np.clip(c * k, 0, 246)]; r["color"] = sin_azul(r["color"], notas) if r.get("foto") is None else r["color"]
    if r.get("foto") is not None: r["foto"] = np.clip(r["foto"].astype(np.float32) * k, 0, 248).astype(np.uint8)
    return k


NEUTROS, AZULES = ("white", "off-white", "light grey", "grey", "dark grey", "black"), ("blue", "light blue", "navy blue")


def sin_azul(c, notas, fuerza=0.88):
    """(25 dic) delante de la ventana, una tela gris o blanca coge el azul de la calle: en el vídeo, con la cámara puesta a la luz de dentro, unas lamas grises salían (153, 225, 246). notas: de qué color dice SigLIP que son (CLARO). Si dice gris o blanco, casi sin tono; si dice azul, se queda"""
    c = np.array(c, float)
    if c[2] < c[0] * 1.03: return [int(v) for v in c]                         # no tira a azul: no es la calle
    s = max(1e-9, sum(notas.values())); q = float(np.clip((sum(notas[k] for k in NEUTROS) - 1.3 * sum(notas[k] for k in AZULES)) / s / 0.45, 0, 1)) * fuerza; l = float(c @ [0.3, 0.59, 0.11]); return [int(round(v)) for v in np.clip(l + (c - l) * (1 - q), 0, 248)]


def _tono(c):
    x = np.log(np.maximum(np.array(c, float), 8)); return x - x.mean()


def misma_tela(t, N):
    """si alguna tiene dibujo, la que mejor se ve hace de muestra para las que son de la misma tela: mismo dibujo y a la misma altura. N: las cortinas, con lo que dijo mirar() en "_tela" → cuántas van con dibujo"""
    D = [o for o in N if (o.get("_tela") or {}).get("foto") is not None]
    if not D: return 0
    m = max(D, key=lambda o: o["_tela"]["trozo"][2] * o["_tela"]["trozo"][3]); q = m["_tela"]; al = m["caja"]["z1"] - m["caja"]["z0"]; f = "cortina_tela.png"; Image.fromarray(q["foto"]).save(t.ruta("texturas", f)); n = 0; u0, z0, an, h = q["trozo"]
    for o in N:
        k = (o.get("_tela") or {}).get("clase")
        if o is m or k in ("rayas", "estampada") or k != "visillo" and np.abs(_tono(o["color"]) - _tono(q["color"])).max() < 0.28: o.setdefault("texturas", {})["tela_cortina"] = f; o["tela_m"] = [round(float(v), 3) for v in (u0, an, al - z0 - h, h)]; o["color"] = list(q["color"]); o["opaca"] = True; o["tela_clase"] = q["clase"]; n += 1      # [desde la izquierda, ancho, desde arriba, alto] del trozo de muestra
    t.log(f"cortinas con dibujo ({q['clase']}): {n}, con un trozo de {an:.2f} × {h:.2f} m"); return n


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
