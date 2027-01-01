"""(1 ene) sillas de madera con la tela clara: la tela no va del color de la madera"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
import colores_vistos as cv

t = types.SimpleNamespace(log=lambda s: None)


def sillas(claro):
    a = np.full((96, 96, 3), (120, 60, 30), np.uint8)
    if claro: a[30:70, 25:75] = (222, 210, 185)
    return [(dict(tipo="silla", color=[120, 80, 50], color_patas=[105, 49, 16]), dict(color="marrón", rgb=[166, 103, 67], fotos=[Image.fromarray(a)] * 2)) for _ in range(4)]


def test_la_tela_es_la_clara():
    L = sillas(True); assert cv.asiento_claro(t, "tapizada", L, None, [.7] * 8) == 4 and min(L[0][0]["color"]) > 150 and L[0][0]["color_patas"] == [105, 49, 16]


def test_las_marrones_no():
    for L, v in ((sillas(False), .9), (sillas(True), .1)): assert cv.asiento_claro(t, "tapizada", L, None, [v] * 8) == 0 and L[0][0]["color"] == [120, 80, 50]


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("bien")
