"""(31 dic) un suelo partido en dos por la luz que resulta ser el mismo: su color y la moqueta de pared a pared"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import etapa_detalle as ed


def test_el_roble_no_sale_rojizo():
    r, g, b = ed.color_de_las_dos([136, 72, 43], [103, 73, 55], [142, 109, 74]); assert 1.3 < r / g < 1.45 and 1.3 < g / b < 1.5 and 110 < r < 150      # 44358222


def test_si_coincide_o_las_zonas_no_se_parecen_se_queda():
    assert ed.color_de_las_dos([140, 105, 72], [103, 73, 53], [142, 107, 74]) == [140, 105, 72]
    assert ed.color_de_las_dos([136, 72, 43], [120, 118, 116], [142, 109, 74]) == [136, 72, 43]


def test_moqueta_de_pared_a_pared():
    m = dict(tipo="moqueta", color=[207, 198, 158], _nota=1.0); z = dict(tipo="moqueta", color=[191, 219, 248], _nota=1.0); ta = dict(tipo="tarima", color=[207, 198, 158], _nota=0.31)
    assert ed.misma_moqueta(m, ta, z)                                          # 42446595
    assert not ed.misma_moqueta(m, dict(ta, _nota=0.9), z)                     # tarima clara y moqueta: dos suelos
    assert not ed.misma_moqueta(m, dict(ta, tablas={"ancho": 0.1}), z) and not ed.misma_moqueta(dict(m, _nota=0.5), ta, z) and not ed.misma_moqueta(dict(m, tipo="tarima"), ta, z)
