"""(1 ene) los barrotes del cabecero no son dibujo de la pared; un papel que sigue por encima, sí"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import etapa_detalle as ed

PX, H, L = 160, 2.5, 1.6      # el pecho de una chimenea, con la cama delante y un cuadro grande encima


def pared(alto):
    im = np.full((int(H * PX), int(L * PX), 3), 200, np.uint8); n = int((H - alto) * PX); im[n:, ::12] = 40; im[n:, 1::12] = 40; im[n:, 2::12] = 40; return im


CAMA = [(0.0, 1.6, 0.0, 0.75, 0.0, "cama")]; CUADRO = [dict(u0=0.3, u1=1.3, z0=1.6, z1=2.3)]; V = np.ones((int(H * PX), int(L * PX)), bool)


def test_barrotes():
    assert ed.sin_la_cama(pared(1.4), CAMA, CUADRO, L, H, V) == []


def test_papel():
    assert ed.sin_la_cama(pared(2.5), CAMA, [], L, H, V) is None


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("bien")
