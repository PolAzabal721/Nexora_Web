"""(25 dic) El marco de los muebles. En las cómodas, mesillas y armarios de bastidor (los blancos de cajones de media Inglaterra) los cajones van metidos dentro de un marco: dos montantes que bajan hasta el suelo y son las patas, y un listón arriba y otro abajo.
El detector señala el cajón justo por su rendija, pero después se estiraba hasta el canto del mueble («lo que baila unos centímetros es de la foto») y el marco se perdía: cajones descentrados, un hueco abierto a un lado y las patas como tacos pegados.
Aquí se mira si hay de verdad una rendija oscura en el borde de los cajones y, por fuera, más mueble del mismo color; y hasta dónde llega."""
import numpy as np

HOJAS = ("puerta", "cajon", "cristal", "espejo")


def _lum(I): return I[..., 0] * 0.299 + I[..., 1] * 0.587 + I[..., 2] * 0.114


def rendija(L, x, filas, px, cerca=0.022):
    """la raya oscura en x (columna) a lo largo de esas filas → (columna, cuánto más oscura que lo de sus lados, qué parte de las filas la tiene)"""
    r = max(3, int(round(cerca * px))); w = L.shape[1]; a, b = max(0, x - r), min(w, x + r + 1)
    if b - a < 5 or len(filas) < 8: return None
    Z = L[filas][:, max(0, a - 6):min(w, b + 6)]; d0 = a - max(0, a - 6); k = 3; C = np.zeros((len(filas), b - a))
    for i in range(b - a):
        c = i + d0; iz, de = Z[:, max(0, c - 6):max(1, c - 2)], Z[:, c + 3:c + 7]
        if iz.shape[1] < 2 or de.shape[1] < 2: continue
        C[:, i] = 1 - Z[:, c] / np.maximum(8.0, np.minimum(iz.mean(1), de.mean(1)))
    s = np.convolve(np.median(C, 0), np.ones(k) / k, "same"); G = [i for i in range(1, b - a - 1) if s[i] >= s[i - 1] and s[i] >= s[i + 1] and s[i] > 0.022]
    if not G: return None
    i = min((i for i in G if s[i] > 0.25 * max(s[q] for q in G)), key=lambda i: abs(i + a - x))      # la más cercana al borde señalado: más allá puede haber otra raya más negra (el canto de una columna)
    m = C[:, max(0, i - 2):i + 3].max(1); return a + i, float(np.median(m)), float((m > 0.035).mean())


def _borde(I, x, filas, px, lado, tope=0.15, salto=20):
    """desde la rendija hacia fuera: dónde deja de haber mueble (cambia el color) → metros de marco y si se ha visto el final"""
    w = I.shape[1]; n = int(tope * px); ref0 = 4; X = []
    for f in filas:
        k = [x + lado * (ref0 + i) for i in range(n)]; k = [q for q in k if 0 <= q < w]
        if len(k) < 6: X.append(len(k) + ref0); continue
        c = I[f, k]; ref = np.median(c[:max(4, int(0.012 * px))], 0); d = np.abs(c - ref).max(1) > salto; j = next((j for j in range(len(k) - 4) if d[j:j + 5].all()), None); X.append(None if j is None else j + ref0)
    v = [q for q in X if q is not None]
    if len(v) < 0.5 * len(X): return min(n, (x if lado < 0 else w - 1 - x)) / px, False
    return float(np.median(v)) / px, True


def _tapa(I, x0, x1, px):
    """de qué columna a qué columna llega la tapa: las filas de arriba, del centro hacia los lados mientras no cambie el color → (izquierda, derecha) o None"""
    h, w = I.shape[:2]; R = []
    for y in range(1, max(3, int(0.022 * px))):
        f = np.median(I[max(0, y - 1):y + 2], 0); c = np.median(f[int(x0 + 0.2 * (x1 - x0)):int(x0 + 0.8 * (x1 - x0))], 0); d = np.abs(f - c).max(1) > 26
        if d[int(x0 + 0.1 * (x1 - x0)):int(x1 - 0.1 * (x1 - x0))].mean() > 0.15: continue      # hay cosas encima
        a = next((k for k in range(int(x0 + 0.1 * (x1 - x0)), 3, -1) if d[k - 4:k].all()), 0); b = next((k for k in range(int(x1 - 0.1 * (x1 - x0)), w - 4) if d[k:k + 4].all()), w); R.append((a, b))
    if len(R) < 2: return None
    a, b = np.median([q[0] for q in R]), np.median([q[1] for q in R]); return (float(a), float(b)) if a <= x0 + 0.012 * px and b >= x1 - 0.012 * px else None


def _bajo(I, i, d, b0, px, salto=24):
    """el listón de abajo: desde el último cajón, dónde se acaba el mueble y se ve el suelo entre los montantes, si estos sí siguen hasta abajo → metros sobre el suelo o None"""
    h = I.shape[0]; y0 = int(round((1 - b0) * h)) + max(2, int(0.006 * px)); xs = np.linspace(i["x"] + 0.12 * (d["x"] - i["x"]), d["x"] - 0.12 * (d["x"] - i["x"]), 60).astype(int)
    if h - y0 < 0.07 * px: return None
    F = []
    for x in xs:
        c = I[y0:h, max(0, x - 1):x + 2].mean(1); ref = np.median(c[1:max(3, int(0.012 * px))], 0); f = np.abs(c - ref).max(1) > salto; j = next((j for j in range(len(f) - 4) if f[j:j + 4].all()), None); F.append(np.nan if j is None else j)
    F = np.array(F, float)
    if np.isfinite(F).mean() < 0.7: return None
    y = y0 + float(np.nanmedian(F)); al = (h - y) / px; ok = 0
    if float(np.nanpercentile(np.abs(F - np.nanmedian(F)), 60)) > 0.02 * px or not 0.04 < al < 0.34 or (y - y0) / px > 0.16: return None
    hu = np.median(I[int(y + 0.2 * (h - y)):int(h - 0.15 * (h - y)), int(i["x"]) + 6:int(d["x"]) - 6].reshape(-1, 3), 0)      # lo que se ve por debajo: tiene que ser otra cosa, no el zócalo
    for x0, x1 in ((i["x"] - i["an"] * px, i["x"]), (d["x"], d["x"] + d["an"] * px)):      # los montantes, por debajo del listón, son del color del mueble
        m = 0.25 * (x1 - x0); z = I[int(y + 0.25 * (h - y)):int(h - 0.2 * (h - y)), int(x0 + m):max(int(x0 + m) + 1, int(x1 - m))]; r = I[max(0, y0 - int(0.2 * px)):y0, int(x0 + m):max(int(x0 + m) + 1, int(x1 - m))]
        if z.size and r.size and np.abs(np.median(z.reshape(-1, 3), 0) - np.median(r.reshape(-1, 3), 0)).max() < 45 and np.abs(np.median(z.reshape(-1, 3), 0) - hu).max() > 26: ok += 1
    return round(al, 3) if ok else None


def mirar(img, P, W, H):
    """img: el frente enderezado (W × H m); P: los paneles tal como los señala el detector → dict(izq, der, u0, u1, arriba, abajo, medio) en metros y tantos por uno, o None. izq, der: lo ancho del montante; u0, u1: de dónde a dónde va el mueble en la foto"""
    F = [p for p in P if p["tipo"] in HOJAS]
    if not F or any(p["tipo"] == "hueco" for p in P): return None
    I = img.astype(np.float32); h, w = I.shape[:2]; px = w / W; L = _lum(I); a0, a1 = min(p["u0"] for p in F), max(p["u1"] for p in F); R = {}
    for k, c, lado in (("izq", a0, -1), ("der", a1, 1)):
        filas = []
        for p in F:
            if abs((p["u0"] if lado < 0 else p["u1"]) - c) * W > 0.025: continue
            y0, y1 = int((1 - p["v1"]) * h), int((1 - p["v0"]) * h); m = int(0.12 * (y1 - y0)); filas += list(range(y0 + m, y1 - m, max(1, (y1 - y0) // 60)))
        filas = [f for f in filas if 0 <= f < h]; x = int(round(c * w))
        if len(filas) < 12 or not 4 < x < w - 5: continue
        r = rendija(L, x, filas, px)
        if r is None or r[1] < 0.045 or r[2] < 0.55: continue
        an, fin = _borde(I, r[0], filas, px, lado); dentro = np.median(I[filas][:, slice(r[0] + 6, r[0] + 20) if lado < 0 else slice(max(0, r[0] - 19), max(1, r[0] - 5))].reshape(-1, 3), 0); q = slice(max(0, r[0] - 5 - int(0.6 * an * px)), max(1, r[0] - 4)) if lado < 0 else slice(r[0] + 5, r[0] + 6 + int(0.6 * an * px)); fuera = np.median(I[filas][:, q].reshape(-1, 3), 0) if I[filas][:, q].size else dentro + 99
        if an < 0.014 or np.abs(dentro - fuera).max() > 34: continue
        R[k] = dict(x=r[0], an=an, fin=fin, oscura=r[1], parte=r[2])
    if not R: return None
    if len(R) == 1:                                                           # de un lado no se ve (la colcha, un trasto): el marco es igual de los dos
        k, q = next(iter(R.items()))
        o = "der" if k == "izq" else "izq"; libre = (a0 if o == "izq" else 1 - a1) * W
        if q["an"] > 0.10 or not q["fin"] and not 0.025 < q["an"] < 0.075 or libre < 0.6 * q["an"]: return None      # las hojas llegan hasta el canto por ese lado: ahí no hay marco
        R[o] = dict(q, x=int(round((a1 if o == "der" else a0) * w)), visto=False)
    i, d = R["izq"], R["der"]; ancho = min((q["an"] for q in (i, d) if q["fin"]), default=min(i["an"], d["an"]))
    if ancho > 0.13: return None
    for q in (i, d):                                                          # un lado se alarga porque detrás hay algo del mismo color: manda el estrecho
        if q["an"] > 1.45 * ancho + 0.004: q["an"] = ancho
    if min(i["an"], d["an"]) < 0.62 * max(i["an"], d["an"]): return None
    x0, x1 = i["x"] - i["an"] * px, d["x"] + d["an"] * px; t = _tapa(I, x0, x1, px); vuelo = None
    if t:                                                                     # hasta dónde llega la tapa: si sobresale más de cuatro centímetros por un lado, por fuera del montante hay más mueble (una columna, una pilastra)
        vi, vd = (x0 - t[0]) / px, (t[1] - x1) / px
        if vi > 0.04 and vd > 0.04: i["an"], d["an"] = (i["x"] - t[0]) / px, (t[1] - d["x"]) / px; x0, x1 = t; vuelo = 0.0
        elif max(vi, vd) <= 0.04: vuelo = float(np.clip((vi + vd) / 2, 0.0, 0.035))
        if max(i["an"], d["an"]) > 0.16: return None
    b0, b1 = min(p["v0"] for p in F), max(p["v1"] for p in F)
    fi, fd = x0 / px, (w - x1) / px                                           # lo que queda por fuera de los montantes
    if vuelo != 0.0 and min(fi, fd) > 0.035 and abs(fi - fd) < 0.03:          # lo mismo de los dos lados y del color del mueble: son sus columnas, no lo que tiene detrás
        ref = np.median(I[:, int(i["x"]) + 4:int(d["x"]) - 4].reshape(-1, 3), 0); y = slice(int(0.15 * h), int(0.8 * h))
        if all(np.abs(np.median(I[y, q].reshape(-1, 3), 0) - ref).max() < 50 for q in (slice(1, int(x0) - 2), slice(int(x1) + 2, w - 1))): i["an"], d["an"], x0, x1, vuelo = i["x"] / px, (w - d["x"]) / px, 0.0, float(w), 0.0
        if max(i["an"], d["an"]) > 0.16: return None
    try: ba = _bajo(I, i, d, b0, px) if max(i["an"], d["an"]) < 0.075 else None      # con pilastras anchas, abajo lleva zócalo
    except Exception: ba = None
    return dict(bajo=ba, izq=round(float(i["an"]), 3), der=round(float(d["an"]), 3), u0=round(float(np.clip(x0 / w, 0, 1)), 4), u1=round(float(np.clip(x1 / w, 0, 1)), 4), h0=round(float(i["x"] / w), 4), h1=round(float(d["x"] / w), 4), abajo=round(float(b0 * H), 3), arriba=round(float((1 - b1) * H), 3), oscura=round(float(min(i["oscura"], d["oscura"])), 3), vuelo=vuelo)


def aplicar(o, img, P, an, al, M):
    """el mueble va de montante a montante (con lo que vuela la tapa), y las hojas donde se han visto → (foto recortada, paneles, corte (de 0 a 1) o None). La caja la mueve quien llama"""
    vuelo = 0.015 if M.get("vuelo") is None else M["vuelo"]
    if M["u0"] * an < 0.008 or (1 - M["u1"]) * an < 0.008: vuelo = max(0.0, min(vuelo, min(M["u0"], 1 - M["u1"]) * an))
    U0, U1 = max(0.0, M["u0"] - vuelo / an), min(1.0, M["u1"] + vuelo / an)
    if (U0 + 1 - U1) * an < 0.012 or (U1 - U0) * an < 0.2: U0, U1 = 0.0, 1.0
    for p in P:
        if p["tipo"] not in HOJAS: continue
        a, b = p["u0"], p["u1"]
        if abs(a - M["h0"]) * an < 0.03: a = M["h0"]
        if abs(b - M["h1"]) * an < 0.03: b = M["h1"]
        p["u0"], p["u1"] = float(np.clip((a - U0) / (U1 - U0), 0, 1)), float(np.clip((b - U0) / (U1 - U0), 0, 1))
    w = img.shape[1]; o["marco_visto"] = dict(izq=M["izq"], der=M["der"], vuelo=round(float(vuelo), 3), abajo=M["abajo"], arriba=M["arriba"], bajo=M.get("bajo"))
    return (img[:, int(U0 * w):max(int(U0 * w) + 8, int(U1 * w))], P, (U0, U1)) if (U0, U1) != (0.0, 1.0) else (img, P, None)
