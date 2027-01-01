import re, os
import numpy as np
S = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "etapa_objetos.py"), encoding="utf8").read(); N = dict(np=np); exec(re.search(r"^def de_la_misma_tela\(.*?(?=^\S)", S, re.S | re.M).group(0), N); f = N["de_la_misma_tela"]


def test_sofa_claro_con_cojines_negros():
    """44358222: el cojín negro era el grupo más grande y el sofá beis salía marrón oscuro"""
    c = np.array([[58, 44, 36], [129, 97, 68], [171, 142, 112], [209, 188, 159], [242, 248, 240]]); g = f(c, np.array([2300, 1700, 2100, 1500, 400])); assert 0 not in g and 2 in g


def test_sofa_oscuro_de_verdad(): assert f(np.array([[40, 38, 36], [58, 55, 52], [80, 76, 71], [200, 190, 180], [150, 60, 40]]), np.array([3000, 2500, 1200, 900, 400]))[0] == 0
def test_rojo(): assert 0 in f(np.array([[205, 5, 26], [160, 4, 20], [193, 89, 49], [248, 185, 121], [90, 60, 40]]), np.array([4000, 2000, 700, 700, 600]))


def test_un_sofa_gris_al_sol_no_es_blanco():
    """47334963: el montón claro, 206; lo de en medio, 135"""
    import etapa_objetos as eo
    c = eo.ni_tan_claro([206, 211, 207], [135, 130, 119]); assert 155 < c.mean() < 178
    assert list(eo.ni_tan_claro([165, 149, 129], [137, 116, 92])) == [165, 149, 129]      # se llevan poco (44358222)
    assert list(eo.ni_tan_claro([206, 211, 207], [47, 36, 19])) == [206, 211, 207]      # sofá claro lleno de cojines negros


def test_el_color_reconocido_llega_al_dibujo():
    """(1 ene) 48458452"""
    import colores_vistos as cv
    o = dict(color=[150, 131, 103], colores=[[141, 125, 98], [60, 60, 60]]); cv.al_color(o, [182, 166, 139]); assert o["color"] == o["colores"][0] == [182, 166, 139] and o["colores"][1] == [60, 60, 60]
    o = dict(color=[1, 1, 1], colores=[[9, 9, 9]], tela=dict(img="x.png")); cv.al_color(o, [5, 5, 5]); assert o["colores"][0] == [9, 9, 9]
    o = dict(color=[1, 1, 1]); cv.al_color(o, [5, 5, 5]); assert "colores" not in o
