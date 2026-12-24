"""(24 dic) Qué chimenea es. Todas se dibujaban igual: un mueble oscuro que sobresale con la foto pegada delante. La que tiene su marco (repisa, jambas y el hierro) queda bien así; pero la de obra es un hueco en la pared, con
su ladrillo, la viga de madera encima y casi siempre una estufa de hierro dentro."""
import math
import numpy as np
from PIL import Image
from scipy import ndimage

TIPO = {"estufa": ["a wood burning stove standing inside a fireplace opening", "a black iron wood stove with a glass door"], "marco": ["a fireplace with a mantelpiece surround", "a cast iron fireplace with an arched decorative insert", "a marble fireplace surround"],
        "hueco": ["an open brick fireplace with logs", "an empty brick fireplace opening in a wall"]}
FORMA = {"redonda": ["a cylindrical wood burning stove", "a round modern stove"], "cuadrada": ["a rectangular box shaped wood burning stove", "a traditional square cast iron stove with legs"]}
DENTRO = {"ladrillo": ["a fireplace opening with exposed brick walls inside"], "liso": ["a fireplace opening with plain plastered walls inside", "a fireplace with a black metal interior"]}


def viga(im, vista, px, q, pared):
    """la repisa de encima del hueco, buscada en la pared enderezada (im, px por metro, fila 0 arriba): una franja seguida de otro color que la pared, de 6 a 34 cm de alto → dict(u0, u1, z0, z1, color) o None"""
    h, w = vista.shape; f = im.astype(np.float32); d = np.abs(f - np.asarray(pared, np.float32)).max(2); L = q["u1"] - q["u0"]; fila = lambda z: int(np.clip(h - z * px, 0, h - 1)); c0, c1 = max(0, int((q["u0"] + 0.12 * L) * px)), min(w, int((q["u1"] - 0.12 * L) * px)); t, b = fila(q["z1"] + 0.45), fila(max(0.4, q["z1"] - 0.30))
    if c1 - c0 < 0.3 * px or b - t < 0.2 * px: return None
    v = vista[t:b, c0:c1]; s = np.array([np.median(d[t + i, c0:c1][v[i]]) if v[i].mean() > 0.6 else np.nan for i in range(b - t)]); o = s > 26; l, n = ndimage.label(np.nan_to_num(o)); me = None
    for k in range(1, n + 1):
        I = np.where(l == k)[0]; al = len(I) / px; m = np.median(f[t + I[0] + 2:t + I[-1] - 1, c0:c1].reshape(-1, 3), 0) if len(I) > 5 else None
        if m is None or not 0.06 < al < 0.34 or I[0] == 0 or m.max() < 45: continue      # lo negro es la boca del hueco
        co = np.array([np.median(d[t + I[0] + 2:t + I[-1] - 1, x]) for x in range(w)]) > 22; x0 = (c0 + c1) // 2; a = x0
        while a > 0 and co[max(0, a - int(0.03 * px)):a].any(): a -= 1
        e = x0
        while e < w - 1 and co[e:e + int(0.03 * px) + 1].any(): e += 1
        if (e - a) / px > 0.75 * L and (me is None or al > me["z1"] - me["z0"]): me = dict(u0=a / px, u1=e / px, z0=(h - t - I[-1] - 1) / px, z1=(h - t - I[0]) / px, color=[int(x) for x in m])
    if me: me["u0"], me["u1"] = max(me["u0"], q["u0"] - 0.45), min(me["u1"], q["u1"] + 0.45)
    return me


def hondo(X, a, eu, nor, q):
    """cuánto se mete en el muro, por los puntos medidos detrás de la pared → metros (0 si no se mete)"""
    d, u = (X[:, :2] - a) @ nor, (X[:, :2] - a) @ eu; m = (u > q["u0"] + 0.06) & (u < q["u1"] - 0.06) & (X[:, 2] > 0.08) & (X[:, 2] < q["z1"] - 0.08) & (d < 0.12) & (d > -1.0)
    return 0.0 if m.sum() < 60 else float(np.clip(-np.percentile(d[m], 12), 0.0, 0.6)) if (d[m] < -0.10).mean() > 0.22 else 0.0


def mirar(t, q, crop, im, vista, px, pared, X, a, eu, nor, detectar, notas=None):
    """q: la chimenea encontrada (u0, u1, z1); crop: su foto enderezada; im, vista, px: la pared entera. Si es de obra, le pone q["hueco"], q["fondo"], q["viga"], q["estufa"] y q["ladrillo"]"""
    if notas is None:
        import verificador, plantas
        M = verificador._siglip(); notas = lambda D: plantas._notas(M, [Image.fromarray(np.ascontiguousarray(crop))], D)
    p = notas(TIPO); k = max(p, key=p.get); f = hondo(X, a, eu, nor, q); t.log("  chimenea: " + ", ".join(f"{n} {v:.2f}" for n, v in sorted(p.items(), key=lambda q: -q[1])) + f"; se mete {f:.2f} m")
    if k == "marco" or p[k] < 0.5 or f < 0.08 and p[k] < 0.8: return None
    q["hueco"] = True; q["fondo"] = round(max(0.28, min(0.5, f)), 2); v = viga(im, vista, px, q, pared)
    if v:
        q["viga"] = v
        if v["z0"] < q["z1"]: q["z1"] = max(0.5, v["z0"] - 0.03)              # el recuadro cogía también la viga
        t.log(f"  viga de {v['u1'] - v['u0']:.2f} × {v['z1'] - v['z0']:.2f} m a {v['z0']:.2f} del suelo, color {v['color']}")
    h, w = crop.shape[:2]; W, H = q["u1"] - q["u0"], q["z1"]; es = None
    if k == "estufa":
        for et, s, u0, u1, v0, v1 in detectar(Image.fromarray(np.ascontiguousarray(crop)), ("wood stove.",)):
            if s > 0.3 and 0.18 < u1 - u0 < 0.8 and v1 - v0 > 0.4 and v0 < 0.25 and (es is None or s > es[0]): es = (s, u0, u1, v1)
        _, u0, u1, v1 = es or (0, 0.30, 0.70, 0.80); fo = notas(FORMA); r = max(fo, key=fo.get); an = float(np.clip((u1 - u0) * W, 0.34, min(0.75, 0.8 * W))); q["estufa"] = dict(u=round(q["u0"] + (u0 + u1) / 2 * W, 3), an=round(an, 3), al=round(float(np.clip(v1 * H, 0.42, H - 0.06)), 3), forma=r); t.log(f"  estufa {r} ({fo[r]:.2f}) de {an:.2f} × {q['estufa']['al']:.2f} m")
    d = notas(DENTRO); z = np.asarray(crop).astype(np.float32); m = np.ones((h, w), bool); m[int(0.62 * h):] = False
    if es: m[:, int(es[1] * w):int(es[2] * w)] = False
    c = np.percentile(z[m], 62, axis=0) if m.sum() > 400 else np.array([110, 84, 66.0]); q["ladrillo"] = bool(d["ladrillo"] > 0.5); c = np.clip(c * max(1.0, 104 / max(30.0, c.mean())), 0, 225); q["color_dentro"] = [int(x) for x in c]; t.log(f"  por dentro, {'ladrillo' if q['ladrillo'] else 'liso'} ({d['ladrillo']:.2f}) {q['color_dentro']}"); return k


def dibujar_ladrillo(color, junta=(176, 168, 156), px=900, filas=8, semilla=0):
    """un trozo de pared de ladrillo a soga que casa por los cuatro lados → (imagen, ancho, alto en metros)"""
    r = np.random.default_rng(semilla); L, A, J = 0.215, 0.065, 0.010; n = 3; W, H = int(n * (L + J) * px), int(filas * (A + J) * px); T = np.zeros((H, W, 3), np.float32) + np.asarray(junta, float) * 0.72; T *= (1 + ndimage.gaussian_filter(r.normal(0, 1, (H, W)), 1.2, mode="wrap") * 0.10)[..., None]
    lo = ndimage.gaussian_filter(r.normal(0, 1, (H, W)), 9, mode="wrap"); lo /= lo.std(); fi = ndimage.gaussian_filter(r.normal(0, 1, (H, W)), 1.6, mode="wrap"); fi /= fi.std()
    for i in range(filas):
        y0, y1 = int((i * (A + J) + J / 2) * px), int((i * (A + J) + J / 2 + A) * px)
        for j in range(n):
            x0 = int(((j + 0.5 * (i % 2)) * (L + J) + J / 2) * px); I = np.arange(x0, x0 + int(L * px)); X = I % W; h, w = y1 - y0, len(I); u, v = np.minimum(np.arange(w), np.arange(w)[::-1]), np.minimum(np.arange(h), np.arange(h)[::-1]); d = np.minimum(u[None], v[:, None]) + 2.2 * fi[y0:y1][:, X]; m = np.clip((d - 1.5) / 2.5, 0, 1)[..., None]
            c = np.asarray(color, float) * np.exp(r.normal(0, 0.16) + np.array([r.normal(0, .03), 0, r.normal(0, .05)])); T[y0:y1, X] = T[y0:y1, X] * (1 - m) + m * c * np.exp(0.07 * lo[y0:y1][:, X] + 0.06 * fi[y0:y1][:, X])[..., None]
    return np.clip(T, 0, 255).astype(np.uint8), W / px, H / px
