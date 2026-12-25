"""(25 dic) una superficie que ninguna cámara ve no puede quedarse con la máscara de la anterior"""
import numpy as np
import geometria as g


def test_sin_camaras_la_mascara_es_de_su_tamano_y_vacia():
    g.ULTIMA_MASCARA = np.ones((5, 7), bool); im, c = g.textura_nitida([], np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), 1.0, 0.5, normal=np.array([0, 0, 1.0]), px_m=40)
    assert c == 0 and g.ULTIMA_MASCARA.shape == im.shape[:2] and not g.ULTIMA_MASCARA.any()
    g.ULTIMA_MASCARA = np.ones((5, 7), bool); im, c = g.textura_plano([], np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), 1.0, 0.5, px_m=40, normal=np.array([0, 0, 1.0]))
    assert c == 0 and g.ULTIMA_MASCARA.shape == im.shape[:2] and not g.ULTIMA_MASCARA.any()
