"""(31 dic, Pol) dormitorio verde: cristales de la puerta, cabecero recto, pantalla cuadrada y la segunda balda"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import estantes_deducidos as ed, etapa_detalle, puertas

PX = 220


def _puerta(cortada=True):
    im = np.zeros((int(2.06 * PX), int(0.62 * PX), 3), float); im[:] = (170, 100, 72); im[:, :10] = (70, 45, 30)      # la librería de al lado
    for z in np.arange(0.27, 1.9, 0.30): im[int((2.06 - z - 0.13) * PX):int((2.06 - z) * PX), int(0.18 * PX):(int(0.62 * PX) if cortada else int(0.54 * PX))] = (95, 92, 90)
    return np.clip(im + np.random.RandomState(0).normal(0, 3, im.shape), 0, 255).astype(np.uint8)


def test_las_franjas_de_cristal():
    im = _puerta(); R = puertas.bandas_de_cristal(im, np.ones(im.shape[:2], bool), PX); assert len(R) == 6
    for q in R: assert abs(q[0] - 0.18) < 0.02 and q[1] > 0.55 and abs(q[3] - q[2] - 0.13) < 0.02


def test_una_lisa_no_lleva_franjas():
    im = np.full((450, 136, 3), (170, 100, 72), np.uint8); assert puertas.bandas_de_cristal(im, np.ones(im.shape[:2], bool), PX) == []


def test_pantalla_cuadrada():
    class T:
        def log(s, m): pass
    O = [dict(tipo="lampara_pie", pantalla="conica", caja=dict(z1=1.3), n=v) for v in (dict(cuadrada=.97, redonda=.01), dict(cuadrada=.36, redonda=.27), dict(cuadrada=.55, redonda=.02))]
    assert etapa_detalle.pantallas_cuadradas(T(), O, None, None, notas=lambda o: o["n"]) == 1 and O[0]["pantalla"] == "cuadrada" and O[1]["pantalla"] == "conica"


def test_la_balda_de_arriba_con_algo_mas_de_margen():
    q = lambda y, z: dict(tipo="caja", X=[0.2, y, z + 0.05], an=0.3, al=0.10, veces=3); e = dict(objetos=[], encimeras=[], paredes=[dict(nombre="n", a=[0, 0], b=[0.0, 3.0])]); F = [q(0.8, 2.06), q(1.4, 2.09), q(1.75, 2.16)]
    assert not ed.deducir(e, F)
    e["objetos"] = [dict(id=1, tipo="estanteria", balda=True, desde_fotos=True, caja=dict(cx=0.12, cy=1.4, sx=1.2, sy=0.24, yaw=1.5708, z0=1.66, z1=1.70))]; assert len(ed.deducir(e, F)) == 1
