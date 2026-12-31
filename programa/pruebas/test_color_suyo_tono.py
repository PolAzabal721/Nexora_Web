"""(31 dic) lo que tiene echado encima un mueble se aparta también por el tono (calibrar._lo_suyo_tono)"""
import os, re, math
import numpy as np
S = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calibrar.py"), encoding="utf8").read()
N = dict(np=np, math=math); [exec(re.search(r"^def " + f + r"\(.*?(?=^\S)", S, re.S | re.M).group(0), N) for f in ("_lo_suyo", "_lo_suyo_tono")]
R = np.random.default_rng(1)


def puntos(n, c, d=0.03): return np.array(c) + R.normal(0, d, (n, 3))


def test_la_toalla_no_cuenta():
    C = np.r_[puntos(80, [0.03, 0, -0.03]), puntos(40, [-0.25, 0, 0.35])]; q, b = N["_lo_suyo_tono"](C); assert q[:80].mean() > 0.9 and q[80:].mean() < 0.1 and b < 0.06


def test_si_todo_dice_lo_mismo_cuenta_todo():
    q, _ = N["_lo_suyo_tono"](puntos(100, [0.2, 0, -0.3])); assert q.all()


def test_mitad_y_mitad_corrige_menos():
    q, b = N["_lo_suyo_tono"](np.r_[puntos(60, [0.03, 0, -0.03]), puntos(55, [-0.25, 0, 0.35])]); assert q.all() and b > 0.10      # puede ser el sol y la sombra: cuentan todos, pero bailan mucho


def test_pocos_puntos():
    q, _ = N["_lo_suyo_tono"](puntos(10, [0.2, 0, -0.3])); assert q.all()
