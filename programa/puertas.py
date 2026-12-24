"""(24 dic) Cómo es cada puerta: lisa, de plafones, con cristales arriba o toda de cristal; de qué lado y de qué clase es la manilla; y su color, sin contar los cristales."""
import numpy as np
from PIL import Image

ESTILOS = {"lisa": ["a plain flat interior door", "a flush wooden door"], "plafones": ["an interior door with raised panels", "a white six panel door"], "media": ["a door with frosted glass panes in its upper half", "an interior door with glass panels"], "cristalera": ["a full length glass door", "a glass patio door"]}


def parecido(im, textos):
    """→ (nombre, seguridad): a cuál de esas cosas se parece más"""
    import torch, verificador
    M = verificador._siglip(); K = [(k, x) for k, L in textos.items() for x in L]; x = M["sp"](text=[f"This is a photo of {q}." for _, q in K], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
    with torch.no_grad(): z = M["sm"](input_ids=x, **M["sp"](images=[Image.fromarray(np.ascontiguousarray(im))], return_tensors="pt").to(M["sdev"])).logits_per_image[0].cpu().numpy().astype(float)
    p = np.exp(z - z.max()); p /= p.sum(); d = {}
    for (k, _), v in zip(K, p): d[k] = d.get(k, 0) + float(v)
    k = max(d, key=d.get); return k, d[k]


def estilo(im):
    """→ (nombre, seguridad) mirando la puerta enderezada"""
    return parecido(im, ESTILOS)


def manilla(im, W, H, detectar):
    """→ dict(lado: 0 izquierda o 1 derecha, z, tipo) o None"""
    me = None
    for _, s, u0, u1, v0, v1 in detectar(Image.fromarray(im), ("door handle. door knob.",)):
        an, al = (u1 - u0) * W, (v1 - v0) * H; u, z = (u0 + u1) / 2, (v0 + v1) / 2 * H
        if s < 0.25 or an > 0.24 or al > 0.32 or not 0.75 < z < 1.35 or 0.28 < u < 0.72: continue
        if me is None or s > me[0]: me = (s, dict(lado=int(u > 0.5), z=round(float(z), 3), tipo="palanca" if an > 1.35 * al or al > 0.13 else "pomo"), (u0, u1, v0, v1))
    if me is None: return None
    try:                                                                      # pomo o palanca: visto de lado el recuadro engaña, se mira de cerca
        h, w = im.shape[:2]; u0, u1, v0, v1 = me[2]; r = 0.9 * max((u1 - u0) * w, (v1 - v0) * h); cx, cy = (u0 + u1) / 2 * w, (1 - (v0 + v1) / 2) * h; z_ = im[int(max(0, cy - r)):int(cy + r) + 1, int(max(0, cx - r)):int(cx + r) + 1]; k, s_ = parecido(z_, {"pomo": ["a round door knob"], "palanca": ["a lever door handle", "a long door pull handle"]})
        if s_ > 0.65: me[1]["tipo"] = k
    except Exception: pass
    return me[1]


def color(im, vista, est):
    """el de la hoja: con cristales arriba, solo la parte de abajo; toda de cristal, el de su marco"""
    h, w = im.shape[:2]; m = vista.copy()
    if est == "media": m[:int(0.55 * h)] = False
    if est == "cristalera": m[int(.1 * h):int(.93 * h), int(.16 * w):int(.84 * w)] = False
    q = np.asarray(im)[m].astype(float)
    if len(q) < 200: return None
    k = np.round(q / 18).astype(int); u, n = np.unique(k, axis=0, return_counts=True); z = np.abs(k - u[n.argmax()]).max(1) <= 1; c = np.median(q[z], 0)
    return [235, 233, 228] if c.min() > 116 and c.max() - c.min() < 0.27 * c.max() else [int(v) for v in c]      # casi todas las claras y sin color son blancas: la foto las coge en sombra
