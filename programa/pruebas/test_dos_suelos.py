"""(24 dic) Dos suelos en la misma planta (la cocina con baldosa y el salón con tarima)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import etapa_detalle as ed, suelos


def _pisos(f, c1=(190, 150, 108), c2=(98, 104, 106), px=100, h=500, w=700):
    r = np.random.default_rng(0); x, y = np.arange(w)[None] / px * np.ones((h, 1)), (h - np.arange(h)[:, None]) / px * np.ones((1, w)); m = f(x, y); im = np.zeros((h, w, 3)); im[~m] = c1; im[m] = c2; im *= (0.75 + 0.5 * np.exp(-((x - 1) ** 2 + (y - 4) ** 2) / 6))[..., None]
    li = np.ones((h, w), bool); li[100:220, 200:420] = False; li[300:420, 500:640] = False; return np.clip(im + r.normal(0, 8, im.shape), 0, 255).astype(np.uint8), li


def test_media_planta_de_otro_suelo(): r = suelos.partir(*_pisos(lambda x, y: x > 4.2), 100); assert r and abs(r["rect"][0] - 4.2) < 0.11 and r["rect"][1:] == (None, None, None)
def test_una_esquina_de_otro_suelo(): r = suelos.partir(*_pisos(lambda x, y: (x > 4) & (y > 2.6)), 100); assert r and abs(r["rect"][0] - 4) < 0.11 and abs(r["rect"][2] - 2.6) < 0.11 and r["rect"][1] is None and r["rect"][3] is None
def test_un_solo_suelo_con_sol_no_se_parte(): assert suelos.partir(*_pisos(lambda x, y: x > 99), 100) is None
def test_la_misma_madera_un_poco_mas_oscura_no_se_parte(): assert suelos.partir(*_pisos(lambda x, y: x > 4, (190, 150, 108), (170, 134, 96)), 100) is None


def test_en_zona():
    assert ed.en_zona((3, 1), (2, None, None, None)) and not ed.en_zona((1, 1), (2, None, None, None)) and not ed.en_zona((3, 1), (2, None, 1.5, None)) and ed.en_zona((3, 2), (2, None, 1.5, None))
