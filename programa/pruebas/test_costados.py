# costados y tapa de los muebles a partir del borde de la cara delantera (punto 6 del plan de noche)
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import etapa_escena as ee

LISO = [100, 100, 100]


def frente():
    """cara delantera 100 x 200: borde izquierdo rojo, borde derecho azul, resto gris"""
    f = np.full((100, 200, 3), 100, np.uint8)
    f[:, :10] = (200, 0, 0); f[:, -10:] = (0, 0, 200)
    return f


def rojo(c): return c[0] > 180 and c[2] < 30
def azul(c): return c[2] > 180 and c[0] < 30


def test_delantera_y0_cada_costado_continua_su_borde_y_se_funde():
    r = ee.costados_y_tapa(frente(), 0.5, LISO, LISO, detras=1)
    assert rojo(r["x0"][50, -1]) and azul(r["x1"][50, 0])          # junto a la cara delantera
    assert list(r["x0"][50, 0]) == LISO and list(r["x1"][50, -1]) == LISO   # al fondo, liso
    assert rojo(r["arriba"][-1, 0]) and azul(r["arriba"][-1, -1]) and list(r["arriba"][0, 0]) == LISO


def test_delantera_y1_orientacion_al_reves():
    r = ee.costados_y_tapa(frente(), 0.5, LISO, LISO, detras=-1)
    assert azul(r["x0"][50, 0]) and rojo(r["x1"][50, -1])
    assert azul(r["arriba"][0, 0]) and rojo(r["arriba"][0, -1]) and list(r["arriba"][-1, 0]) == LISO


def test_madera_sin_textura_de_tapa():
    assert "arriba" not in ee.costados_y_tapa(frente(), 0.5, LISO, None, detras=1)


def test_quita_lo_que_habia_encima():
    f = np.full((100, 60, 3), 150, np.uint8); f[:6, 20:40] = 10    # algo oscuro asomando por arriba
    r = ee.sin_lo_de_encima(f)
    assert (r[:8] == 150).all()


def test_no_toca_una_cara_sin_nada_encima():
    f = np.full((100, 60, 3), 150, np.uint8); f[40:] = 30
    assert (ee.sin_lo_de_encima(f) == f).all()


def test_rincon_de_cocina_en_ele():
    import numpy as np, cocina
    def m(tipo, cx, cy, sx, sy, yaw=0.0, z1=.92): return dict(id=0, tipo=tipo, caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=yaw, z0=0, z1=z1))
    O = [m("armario", -.44, 1.21, 1.36, .63, 1.57), m("electrodomestico", .45, 2.24, .84, .59, 3.14, 1.09)]
    g = np.stack(np.meshgrid(np.arange(-.75, .85, .04), np.arange(.6, 2.5, .04)), -1).reshape(-1, 2); X = np.c_[g, np.full(len(g), .92)]; N = np.tile([0, 0, 1.], (len(g), 1))
    li = (X[:, 0] > -.12) & (X[:, 1] < 1.93); X, N = X[~li], N[~li]               # el hueco de en medio es suelo, no encimera
    R = cocina.rincones(O, X, N); assert len(R) == 1 and abs(R[0]["cx"] + .36) < .05 and R[0]["cy"] > 2.1 and R[0]["visto"] > .8
    assert cocina.rincones(O, X[X[:, 1] < 1.9], N[X[:, 1] < 1.9]) == []          # si ahí no se ve encimera, no se inventa
    assert cocina.rincones([O[0], m("armario", -.44, 2.2, .6, .6, 1.57)], X, N) == []   # sin aparatos no es una cocina
