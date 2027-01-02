"""El suelo, comparado con su rodapié blanco: una moqueta que en las fotos sale naranja por la bombilla vuelve a su color; con un rodapié de madera o casi sin ver, no se toca."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import suelo_blanco as sb


class T:
    def __init__(s): s.r = []
    def log(s, m): s.r.append(m)


def _con(r):
    a = sb.medir; sb.medir = lambda esc, cams, **k: r; return a


BIEN = dict(color=[188, 169, 157], fotos=44, tramos=13, dispersion=0.24, blanco=[169, 146, 113], con="el rodapié blanco")


def test_la_moqueta_naranja_vuelve_a_beis():
    a = _con(BIEN)
    try: E = dict(suelo=dict(tipo="moqueta", color=[177, 133, 94]), rodapie=dict(color=[227, 224, 219])); n = sb.aplicar(T(), E, []); assert n and abs(n[0] - 184) < 5 and 150 < n[1] < 165 and 128 < n[2] < 145 and E["suelo"]["color"] == n
    finally: sb.medir = a


def test_sin_rodapie_blanco_o_visto_en_pocas_fotos_no_se_toca():
    a = _con(BIEN)
    try: assert sb.aplicar(T(), dict(suelo=dict(color=[177, 133, 94], pieza=dict(img="x.png")), rodapie=dict(color=[227, 224, 219])), []) is None
    finally: sb.medir = a
    a = _con(dict(BIEN, fotos=4))
    try: assert sb.aplicar(T(), dict(suelo=dict(color=[177, 133, 94]), rodapie=dict(color=[227, 224, 219])), []) is None
    finally: sb.medir = a


def test_dos_trozos_del_mismo_suelo():
    import etapa_detalle as ed
    a = sb.medir; p = ed.pintar_suelo; ed.pintar_suelo = lambda *q: None; f = lambda: dict(suelo=dict(tipo="pieza", color=[197, 193, 187], baldosa=dict(junta=[160] * 3), zonas=[dict(tipo="pieza", color=[237, 222, 173], baldosa=dict(junta=[200] * 3), rect=[1.7, None, None, None])]), rodapie=dict(color=[122, 85, 62]))
    try:
        sb.medir = lambda esc, cams, zona=None, fuera=(): dict(BIEN, con="la pared", color=[143, 138, 127] if zona else [139, 132, 132], fotos=7 if zona else 35); E = f(); n = sb.aplicar(T(), E, []); assert "zonas" not in E["suelo"] and n and n[0] < 165      # al sol y bajo los focos, pero es la misma pizarra
        sb.medir = lambda esc, cams, zona=None, fuera=(): dict(BIEN, con="la pared", color=[90, 80, 70] if zona else [170, 160, 150]); E = f(); sb.aplicar(T(), E, []); assert E["suelo"]["zonas"][0]["color"][0] < 130 < E["suelo"]["color"][0]      # dos de verdad: cada uno el suyo
    finally: sb.medir = a; ed.pintar_suelo = p


class Cam:
    """desde lo alto, mirando al rincón: las paredes, crema; el suelo, gris; el rodapié, de madera. Todo a media luz"""
    def __init__(s, x): s.C = np.array([x, -2.0, 1.5]); s.nombre = str(x); s.w, s.h = 640, 480
    def proyectar(s, P): d = np.asarray(P, float) - s.C; z = d[:, 1] * 0.86 - d[:, 2] * 0.5; y = -(d[:, 2] * 0.86 + d[:, 1] * 0.5); return 320 + 420 * d[:, 0] / z, 240 + 420 * y / z, z
    def rayos(s): u, v = np.meshgrid(np.arange(640) + 0.5, np.arange(480) + 0.5); x, y = (u - 320) / 420, (v - 240) / 420; return np.stack([x, 0.86 - 0.5 * y, -0.5 - 0.86 * y], -1)
    def _ve(s):
        r = s.rayos(); tw = (0 - s.C[1]) / np.maximum(1e-6, r[..., 1]); zw = s.C[2] + r[..., 2] * tw; ts = np.where(r[..., 2] < 0, -s.C[2] / np.minimum(-1e-6, r[..., 2]), 1e9); sue = ts < tw; im = np.where(sue[..., None], 0.75 * np.array([140, 135, 128.0]), np.where((zw < 0.1)[..., None], (90, 60, 35), 0.75 * np.array([222, 214, 196.0]))); return im.astype(np.uint8), np.where(sue, ts, tw).astype(np.float32)
    def imagen(s): return s._ve()[0]
    def profundidad(s): return s._ve()[1]
    def libre(s): pass


def test_con_rodapie_de_madera_se_compara_con_la_pared():
    C = [Cam(x) for x in np.linspace(-0.8, 0.8, 14)]; E = dict(suelo=dict(tipo="pieza", color=[197, 193, 187], pieza=dict(img="b.png"), baldosa=dict(junta=[164, 161, 156])), rodapie=dict(color=[122, 85, 62], alto=0.1), paredes=[dict(nombre="pared_n", a=[-2.5, 0.0], b=[2.5, 0.0], color_liso=[222, 214, 196])])
    r = sb.medir(E, C); assert r and r["con"] == "la pared" and max(abs(x - y) for x, y in zip(r["color"], (140, 135, 128))) < 10, r
    import etapa_detalle as ed
    p = ed.pintar_suelo; ed.pintar_suelo = lambda *a: None
    try: n = sb.aplicar(T(), E, C); assert n and 150 < n[0] < 172
    finally: ed.pintar_suelo = p
    assert sb.medir(dict(E, paredes=[dict(E["paredes"][0], color_liso=[90, 60, 50])]), C) is None      # una pared oscura no sirve de vara


def test_las_juntas_suben_o_bajan_con_la_baldosa():
    import etapa_detalle as ed
    a = _con(BIEN); p = ed.pintar_suelo; V = []; ed.pintar_suelo = lambda t, S, suf="": V.append(S["color"])
    try: E = dict(suelo=dict(tipo="baldosa", color=[177, 133, 94], baldosa=dict(junta=[150, 120, 90])), rodapie=dict(color=[227, 224, 219])); sb.aplicar(T(), E, []); assert V and E["suelo"]["baldosa"]["junta"][2] > 115
    finally: sb.medir = a; ed.pintar_suelo = p


def test_el_rodapie_crema_no_le_quita_el_beis_a_la_moqueta():
    c = sb.rodapie_crema([195, 190, 196], [234, 195, 135], [212, 181, 145]); assert c[0] > c[1] > c[2] and 150 < c[2] < 180
    for b, t in (([178, 159, 143], [139, 122, 97]), ([170, 157, 133], [187, 176, 151]), ([168, 161, 146], [185, 175, 165]), ([201, 189, 177], [188, 175, 145])): assert sb.rodapie_crema([180, 160, 140], b, t) is None


def test_de_que_es_la_escalera_que_baja():
    import huecos as h
    assert h.elegir(dict(abierta=.3, madera=.4, moqueta=.2, piedra=.1), (150.4, 90, 40)) == dict(material="madera", color=[150, 90, 40]) and h.elegir(dict(abierta=.1, madera=.35, moqueta=.4, piedra=.15), (1, 2, 3)) is None


def test_la_pantalla_negra_delante_de_la_persiana():
    import numpy as np, etapa_detalle as d
    r = np.random.default_rng(0); Q = np.r_[r.normal(30, 6, (60, 3)), r.normal(225, 8, (40, 3))]; c = d.pantalla_oscura(Q, .9); assert max(c) < 45 and d.pantalla_oscura(Q, .5) is None and d.pantalla_oscura(Q + 90, .9) is None


def test_la_nevera_blanca_con_luz_de_bombilla():
    import segunda_opinion as s
    o = lambda c: dict(tipo="electrodomestico", nombre="n", color=c)
    def va(c, p): q = o(c); s.acabados(T(), [q], None, None, notas=lambda _: p); return q["color"]
    assert va([165, 150, 120], dict(blanco=.45, acero=.1, negro=.21, color=.24)) == s.TONO["blanco"] and va([150, 138, 112], dict(blanco=.41, acero=.09, negro=.04, color=.46)) == s.TONO["blanco"]
    assert va([165, 150, 120], dict(blanco=.3, acero=.4, negro=.1, color=.2)) == [165, 150, 120] and va([150, 105, 60], dict(blanco=.3, acero=.05, negro=.05, color=.6)) == [150, 105, 60] and va([170, 30, 30], dict(blanco=.3, acero=.05, negro=.05, color=.6)) == [170, 30, 30]


def test_los_escalones_naranjas_no_son_de_la_moqueta_beis():
    import huecos as h
    q = dict(moqueta=.6, madera=.25, abierta=.05, piedra=.1); assert h.elegir(q, [174, 98, 41], [196, 160, 120])["material"] == "madera" and h.elegir(q, [190, 150, 105], [196, 160, 120])["material"] == "moqueta" and h.elegir(q, [174, 98, 41])["material"] == "moqueta"


def test_las_grecas_alternadas_son_una_pieza_de_dos_columnas():
    import numpy as np, papel
    r = np.random.default_rng(0); G = np.zeros((20, 22), np.float32); G[2:4, 2:20] = 1; G[2:18, 18:20] = 1; G[16:18, 4:20] = 1; G[8:18, 4:6] = 1; G[8:10, 4:14] = 1
    def pared(alterna): P = np.concatenate([np.concatenate([np.roll(G, 10 * alterna * (k % 2), 0)[:, ::-1 if alterna and k % 2 else 1]] * 10, 0) for k in range(10)], 1); return np.repeat((P - P.mean())[..., None], 3, -1) + r.normal(0, .5, P.shape + (3,)).astype(np.float32)
    M = np.ones((200, 220), bool); M[120:, 60:150] = False
    assert papel.si_van_alternadas(pared(1), M, .22, .20, 100)[0] == .44 and papel.si_van_alternadas(pared(0), M, .22, .20, 100) == (.22, .20)


def test_el_roble_con_sol_no_sale_verdoso():
    import numpy as np, etapa_detalle as d
    r = np.random.default_rng(0); im = np.clip(np.array([223, 170, 96]) + r.normal(0, 5, (100, 140, 3)), 0, 255); im[:, 30:] = np.clip(np.array([335, 237, 145]) + r.normal(0, 4, (100, 110, 3)), 0, 255); v = np.ones((100, 140), bool)
    c = d.color_con_trastos(im.astype(np.uint8), v, 160); assert abs(c[0] - 223) < 8 and abs(c[1] - 170) < 8 and abs(c[2] - 96) < 8
    im[:] = [255, 237, 145]; assert d.color_con_trastos(im.astype(np.uint8), v, 160) is None
    q = d.juntos([320.0, 200, 100]); assert abs(q[0] - 250) < 1e-6 and abs(q[1] / q[0] - 200 / 320) < 1e-6 and list(d.juntos([100.0, 50, 20])) == [100, 50, 20]


def test_la_nota_vista_no_castiga_una_cocina_naranja():
    import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco"))
    import parecido, numpy as np; from PIL import Image
    im = lambda c: Image.fromarray(np.uint8(np.r_[np.full((60, 160, 3), c, np.uint8), np.full((60, 160, 3), (150, 150, 155), np.uint8)])); a = im((235, 85, 5)); assert parecido.nota_vista(a, im((215, 80, 20)))[0] > 75 > 45 > parecido.nota_vista(a, im((90, 120, 200)))[0]
