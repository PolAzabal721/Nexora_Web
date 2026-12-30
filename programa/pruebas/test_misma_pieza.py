import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import suelos

B = dict(tipo="pieza", baldosa=dict(an=.296, al=.296, giro=44.0))


def test_las_tablas_eran_las_baldosas(): T = dict(tipo="tarima", giro=45.0, tablas=dict(ancho=.289)); assert suelos.misma_pieza(B, T) is B and suelos.misma_pieza(T, B) is B


def test_tarima_de_verdad(): assert suelos.misma_pieza(B, dict(giro=45.0, tablas=dict(ancho=.12))) is None and suelos.misma_pieza(B, dict(giro=0.0, tablas=dict(ancho=.29))) is None and suelos.misma_pieza(B, dict(baldosa=dict(an=.29, al=.29))) is None
