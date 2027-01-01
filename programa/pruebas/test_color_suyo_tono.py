"""(31 dic) lo que tiene echado encima un mueble se aparta también por el tono (calibrar._lo_suyo_tono)"""
import os, re, math
import numpy as np
S = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calibrar.py"), encoding="utf8").read()
N = dict(np=np, math=math); [exec(re.search(r"^def " + f + r"\(.*?(?=^\S)", S, re.S | re.M).group(0), N) for f in ("_lo_suyo", "_lo_suyo_tono", "_sin_apagar", "_tono_total")]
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


def test_un_color_vivo_no_se_apaga():
    """la pared naranja de 44358222 y la butaca roja de 42445670 (31 dic)"""
    sat = lambda c: float(np.ptp(np.log(c)))
    for b, c in (([0.92, 0.165, 0.02], [-0.35, 0.0, 0.7]), ([0.72, 0.008, 0.007], [-0.7, 0.3, 0.1])): b = np.array(b); z = N["_sin_apagar"](np.array(c), b); assert sat(b * np.exp(c)) < 0.9 * sat(b) and sat(b * np.exp(z)) > 0.88 * sat(b), (sat(b), sat(b * np.exp(z)))


def test_lo_vivo_gira_poco():
    """la pared naranja de 44358222 se iba a roja"""
    b = np.array([0.92, 0.165, 0.02]); z = N["_sin_apagar"](np.array([0.15, -0.30, 0.15]), b); assert np.abs(z).max() < 0.13


def test_lo_gris_no_cambia():
    c = np.array([-0.1, 0.0, 0.2]); assert np.allclose(N["_sin_apagar"](c, np.array([0.5, 0.47, 0.42])), c)


def test_el_tope_es_en_total():
    """roble que acababa rosa (47204322), rodapié blanco que acababa amarillo; da igual en cuántas vueltas"""
    F = N["_tono_total"]; ptp = lambda c: float(np.ptp(np.log(c)))
    b = np.array([0.61, 0.39, 0.24]); z = b * F([0.63, 0.62, 1.14], b); assert z[0] > z[1] * 1.3 and z[1] > z[2] * 1.3 and ptp(z) > 0.7 * ptp(b)
    b = np.array([0.90, 0.88, 0.84]); assert ptp(b * F([1.01, 0.90, 0.52], b)) < 0.35
    s = np.array([0.8, 0.78, 0.75]); b = np.array([0.61, 0.39, 0.24]); assert np.allclose(F(s, b), s, rtol=0.03)      # lo que cambia poco se queda
    s = np.array([0.63, 0.62, 1.14]); u = F(F(s, b), b); assert np.allclose(u, F(s, b), rtol=0.02)      # aplicarlo otra vez no lo mueve
    l = np.array([0.2126, 0.7152, 0.0722]); assert abs(float((b * F(s, b)) @ l) / float((b * s) @ l) - 1) < 1e-6      # la misma claridad


def test_un_rojo_no_acaba_granate():
    """42445670: al sillón se le quería dejar en 0,70 de claridad y salía en 0,28"""
    b = np.array([0.72, 0.011, 0.012]); z = N["_tono_total"](np.array([0.276, 0.58, 0.588]), b, np.log(0.70)); l = np.array([0.2126, 0.7152, 0.0722]); assert 0.6 < float((b * z) @ l) / float(b @ l) < 0.8


def test_la_madera_no_se_va_a_rosa_ni_a_verde():
    """47204322 y 47430402"""
    F = N["_tono_total"]
    for b in ([0.61, 0.39, 0.24], [0.9, 0.49, 0.22], [0.75, 0.68, 0.55]):
        for s in ([0.9, 0.6, 1.0], [1.1, 0.6, 1.1], [0.7, 1.0, 0.7]):
            b_ = np.array(b); g = np.log(F(np.array(s), b_)); assert g[1] - (g[0] + g[2]) / 2 > -0.031 and g[1] - g[0] < 0.20


def test_pared_medida_en_sombra():
    """47430402: marrón oscura y, en las fotos, tres veces más clara"""
    import re
    F = {"np": np}; exec(re.search(r"^def _pared_de_la_otra\(.*?(?=^\S)", open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "calibrar.py")).read(), re.S | re.M).group(0), F); f = F["_pared_de_la_otra"]
    b = [0.13, 0.10, 0.07]; o = [(900, [0.82, 0.82, 0.82])]
    assert f(1.1, [0.028, 0.037, 0.053], o) is None and f(1.1, [0.05, 0.05, 0.05], o) is None      # azul oscura o gris: lo es de verdad (47334963)
    assert f(1.1, b, o) is not None and f(0.3, b, o) is None and f(1.1, [0.4, 0.4, 0.4], o) is None and f(1.1, b, [(20, [0.8, 0.8, 0.8])]) is None and f(1.1, b, [(900, [0.8, 0.2, 0.1])]) is None


def test_la_lampara_amarilla_no_se_va_a_verde():
    b = np.array([0.94, 0.5, 0.012]); g = np.log(N["_tono_total"](np.array([0.5, 0.75, 0.7]), b)); assert g[1] - g[0] < 0.08


def test_quitarle_azul_a_la_madera_no_la_pone_naranja():
    """48458452: en la foto la mesa tiene el mismo rojo contra verde que en el dibujo y menos azul"""
    b = np.array([1.01, 0.358, 0.067]); g = np.log(N["_tono_total"](np.array([0.54, 0.545, 0.45]), b)); assert abs(g[1] - g[0]) < 0.03 and g[2] < g[0] - 0.1


def test_ni_la_mesa_rosa_ni_la_pared_salmon():
    """(1 ene) 42446595 y 45662816: eran los propios topes los que las ponían así"""
    F = N["_tono_total"]; b = np.array([0.517, 0.207, 0.057]); g = np.log(F(np.array([0.85, 1.02, 1.15]), b)); assert g[2] - g[0] < 0.36 and g[1] - g[0] > 0.12
    b = np.array([0.423, 0.262, 0.165]); s = np.array([1.19, 1.49, 1.63]); q = b * F(s, b, None, True); z = b * F(s, b); assert q[0] / q[2] < 2.1 < z[0] / z[2] and q[0] > q[1] > q[2]
