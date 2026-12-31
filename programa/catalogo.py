"""(24 dic) Catálogo de materiales libres (CC0: Poly Haven y ambientCG). El programa compara el trozo de foto enderezado con la huella de cada muestra
(SigLIP2 en gris: solo cuenta el dibujo, no el color) y se queda con la que más se parece; luego se tiñe con el color real medido. Solo se descargan las que se usan.
catalogo.json: id, fuente, tipo, m (lado real en metros), veta («h» horizontal, «v» vertical, «» sin veta) · catalogo_huellas.npz: una fila por muestra."""
import os, json, io, time, zipfile, urllib.request, numpy as np
from PIL import Image
from scipy import ndimage
import biblioteca
from comun import CFG

AQUI = os.path.dirname(os.path.abspath(__file__)); LADO, PXM = 0.35, 400     # las huellas se hicieron con trozos de 35 cm a 400 px por metro
_C = {}


def lista():
    if not _C:
        _C["l"] = {r["id"]: r for r in json.load(open(os.path.join(AQUI, "catalogo.json"), encoding="utf8"))}; z = np.load(os.path.join(AQUI, "catalogo_huellas.npz")); _C["e"] = {str(k): v.astype(np.float32) for k, v in zip(z["ids"], z["E"])}
    return _C["l"]


def gris(z):
    a = np.asarray(z).astype(np.float32) @ np.array([.3, .59, .11], np.float32); f = ndimage.gaussian_filter(a, max(4, a.shape[0] * .3), mode="nearest"); return np.clip(128 * a / np.maximum(f, 10), 0, 255)


def veta_vertical(a):
    """¿la veta de este trozo va de arriba abajo?"""
    b = ndimage.gaussian_filter(np.asarray(a, np.float32), 1); return bool((ndimage.sobel(b, 1) ** 2).sum() >= (ndimage.sobel(b, 0) ** 2).sum())


def huella(trozos):
    """trozos en gris (2D) → huellas normalizadas"""
    import torch, verificador
    M = verificador._siglip(); I = [Image.fromarray(np.repeat(np.clip(a, 0, 255).astype(np.uint8)[..., None], 3, 2)).resize((384, 384), Image.BICUBIC) for a in trozos]; out = []
    for i in range(0, len(I), 8):
        with torch.no_grad(): e = M["sm"].get_image_features(**M["sp"](images=I[i:i + 8], return_tensors="pt").to(M["sdev"])); e = e if torch.is_tensor(e) else e.pooler_output
        out.append((e / e.norm(dim=-1, keepdim=True)).cpu().numpy())
    return np.concatenate(out)


def elegir(trozos, px, tipos, sin=(), color=None):
    """trozos (h × w × 3) a px por metro; tipos: («chapa», …); color: el medido → [(id, parecido)] de más a menos, o [] si no hay con qué"""
    L = lista(); k = int(LADO * PXM); T = []
    for z in trozos:
        n = min(int(LADO * px), *np.asarray(z).shape[:2])
        if n < 0.16 * px: continue
        y, x = (z.shape[0] - n) // 2, (z.shape[1] - n) // 2; q = np.asarray(Image.fromarray(np.asarray(z)[y:y + n, x:x + n]).resize((max(8, int(n / px * PXM)),) * 2, Image.BICUBIC)); a = gris(q)
        if a.shape[0] < k: a = np.pad(a, ((0, k - a.shape[0]),) * 2, mode="reflect") if a.shape[0] > k // 2 else np.tile(a, (3, 3))[:k, :k]
        T.append(np.rot90(a) if any(t in ("chapa", "tarima") for t in tipos) and not veta_vertical(a) else a)
    if not T: return []
    gr = float(np.median([a.std() for a in T])) * 1.25                        # (las fotos, movidas, tienen algo menos de grano que la muestra)
    e = huella(T).mean(0); e = e / np.linalg.norm(e); c = [(i, float(_C["e"][i] @ e / np.linalg.norm(_C["e"][i]))) for i, r in L.items() if r["tipo"] in tipos and i in _C["e"] and i not in sin]
    c = [(i, v - 0.022 * min(1.6, abs(np.log((L[i].get("grano", gr) + 1.0) / (gr + 1.0))))) for i, v in c]   # parecidos casi iguales: manda que tenga el mismo grano (una haya lisa no es un roble veteado)
    if color is not None:                                                     # a igual dibujo, la que ya es de ese tono: un olivo oscuro aclarado a la fuerza no parece roble
        x = np.log(np.maximum(np.asarray(color, float), 8)); dif = lambda i: (lambda y: float(np.abs((y - y.mean()) - (x - x.mean())).max() + 0.45 * abs(y.mean() - x.mean())))(np.log(np.maximum(np.asarray(L[i]["media"], float), 8))) if L[i].get("media") else 0.4; c = [(i, v - 0.075 * min(0.9, dif(i))) for i, v in c]
    return sorted(c, key=lambda q: -q[1])


_CAIDA = {"n": 0, "t": 0.0}


def _acg(id_, res="2K"):
    """material de ambientCG (zip con sus mapas) → dict con rutas"""
    d = os.path.join(biblioteca.CARPETA, "tex", id_); h = os.path.join(d, "mapas.json")
    if os.path.exists(h): return json.load(open(h))
    if _CAIDA["n"] >= 2 and time.time() - _CAIDA["t"] < 90: raise OSError("ambientCG no responde")      # (31 dic) y al minuto y medio se vuelve a probar: con dos fallos seguidos se rendía para toda la casa y la moqueta salía sin pelo
    #             # (24 dic) desde GitHub hay ratos en que no contesta: dos minutos de espera por material y el suelo entero se quedaba sin hacer
    try: b = urllib.request.urlopen(urllib.request.Request(f"https://ambientcg.com/get?file={id_}_{res}-JPG.zip", headers={"User-Agent": "salon3d"}), timeout=30).read(); _CAIDA["n"] = 0
    except Exception: _CAIDA["n"] += 1; _CAIDA["t"] = time.time(); raise
    os.makedirs(d, exist_ok=True); out = {}; z = zipfile.ZipFile(io.BytesIO(b))
    for n in z.namelist():
        k = next((k for k, s in (("color", "_Color.jpg"), ("normal", "_NormalGL.jpg"), ("rugosidad", "_Roughness.jpg")) if n.endswith(s)), None)
        if k: out[k] = os.path.join(d, k + ".jpg"); open(out[k], "wb").write(z.read(n))
    if "color" in out: out["media"] = [int(v) for v in np.asarray(Image.open(out["color"]).convert("RGB").resize((64, 64))).reshape(-1, 3).mean(0)]
    json.dump(out, open(h, "w")); return out


def primero(c, n=6):
    """de una lista [(id, parecido)], el primero que se puede tener ahora: si la web de uno no responde, vale el siguiente que más se parece (si está ya bajado o es de la otra web) → (id, material) o None"""
    for i, v in c[:n] + [q for q in c[n:] if lista()[q[0]]["fuente"] == "ph" or os.path.exists(os.path.join(biblioteca.CARPETA, "tex", q[0], "mapas.json"))][:3]:
        try: return i, material(i)
        except Exception as e_: print(f"material {i}: {e_}")
    return None


def pareja(a, normal=False, s=0.03):
    """(25 dic) la muestra de una moqueta sin sus zonas más claras y más oscuras: miden medio palmo, se repiten cada 35 cm y de lejos la moqueta lisa de verdad salía a nubes. Se queda el pelo (lo que mide menos de un centímetro)"""
    a = np.asarray(a).astype(np.float32); g_ = max(2.0, s * a.shape[1]); lo = np.stack([ndimage.gaussian_filter(a[..., k], g_, mode="wrap") for k in range(3)], -1); m = lo.reshape(-1, 3).mean(0)
    if normal: a[..., :2] += m[:2] - lo[..., :2]
    else: a *= m / np.maximum(lo, 1.0)
    return np.clip(a, 0, 255).astype(np.uint8)


def material(id_, vertical=False):
    """descarga (una vez) la muestra elegida → {color, normal, rugosidad, media, m}; vertical=True: con la veta de arriba abajo"""
    r = lista()[id_]; q = dict(biblioteca.textura(id_) if r["fuente"] == "ph" else _acg(id_)); q["m"] = r["m"]
    if r["tipo"] == "moqueta" and CFG.get("moqueta_pareja", True):
        for k in ("color", "normal"):
            if not q.get(k): continue
            s = os.path.join(os.path.dirname(q[k]), k + "_pareja.jpg")
            if not os.path.exists(s): Image.fromarray(pareja(Image.open(q[k]).convert("RGB"), k == "normal")).save(s, quality=94)
            q[k] = s
    if vertical and r.get("veta") == "h":
        for k in ("color", "normal", "rugosidad"):
            if not q.get(k): continue
            s = os.path.join(os.path.dirname(q[k]), "v_" + os.path.splitext(os.path.basename(q[k]))[0] + ".jpg")
            if not os.path.exists(s):
                a = np.rot90(np.asarray(Image.open(q[k]).convert("RGB")))
                if k == "normal": a = np.stack([255 - a[..., 1], a[..., 0], a[..., 2]], -1)   # al girar la imagen también gira hacia dónde se inclina la superficie
                Image.fromarray(np.ascontiguousarray(a)).save(s, quality=94)
            q[k] = s
    return q


def fuerza(a, px):
    """cuánto se marcan las vetas de un trozo, en las que mide un centímetro o más (las finas, en un vídeo movido, se borran y no se pueden comparar)"""
    z = np.log(np.maximum(np.asarray(a, np.float32) @ np.array([.3, .59, .11], np.float32), 6.0)); b = ndimage.gaussian_filter(z, 0.006 * px, mode="nearest") - ndimage.gaussian_filter(z, 0.05 * px, mode="nearest"); k = int(0.012 * px)
    b = b[k:-k, k:-k] if min(b.shape) > 4 * k else b; return float(np.percentile(b, 88) - np.percentile(b, 12)) / 2.35


def fuerza_dentro(trozos, px, an, al):
    """(25 dic) lo mismo dentro de cada baldosa: en un trozo de medio metro caen sus juntas, y un gres liso con la junta oscura parecía mármol muy veteado. Se mira por ventanas de media baldosa y valen las más tranquilas, que son las que no pisan ninguna junta → fuerza o None"""
    la = int(max(0.09, 0.55 * min(an, al, 0.40)) * px); F = []
    for z in trozos:
        h, w = np.asarray(z).shape[:2]; p = max(1, la // 4); f = [fuerza(z[y:y + la, x:x + la], px) for y in range(0, h - la + 1, p) for x in range(0, w - la + 1, p)]
        if len(f) >= 4: F.append(float(np.percentile(f, 20)))
    return float(np.median(F)) if F else None


def rebaja_en_baldosa(trozos, px, an, al, mat):
    """→ por cuánto hay que rebajar el dibujo de la muestra (de 0,15 a 1) para que cada baldosa se vea tan lisa o tan veteada como en las fotos, o None si no se puede saber"""
    f = fuerza_dentro(trozos, px, an, al)
    if f is None: return None
    try: k = max(128, int(400 * float(mat.get("m", 1.0)))); I = np.asarray(Image.open(mat["color"]).convert("RGB").resize((k, k), Image.BOX)); la = int(max(0.09, 0.55 * min(an, al, 0.40)) * 400); r = np.random.default_rng(0); m = float(np.median([fuerza(I[y:y + la, x:x + la], 400) for y, x in zip(r.integers(0, max(1, k - la), 24), r.integers(0, max(1, k - la), 24))]))
    except Exception: return None
    return float(np.clip(1.15 * f / max(m, 1e-3), 0.15, 1.0)) if m > 0.004 else 1.0


def contraste(trozos, px, mat):
    """→ por cuánto hay que rebajar el dibujo de la muestra para que se marque lo mismo que en la foto (de 0,3 a 1)"""
    try: im = Image.open(mat["color"]).convert("RGB"); k = max(128, int(400 * float(mat.get("m", 1.0)))); m = fuerza(np.asarray(im.resize((k, k), Image.BOX)), 400)
    except Exception: return 1.0
    f = [fuerza(z, px) for z in trozos if min(np.asarray(z).shape[:2]) > 0.14 * px]
    return float(np.clip(1.15 * np.median(f) / max(m, 1e-3), 0.3, 1.0)) if f and m > 0.004 else 1.0
