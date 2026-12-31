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


def test_lo_de_al_lado_no_tine_el_suelo():
    assert ed.color_del_suelo([180, 121, 61], 29, [197, 145, 104]) == [197, 145, 104]      # moqueta beis entre sofás rojos (42445670)
    assert ed.color_del_suelo([149, 79, 47], 16, [103, 73, 55]) == [103, 73, 55]           # roble con la pared naranja (44358222)


def test_la_moqueta_puede_ser_gris():
    import suelo_blanco as sb
    r = dict(color=[198, 193, 196], fotos=17, tramos=8); c = sb.moqueta_a_medias(dict(tipo="moqueta", color=[227, 167, 120]), r); assert c[0] > c[1] > c[2] and 1.2 < c[0] / c[2] < 1.5
    assert sb.moqueta_a_medias(dict(tipo="tarima", color=[227, 167, 120]), r) is None
