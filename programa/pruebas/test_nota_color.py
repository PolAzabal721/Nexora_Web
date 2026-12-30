"""(30 dic) unas sillas negras dibujadas beige no movían el parecido"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco"))


def _sala(silla, luz=(1, 1, 1)):
    I = np.zeros((300, 400, 3), np.float32); I[:180] = (222, 218, 208); I[180:] = (190, 150, 100); I[90:260, 60:160] = I[90:260, 230:330] = silla; return Image.fromarray(np.uint8(np.clip(I * luz, 0, 255)))


def test_nota_las_sillas_y_no_la_bombilla():
    import parecido as p
    f = _sala((32, 26, 19)); bien, mal, luz = (p.nota_color(f, d)[0] for d in (f, _sala((140, 111, 84)), _sala((32, 26, 19), (1.05, .95, .78)))); assert bien > 99 and mal < 75 and luz > mal + 10, (bien, mal, luz)
