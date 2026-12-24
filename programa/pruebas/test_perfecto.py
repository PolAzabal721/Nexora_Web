# el detector perfecto del banco: puntos dentro de la caja de Apple -> un grupo por foto
import os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "banco"))
import perfecto, evaluar


class Camara:
    def libre(self): pass


def test_grupos_por_foto_y_tipo(monkeypatch):
    monkeypatch.setattr(perfecto.g, "visibles", lambda c, P: (np.ones(len(P), bool),))
    P = np.random.default_rng(0).uniform(0, 1, (1000, 3))
    caja = dict(cx=0.5, cy=0.5, sx=1.0, sy=1.0, yaw=0.0, z0=0.0, z1=1.0)
    gt = [dict(tipo="chair", caja=caja), dict(tipo="cabinet", caja=dict(caja, z1=2.0)), dict(tipo="table", caja=dict(caja, cx=9.0))]
    out = perfecto.grupos_de(gt, [Camara(), Camara()], P)
    assert [x["tipo"] for x in out] == ["silla", "armario", "silla", "armario"]   # la mesa no tiene puntos
    assert len(out[0]["idx"]) == 1000


def test_cajas_apple_sin_giro_ni_escala():
    ann = [dict(label="table", segments=dict(obbAligned=dict(centroid=[1, 2, 0.4], axesLengths=[1.2, 0.8, 0.8], normalizedAxes=[1, 0, 0, 0, 1, 0, 0, 0, 1]))),
           dict(label="sink", segments={})]
    (m,) = evaluar.cajas_apple(ann, 1.0, np.eye(3), np.zeros(3))
    c = m["caja"]
    assert m["tipo"] == "table" and abs(c["cx"] - 1) < 1e-6 and abs(c["cy"] - 2) < 1e-6
    assert sorted([round(c["sx"], 2), round(c["sy"], 2)]) == [0.8, 1.2] and abs(c["z1"] - 0.8) < 1e-6


def test_dos_colores_de_verdad_o_costura_de_fotos():
    import blancos
    assert blancos.es_salto(dict(claro=1.95, color=[1.81, 1.9, 2.16], parejo=0.96, fondo=0.016)) and blancos.es_salto(dict(claro=1.11, color=[1.04, 1.11, 1.18], parejo=0.97, fondo=0.015))      # friso blanco encima del listón (45662987 y 44358518)
    assert not blancos.es_salto(dict(claro=0.946, color=[0.949, 0.946, 0.942], parejo=0.89, fondo=0.058)) and not blancos.es_salto(dict(claro=0.869, color=[0.861, 0.872, 0.874], parejo=1.0, fondo=0.055))      # la luz, que baja hacia el techo


def test_rodape_blanco_en_pared_casi_blanca():
    import blancos
    p = np.r_[np.full(11, 1.02), np.full(39, 0.99)]; assert blancos.escalon(p) is None and abs(blancos.escalon(p, 0.015, 22)[0] - 0.115) < 0.02
