"""Los aparatos de la encimera: cada clase que se reconoce tiene su modelo, y si no se ve claro se queda la caja con su foto."""
import os, re, sys
import numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, P)
import aparatos, plantas, verificador


def pon(monkeypatch, clase, acabado):
    monkeypatch.setattr(verificador, "_siglip", lambda: {}); monkeypatch.setattr(plantas, "_notas", lambda M, I, D, *a: acabado if "acero" in D else clase)


FO = [np.zeros((60, 60, 3), np.uint8)]


def test_que_cafetera_es(monkeypatch):
    pon(monkeypatch, dict(expres=.8, capsulas=.1, filtro=.05, italiana=.05), dict(acero=.7, negro=.2, blanco=.05, color=.05)); assert aparatos.reconocer("cafetera", FO) == ("expres", .8, "acero", .7)
    pon(monkeypatch, dict(expres=.3, capsulas=.3, filtro=.2, italiana=.2), dict(acero=.4, negro=.3, blanco=.2, color=.1)); assert aparatos.reconocer("cafetera", FO) is None
    pon(monkeypatch, dict(redondo=.2, barra=.1, caja=.1, otra=.6), dict(acero=.4, negro=.3, blanco=.2, color=.1)); assert aparatos.reconocer("altavoz", FO) is None      # era un bote de cocina
    assert aparatos.reconocer("jarron", FO) is None and aparatos.reconocer("cafetera", [np.zeros((8, 8, 3), np.uint8)]) is None


def test_todas_tienen_modelo():
    m = open(os.path.join(P, "modelos_aparatos.py"), encoding="utf8").read(); f = m[m.index("def aparato("):]
    for tipo in aparatos.CLASE: assert f'"{tipo}"' in f, tipo
    for c in ("expres", "capsulas", "filtro"): assert f'"{c}"' in f, c
    for a in ("acero", "negro", "blanco"): assert f'"{a}"' in m, a
    assert re.search(r"aparato\(k, d\)", open(os.path.join(P, "modelos_cosas.py"), encoding="utf8").read())


def test_la_maceta_no_sale_dos_veces():
    import cosas
    p = dict(tipo="planta", apoyo=3, u=0.0, v=0.0, an=.57, maceta=[105, 100, 76]); j = dict(tipo="jarron", apoyo=3, u=.37, v=.07, an=.28, color=[103, 96, 72]); assert cosas.sin_macetas_sueltas([p, j], 3) == [p]
    for q in (dict(j, color=[150, 60, 50]), dict(j, u=1.4), dict(j, apoyo=1)): assert len(cosas.sin_macetas_sueltas([p, q], 3)) == 2


def test_el_mismo_microondas_en_dos_encimeras():
    import cosas
    S = [dict(cx=3.8, cy=1.9, sx=1.4, sy=.6, yaw=0.0, z=.95, de="encimera0"), dict(cx=4.2, cy=.9, sx=1.8, sy=.6, yaw=-1.5708, z=.95, de="encimera1"), dict(cx=0, cy=0, sx=9, sy=9, yaw=0.0, z=0.0, de="suelo")]; f = np.zeros((30, 30, 3), np.uint8)
    m = dict(tipo="microondas", apoyo=0, u=.45, v=.05, an=.56, al=.3, fo=.4, veces=3, voto=.56, foto=f); n = dict(m, apoyo=1, u=-.9, v=.0, an=.5, veces=1, voto=.65)
    r = cosas.sin_repetir([dict(m), dict(n)], S); assert len(r) == 1 and r[0]["apoyo"] == 0 and r[0]["veces"] == 4 and len(r[0]["fotos"]) == 2
    t = dict(m, tipo="tostadora", an=.3, veces=1); assert len(cosas.sin_repetir([dict(t, u=0.0), dict(t, u=.33)], S)) == 1      # la tostadora, a un palmo de sí misma
    b = dict(m, tipo="tarro", an=.12, veces=2); assert len(cosas.sin_repetir([dict(b, u=0.0), dict(b, u=.2), dict(b, u=.4)], S)) == 3 and len(cosas.sin_repetir([dict(m), dict(t)], S)) == 2      # tres botes son tres botes


def test_un_jarron_con_flores():
    import cosas
    q = dict(al=.25, an=.12, px_m=400.0, alta=np.zeros((290, 135, 3), np.uint8)); r = cosas.ramo(q, lambda f, tx: [("flowers", .6, .05, .95, .4, .97), ("flowers", .2, 0, 1, 0, 1)]); assert abs(r[0] - .97 * 290 / 400) < 1e-6 and abs(r[1] - .9 * 135 / 400) < 1e-6
    assert cosas.ramo(q, lambda f, tx: []) == (1.9 * .25, 1.7 * .12)
