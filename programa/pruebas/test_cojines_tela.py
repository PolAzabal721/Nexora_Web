"""(25 dic) Un cojín liso es de su color, sin la foto; uno con dibujo lleva el suyo, a su tamaño y sin lo que asoma alrededor."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cojines


def foto(dibujo):
    r = np.random.default_rng(0); im = np.zeros((200, 200, 3), float) + (200, 60, 40); y, x = np.mgrid[:200, :200]; M = (abs(x - 100) < 70) & (abs(y - 100) < 70); c = np.array((40, 90, 60.0)); im[M] = c
    if dibujo: im[M & ((x // 12) % 2 == 0)] = (210, 200, 120)
    im *= (1 + .35 * np.sin(y / 60.0))[..., None]; return np.clip(im + r.normal(0, 2, im.shape), 0, 255).astype(np.uint8), M


def test_liso():
    im, M = foto(False); c, z, _ = cojines.tela(dict(entero=im, caja=(30, 30, 170, 170)), dict(liso=.9, dibujo=.1), lambda f, b: M); assert z is None and c[1] > 1.6 * c[0] and c[1] > c[2]


def test_con_dibujo_a_su_tamano():
    im, M = foto(True); M = M & (np.mgrid[:200, :200][1] < 130); c, z, _ = cojines.tela(dict(entero=im, caja=(30, 30, 170, 170)), dict(liso=.1, dibujo=.9), lambda f, b: M); A = np.asarray(z).astype(float); assert z.size == (256, 256) and not ((A[..., 0] > 150) & (A[..., 1] < 90)).any()      # nada del fondo rojo
    f = A[128].mean(-1); f = f - f.mean(); k = np.abs(np.fft.rfft(f)); assert abs(int(k.argmax()) - 256 / (24 * 256 / 140)) <= 1.01                                          # la raya, del ancho que toca (24 px de 140)
    assert abs(A[40].mean() / A[215].mean() - 1) < .25                                                                                 # la sombra de la foto, fuera
