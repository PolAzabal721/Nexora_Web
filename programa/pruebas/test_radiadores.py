"""(26 dic) los radiadores, en su sitio"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_el_radiador_va_delante_de_su_pared():
    """(26 dic) el de 44796579, debajo de la ventana, estaba cuatro centímetros por detrás del plano de la pared"""
    import radiadores
    W = [dict(nombre="pared_n", a=[-.69, 2.96], b=[2.10, 2.96])]; o = dict(tipo="radiador", caja=dict(cx=.81, cy=3.01, sx=1.11, sy=.13, yaw=0.0, z0=.1, z1=.76)); k = radiadores.delante_de_su_pared(o, W); assert k > .1 and o["caja"]["cy"] + .065 < 2.96 and abs(o["caja"]["cx"] - .81) < 1e-6
    o["caja"]["cy"] = 2.89; assert radiadores.delante_de_su_pared(o, W) == 0.0
