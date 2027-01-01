"""(25 dic) Paredes de piedra o de ladrillo a la vista. Salían pintadas de liso, y en una casa de piedra eso es media foto. Aquí no se repite una pieza: cada piedra es distinta, así que la pared lleva su propia foto enderezada, con la luz
igualada y lo que tapan los muebles rellenado con trozos de la misma pared (elegidos para que casen con lo que hay al lado)."""
import math
import numpy as np
from scipy import ndimage

QUE = {"piedra": ["an exposed natural stone wall", "a rustic wall of rough stones"], "ladrillo": ["an exposed brick wall", "a red brick wall"], "madera": ["a wall covered with wooden panels", "wooden wall cladding"],
       "pintada": ["a plain painted wall", "a smooth plaster wall", "a white wall with a shadow"], "azulejo": ["a tiled wall"], "papel": ["patterned wallpaper"],
       "cosa": ["a door", "a window", "a piece of furniture", "a picture on a wall", "a radiator", "clothes hanging on a wall", "a curtain", "a shelf with objects", "a tiled floor", "a fireplace with a wood burning stove", "a kitchen seen through a doorway"]}
LADO = 0.60


def trozos(im, m, px, lado=LADO):
    """→ [(columna, fila, trozo)] de los trozos que se ven enteros"""
    l = int(lado * px); T = []
    for y in range(0, max(1, im.shape[0] - l // 2), l // 2):
        for x in range(0, max(1, im.shape[1] - l // 2), l // 2):
            q = m[y:y + l, x:x + l]
            if q.size >= 0.45 * l * l and q.mean() > 0.8: T.append((x, y, im[y:y + l, x:x + l]))
    return T


def donde(R, W, H, px, lado=LADO):
    """R: [(x, y, {clase: nota})] → (u0, u1, clase, parte) del tramo de pared a la vista, o None. Las puertas, los cuadros y lo que tapa no cuentan ni a favor ni en contra"""
    l = lado * px; C = {}
    for x, y, n in R:
        ob, k = n["piedra"] + n["ladrillo"], max(n, key=n.get)
        if k == "cosa" and ob < 0.35: continue
        C.setdefault(x, []).append((ob > max(n["pintada"], n["papel"], n["azulejo"], n["madera"]), n["ladrillo"] - n["piedra"], y / px))
    X = sorted(C); si = {x: np.mean([q[0] for q in C[x]]) >= 0.5 for x in X}; me, ini = None, None
    for i, x in enumerate(X + [None]):
        if x is not None and si[x]: ini = x if ini is None else ini; fin = x; continue
        if ini is not None:
            if me is None or fin - ini > me[1] - me[0]: me = (ini, fin)
            ini = None
    if me is None: return None
    D = [q for x in X if me[0] <= x <= me[1] for q in C[x]]; pa = float(np.mean([q[0] for q in D]))
    if len(D) < 4 or pa < 0.6: return None
    Y = [q[2] for q in D if q[0]]
    if max(Y) - min(Y) < min(0.85, 0.35 * H): return None                      # solo se ve abajo: es el hueco de una chimenea, no la pared
    u0, u1 = me[0] / px, (me[1] + l) / px; u0 = 0.0 if u0 < 0.35 else u0 + 0.12; u1 = W if W - u1 < 0.35 else u1 - 0.12
    return (float(u0), float(u1), "ladrillo" if np.mean([q[1] for q in D if q[0]]) > 0.25 else "piedra", pa) if u1 - u0 > 0.4 else None


def igualar(I, V, px, s=0.45, cuanto=0.85):
    """quita la luz: lo claro y lo oscuro de cada zona y su tono, no el dibujo de las piedras"""
    I = I.astype(np.float32); m = V.astype(np.float32); G = ndimage.gaussian_filter(m, s * px) + 1e-3; B = np.stack([ndimage.gaussian_filter(I[..., k] * m, s * px) / G for k in range(3)], -1); return np.clip(I * (np.median(I[V], 0) / np.maximum(B, 6)) ** cuanto, 0, 255)


def rellenar(I, V, px, bloque=0.34, borde=0.08, semilla=3, intentos=220):
    """lo que no se ve, con trozos de la misma pared: en cada sitio, el que mejor casa con lo que ya hay alrededor → la pared entera, o None si no hay de dónde coger"""
    r = np.random.default_rng(semilla); h, w = V.shape; R = I.astype(np.float32).copy(); ok = V.copy(); fu = ndimage.binary_erosion(V, iterations=max(1, int(0.02 * px)), border_value=1)
    for B in (int(bloque * px), int(0.6 * bloque * px), int(0.4 * bloque * px)):
        B = min(B, h, w); c = np.pad(np.cumsum(np.cumsum(fu.astype(np.int64), 0), 1), ((1, 0), (1, 0))); L = c[B:, B:] - c[:-B, B:] - c[B:, :-B] + c[:-B, :-B]; Y, X = np.where(L >= 0.995 * B * B)
        if len(Y) >= 12: break
    else: return None
    S = I.astype(np.float32); p = max(4, B - int(borde * px)); G = [(min(y, h - B), min(x, w - B)) for y in range(0, h - B + p, p) for x in range(0, w - B + p, p)]; G = [q for q in dict.fromkeys(G) if not ok[q[0]:q[0] + B, q[1]:q[1] + B].all()]
    while G:
        G.sort(key=lambda q: -ok[q[0]:q[0] + B, q[1]:q[1] + B].mean()); y, x = G.pop(0); K = ok[y:y + B, x:x + B]; T = R[y:y + B, x:x + B]
        if K.all(): continue
        i = r.choice(len(Y), min(intentos, len(Y)), replace=False); me = None
        for j in i:
            if abs(Y[j] - y) < 0.3 * B and abs(X[j] - x) < 0.3 * B: continue
            s = S[Y[j]:Y[j] + B:3, X[j]:X[j] + B:3]; k = K[::3, ::3]; e = float(((s - T[::3, ::3])[k] ** 2).mean()) if k.sum() > 12 else float(r.random())
            if me is None or e < me[0]: me = (e, j)
        if me is None: continue
        s = S[Y[me[1]]:Y[me[1]] + B, X[me[1]]:X[me[1]] + B]
        if K.any(): a = np.clip(ndimage.distance_transform_edt(np.pad(K, 1, mode="edge"))[1:-1, 1:-1] / max(2.0, 0.022 * px), 0, 1)[..., None]
        else: a = np.zeros((*K.shape, 1))
        R[y:y + B, x:x + B] = T * a + s * (1 - a); ok[y:y + B, x:x + B] = True
    return R


def de_piedra(R, forma, px, lado=LADO):
    """de los trozos preguntados, qué parte de la foto es de verdad esa pared (y no la cocina que se ve por la puerta ni un abrigo colgado): cada punto lo votan los trozos que lo cogen"""
    l = int(lado * px); S = np.zeros(forma, np.int16)
    for x, y, n in R: S[y:y + l, x:x + l] += 1 if n["piedra"] + n["ladrillo"] > max(n["pintada"], n["papel"], n["azulejo"], n["madera"], n["cosa"] * 0.8) else -1
    return S > 0


def hacer(im, m, u0, u1, px, fuera=()):
    """→ (la foto de ese tramo, ya limpia y entera; su color). fuera: [(u0, u1, z0, z1)] lo que no es pared (puertas, ventanas, cuadros)"""
    h = im.shape[0]; a, b = int(u0 * px), int(math.ceil(u1 * px)); V = m.copy()
    for p, q, z0, z1 in fuera: V[max(0, int(h - (z1 + 0.04) * px)):max(0, int(h - max(0.0, z0 - 0.04) * px)), max(0, int((p - 0.05) * px)):max(0, int((q + 0.05) * px))] = False
    I, V = im[:, a:b], V[:, a:b]; V = V & (I.max(-1) < 250)
    if V.mean() < 0.12: return None
    Z = igualar(I, V, px); R = rellenar(Z, V, px)
    return None if R is None else (np.clip(R, 0, 255).astype(np.uint8), [int(v) for v in np.median(Z[V], 0)])


def relieve(R, px, ladrillo=False):
    """de la foto, cuánto sale cada punto → 0 (el fondo de la junta) a 255 (la cara de la piedra). (31 dic) No vale «lo claro, hacia fuera»: el cemento entre ladrillos suele ser más claro que el ladrillo, y salía la junta y se hundía el ladrillo.
    La junta es una raya fina: si lo que se aparta del resto en rayas finas es lo claro, la junta es clara; si es lo oscuro, oscura"""
    I = R.astype(np.float32); pase = lambda l: ndimage.gaussian_filter(l, 0.0025 * px) - ndimage.gaussian_filter(l, 0.05 * px)
    l = I.mean(-1); d = pase(l); s = max(1.0, float(np.std(d))); d = np.clip(d / s, -2.4, 2.4); k = _cola(d)
    c = pase((I[..., 0] - I[..., 2]) * 120 / np.maximum(l, 20)); sc = float(np.std(c)); c = np.clip(c / max(1.0, sc), -2.4, 2.4); kc = _cola(c)
    if ladrillo and sc > 7.0 and abs(kc) > max(0.10, 1.5 * abs(k)): d, k = c, kc             # (1 ene) ladrillo y cemento igual de claros: lo que los separa es el color. En la piedra no vale: hay piedras de varios colores
    if k > 0.04: d = -d
    c = np.clip((d + 1.15) / 1.0, 0, 1); c = c * c * (3 - 2 * c); e, n = ndimage.label(c < 0.5); ar = ndimage.sum(np.ones_like(c), e, np.arange(n + 1)); suelto = (ar < (0.055 * px) ** 2)[e] & (e > 0)      # un poro o una mancha dentro de una piedra no es junta: las juntas van unidas unas con otras
    c = np.where(suelto | ndimage.binary_dilation(suelto, iterations=4) & (c > 0.02), np.maximum(c, 0.92), c); c = ndimage.gaussian_filter(c, 0.0035 * px); return np.clip(255 * (0.80 * ndimage.gaussian_filter(c, 0.002 * px) + 0.20 * np.clip((d + 1) / 2.6, 0, 1)), 0, 255).astype(np.uint8)


def _cola(d):
    """hacia qué lado tiene la cola larga (−1 a 1). La cara de las piezas ocupa mucho y se aparta poco; las juntas, poco y mucho: la cola larga es la suya"""
    a, b = np.percentile(d, [4, 96]); m = float(np.median(d)); return float(((b - m) - (m - a)) / max(1e-6, b - a))


def poner(t, esc, cams, ims, det, notas=None, PX=260):
    """w["piedra"] = dict(clase, u0, u1, z1, img, alto, ancho, fu, fz, color) en cada pared que lo es → cuántas"""
    import geometria as g
    from PIL import Image
    H = float(esc["medidas"]["alto"]); n = 0
    for w in esc["paredes"]:
        if w["nombre"] not in ims: continue
        im, m, px = ims[w["nombre"]]; a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"], float) - a)))
        if L < 0.5 or m.mean() < 0.1: continue
        T = trozos(im, m, px)
        if len(T) < 4: continue
        if notas is None:
            # primero, a ojo: una pared lisa no hace falta preguntarla
            f = float(np.median([np.abs(z.astype(np.float32).mean(-1) - ndimage.gaussian_filter(z.astype(np.float32).mean(-1), 0.02 * px)).mean() for _, _, z in T]))
            if f < 2.2: continue
            import plantas, verificador
            M = verificador._siglip(); pr = lambda L_: [dict(zip(QUE, (float(v) for v in f_))) for f_ in plantas._por_foto(M, [Image.fromarray(np.ascontiguousarray(z)).resize((224, 224), Image.BICUBIC) for z in L_], QUE, lote=8)]
            if max(q["piedra"] + q["ladrillo"] for q in pr([z for _, _, z in T[:: max(1, len(T) // 6)][:6]])) < 0.35: continue      # seis trozos y ninguno lo parece
            R = [(x, y, q) for (x, y, _), q in zip(T, pr([z for _, _, z in T]))]
        else: R = [(x, y, notas(w, x / px, z)) for x, y, z in T]
        r = donde(R, L, H, px)
        if r is None: continue
        u0, u1, cl, pa = r; eu = (np.array(w["b"], float) - a) / L; i2, c = (g.textura_nitida(cams, np.array([*a, 0.0]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), L, H, normal=np.array([eu[1], -eu[0], 0.0]), px_m=PX, max_cams=12, tapan=g.estorban(esc["objetos"])) if cams else (im, 1.0)); m2, p2 = (g.ULTIMA_MASCARA.copy(), PX) if cams else (m, px)
        si = np.asarray(Image.fromarray(de_piedra(R, im.shape[:2], px)).resize((i2.shape[1], i2.shape[0]), Image.NEAREST)); m2 = m2 & si
        F = [(q["u0"], q["u1"], q.get("z0", 0.0), q["z1"]) for k in ("ventana", "puerta", "chimenea", "cuadro", "tele", "cortina") for q in det.get(w["nombre"], {}).get(k, []) if q.get("voto", 1) >= 0.3] + [(q["u0"], q["u1"], q.get("z0", 0.0), q["z1"]) for q in w.get("vanos") or []]; q = hacer(i2, m2, u0, u1, p2, F)
        if q is None: t.log(f"{w['nombre']}: de {cl} ({pa:.2f}), pero se ve demasiado poco para copiarla"); continue
        nm = f"piedra_{w['nombre']}"; Image.fromarray(q[0]).save(t.ruta("texturas", nm + ".jpg"), quality=93); Image.fromarray(relieve(q[0], p2, cl == "ladrillo")).save(t.ruta("texturas", nm + "_relieve.png")); w["piedra"] = dict(clase=cl, u0=round(u0, 3), u1=round(u1, 3), z1=round(H, 3), img=nm + ".jpg", relieve=nm + "_relieve.png", ancho=round(q[0].shape[1] / p2, 4), alto=round(q[0].shape[0] / p2, 4), fu=round(u0, 3), fz=0.0, color=q[1]); n += 1
        t.log(f"{w['nombre']}: de {cl} a la vista ({pa:.2f} de {len(R)} trozos), de {u0:.2f} a {u1:.2f} m, con su foto")
    return n
