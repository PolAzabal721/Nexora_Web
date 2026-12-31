"""(31 dic) la alfombra infantil de colores salía lisa y verde, y las estanterías de pared con libros, una tabla pelada"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import alfombras

N = dict(dibujo=0.30, persa=0.01, lisa=0.2, peluda=0.1, oveja=0.0, suelo=0.05, plastico=0.0, cosas=0.21)


def test_la_de_colores_lleva_dibujo():
    assert alfombras.segun_arriba("lisa", N, 2.1, 0.31) == "dibujo"


def test_las_lisas_siguen_lisas():
    assert alfombras.segun_arriba("lisa", N, 2.1, 0.05) == "lisa"                                    # sin colores
    assert alfombras.segun_arriba("lisa", dict(N, dibujo=0.0, persa=0.0, cosas=0.99), 1.38, 0.29) == "lisa"      # la silla de oficina encima


def test_cuenta_los_colores_y_no_las_sombras():
    I = np.full((300, 300, 3), (120, 130, 100), np.uint8); assert alfombras.muchos_colores(I, 100) < 0.02
    S = I.copy(); S[:, 150:] = S[:, 150:] // 2; assert alfombras.muchos_colores(S, 100) < 0.05
    C = I.copy(); C[:90] = (220, 120, 30); C[200:, :150] = (40, 120, 190); assert alfombras.muchos_colores(C, 100) > 0.25


def test_la_estanteria_con_fondo_no_es_una_tabla():
    s = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "constructor_blender.py"), encoding="utf8").read()
    assert "alto < 0.55 and not con_fondo" in s


def test_la_alfombra_grande_se_cubre_entre_todas_las_fotos():
    s = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "etapa_detalle.py"), encoding="utf8").read()
    assert 'cubrir=q["an"] * q["al"] > 2.5' in s
