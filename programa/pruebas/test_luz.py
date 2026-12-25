# (25 dic) La luz de la casa: cuándo se corrige y cuánto.
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import luz, suelos, etapa_detalle as ed, colores_vistos as cv


def test_un_blanco_naranja_dice_la_luz_y_una_pared_naranja_no():
    n = lambda c: luz.tinte(c, (0, 3)); noche = [(n([190, 130, 75]), 1.2, "techo"), (n([200, 150, 95]), 0.6, "cama")]; x = luz.juntar(noche); q = luz.cuanto(x); assert q is not None and q[2] > 1.25 and q[0] < 0.95
    dia = [(n([185, 180, 168]), 1.2, "techo")]; assert luz.cuanto(luz.juntar(dia)) is None
    bano = [(n([240, 110, 5]), 1.2, "techo"), (n([210, 205, 195]), 1.5, "inodoro")]; assert luz.cuanto(luz.juntar(bano)) is None      # un techo pintado de naranja con el váter blanco: es pintura


def test_lo_dicho():
    m, f = luz.dicho({"cream": 0.4, "white": 0.4, "beige": 0.2}); assert abs(m[0]) < 3 and 4 < m[1] < 14 and f > 0.7


def test_lo_quemado_no_se_vuelve_azul_y_no_se_pasa():
    im = np.full((60, 80, 3), (180, 130, 80), np.uint8); im[:10, :10] = 255; o = luz.corregir(im, [0.8, 1.0, 1.6]); assert (o[0, 0] == 255).all() and abs(int(o[30, 30, 0]) - int(o[30, 30, 2])) < 30
    neutra = np.full((60, 80, 3), (190, 186, 180), np.uint8); k = luz.sin_pasarse(neutra, np.array([0.8, 1.0, 1.6])); r = neutra[0, 0] * k; assert r[2] < 1.12 * r[0]      # esa foto ya la arregló el móvil


def test_dos_suelos_por_lo_que_son():
    R = np.full((12, 20, 5), np.nan); r = np.random.default_rng(0)
    for j in range(12):
        for i in range(20):
            if r.random() < 0.6: p = [.8, .08, .04, .04, .04] if i < 13 else [.12, .5, .05, .25, .08]; p = np.maximum(np.array(p) + r.normal(0, .12, 5), .01); R[j, i] = p / p.sum()
    q = suelos.partir_por_material(R); assert q and q["dentro"] == "duro" and q["fuera"] == "madera" and abs(q["rect"][0] - 5.2) < 0.45, q
    R[:, :, :] = np.where(np.isfinite(R), [.8, .08, .04, .04, .04], R); assert suelos.partir_por_material(R) is None


def test_el_tono_del_suelo_el_de_toda_la_casa():
    c = ed.color_del_suelo([167, 147, 136], 35, [117, 124, 134]); assert c[0] > c[1] > c[2] and 120 < np.mean(c) < 150; assert ed.color_del_suelo([123, 90, 65], 24, [100, 77, 53]) == [100, 77, 53]


def test_color_por_su_nombre():
    assert cv.es_de(cv.lab(np.array([[214, 178, 196.]])), "rosa").all() and not cv.es_de(cv.lab(np.array([[120, 118, 112.]])), "rosa").any() and cv.es_de(cv.lab(np.array([[30, 45, 80.]])), "azul marino").all()


def test_la_colcha_blanca_es_blanca_y_la_verde_verde(tmp_path):
    import camas, luz as lz
    class T:
        def ruta(self, *a): return str(tmp_path.joinpath(*a))
        def log(self, m): pass
    no = {k: 0.0 for k in lz.LAB}; o = dict(cama=dict(color_colcha=[173, 148, 112], almohadas=[dict(color=[180, 160, 125])])); k = camas.ropa(T(), o, None, None, dict(no, white=.4, cream=.2, **{"off-white": .35})); c = o["cama"]["color_colcha"]; assert k is not None and min(c) > 165 and max(c) - min(c) < 32 and min(o["cama"]["almohadas"][0]["color"]) > 170, c
    o = dict(cama=dict(color_colcha=[70, 110, 80])); assert camas.ropa(T(), o, None, None, dict(no, green=.8, white=.1)) is None and o["cama"]["color_colcha"] == [70, 110, 80]
