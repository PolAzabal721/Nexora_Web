"""(24 dic) De qué es el rodapié: blanco, de madera, oscuro o de baldosa. Por el color solo se falla: con luz de bombilla y el reflejo de un suelo de madera, uno blanco sale marrón y se dibujaba de roble.
Se enderezan los trozos de abajo de las paredes que están despejados y SigLIP dice qué es."""
import numpy as np
from PIL import Image
import geometria as g

QUE = {"blanco": ["the bottom of a wall with a white skirting board", "a white painted baseboard above the floor"], "madera": ["the bottom of a wall with a brown wooden baseboard", "a natural wood skirting board above the floor"], "oscuro": ["the bottom of a wall with a black or dark grey baseboard"],
       "baldosa": ["the bottom of a wall with a ceramic tile baseboard", "a tiled wall meeting a tiled floor"], "sin": ["a plain wall meeting the floor without any baseboard"]}


def trozos(PA, cams, paredes, tope=5, largo=1.1, alto=0.42, px=380):
    """PA: {pared: (imagen enderezada, dónde está libre, px)} → fotos enderezadas del pie de la pared donde no hay nada delante"""
    C = []
    for w in paredes:
        if w["nombre"] not in PA: continue
        im, li, p = PA[w["nombre"]]; h = li.shape[0]; b = li[h - int(0.24 * p):h - 2].mean(0) > 0.92; x = 0
        while x < len(b):
            if not b[x]: x += 1; continue
            y = x
            while y < len(b) and b[y]: y += 1
            if (y - x) / p >= 0.35: C.append(((y - x) / p, x / p, y / p, w))
            x = y
    out = []
    for an, u0, u1, w in sorted(C, key=lambda c: -c[0])[: 2 * tope]:
        a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"], float) - a))); e = (np.array(w["b"], float) - a) / L; n = np.array([e[1], -e[0]]); m = (u0 + u1) / 2; k = min(largo, an)
        im, v = g.textura_nitida(cams, np.array([*(a + e * (m - k / 2)), 0.0]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), k, alto, normal=np.array([*n, 0.0]), px_m=px, max_cams=4)
        if v > 0.85: out.append(im)
        if len(out) == tope: break
    return out


def mirar(PA, cams, paredes):
    """→ ({clase: probabilidad}, nº de trozos) o None"""
    T = trozos(PA, cams, paredes)
    if not T: return None
    import plantas, verificador
    return plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(z)) for z in T][:5], QUE, "This is a photo of {}."), len(T)


def decidir(t, esc, PA, cams):
    """corrige el color del rodapié medido con lo que dice la foto"""
    r = mirar(PA, cams, esc["paredes"])
    if r is None: return
    d, n = r; k = max(d, key=d.get); t.log(f"rodapié: {k} ({', '.join(f'{a} {b:.2f}' for a, b in sorted(d.items(), key=lambda z: -z[1])[:3])}; {n} trozos)"); R = esc.get("rodapie"); c = np.array(R["color"], float) if R else None; mad = R is not None and c[0] > c[1] > c[2] and c[0] - c[2] > 0.30 * c[0]
    if k == "blanco" and d[k] > 0.5:
        if R is None: esc["rodapie"] = dict(alto=0.08, color=[234, 232, 227])
        elif mad or c.mean() < 200: R["color"] = [234, 232, 227]
    elif k == "madera" and d[k] > 0.6 and R is not None and not mad and c.mean() < 170: R["color"] = [int(v) for v in np.clip(np.array([1.18, 0.98, 0.76]) * c.mean(), 0, 235)]
    elif k == "sin" and d[k] > 0.75 and R is not None: esc.pop("rodapie")
