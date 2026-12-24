"""El dibujo del mantel: se saca la pieza que se repite aunque haya cosas encima, y una mesa lisa o de cristal con reflejos no tiene dibujo."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baldosas, tableros


def mantel(px=500, w=1.2, h=0.8, a=0.06, b=0.05, trasto=True):
    y, x = np.mgrid[0:int(h * px), 0:int(w * px)] / px; g = 0.5 + 0.5 * np.cos(2 * np.pi * x / a) * np.cos(2 * np.pi * y / b); im = 150 + 60 * g[..., None] * np.array([1.0, 0.97, 0.9]); im = im + np.random.default_rng(0).normal(0, 4, im.shape)
    if trasto: im[60:180, 80:260] = [150, 80, 40]
    return np.clip(im, 0, 255).astype(np.uint8)


def test_el_dibujo_sale_aunque_haya_algo_encima():
    im = mantel(); v = np.ones(im.shape[:2], bool); z = tableros.limpio(im, v, 500); assert not z[80:160, 100:240].any() and z.mean() > 0.6
    p = baldosas.pieza(im, z, 500, dmin=0.018, dmax=0.22, minimo=0.55); es = lambda v, d: abs(v / d - round(v / d)) < 0.06 and v < 2.2 * d      # la pieza, o dos juntas
    assert p and es(p["ancho"], 0.06) and es(p["alto"], 0.05) and tableros.costura(p["textura"]) < 2.5


def test_lisa_no_tiene_dibujo_y_un_trozo_cualquiera_no_casa():
    im = np.clip(170 + np.random.default_rng(1).normal(0, 3, (400, 600, 3)), 0, 255).astype(np.uint8); assert baldosas.pieza(im, np.ones(im.shape[:2], bool), 500, dmin=0.018, dmax=0.22, minimo=0.55) is None
    y, x = np.mgrid[0:30, 0:30]; assert tableros.costura(np.repeat((100 + 3.0 * x)[..., None], 3, 2)) > 2.5
