"""(26 dic) Una mancha oscura pegada al borde de la foto de la pared no puede tirar la casa entera, y una tele de verdad se sigue encontrando."""
import os, sys, tempfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import etapa_escena as ee


class T:
    def __init__(s, d): s.d = d
    def ruta(s, *a): return os.path.join(s.d, *a)


def escena(d, manchas, L=3.0, H=2.5, px=220):
    os.makedirs(os.path.join(d, "texturas"), exist_ok=True); im = np.full((int(H * px), int(L * px)), 200, np.uint8)
    for u0, u1, z0, z1 in manchas: im[int((H - z1) * px):int((H - z0) * px), int(u0 * px):int(u1 * px)] = 20
    Image.fromarray(im).convert("RGB").save(os.path.join(d, "texturas", "p.png")); return [dict(nombre="p", a=[0, 0], b=[-L, 0], textura="p.png")], [dict(tipo="mueble_bajo", id=1, caja=dict(cx=-1.5, cy=0.25, sx=1.4, sy=0.4, yaw=0.0, z0=0.0, z1=0.5))]


def pasa(manchas):
    with tempfile.TemporaryDirectory() as d: P, O = escena(d, manchas); return ee.buscar_teles(T(d), O, P, 2.5)


def test_mancha_en_el_borde(): assert pasa([(0.80, 0.835, 0.6, 0.66)]) == []                # siete píxeles en el canto del trozo que se mira


def test_tele_de_verdad(): L = pasa([(1.0, 2.0, 0.7, 1.27)]); assert len(L) == 1 and 0.9 < L[0]["caja"]["sx"] < 1.1


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
