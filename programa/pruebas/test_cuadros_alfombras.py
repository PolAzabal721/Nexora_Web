import os, sys, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import alfombras, cuadros, etapa_detalle as ed


def _suelo(w=640, h=440, semilla=0):
    r = np.random.default_rng(semilla); a = np.zeros((h, w, 3), np.float32) + (176, 128, 74); a *= 1 + 0.10 * np.sin(np.arange(w) / 5.0)[None, :, None]; return np.clip(a + r.normal(0, 7, (h, w, 1)), 0, 255).astype(np.uint8)


def _con_alfombra(giro, cx=300, cy=220, an=290, al=190):
    a = Image.fromarray(_suelo()); c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro)); P = [(cx + c * x * an / 2 - s * y * al / 2, cy + s * x * an / 2 + c * y * al / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; ImageDraw.Draw(a).polygon(P, fill=(120, 112, 104)); return np.asarray(a), P


def test_alfombra_recta_y_girada():
    for giro in (0, 18, -24):
        im, P = _con_alfombra(giro); x, y = [p[0] for p in P], [p[1] for p in P]; li = np.ones(im.shape[:2], bool); li[0:180, 380:640] = False                                            # una esquina, tapada por un mueble
        q = alfombras.ajustar(im, li, (min(x) + 20, min(y) + 20, max(x) - 30, max(y) - 10), 160); assert q and alfombras.buena(q, 160, 4.0 * 2.75), q
        assert abs(q["cx"] - 300) < 16 and abs(q["cy"] - 220) < 16, q
        assert abs(q["an"] - 290) < 26 and abs(q["al"] - 190) < 26, q
        assert abs((-q["giro"]) - giro) < 5, (giro, q["giro"])


def test_suelo_sin_alfombra_no_inventa():
    im = _suelo(); q = alfombras.ajustar(im, np.ones(im.shape[:2], bool), (150, 120, 420, 320), 160); assert q is None or not alfombras.buena(q, 160, 11.0)


def _cuadro(marco, ancho, pared=(205, 200, 190), giro=1.0):
    W, H = 420, 480; a = np.zeros((H, W, 3), np.uint8) + np.array(pared, np.uint8); I = Image.fromarray(a); d = ImageDraw.Draw(I); d.rectangle((36, 34, W - 40, H - 38), fill=marco); k = ancho; d.rectangle((36 + k, 34 + k, W - 40 - k, H - 38 - k), fill=(240, 240, 238))
    for j in range(6): d.line([(90 + 24 * i, 110 + 50 * j + 18 * (i % 2)) for i in range(11)], fill=(90, 90, 92), width=7)
    return np.asarray(I.rotate(giro, Image.BICUBIC, fillcolor=pared))


def test_marco_dorado_y_negro():
    im = _cuadro((186, 142, 72), 26); r = cuadros.separar(im, 500, 0.07); assert r and r["marco"], r
    assert abs(r["marco"]["ancho"] - 0.052) < 0.012 and abs(r["marco"]["color"][0] - 186) < 20
    assert r["lamina"][:6].mean() > 215 and r["lamina"][:, -6:].mean() > 215                # en la lámina ya no queda marco
    r = cuadros.separar(_cuadro((30, 28, 26), 9), 500, 0.07); assert r and r["marco"] and r["marco"]["ancho"] < 0.03 and max(r["marco"]["color"]) < 60


def test_espejo_por_el_reflejo():
    r = np.random.default_rng(1); S = np.c_[r.uniform(0, 4, 9000), np.zeros(9000) + 3.0 + r.normal(0, 0.01, 9000), r.uniform(0.2, 2.3, 9000)]; M = np.c_[r.uniform(1.2, 2.0, 4000), r.uniform(1.4, 2.0, 4000), r.uniform(0.3, 1.1, 4000)]; X = np.r_[S, M]      # la pared de enfrente (y = 3) y un mueble; la pared del espejo es y = 0
    R = X.copy(); R[:, 1] *= -1; R = R[(R[:, 0] > 1) & (R[:, 0] < 2.4)]; a, eu, nor = np.zeros(2), np.array([1.0, 0]), np.array([0, 1.0])
    assert ed.reflejo(np.r_[X, R], a, eu, nor, 1.0, 2.4, 2.5) > 0.4                              # espejo: detrás está la misma habitación, al revés
    O = np.c_[r.uniform(1, 2.4, 6000), -r.uniform(0.6, 2.2, 6000), r.uniform(0.3, 2.2, 6000)]
    assert ed.reflejo(np.r_[X, O], a, eu, nor, 1.0, 2.4, 2.5) < 0.2                              # paso a otra habitación
    assert ed.reflejo(X, a, eu, nor, 1.0, 2.4, 2.5) == 0.0                                      # pared normal


def test_puerta_por_donde_entra_la_camara():
    import habitacion as hb
    class C:
        def __init__(s, x, y): s.C = np.array([x, y, 1.5])
    W = [dict(nombre="pared_s", a=(4.0, 0.0), b=(0.0, 0.0), L=4.0), dict(nombre="pared_o", a=(0.0, 0.0), b=(0.0, 3.0), L=3.0)]
    cams = [C(1.0, -1.2 + 0.15 * i) for i in range(20)] + [C(1.0 + 0.1 * i, 1.6) for i in range(20)]; VA = {}
    assert hb.por_donde_entra(VA, W, cams, 2.5) == 1; q = VA["pared_s"][0]; assert abs((q["u0"] + q["u1"]) / 2 - 3.0) < 0.05 and "pared_o" not in VA          # u se mide desde a = (4, 0)
    assert hb.por_donde_entra(VA, W, cams, 2.5) == 0                                             # ya está
    assert hb.por_donde_entra({}, W, [C(1 + 0.1 * i, 0.05 * (-1) ** i) for i in range(20)], 2.5) == 0      # solo roza la pared


def test_armario_de_espejos_y_hojas():
    import frentes
    D = [("mirror sliding mirror door", .32, 0, .46, .09, 1.), ("sliding mirror door", .27, .44, .89, .09, 1.), ("mirror", .34, .01, .45, .24, .99)]; assert len(frentes.espejos(D, 1.32, 2.2)) == 2
    assert frentes.espejos([("mirror", .28, .1, .5, .1, .95)], 1.3, 2.2) == []                    # uno solo y dudoso: no
    P = [dict(u0=.0, u1=.94, v0=.38, v1=.71, tipo="cajon"), dict(u0=.0, u1=1., v0=.71, v1=1., tipo="cajon"), dict(u0=.0, u1=.94, v0=.04, v1=.43, tipo="cajon")]; frentes.alinear(P, .78, 1.18)
    assert all(p["u0"] == 0 and p["u1"] == 1 for p in P); v = sorted((p["v0"], p["v1"]) for p in P); assert v[0][0] == 0 and abs(v[0][1] - v[1][0]) < 1e-6 and abs(v[1][1] - v[2][0]) < 1e-6
    P = [dict(u0=0., u1=1., v0=0., v1=1., tipo="puerta")]; T = [dict(u=.44, v=.6, an=.02, al=.14, voto=.4), dict(u=.52, v=.6, an=.02, al=.14, voto=.4)]; R, n = frentes.partir(P, T, .95, .75); assert n == 1 and len(R) == 2 and abs(R[0]["u1"] - .48 / .95) < 1e-6
    P = [dict(u0=0., u1=1., v0=0., v1=1., tipo="cajon")]; T = [dict(u=.2, v=.24, an=.14, al=.03, voto=.4), dict(u=.2, v=.09, an=.14, al=.03, voto=.4)]; R, n = frentes.partir(P, T, .4, .3); assert n == 1 and len(R) == 2 and all(p["tipo"] == "cajon" for p in R)
