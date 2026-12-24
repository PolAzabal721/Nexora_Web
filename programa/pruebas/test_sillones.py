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
