"""(26 dic) la colcha carmesí que salía bermellón"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import camas


def _f(c, s=6, trozo=0.85):
    r = np.random.default_rng(int(sum(c))); im = np.zeros((60, 200, 3)) + c; im[:, int(200 * trozo):] = (120, 116, 110); return np.clip(im * r.uniform(0.8, 1.15, (60, 200, 1)) + r.normal(0, s, im.shape), 0, 255).astype(np.uint8)


def test_el_tono_de_las_fotos_con_la_claridad_de_la_nube():
    o = dict(cama=dict(color_colcha=[215, 58, 37])); c = camas.tono_de_la_colcha(o, F=[_f((181, 53, 45)), _f((214, 64, 54)), _f((205, 62, 51)), _f((149, 43, 41))]); assert c and c[2] > 48 and abs(np.dot(c, (.3, .59, .11)) - np.dot((215, 58, 37), (.3, .59, .11))) < 3, c


def test_ni_una_blanca_ni_cuando_no_se_ponen_de_acuerdo():
    assert camas.tono_de_la_colcha(dict(cama=dict(color_colcha=[230, 226, 215])), F=[_f((230, 226, 215))] * 3) is None
    assert camas.tono_de_la_colcha(dict(cama=dict(color_colcha=[215, 58, 37])), F=[_f((40, 60, 160))] * 3) is None      # eso no es la colcha


if __name__ == "__main__":
    for f in [v for k, v in list(globals().items()) if k.startswith("test_")]: f(); print("bien:", f.__name__)
