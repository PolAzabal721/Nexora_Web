"""(31 dic) Las paredes de una ducha casi siempre van alicatadas, aunque el resto del baño esté pintado. En la 43896558 eran de piedra beis de suelo a techo y salían blancas: con piezas de medio metro y juntas finas, el paso general no las veía. Aquí ya se sabe dónde está la ducha: se miran solo sus paredes, de cerca."""
import math
import numpy as np
from PIL import Image

QUE = {"azulejo": ["a shower wall covered with large stone tiles", "beige travertine tiles on a wall", "ceramic wall tiles with grout lines", "a tiled shower wall"], "pintura": ["a plain painted wall", "a smooth white wall"], "otro": ["a glass shower door", "a towel", "a bathroom floor", "a blurry photo"]}


def tramo(w, b):
    """el trozo de la pared w que ocupa la ducha b (caja) → (u0, u1) o None si no está pegada a ella"""
    a = np.asarray(w["a"], float); d = np.asarray(w["b"], float) - a; L = float(np.hypot(*d)); d = d / max(L, 1e-6); s = np.array([d[1], -d[0]]); c, k = math.cos(b["yaw"]), math.sin(b["yaw"])
    P = np.array([[b["cx"] + c * x - k * y, b["cy"] + k * x + c * y] for x in (-b["sx"] / 2, b["sx"] / 2) for y in (-b["sy"] / 2, b["sy"] / 2)]) - a; v = np.abs(P @ s); u = P @ d
    if np.sort(v)[1] > 0.15: return None
    u0, u1 = max(0.0, float(u.min()) - 0.02), min(L, float(u.max()) + 0.02); return (u0, u1) if u1 - u0 > 0.45 else None


def poner(t, esc, cams, notas=None):
    import geometria as g
    H = float(esc["medidas"]["alto"]); n = 0; V = []
    for o in esc["objetos"]:
        if o["tipo"] != "banera" or o.get("estilo") != "ducha": continue
        for w in esc["paredes"]:
            q = None if w.get("alicatado") or w.get("azulejo") else tramo(w, o["caja"])
            if not q: continue
            a = np.asarray(w["a"], float); d = np.asarray(w["b"], float) - a; d = d / max(1e-6, float(np.hypot(*d))); s = np.array([d[1], -d[0]]); F = []
            for k in range(0, len(cams), max(1, len(cams) // 60)):            # foto a foto: lo cosido de varias, a través del cristal, sale borroso
                f, co = g.textura_nitida([cams[k]], np.array([*(a + d * q[0]), 0.12]), np.array([*d, 0.0]), np.array([0, 0, 1.0]), q[1] - q[0], min(2.2, H) - 0.12, normal=np.array([*s, 0.0]), px_m=220, max_cams=1); m = g.ULTIMA_MASCARA.copy()
                if m.mean() < 0.15: continue
                y, x = np.nonzero(m); y0, y1, x0, x1 = np.percentile(y, 4), np.percentile(y, 96), np.percentile(x, 4), np.percentile(x, 96); r = f[int(y0):int(y1), int(x0):int(x1)]
                if min(r.shape[:2]) > 50: F.append((float(m.mean()), r, f[m]))
            F = sorted(F, key=lambda z: -z[0])[:8]
            if len(F) < 2: continue
            if notas is None:
                import plantas, verificador
                p = plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(z[1])) for z in F], QUE)
            else: p = notas([z[1] for z in F])
            V.append((w, q, p, [np.median(z[2], 0) for z in F]))
    if not V: return 0
    t.log("paredes de la ducha: " + ", ".join(f"{w['nombre']} azulejo {p['azulejo']:.2f}, pintura {p['pintura']:.2f}" for w, _, p, _ in V))
    # las dos del rincón van iguales: basta con que una se vea clara y la otra no parezca pintada (a través del cristal, 0,25 de azulejo y 0,02 de pintura)
    if max(p["azulejo"] for _, _, p, _ in V) < 0.65: return 0
    S = [z for z in V if z[2]["pintura"] < 0.25]; c = np.median(np.concatenate([z[3] for z in S]), 0) if S else None
    if c is None: return 0
    import azulejo_fotos, os
    c = np.clip(c * min(1.45, 205 / max(60.0, float(c.max()))), 25, 238); ju = np.clip(c * 0.82, 20, 235); os.makedirs(t.ruta("texturas"), exist_ok=True); an, al = 0.60, 0.40; Image.fromarray(azulejo_fotos.pieza_lisa([int(v) for v in c], [int(v) for v in ju], an, al)).save(t.ruta("texturas", "alicatado_ducha.png"))
    for w, q, p, _ in S: w["alicatado"] = dict(img="alicatado_ducha.png", ancho=an, alto=al, pieza=[an, al], color=[int(v) for v in c], junta=[int(v) for v in ju], clase="azulejo", lisa=True, u0=round(q[0], 3), u1=round(q[1], 3), z1=round(H, 3), fu=0.0, fz=0.0, sh=0.0, por_fotos=True, de_ducha=True); n += 1
    t.log(f"ducha alicatada: {n} pared(es), color {[int(v) for v in c]}"); return n
