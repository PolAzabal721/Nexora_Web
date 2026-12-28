"""(26 dic) unas sillas pintadas de verde menta no salen blancas; unas blancas, sí"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest; pytest.importorskip("cv2")
from PIL import Image
import sillas


def fotos(c): r = np.random.default_rng(0); a = np.full((96, 96, 3), (170, 110, 70), np.float32) + r.normal(0, 6, (96, 96, 3)); a[20:50, 30:60] = np.array(c) + r.normal(0, 4, (30, 30, 3)); return lambda o: [Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))]
silla = lambda: dict(tipo="silla", estilo="madera", _pin_crudo=[208, 209, 198], color_patas=[232, 235, 228], color=[232, 235, 228])


def test_menta():
    O = [silla(), silla()]; r = sillas.pastel(O, [], None, lambda F: {"mint green": .3, "duck egg blue": .2, "white": .15, "cream": .1}, fotos((190, 218, 206))); assert r and O[0]["_pastel"][0] < -6
    c = sillas.con_tono([231, 242, 232], O[0]["_pastel"]); assert c[1] - c[0] > 18 and c[1] > 225                       # verde de verdad, e igual de clara


def test_blanca():
    O = [silla()]; assert not sillas.pastel(O, [], None, lambda F: {"mint green": .1, "white": .5, "cream": .2}, fotos((225, 225, 220))) and "_pastel" not in O[0]
    assert not sillas.pastel(O, [], None, lambda F: {"mint green": .6, "white": .1}, fotos((225, 225, 220)))                # si en las fotos no hay ni un punto de ese color, tampoco


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
