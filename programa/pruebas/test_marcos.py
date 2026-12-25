"""El marco de los muebles: se mide si los cajones van metidos en él, no se inventa si las hojas llegan al canto, y al recortar los cajones siguen donde estaban. Y la veta: tumbada en los cajones."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import frentes, marcos

PX = 400


def _mueble(an=0.60, al=0.70, iz=0.045, sobra=(0.0, 0.0), marco=True, seed=1):
    """una mesilla blanca de dos cajones sobre un fondo gris; sobra: lo que coge la foto de más a cada lado"""
    r = np.random.default_rng(seed); W = an + sum(sobra); h, w = int(al * PX), int(W * PX); I = np.full((h, w, 3), (95, 88, 80), float); x0, x1 = int(sobra[0] * PX), int((sobra[0] + an) * PX); I[:int(0.80 * h), x0:x1] = (226, 224, 216)
    a, b = (x0 + int(iz * PX), x1 - int(iz * PX)) if marco else (x0, x1); P = []
    for v0, v1 in ((0.30, 0.60), (0.62, 0.92)):
        y0, y1 = int((1 - v1) * h), int((1 - v0) * h)
        for q in (slice(y0 - 1, y0 + 1), slice(y1 - 1, y1 + 1)): I[q, a:b] = (90, 86, 80)
        if marco: I[y0:y1, a - 1:a + 1] = (90, 86, 80); I[y0:y1, b - 1:b + 1] = (90, 86, 80)
        P.append(dict(tipo="cajon", u0=a / w, u1=b / w, v0=v0, v1=v1, color=[226, 224, 216]))
    return np.clip(I + r.normal(0, 2.0, I.shape), 0, 255).astype(np.uint8), P, W, al


def test_el_marco_se_mide_y_lo_de_al_lado_se_recorta():
    im, P, W, H = _mueble(sobra=(0.02, 0.09)); M = marcos.mirar(im, P, W, H)
    assert M and abs(M["izq"] - 0.045) < 0.006 and abs(M["der"] - 0.045) < 0.006 and abs(M["u0"] * W - 0.02) < 0.006 and abs(M["u1"] * W - 0.62) < 0.006
    o = {}; im2, P2, k = marcos.aplicar(o, im, P, W, H, M); an = W * (k[1] - k[0]); assert 0.60 <= an < 0.645 and im2.shape[1] < im.shape[1]
    assert abs((P2[0]["u1"] - P2[0]["u0"]) * an - 0.51) < 0.01 and abs(P2[0]["u0"] - (1 - P2[0]["u1"])) * an < 0.012 and o["marco_visto"]["izq"] == M["izq"]


def test_si_los_cajones_llegan_al_canto_no_hay_marco():
    im, P, W, H = _mueble(marco=False); assert marcos.mirar(im, P, W, H) is None


def test_con_marco_los_cajones_no_se_estiran_hasta_el_borde():
    f = lambda: [dict(tipo="cajon", u0=0.10, u1=0.90, v0=0.3, v1=0.6), dict(tipo="cajon", u0=0.10, u1=0.90, v0=0.6, v1=0.92)]
    P = f(); frentes.alinear(P, 0.5, 0.7); assert P[0]["u0"] == 0.0
    P = f(); frentes.alinear(P, 0.5, 0.7, canto=False); assert abs(P[0]["u0"] - 0.10) < 1e-6 and abs(P[1]["v1"] - 0.92) < 1e-6


def test_la_veta_tumbada_y_de_pie():
    from scipy import ndimage as nd
    r = np.random.default_rng(3); a = nd.gaussian_filter(r.normal(0, 1, (160, 300)), (1.2, 40)); a = 120 + 14 * a / a.std(); q = np.repeat(a[..., None], 3, 2)
    assert frentes.hilo(q) < -0.5 and frentes.hilo(np.transpose(q, (1, 0, 2))) > 0.5


def test_el_liston_de_abajo_y_las_patas_salen_del_marco():
    import bases
    im, P, W, H = _mueble(); h, w = im.shape[:2]; im = im.copy(); iz = int(0.045 * PX)
    im[int(0.80 * h):, :iz] = (226, 224, 216); im[int(0.80 * h):, w - iz:] = (226, 224, 216); M = marcos.mirar(im, P, W, H); assert M and abs(M["bajo"] - 0.14) < 0.01
    im[int(0.80 * h):] = (226, 224, 216); im[int(0.80 * h):int(0.80 * h) + 6] = (150, 146, 138); assert marcos.mirar(im, P, W, H)["bajo"] is None      # un zócalo entero, con su sombra: no son patas
    o = dict(id=1, tipo="mueble_bajo", nombre="mesilla", marco_visto=dict(izq=0.045, der=0.045, bajo=0.14)); a = bases.mirar; bases.mirar = lambda t, objs, cams: {1: dict(tipo="suelo", alto=0.0)}
    class T:
        def log(s, m): pass
    try: bases.poner(T(), [o], []); assert o["base"]["tipo"] == "patas" and o["base"]["alto"] == 0.14
    finally: bases.mirar = a


def test_tiradores_a_juego_solo_si_uno_casi_no_se_vio():
    import frentes
    a, b = dict(tirador="barra", _tir_vistos=12), dict(tirador="pomo", _tir_vistos=3); assert not frentes.tiradores_a_juego(a, b) and a["tirador"] == "barra" and b["tirador"] == "pomo"
    a, b = dict(tirador="barra", _tir_vistos=8), dict(tirador="pomo", _tir_vistos=1); assert frentes.tiradores_a_juego(a, b) and a["tirador"] == b["tirador"] == "barra"
    a, b = dict(tirador="barra"), dict(tirador="pomo"); frentes.tiradores_a_juego(a, b); assert a["tirador"] == b["tirador"] == "pomo"
