"""Una butaca suelta se dibuja con su modelo solo si en las fotos se ve claro."""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sofas
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_solo_si_se_ve_claro():
    assert sofas.clase_sillon(dict(curvo=.7, cubo=.1, relax=.05)) == "curvo"
    assert sofas.clase_sillon(dict(barril=.27, relax=.20, laminado=.18, cubo=.1)) is None      # un puf con una manta encima
    assert sofas.clase_sillon(dict(curvo=.45, cubo=.42)) is None                               # empatado con el de siempre
    assert sofas.clase_sillon(dict(relax=.92, cubo=.07, curvo=.01)) is None


def test_cada_clase_tiene_su_modelo():
    s = open(os.path.join(AQUI, "modelos_sillones.py"), encoding="utf8").read(); m = set(re.findall(r'"(\w+)": sillon_', s)); assert m == set(sofas.SILLON) - set(sofas.SIN_MODELO)


def test_el_sofa_mira_hacia_donde_dicen_los_puntos_y_las_fotos():
    import math, numpy as np, sofas
    r = np.random.default_rng(0); asiento = np.c_[r.uniform(-1, 1, 900), r.uniform(-.45, .45, 900), np.full(900, .45)]; respaldo = np.c_[r.uniform(-1, 1, 500), r.uniform(.28, .45, 500), r.uniform(.5, .85, 500)]; o = dict(tipo="sofa", respaldo=-1, respaldo_por="pared", caja=dict(cx=0., cy=0., sx=2., sy=.9, yaw=0., z0=0., z1=.85)); sofas.orientar(o, np.r_[asiento, respaldo]); assert o["respaldo"] == 1
    d = [(0, -2), (1, -2), (0, 2)]; assert sofas.cuadra(d, [.95, .9, .1], (0, -1)) > 1.5 and sofas.cuadra(d, [.95, .9, .1], (0, 1)) < -1.5 and abs(sofas.cuadra(d, [.5, .5, .5], (0, 1))) < 0.3


def _sofa_en_l(n=6000, semilla=0):
    """asiento de 2,4 × 0,95 con el respaldo en y+ y una chaise longue en la punta izquierda que llega a 1,6 de fondo → puntos"""
    import numpy as np
    r = np.random.default_rng(semilla); A = np.c_[r.uniform(-1.2, 1.2, n), r.uniform(-0.15, 0.8, n), r.normal(.43, .01, n)]; B = np.c_[r.uniform(-1.2, 1.2, n // 2), r.uniform(.5, .8, n // 2), r.uniform(.5, .85, n // 2)]; C = np.c_[r.uniform(-1.2, -.45, n // 2), r.uniform(-0.8, 0.8, n // 2), r.normal(.43, .01, n // 2)]; return np.r_[A, B, C]


def test_un_sofa_en_l_mal_orientado_se_arregla_y_encuentra_su_chaise():
    import math, numpy as np, sofas
    P = _sofa_en_l(); o = dict(tipo="sofa", respaldo=-1, partes=[[-1.2, 1.15, -.8, .1], [1.15, 1.2, -.8, .8]], caja=dict(cx=0., cy=0., sx=2.4, sy=1.6, yaw=0., z0=0., z1=.86)); sofas.orientar(o, P); p, c = o["partes"]
    assert o["respaldo"] == 1 and abs(p[1] - p[0] - 2.4) < .01 and abs(p[3] - .8) < .02 and abs((p[3] - p[2]) - .95) < .12 and abs(c[0] + 1.2) < .02 and abs(c[1] + .45) < .14 and abs((c[3] - c[2]) - 1.6) < .16
    # girado media vuelta en el mundo sale lo mismo en sus ejes
    G = P * [-1, -1, 1]; q = dict(tipo="sofa", respaldo=-1, caja=dict(cx=0., cy=0., sx=2.4, sy=1.6, yaw=math.pi, z0=0., z1=.86)); sofas.orientar(q, G); assert q["respaldo"] == 1 and np.allclose(q["partes"][1], c, atol=.15)


def test_la_chaise_contada_como_otro_sofa_se_quita_y_un_sofa_recto_no_tiene():
    import numpy as np, sofas
    class T:
        def log(s, x): pass
    P = _sofa_en_l(); o = dict(id=1, nombre="a", tipo="sofa", respaldo=-1, respaldo_por="pared", caja=dict(cx=0., cy=0., sx=2.4, sy=1.6, yaw=0., z0=0., z1=.86)); q = dict(id=2, nombre="b", tipo="sofa", respaldo=1, caja=dict(cx=-.8, cy=-.35, sx=.8, sy=.9, yaw=0., z0=0., z1=.5)); L = [o, q]; sofas.preparar(T(), L, P, None); assert len(L) == 1 and len(o["partes"]) == 2
    R = P[(P[:, 1] > -.16)]; r = dict(tipo="sofa", respaldo=-1, respaldo_por="pared", caja=dict(cx=0., cy=.325, sx=2.4, sy=.96, yaw=0., z0=0., z1=.86)); sofas.orientar(r, R); assert r["respaldo"] == 1 and not r.get("partes")
