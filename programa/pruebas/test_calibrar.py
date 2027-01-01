"""calibrar.py se carga dentro de Blender con exec: aquí se comprueba que ningún comentario se come parte de una línea (pasó el 24 dic) y que las funciones de color hacen lo que dicen"""
import os, re, math
import numpy as np

RUTA = os.path.join(os.path.dirname(__file__), "..", "calibrar.py")


def test_los_comentarios_no_se_comen_codigo():
    for d in ("calibrar.py", "modelos_sofas.py", "modelos_plantas.py", "modelos_casa.py", "modelos_pro.py", "modelos_cosas.py"):
        for i, l in enumerate(open(os.path.join(os.path.dirname(RUTA), d), encoding="utf8")):
            c = re.search(r"\s#\s(.*)$", l)
            assert not (c and re.search(r";\s*[A-Za-z_]\w*\s*=\s*\S+.*[()\[\]]", c.group(1))), (d, i + 1, l[-120:])


def _matiz():
    s = open(RUTA, encoding="utf8").read(); i = s.index("def _matiz("); j = s.index("\n\n\n", i); d = dict(np=np, math=math); exec(s[i:j], d); return d["_matiz"]


def test_una_pared_crema_no_acaba_verde_ni_azul():
    m = _matiz(); c = np.array([0.75, 0.735, 0.70])
    for x in ([-0.3, 0.15, 0.15], [-0.4, 0.05, 0.35], [-0.2, 0.3, -0.1]):
        n = c * np.exp(m(np.array(x), c)); assert n[0] >= n[1] * 0.985 and n[0] >= n[2] * 0.985, (x, n)


def test_el_negro_con_bombilla_es_negro_y_la_madera_sigue_siendo_madera():
    s = open(RUTA, encoding="utf8").read(); i = s.index("def _sin_bombilla("); j = s.index("\n\n\n", i); d = dict(np=np, math=math); exec(s[i:j], d); f = d["_sin_bombilla"]; lin = lambda c: ((np.array(c) / 255 + .055) / 1.055) ** 2.4; luz = np.array([1.34, .953, .605]); luz = luz / (luz @ [.2126, .7152, .0722])
    for c in ((31, 24, 18), (92, 81, 68), (101, 91, 80), (108, 102, 95)):      # el último ya llegaba medio corregido: con toda la luz quitada salía verdoso
        b = lin(c); n = b * f(b, luz); assert (n.max() - n.min()) < .5 * (b.max() - b.min()) and n[0] >= n[1] >= n[2] and abs(n @ [.2126, .7152, .0722] - b @ [.2126, .7152, .0722]) < .1 * b.max()
    assert f(lin((170, 120, 70)), luz) is None and f(lin((186, 41, 61)), luz) is None and f(lin((92, 81, 68)), np.ones(3)) is None and f(lin((120, 120, 121)), luz) is None      # madera, granate; con luz blanca, o si ya es gris, no se toca nada


def test_un_horno_no_es_marron():
    s = open(os.path.join(os.path.dirname(RUTA), "modelos_casa.py"), encoding="utf8").read(); i = s.index("def color_de_aparato("); j = s.index("\n\n\n", i); d = {}; exec(s[i:j], d); f = d["color_de_aparato"]
    assert max(f((99, 74, 31))) - min(f((99, 74, 31))) == 0 and f((180, 40, 42)) == [180, 40, 42] and f((60, 90, 150)) == [60, 90, 150] and max(f((236, 226, 206))) - min(f((236, 226, 206))) < 6


def test_el_escalon_del_rodapie():
    import numpy as np, blancos
    r = np.random.default_rng(0); p = np.ones(50) + r.normal(0, 0.008, 50); p[:14] += 0.07; h, d = blancos.escalon(p); assert abs(h - 0.14) < 0.012 and 0.05 < d < 0.09
    p = np.ones(50) + r.normal(0, 0.008, 50); assert blancos.escalon(p) is None
    p[:10] -= 0.4; h, d = blancos.escalon(p); assert abs(h - 0.10) < 0.012 and d < -0.3                 # de madera oscura
    p = np.ones(50); p[:3] -= 0.12; p[3:13] += 0.06; h, d = blancos.escalon(p); assert abs(h - 0.13) < 0.012 and d > 0      # la sombra de abajo no engaña


def _suelta(nombre):
    s = open(RUTA, encoding="utf8").read(); i = s.index(f"def {nombre}("); j = s.index("\n\n\n", i); d = dict(np=np, math=math); exec(s[i:j], d); return d[nombre]


def test_un_ciruela_no_es_un_negro_con_bombilla():
    f = _suelta("_sin_bombilla"); lin = lambda c: ((np.array(c) / 255 + .055) / 1.055) ** 2.4; luz = np.array([1.20, 0.98, 0.76])
    a, b = lin((80, 67, 65)), lin((31, 24, 18)); q = f(a, luz); n = a if q is None else a * q; assert n[0] / n[1] > 1.22 and f(b, luz) is not None      # un sofá ciruela oscuro acababa gris; un negro bajo la bombilla sí vuelve a ser negro


def test_mitad_al_sol_y_mitad_a_la_sombra_vale_lo_de_en_medio():
    f = _suelta("_lo_suyo"); r = np.random.default_rng(0); d = np.concatenate([r.normal(0.32, 0.12, 100), r.normal(-1.24, 0.12, 96)]); assert f(d).all()
    d = np.concatenate([r.normal(-0.05, 0.10, 200), r.normal(-2.1, 0.10, 80)]); assert 0.6 < f(d).mean() < 0.8      # una manta oscura encima de un sofá claro: vale el sofá


def test_un_suelo_que_brilla_vale_por_lo_que_menos_brilla():
    f = _suelta("_sin_reflejo"); r = np.random.default_rng(1); d = np.concatenate([r.normal(-0.4, 0.05, 130), r.uniform(-0.1, 0.8, 170)]); x = f(np.stack([d, d, d], -1), d); assert -0.45 < x[0] < -0.25 and np.median(d) > -0.2


def test_lo_blanco_se_queda_blanco():
    s = open(RUTA, encoding="utf8").read(); assert re.search(r"BLANCO_MIN = -0\.1\d", s) and "m.startswith(BLANCOS)" in s and all(k in s[s.index("BLANCOS = ("):][:140] for k in ("carpinteria", "rodapie", "loza"))


def test_la_calle_se_ve_con_su_luz():
    """(26 dic) por la ventana se veía la calle con la misma luz que dentro, naranja y oscura; en las fotos sale casi blanca"""
    s = open(RUTA, encoding="utf8").read(); d = dict(np=np, math=math)
    for f in ("_es_vista", "_luz_de_la_vista"): i = s.index(f"def {f}("); exec(s[i:s.index("\n\n\n", i)], d)
    ex = np.array([0.2, -0.3, 0.1]); V = [("ventana_pared_s0_vista", i, math.log(0.3), ex[i] + 0.8 * math.log(0.3 * 3.0)) for i in range(3) for _ in range(6)] + [("paso_pared_o0_fondo", 1, math.log(0.2), ex[1] + 0.8 * math.log(0.2 * 0.7)), ("paso_pared_o0_suelo", 1, math.log(0.2), ex[1] + 0.8 * math.log(0.2 * 0.7))] * 5; r = d["_luz_de_la_vista"](V, ex); assert abs(r["ventana_pared_s0_vista"] - 3.0) < 0.05 and abs(r["paso_pared_o0"] - 0.7) < 0.02 and len(r) == 2, r
    assert d["_es_vista"]("obj3_suelo") is None and d["_luz_de_la_vista"](V[:4], ex) == {}      # con cuatro puntos no se toca


def test_que_es_claro():
    f = _suelta("_es_claro"); lin = lambda c: (np.array(c) / 255) ** 2.2
    assert f(lin((148, 133, 116))) and f(lin((183, 182, 168))) and not f(lin((92, 81, 68))) and not f(lin((31, 24, 18)))


def test_el_color_de_una_madera_tenida():
    """(1 ene) lo que se pinta: la textura sin su tono, por el tinte → el color medido. La base tiene que decir lo mismo"""
    m = np.array([0.35, 0.18, 0.08]); c = np.array([0.45, 0.30, 0.19]); l_ = np.array([0.2126, 0.7152, 0.0722]); q = 0.8; tinte = 0.8 * c / ((1 - q) * m + q * float(m @ l_)); f = _suelta("_media_sin_tono")
    assert np.allclose(f(m, q) * tinte, 0.8 * c) and np.allclose(f(m, 0.0), m)
