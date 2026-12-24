"""(24 dic) Qué suelo es y con qué se dibuja. El tipo se decide mirando las fotos enteras donde más suelo se ve (62 casas etiquetadas a mano: 87 % de acierto;
mirando solo el trozo de suelo, como antes, 21 %). La baldosa se mide por sus juntas, la tabla por su dirección, y la textura sale del catálogo libre, teñida con el color real."""
import math, numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG

TIPOS = {"tarima": ["a wooden plank floor", "a laminate wood floor"], "espiga": ["a herringbone parquet floor"], "baldosa": ["a ceramic tile floor with grout lines", "large floor tiles", "a stone tile floor"], "moqueta": ["a carpeted floor", "a wall-to-wall carpet"],
         "vinilo": ["a speckled vinyl floor", "a linoleum floor"], "marmol": ["a polished marble floor"], "terrazo": ["a terrazzo floor"], "cemento": ["a smooth concrete floor"]}
PESO = {"moqueta": 0.12, "vinilo": 0.3, "baldosa": 1.5, "cemento": 0.4, "marmol": 0.7, "terrazo": 0.7}                      # el modelo dice «moqueta» de más en cuanto la foto está movida


def fotos_de_suelo(cams, X, B, n=6, dentro=None):
    """las fotos donde más suelo de ESTA habitación se ve → [(cámara, recorte (x0, y0, x1, y1))]"""
    m = (np.abs(X[:, 2]) < 0.03) & (X[:, 0] > B["x0"] + .1) & (X[:, 0] < B["x1"] - .1) & (X[:, 1] > B["y0"] + .1) & (X[:, 1] < B["y1"] - .1); F = X[m]
    if len(F) < 200: return []
    F = F[np.random.default_rng(0).choice(len(F), min(1500, len(F)), replace=False)].astype(float)
    if dentro is not None: F = F[[dentro(p) for p in F]]
    if len(F) < 60: return []
    L = []
    for i, c in enumerate(cams[:: max(1, len(cams) // 90)]):
        ok, u, v, z = g.visibles(c, F); c._prof = None
        if ok.sum() < 30: continue
        L.append((len(np.unique((np.c_[u[ok] / c.w, v[ok] / c.h] * 12).astype(int), axis=0)), i, c, (int(np.percentile(u[ok], 4)), int(np.percentile(v[ok], 4)), int(np.percentile(u[ok], 96)), int(np.percentile(v[ok], 96)))))
    L.sort(key=lambda q: -q[0]); E = []
    for q in L:
        if all(abs(q[1] - e[1]) > 2 for e in E): E.append(q)
        if len(E) == n: break
    return [(q[2], q[3]) for q in E]


def tipo_de_suelo(fotos, trozos=(), px=300):
    """→ {tipo: probabilidad} con SigLIP2 sobre la foto entera y sobre la zona de suelo; y la veta: la madera la tiene en una dirección, la moqueta y el vinilo moteado no (62 casas: 87 % → 92 %)"""
    import torch, os, verificador
    M = verificador._siglip(); L = [(k, x) for k, v in TIPOS.items() for x in v]
    if "stx_suelo" not in M: M["stx_suelo"] = M["sp"](text=[f"This is a photo of {x}." for _, x in L], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    P = np.zeros(len(TIPOS))
    for c, r in fotos:
        im = Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB"); I = [im] + ([im.crop(r)] if r[2] - r[0] > 40 and r[3] - r[1] > 40 else [])
        with torch.no_grad(): z = M["sm"](input_ids=M["stx_suelo"], **M["sp"](images=I, return_tensors="pt").to(M["sdev"])).logits_per_image.cpu().numpy().astype(float)
        z = z + np.log([PESO.get(k, 1.0) for k, _ in L]); q = np.exp(z - z.max(1, keepdims=True)); q /= q.sum(1, keepdims=True); P += np.array([q[:, [i for i, (k2, _) in enumerate(L) if k2 == k]].sum(1).mean() for k in TIPOS])
    if len(trozos):
        import materiales as ma
        cl = float(np.median([direccion(np.clip(ma.sin_luz(z, px), 0, 255), np.ones(z.shape[:2], bool), px)[1] for z in trozos])); ig = float(np.median([ma.grano(z, px)[1] for z in trozos]))
        P = P * np.array([0.25 if k in ("tarima", "espiga") and cl < 2 and ig > 0.3 else 0.35 if k in ("moqueta", "vinilo", "cemento") and cl > 6 and ig < 0.2 else 1.0 for k in TIPOS])
    return {k: float(v) for k, v in zip(TIPOS, P / max(1e-9, P.sum()))}


def direccion(im, libre, px):
    """hacia dónde van las tablas (grados, 0 = a lo largo de x) y cómo de claro está; con todas las juntas y vetas a la vista"""
    a = im.astype(np.float32).mean(2); a = ndimage.gaussian_filter(a, max(1.0, 0.004 * px)); gx, gy = ndimage.sobel(a, 1), ndimage.sobel(a, 0); m = ndimage.binary_erosion(libre, iterations=3); f = np.hypot(gx, gy); m &= f > np.percentile(f[m], 60) if m.sum() > 500 else False
    if m.sum() < 500: return 0.0, 0.0
    t = (np.degrees(np.arctan2(gy[m], gx[m])) + 90) % 180; w = np.minimum(f[m], np.percentile(f[m], 95)); h = np.bincount((t / 3).astype(int) % 60, weights=w, minlength=60); h = (h + np.roll(h, 1) + np.roll(h, -1)) / 3; k = int(h.argmax()); return float((180 - (k * 3 + 1.5)) % 180), float(h[k] / max(1e-6, np.median(h)))


def pintar_baldosa(an, al, color, junta, dibujo=None, px=420, nx=3, ny=3, semilla=0):
    """nx × ny baldosas con su junta, cada una de un tono un pelo distinto, y si hay dibujo (mármol, piedra) un trozo distinto en cada una"""
    r = np.random.default_rng(semilla); w, h = int(an * px), int(al * px); T = np.zeros((h * ny, w * nx, 3), np.float32); e = max(1, int(round(0.0022 * px)))
    for j in range(ny):
        for i in range(nx):
            z = np.zeros((h, w, 3), np.float32) + color
            if dibujo is not None:
                q = dibujo; y, x = r.integers(max(1, q.shape[0] - h + 1)), r.integers(max(1, q.shape[1] - w + 1)); q = q[y:y + h, x:x + w].astype(np.float32); q = q if q.shape[:2] == (h, w) else np.asarray(Image.fromarray(dibujo).resize((w, h))).astype(np.float32); z *= q / np.maximum(8, q.reshape(-1, 3).mean(0))
            z *= 1 + r.normal(0, 0.012); z[:e] = z[-e:] = junta; z[:, :e] = z[:, -e:] = junta; T[j * h:(j + 1) * h, i * w:(i + 1) * w] = z
    return np.clip(T, 0, 255).astype(np.uint8), w * nx / px, h * ny / px
