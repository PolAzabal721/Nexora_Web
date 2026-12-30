"""(24 dic) Sillas de la misma mesa, forma de las mesas, islas de cocina y muebles que no siguen hasta el techo."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cocina, frentes, mesas, sillas


class T:
    def __init__(s): s.l = []
    def log(s, x): s.l.append(x)


def caja(cx=0., cy=0., sx=1., sy=1., z0=0., z1=1., yaw=0.): return dict(cx=cx, cy=cy, sx=sx, sy=sy, z0=z0, z1=z1, yaw=yaw)
def silla(i, x, y, **k): return dict(id=i, tipo="silla", nombre=f"silla {i}", caja=caja(x, y, 0.47, 0.47, 0, 0.9), color=[60, 58, 55], **k)
def notas(**k): d = {q: 0.01 for q in sillas.QUE}; d.update(k); s = sum(d.values()); return {q: v / s for q, v in d.items()}


def test_sillas_de_la_misma_mesa_van_juntas():
    m = dict(id=9, tipo="mesa", caja=caja(0, 0, 1.6, 0.9, 0, 0.75)); O = [m, silla(1, -0.5, 0.7), silla(2, 0.5, 0.7), silla(3, 0, -0.7), silla(4, 4.0, 3.0)]
    G = sorted(sorted(o["id"] for o in g) for g in sillas.grupos(O)); assert G == [[1, 2, 3], [4]]


def test_entre_varias_dudas_sale_una_clara():
    D = [notas(patin=0.40, oficina=0.35), notas(patin=0.45, tapizada=0.30), notas(alta=0.42, patin=0.36), notas(patin=0.38, oficina=0.36)]; J = sillas.juntar(D); assert max(J, key=J.get) == "patin" and J["patin"] > 0.8


def test_una_foto_mala_no_manda():
    D = [notas(madera=0.8), notas(madera=0.7), notas(taburete=0.97)]; J = sillas.juntar(D); assert max(J, key=J.get) == "madera"


def test_un_taburete_no_pasa_de_ochenta():
    d = sillas.por_medidas(silla(1, 0, 0), notas(taburete=0.6, madera=0.3)); assert d["madera"] > d["taburete"]


def test_a_juego_iguala_color_y_patas():
    A = [silla(1, 0, 0, _juego=1, material="piel", color_patas=[180, 180, 182], patas_que="metal"), silla(2, 1, 0, _juego=1, material="piel", color_patas=[60, 60, 62]), silla(3, 2, 0, _juego=1, patas_que="metal"), silla(4, 5, 5)]
    A[2]["color"] = [86, 80, 74]; A[3]["color"] = [200, 30, 30]; sillas.a_juego(A); assert A[0]["color"] == A[1]["color"] == A[2]["color"] and A[2]["material"] == "piel" and A[1]["patas_que"] == "metal" and A[3]["color"] == [200, 30, 30]


def test_mesa_redonda_de_cristal_aunque_la_nube_diga_otra_cosa():
    o = dict(caja=caja(sx=0.95, sy=0.90, z1=0.72)); f = dict(redonda=0.8, ovalada=0.1, esquinas=0.1); tb = dict(cristal=0.3, ahumado=0.5, madera=0.05, blanco=0.05, negro=0.05, piedra=0.02, mantel=0.03)
    assert mesas.decidir(o, f, tb, esq=0.08)[:2] == ("redonda", "ahumado")


def test_mesa_alargada_no_es_redonda():
    o = dict(caja=caja(sx=1.8, sy=0.9, z1=0.75)); f = dict(redonda=0.6, ovalada=0.1, esquinas=0.3); tb = dict(cristal=0.1, ahumado=0.0, madera=0.7, blanco=0.1, negro=0.0, piedra=0.0, mantel=0.1); q, m, _ = mesas.decidir(o, f, tb); assert q == "esquinas" and m == "madera"


def test_la_pared_de_detras_no_es_mueble():
    r = np.random.default_rng(0); b = caja(0, 0, 1.0, 0.45, 0, 1.0); n = 800; u = r.uniform(-0.45, 0.45, n); z = r.uniform(1.05, 1.9, n); pared = np.stack([u, np.full(n, 0.225) + r.normal(0, 0.01, n), z], 1); frente = np.stack([u, np.full(n, -0.225) + r.normal(0, 0.01, n), z], 1)
    assert frentes.es_pared(pared, b, "y0", 1.05, 1.9) is True and frentes.es_pared(frente, b, "y0", 1.05, 1.9) is False and frentes.es_pared(pared[:20], b, "y0", 1.05, 1.9) is None


def test_isla_de_cocina():
    r = np.random.default_rng(0); n = 3000; b = caja(2, 1, 1.3, 0.8, 0, 1.08); X = np.stack([2 + r.uniform(-0.6, 0.6, n), 1 + r.uniform(-0.35, 0.35, n), 0.91 + r.normal(0, 0.004, n)], 1); N = np.tile([0, 0, 1.0], (n, 1))
    mk = lambda: dict(encimeras=[dict(z=0.92, color=[70, 70, 72], material=dict(id="Marble002", m=1.5))], objetos=[dict(id=1, tipo="armario", nombre="mueble alto", caja=dict(b))])
    e = mk(); cocina.islas(T(), e, None, X, N, lambda c, o: [62, 60, 60]); o = e["objetos"][0]; assert o["isla"]["material"]["id"] == "Marble002" and abs(o["caja"]["z1"] - 0.91) < 0.02
    e = mk(); cocina.islas(T(), e, None, X, N, lambda c, o: [190, 140, 90]); assert "isla" not in e["objetos"][0]
    e = mk(); X2 = X.copy(); X2[:, 2] += 0.12; cocina.islas(T(), e, None, X2, N, lambda c, o: [62, 60, 60]); assert "isla" not in e["objetos"][0]



def test_una_isla_poco_vista_solo_si_toca_la_cocina():
    """(30 dic) con 100-300 puntos en la tapa la península salía blanca; el mueble de la tele, con los mismos, no es una isla"""
    r = np.random.default_rng(0); n = 150; X = np.stack([2 + r.uniform(-0.25, 0.25, n), 1 + r.uniform(-0.25, 0.25, n), 0.84 + r.normal(0, 0.004, n)], 1); N = np.tile([0, 0, 1.0], (n, 1)); C = np.tile([75, 76, 78], (n, 1))
    mk = lambda x: dict(encimeras=[dict(z=0.85, color=[70, 70, 72])], objetos=[dict(id=1, tipo="mueble_bajo", nombre="suelto", caja=caja(2, 1, 0.6, 0.6, 0, 0.84)), dict(id=2, tipo="mueble_bajo", nombre="de la cocina", bajo_encimera=True, caja=caja(x, 1, 0.6, 0.6, 0, 0.84))])
    e = mk(2.7); cocina.islas(T(), e, None, X, N, lambda c, o: None, C); assert e["objetos"][0].get("isla")
    e = mk(6.0); cocina.islas(T(), e, None, X, N, lambda c, o: None, C); assert not e["objetos"][0].get("isla")

def test_la_junta_del_azulejo_blanco_no_es_negra():
    """si no se ve ninguna pieza entera, la junta salía del color de los trastos que hay delante"""
    r = np.random.default_rng(0); px = 300; h, w = int(.16 * px), int(2.2 * px); im = np.zeros((h, w, 3), float) + (235, 236, 233)
    for x in np.arange(17, w, int(.2 * px)): im[:, x:x + 1] = (200, 201, 199)
    im[20:21] = (200, 201, 199); im = np.clip(im + r.normal(0, 3, im.shape), 0, 255); im[10:h, 100:240] = (20, 20, 22); im[5:h, 400:470] = (30, 30, 30); q = cocina.rejillas([(im.astype(np.uint8), np.ones((h, w), bool))], px); assert q and q["piezas"] < 3 and min(q["junta"]) > 140, q


def test_la_campana_va_encima_de_la_placa(monkeypatch):
    import campanas, plantas, verificador
    e = dict(medidas=dict(alto=2.5), paredes=[dict(nombre="pared_n", a=[0, 3], b=[4, 3])], objetos=[dict(id=1, tipo="mueble_bajo", caja=caja(2, 2.7, 3.0, 0.6, 0, 0.88))], encimeras=[dict(pared="pared_n", u0=0.5, u1=3.5, z=0.92, prof=0.62, color=[70, 70, 70], placas=[dict(u0=1.7, u1=2.3, d0=0.05, d1=0.55)])])
    monkeypatch.setattr(verificador, "_siglip", lambda: None); monkeypatch.setattr(verificador, "recortes", lambda *a, **k: [[np.zeros((40, 40, 3), np.uint8)]]); monkeypatch.setattr(campanas, "medir", lambda *a, **k: (1.68, 2.32, 1.58, 2.4, 0.6))
    monkeypatch.setattr(plantas, "_notas", lambda M, I, D, *a: {k: (0.8 if k in ("piramide", "gas") else 0.2 / (len(D) - 1)) for k in D}); monkeypatch.setattr(plantas, "_por_foto", lambda M, I, D, *a: np.array([[(0.8 if k in ("gas", "placa") else 0.2 / (len(D) - 1)) for k in D] for _ in I])); campanas.poner(T(), e, None, None, None)
    o = next(o for o in e["objetos"] if o.get("campana")); b = o["caja"]; assert o["campana"] == "piramide" and abs(b["cx"] - 2.0) < 0.05 and abs(b["cy"] - 2.76) < 0.02 and abs(b["z0"] - 1.58) < 0.02 and b["z1"] > 2.4 and e["encimeras"][0]["placas"][0]["clase"] == "gas"


def test_el_sofa_cruzado_se_endereza_y_se_une_a_su_chaise():
    """el revisor dio un sofá de 0,8 de largo por 1,9 de fondo y su chaise como otro sillón: es un solo sofá en L"""
    import math, sofas
    s = dict(id=0, tipo="sofa", nombre="sofá", caja=caja(-1.2, -1.7, 0.8, 1.9, 0, 0.87)); q = dict(id=1, tipo="sillon", nombre="sillón 2", caja=caja(-0.52, -2.85, 0.83, 0.69, 0, 0.41)); t2 = dict(id=2, tipo="sillon", nombre="sillón 1", caja=caja(1.5, -3.2, 0.98, 0.78, 0, 0.88))
    r = np.random.default_rng(0); n = 2000; X = np.stack([-1.2 + r.uniform(-0.4, 0.4, n), -1.7 + r.uniform(-0.95, 0.95, n), r.uniform(0.0, 0.45, n)], 1); X[:700, 0] = -1.2 - r.uniform(0.2, 0.4, 700); X[:700, 2] = r.uniform(0.6, 0.87, 700)

    class IX: files = ["0"]; __getitem__ = lambda s_, k: np.arange(n)
    O = [s, q, t2]; sofas.preparar(T(), O, X, IX()); assert [o["id"] for o in O] == [0, 2]; b = s["caja"]; assert abs(b["sx"] - 2.38) < 0.1 and 1.0 < b["sy"] < 1.6 and len(s["partes"]) == 2
    c, k = math.cos(b["yaw"]), math.sin(b["yaw"]); g = s["respaldo"]; assert (-k * g) < -0.9                                    # el respaldo mira a la pared de x menor
    ch = s["partes"][1]; e = [b["cx"] + c * (ch[0] + ch[1]) / 2, b["cy"] + k * (ch[0] + ch[1]) / 2]; assert e[1] < -2.5          # la chaise, en la punta de abajo


def test_un_puf_suelto_no_es_chaise():
    import sofas
    s = dict(tipo="sofa", caja=caja(0, 0, 2.0, 0.9, 0, 0.85), respaldo=1); assert sofas.con_chaise(s, dict(caja=caja(0, -1.0, 0.6, 0.6, 0, 0.4))) is None and sofas.con_chaise(s, dict(caja=caja(0.8, -1.9, 0.6, 0.6, 0, 0.4))) is None and sofas.con_chaise(s, dict(caja=caja(0.7, -0.75, 0.6, 0.7, 0, 0.42)))


def test_el_cuerpo_del_sofa_en_l_es_su_parte_con_respaldo():
    import sofas
    o = dict(tipo="sofa", caja=caja(0, 0, 2.0, 0.9, 0, 0.85), respaldo=1); b, p = sofas.con_chaise(o, dict(caja=caja(0.7, -0.75, 0.6, 0.7, 0, 0.42))); q = sofas.cuerpo(dict(o, caja=b, partes=p))["caja"]; assert abs(q["cx"]) < 0.02 and abs(q["cy"]) < 0.02 and abs(q["sx"] - 2.0) < 0.02 and abs(q["sy"] - 0.9) < 0.02


def test_estilo_de_la_cocina():
    n = lambda **k: {**dict(sin=0.05, barra=0.05, pomo=0.05, arco=0.05), **k}; ac = dict(brillo=0.75, mate=0.23, madera=0.02)
    assert cocina.decidir_estilo(ac, n(sin=0.52, barra=0.37), 1, 8) == ("brillo", True) and cocina.decidir_estilo(ac, n(sin=0.52, barra=0.37), 6, 8)[1] is False and cocina.decidir_estilo(dict(brillo=0.4, mate=0.4, madera=0.2), n(barra=0.7), 0, 8) == (None, False)


def test_detalles_de_pared_se_juntan_por_sitio():
    import detalles_pared as dp
    q = lambda n, u, z, que="aplique", pared="pared_n": dict(n=n, u=u, z=z, que=que, pared=pared, voto=0.4, mirada=0.9); G = dp.juntar([q(0, 1.0, 1.9), q(1, 1.1, 1.95), q(2, 2.4, 1.9), q(0, 1.05, 1.1, "interruptor"), q(3, 1.0, 1.9, pared="pared_s")]); assert sorted(len(g) for g in G) == [1, 1, 1, 2]


def test_las_fotos_de_pared_son_las_que_la_miran_de_frente():
    import detalles_pared as dp

    class C:
        w, h = 640, 480
        def __init__(s, x, y, ang): s.C = np.array([x, y, 1.5]); c, k = np.cos(ang), np.sin(ang); s.R = np.array([[k, -c, 0], [0, 0, -1.0], [c, k, 0]])
        def proyectar(s, P): q = (np.asarray(P) - s.C) @ s.R.T; z = np.where(np.abs(q[:, 2]) < 1e-6, 1e-6, q[:, 2]); return 500 * q[:, 0] / z + 320, 500 * q[:, 1] / z + 240, q[:, 2]
    W = [dict(nombre="pared_n", a=[0, 3], b=[4, 3])]; I = dp.fotos_de_paredes([C(2, 1, np.pi / 2), C(2, 1, -np.pi / 2), C(2, 1, 0.0), C(1, 1, np.pi / 2), C(3, 1, np.pi / 2)], W, 2.5, tope=3); assert I and 1 not in I and 2 not in I


def test_el_respaldo_del_sofa_no_es_un_cojin():
    import cojines
    assert cojines.del_sofa([89, 89, 90], [97, 96, 95]) and cojines.del_sofa([80, 84, 90], [97, 99, 104]) and not cojines.del_sofa([216, 208, 195], [97, 96, 95]) and not cojines.del_sofa([90, 60, 40], [97, 96, 95])


def test_sillas_en_circulo_alrededor_de_una_mesa_redonda():
    import math
    m = dict(id=9, tipo="mesa", redonda=True, caja=caja(0, 0, 1.3, 1.3, 0, 0.75)); S = []
    for i, g in enumerate((15, 137, -55, -125)): x, y = 0.55 * math.cos(math.radians(g)), 0.55 * math.sin(math.radians(g)); o = silla(i, 1.0 if x > 0 else -1.0, 0.0); o["caja_vista"] = caja(x, y, 0.4, 0.4, 0, 0.9); S.append(o)
    assert sillas.en_redondo(T(), [m] + S) == 4; A = sorted(math.atan2(o["caja"]["cy"], o["caja"]["cx"]) for o in S); assert all(abs(b - a - math.pi / 2) < 0.02 for a, b in zip(A, A[1:])) and all(0.6 < math.hypot(o["caja"]["cx"], o["caja"]["cy"]) < 0.95 for o in S)
    o = S[0]; fuera = np.array([o["caja"]["cx"], o["caja"]["cy"]]); fuera /= np.hypot(*fuera); y = o["caja"]["yaw"]; assert np.dot([-math.sin(y), math.cos(y)], fuera) > 0.99      # el respaldo, hacia fuera


def test_radiador_visto_en_las_fotos():
    import detalles_pared as dp
    esc = dict(paredes=[dict(nombre="pared_n", a=[0, 3], b=[4, 3])], objetos=[]); q = dict(pared="pared_n", que="radiador", u=1.5, z=.45, an=1.2, al=.55, voto=.5, mirada=.9, delante=0.0)
    o = dp.radiador(T(), esc, [q, dict(q, u=1.6)]); b = o["caja"]; assert len(esc["objetos"]) == 1 and abs(b["cx"] - 1.55) < .01 and 2.9 < b["cy"] < 3 and abs(b["z0"] - .175) < .01
    assert dp.radiador(T(), esc, [q, q]) is None and dp.radiador(T(), dict(esc, objetos=[]), [dict(q, voto=.36)]) is None and dp.radiador(T(), dict(esc, objetos=[]), [dict(q, voto=.38, mirada=.99)])      # ya está; visto una vez y sin seguridad


def test_el_panel_de_la_cocina_llega_al_rincon():
    import cocina
    W = [dict(nombre="o", a=[0, 0], b=[0, 2.4]), dict(nombre="n", a=[0, 2.4], b=[2.7, 2.4])]; f = lambda z: dict(color=[1, 2, 3], z1=z); E = [dict(pared="o", u0=.68, u1=2.4, prof=.6, z=.895, frente_liso=f(1.41)), dict(pared="n", u0=.6, u1=2.7, prof=.61, z=.86, frente_liso=f(1.36))]
    cocina.seguidas(E, W); assert E[1]["pu0"] == 0 and "pu0" not in E[0] and E[0]["z"] == E[1]["z"] and abs(E[0]["frente_liso"]["z1"] - E[1]["frente_liso"]["z1"]) < 1e-9


def test_toda_la_cocina_lleva_el_mismo_tirador():
    import cocina
    p = lambda tp, lg, hor=False: dict(tipo=tp, tiradores=[[.9, .85, hor, lg]]); O = [dict(tirador="arco", _tir_vistos=6, paneles=[p("puerta", .10), p("puerta", .11), p("cajon", .12, True)]), dict(tirador="pomo", _tir_vistos=3, paneles=[p("puerta", .05), p("cajon", .05)]), dict(paneles=[p("puerta", .10)])]
    assert cocina.mismo_tirador(O, dict(sin=.29, arco=.35, barra=.28, pomo=.05)) == "arco" and all(o["tirador"] == "arco" for o in O) and O[1]["paneles"][0]["tiradores"][0][3] >= .09 and O[1]["paneles"][1]["tiradores"][0][2] is True
    assert cocina.mismo_tirador([dict(tirador="arco", _tir_vistos=1, paneles=[])], dict(arco=.3)) is None      # uno solo visto no dice cómo son todos
    O = [dict(tirador="barra", _tir_vistos=4, paneles=[dict(tipo="puerta", tiradores=[(.1, .5, False, .16)])]), dict(tirador="pomo", _tir_vistos=1, paneles=[dict(tipo="cajon", tiradores=((.3, .1, False, .03),))])]
    assert cocina.mismo_tirador(O, dict(sin=.1, arco=.2, barra=.6, pomo=.05)) == "barra" and O[1]["paneles"][0]["tiradores"][0][2] is True and O[1]["paneles"][0]["tiradores"][0][3] > .1      # como salen de medirlos: en tuplas


def test_apliques_por_sus_haces():
    import detalles_pared as dp
    px = 160; h, w = int(2.6 * px), int(3 * px); z, u = np.mgrid[0:h, 0:w]; z, u = (h - z) / px, u / px; Y = np.full((h, w), 120.0)
    for c in (1.0, 2.1):
        for s in (-1, 1): d = s * (z - 1.8); d2 = np.maximum(d - .08, 1e-3); Y += np.where((d > .08) & (np.abs(u - c) < .08 + .9 * d2), 150 * np.exp(-3.2 * d2), 0)
        Y[(np.abs(u - c) < .05) & (np.abs(z - 1.8) < .08)] = 70
    im = np.clip(Y, 0, 255)[..., None].repeat(3, 2).astype(np.uint8); r = dp.apliques_encendidos(im, np.ones((h, w), bool), px); assert sorted(round(q["u"], 1) for q in r) == [1.0, 2.1] and all(abs(q["z"] - 1.8) < .05 for q in r)
    v = np.full((h, w, 3), 130, np.uint8); v[100:200, 100:300] = 250; v[130:150, 100:300] = 90; assert dp.apliques_encendidos(v, np.ones((h, w), bool), px) == []      # una ventana con su travesaño


def test_color_de_encimera_una_vez_y_solo_a_la_encimera():
    # (24 dic) la línea que le quitaba el verde estaba dentro del bucle de los muebles: en una casa sin cocina fallaba y se quedaban sin poner el suelo, el blanco de la casa y todo lo que va detrás
    import etapa_detalle as ed
    c = ed.color_de_encimera([90, 92, 78], "liso"); assert max(c) - min(c) < 6 and 75 < sum(c) / 3 < 95; m = ed.color_de_encimera([170, 120, 70], "madera"); assert list(m) == [170, 120, 70]


def test_reposapies_no_lleva_respaldo_y_la_silla_de_nino_si():
    assert sillas.que_es_baja(0.42, dict(reposapies=0.8, taburete=0.1, nino=0.1)) == "reposapies" and sillas.que_es_baja(0.51, dict(reposapies=0.1, taburete=0.1, nino=0.8)) is None and sillas.que_es_baja(0.9, dict(reposapies=1.0)) is None


def test_una_silla_ancha_con_brazos_es_una_butaca():
    assert sillas.es_butaca(caja(sx=0.70, sy=0.86, z1=0.94), dict(butaca=0.9, silla=0.1)) and not sillas.es_butaca(caja(sx=0.48, sy=0.55, z1=0.9), dict(butaca=0.9, silla=0.1)) and not sillas.es_butaca(caja(sx=0.70, sy=0.86, z1=0.94), dict(butaca=0.3, silla=0.7))


def test_la_silla_de_la_que_solo_se_vio_la_madera():
    A = [dict(id=i, tipo="silla", _juego=1, color=list(c), caja=dict(z1=.9)) for i, c in enumerate(([193, 178, 155], [180, 170, 150], [200, 182, 160], [190, 176, 150], [177, 91, 32], [30, 60, 170]))]; sillas.a_juego(A)
    assert A[4]["color"] == A[0]["color"] and A[5]["color"] == [30, 60, 170]


def test_la_caoba_de_un_respaldo_calado():
    """(25 dic) por el respaldo se ve el mantel blanco: el asiento es el del asiento y la madera, la del respaldo a la luz"""
    import etapa_detalle as ed
    r = np.random.default_rng(0); z = np.r_[np.full(300, .45), r.uniform(.55, .95, 900), r.uniform(.06, .32, 300)]; Q = np.r_[np.tile([150, 120, 112], (300, 1)), np.tile([178, 98, 42], (500, 1)), np.tile([225, 215, 190], (400, 1)), np.tile([80, 35, 7], (300, 1))].astype(float); P = np.c_[r.uniform(-.2, .2, (1500, 2)), z]
    o = dict(estilo="clasica", color=[0, 0, 0]); ed.colores_silla(o, P, Q); assert o["color"] == [150, 120, 112] and o["color_patas"] == [178, 98, 42]
    o = dict(estilo="madera", color=[0, 0, 0]); ed.colores_silla(o, P, Q); assert o["color"] == o["color_patas"] == [178, 98, 42] and o["estilo"] == "madera"
