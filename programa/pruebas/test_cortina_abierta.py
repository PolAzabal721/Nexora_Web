"""(26 dic) una cortina abierta, con la ventana en medio, son dos hojas y no una cerrada de dos metros"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cortinas

PX = 200


def pared(tela=(28, 36, 58), abierta=True, arriba=True, fondo=(205, 190, 165), an=0.42):
    """dos metros y medio de pared con una ventana; las hojas, de 0,30 a 2,20"""
    r = np.random.default_rng(1); H, W = int(2.8 * PX), int(2.5 * PX); im = np.zeros((H, W, 3), np.float32) + fondo; f = lambda z: H - int(z * PX); c = lambda u: int(u * PX); im[f(1.65):f(0.65), c(.75):c(1.75)] = (235, 242, 250)
    x = np.arange(W); pl = 1 + 0.35 * np.sin(2 * np.pi * x / (0.09 * PX))
    for a, b in (((.30, .30 + an), (2.20 - an, 2.20)) if abierta else ((.30, 2.20),)): im[f(2.6):f(0.02), c(a):c(b)] = (np.array(tela)[None] * pl[c(a):c(b), None])[None]
    if arriba and abierta: im[f(2.6):f(1.65), c(.30):c(2.20)] = np.array(tela) * 1.1
    return np.clip(im + r.normal(0, 4, im.shape), 0, 255).astype(np.uint8), np.ones((H, W), bool), dict(u0=.30, u1=2.20, z0=.02, z1=2.6), [dict(u0=.75, u1=1.75, z0=.65, z1=1.65)]


def test_dos_hojas_y_hasta_donde_se_ve():
    for ve in (True, False):
        im, v, q, V = pared(); g = cortinas.abierta(im, v, PX, q, V if ve else []); assert g and abs(g["hojas"][0][1] - .72) < .04 and abs(g["hojas"][1][0] - 1.78) < .04 and abs(g["z"] - 1.65) < .06
    im, v, q, V = pared(arriba=False); g = cortinas.abierta(im, v, PX, q, V); assert g and g["z"] > 2.45                                          # sin estor: se ve hasta arriba


def test_cerrada_no_se_parte():
    im, v, q, V = pared(abierta=False); assert cortinas.abierta(im, v, PX, q, V) is None
    im, v, q, V = pared(tela=(215, 208, 190), abierta=False); assert cortinas.abierta(im, v, PX, q, V) is None


def test_si_la_tela_es_como_la_pared_no_se_inventa():
    im, v, q, V = pared(tela=(205, 190, 165)); g = cortinas.abierta(im, v, PX, q, []); assert g is None or g["claro"] >= .45




def test_la_galeria_no_hace_pliegues():
    im, v, q, V = pared(); g = cortinas.abierta(im, v, PX, q, V); H = im.shape[0]; assert cortinas.galeria(im, v, PX, dict(q, z1=1.64), g["hojas"]) is None
    im2 = im.astype(np.float32); r = np.random.default_rng(3); f = lambda z: H - int(z * PX); im2[f(2.6):f(2.2), int(.3 * PX):int(2.2 * PX)] = np.array((30, 38, 60)); x = np.arange(im.shape[1]); pl = 1 + 0.35 * np.sin(2 * np.pi * x / (0.09 * PX))
    for a, b in ((.30, .72), (1.78, 2.20)): im2[f(2.2):f(0.02), int(a * PX):int(b * PX)] = (np.array((28, 36, 58))[None] * pl[int(a * PX):int(b * PX), None])[None]
    im2 = np.clip(im2 + r.normal(0, 1, im2.shape), 0, 255).astype(np.uint8); z = cortinas.galeria(im2, v, PX, q, [(.30, .72), (1.78, 2.20)]); assert z and abs(z[0] - 2.2) < .05 and z[1] == 2.6


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
