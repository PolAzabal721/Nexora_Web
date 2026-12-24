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
