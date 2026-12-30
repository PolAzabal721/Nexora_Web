"""(30 dic) Detrás del inodoro: ¿cisterna, pared lisa o cajón de obra? Las fotos decían «cisterna metida en la pared» (0,86 y 0,82), pero como había puntos donde iría la cisterna no se les hacía caso, y salía un inodoro de pie con su mochila.
Esos puntos eran un cajón de obra (22 cm de fondo, casi un metro de ancho y 1,15 de alto) o, en la otra casa, el lavabo de al lado. Una cisterna mide menos de 50 cm de ancho"""
import math
import numpy as np


def _ejes(w):
    a = np.array(w["a"], float); e = np.array(w["b"], float) - a; L = float(np.hypot(*e)); e = e / max(L, 1e-6); return a, e, np.array([e[1], -e[0]]), L


def pared_de(b, paredes, atras=None):
    """(atras: hacia dónde mira su espalda; un inodoro en un rincón está más cerca de la pared de al lado) la pared en la que se apoya → (pared, a lo largo, cuánto separado) o None"""
    M = []
    for w in paredes:
        a, e, n, L = _ejes(w); p = np.array([b["cx"], b["cy"]]) - a; u, d = float(p @ e), float(p @ n)
        if -0.05 < u < L + 0.05 and 0 < d < 1.0 and (atras is None or float(n @ atras) < -0.8): M.append((d, w, u))
    return (lambda m: (m[1], m[2], m[0]))(min(M, key=lambda m: m[0])) if M else None


def _sale(U, D, Z, u0, u1, z0, z1, minimo=12):
    m = (U > u0) & (U < u1) & (Z > z0) & (Z < z1); return float(np.median(D[m])) if m.sum() >= minimo else None


def detras(X, b, w, u):
    """→ ("pared", None), ("cisterna", None), ("cajon", dict(u0, u1, fondo, alto)) o (None, None) si no se ve"""
    a, e, n, L = _ejes(w); U, D, Z = (X[:, :2] - a) @ e, (X[:, :2] - a) @ n, X[:, 2]; k = (D > -0.12) & (D < 0.60) & (np.abs(U - u) < 1.6) & (Z < 1.7); U, D, Z = U[k], D[k], Z[k]; f = _sale(U, D, Z, u - 0.16, u + 0.16, 0.64, 0.86, 40)      # (por debajo de 64 cm está la tapa)
    if f is None: return None, None
    if f < 0.06: return "pared", None
    if not 0.09 < f < 0.36: return None, None
    p = 0.05; igual = lambda x: (lambda s: s is not None and abs(s - f) < 0.035)(_sale(U, D, Z, x, x + p, 0.64, 0.95)); i = j = 0
    while u - (i + 1) * p > -0.03 and igual(u - (i + 1) * p): i += 1
    while u + (j + 1) * p < L + 0.03 and igual(u + j * p): j += 1
    if (i + j) * p < 0.60: return "cisterna", None
    alto = 0.9
    while alto < 1.6 and (lambda s: s is not None and abs(s - f) < 0.05)(_sale(U, D, Z, u - 0.25, u + 0.25, alto, alto + 0.05)): alto += 0.05
    return "cajon", dict(u0=round(max(0.0, u - i * p), 3), u1=round(min(L, u + j * p), 3), fondo=round(f, 3), alto=round(alto, 2))


def color(cams, w, q):
    """el color del frente del cajón, enderezado donde está"""
    import geometria as g
    a, e, n, _ = _ejes(w); im, _c = g.textura_nitida(cams, np.array([*(a + e * q["u0"] + n * q["fondo"]), 0.45]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), q["u1"] - q["u0"], q["alto"] - 0.45, normal=np.array([*n, 0.0]), px_m=200, max_cams=6); M = g.ULTIMA_MASCARA
    return [int(v) for v in np.median(im[M], 0)] if M.mean() > 0.25 else None


PULSADOR = {"cromo": ["a shiny chrome flush plate on a bathroom wall"], "blanco": ["a white plastic flush plate on a wall"], "negro": ["a black flush plate on a wall"], "nada": ["a plain wall", "a bathroom wall with tiles"]}


def pulsador(t, o, w, u, fondo, cams):
    """de qué es la placa del pulsador, en la pared enderezada de encima (siempre salía blanca; las dos mías son cromadas)"""
    import geometria as g, plantas, verificador
    from PIL import Image
    a, e, n, _ = _ejes(w); im, _c = g.textura_nitida(cams, np.array([*(a + e * (u - 0.35) + n * fondo), 0.75]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), 0.7, 0.7, normal=np.array([*n, 0.0]), px_m=400, max_cams=3)
    if g.ULTIMA_MASCARA.mean() < 0.6: return
    p = plantas._notas(verificador._siglip(), [Image.fromarray(np.ascontiguousarray(im))], PULSADOR); k = max(("cromo", "blanco", "negro"), key=p.get)
    if p[k] > 0.35: o["pulsador"] = k; t.log(f"  pulsador: {k} ({p[k]:.2f})")


def mirar(t, o, paredes, X, cams, oculta):
    """oculta: lo que dicen las fotos (0 a 1). Le pone o["estilo"] = "oculta" si toca, y a la pared su cajón → qué hay detrás o None si no se sabe"""
    if X is None: return None
    import banos
    m = pared_de(o["caja"], paredes, np.asarray(banos.marco(o, o.get("frente", "y0"))[2], float))
    if m is None: return None
    w, u, d = m; que, q = detras(np.asarray(X, float), o["caja"], w, u)
    if que == "pared" and oculta > 0.65 or que == "cajon" and oculta > 0.45:
        o["estilo"] = "oculta"
        if que == "cajon":
            c = color(cams, w, q) if cams else None; q["color"] = c or w.get("color_liso") or [225, 224, 222]
            if not any(z["u0"] < q["u1"] and z["u1"] > q["u0"] for z in w.get("cajones") or []): w.setdefault("cajones", []).append(q)
            n = _ejes(w)[2]; o["caja"]["cx"] += float(n[0] * q["fondo"]); o["caja"]["cy"] += float(n[1] * q["fondo"])
            t.log(f"inodoro: detrás hay un cajón de obra de {q['u1'] - q['u0']:.2f} × {q['alto']:.2f} m que sale {q['fondo']:.2f}, color {q['color']}")
        else: t.log(f"inodoro: detrás la pared está lisa: sin cisterna a la vista (en las fotos, {oculta:.2f})")
        if cams: pulsador(t, o, w, u, q["fondo"] if q else 0.0, cams)
    return que
