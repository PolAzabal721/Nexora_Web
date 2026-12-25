# (23 dic) juntas de los frentes, orientación, huecos de las paredes, reparto por salas y comparación con la foto
import os, sys, math
import numpy as np
import pytest
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI))
import etapa_detalle as ed, etapa_fichas as ef, geometria as g
B = dict(x0=0.0, x1=5.0, y0=0.0, y1=4.0)


def frente(w, h, vert=(), hor=(), px=160, color=(190, 170, 140)):
    im = np.full((int(h * px), int(w * px), 3), color, np.uint8); im = np.clip(im + np.random.default_rng(0).normal(0, 2, im.shape), 0, 255).astype(np.uint8)
    for u in vert: im[:, int(u * px) - 1:int(u * px) + 1] = 60
    for z in hor: im[int((h - z) * px) - 1:int((h - z) * px) + 1] = 60
    return im


def test_comoda_de_cuatro_cajones():
    P = ed.panelar(frente(0.9, 1.0, hor=(0.25, 0.5, 0.75)), 0.9, 1.0); assert len(P) == 4 and all(p["tipo"] == "cajon" for p in P)
    assert sorted(round(p["v0"], 2) for p in P) == pytest.approx([0, .25, .5, .75], abs=0.03)


def test_armario_de_tres_puertas():
    P = ed.panelar(frente(1.5, 2.1, vert=(0.5, 1.0)), 1.5, 2.1); assert len(P) == 3 and all(p["tipo"] == "puerta" for p in P)


def test_frente_liso_no_inventa_juntas(): assert ed.panelar(frente(1.0, 1.0), 1.0, 1.0) is None


def test_estante_abierto():
    im = frente(0.8, 1.2, hor=(0.6,)); r = np.random.default_rng(1); x = 4
    while x < im.shape[1] - 4: w = int(r.integers(5, 10)); im[6:92, x:x + w] = r.integers(20, 235, 3); x += w   # libros
    assert any(p["tipo"] == "hueco" for p in ed.panelar(im, 0.8, 1.2))


def test_puerta_muy_ancha_son_dos():
    P = ed.limpiar_paneles([dict(u0=0, u1=1, v0=0, v1=1, tipo="puerta", color=[200, 200, 200])], 1.0, 2.0); assert len(P) == 2 and {p["bisagra"] for p in P} == {"i", "d"}


@pytest.mark.parametrize("cx,cy,sx,sy,cara", [(2.5, 3.8, 1.2, 0.4, "y0"), (2.5, 0.2, 1.2, 0.4, "y1"), (4.8, 2, 0.4, 1.2, "x0"), (0.2, 2, 0.4, 1.2, "x1")])
def test_el_frente_mira_a_la_habitacion(cx, cy, sx, sy, cara): assert ed.cara_frente(dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=0.0), B) == cara


def test_cama_cabecera_contra_la_pared(): assert ed.cara_frente(dict(cx=2.5, cy=3.0, sx=1.5, sy=2.0, yaw=0.0), B, cama=True) == "y0"


def test_huecos_creibles():
    q = lambda u0, u1, z0, z1, **k: dict(u0=u0, u1=u1, z0=z0, z1=z1, lleno=0.9, voto=0.8, **k)
    v, p, c = ed.elegir_huecos(dict(ventana=[q(1, 2.2, 0.9, 2.1), q(3, 3.1, 1, 2)], puerta=[q(3.5, 4.4, 0.1, 2.1), q(1.1, 2, 0, 2.1)], cuadro=[q(2.6, 3.1, 1.2, 1.8), q(1.2, 1.6, 1.2, 1.8)], espejo=[]), 5.0, 2.5, [])
    assert len(v) == 1 and len(p) == 1 and len(c) == 1 and p[0]["z0"] == 0


def test_pared_lisa_y_ladrillo():
    r = np.random.default_rng(0); lis = np.clip(np.full((440, 880, 3), (225, 220, 210)) + r.normal(0, 3, (440, 880, 1)), 0, 255).astype(np.uint8); assert ed.pared_lisa(lis, [])[0] is not None
    lad = lis.copy(); lad[:] = (165, 95, 70); lad[::16] = lad[1::16] = lad[2::16] = (205, 195, 185); lad[:, ::50] = (205, 195, 185); assert ed.pared_lisa(lad, [])[0] is None


def test_comparacion_ve_que_faltan_las_juntas():
    con = Image.fromarray(frente(0.9, 1.0, hor=(0.25, 0.5, 0.75))); sin = Image.fromarray(frente(0.9, 1.0)); assert ef.diferencia(con, con)[0] < 1 and ef.diferencia(con, sin)[0] > ef.diferencia(con, con)[0] + 15


def test_reparto_por_salas():
    pytest.importorskip("torch"); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "banco", "entreno")); import entrenar_rtdetr as e
    v2s = e.salas(); vs = sorted(v2s)[:2000]; ap = e.apartar(vs); assert ap and not {v2s[v] for v in ap} & {v2s[v] for v in vs if v not in ap}


def test_planta_de_la_biblioteca_sale_siempre(tmp_path, monkeypatch):
    import biblioteca as b
    monkeypatch.setattr(b, "CARPETA", str(tmp_path)); monkeypatch.setattr(b, "_json", lambda u: {"blend": {"2k": {"blend": {"url": "http://x/p.blend"}}}})
    def baja(u, d): os.makedirs(os.path.dirname(d), exist_ok=True); open(d, "w").write("x"); return d
    monkeypatch.setattr(b, "_bajar", baja); assert b.modelo("p") == b.modelo("p") and isinstance(b.modelo("p"), str)


def test_sanitarios_pegados_a_su_pared():
    import etapa_objetos as eo
    b = eo.medida_sanitario("inodoro", dict(cx=2.0, cy=3.6, sx=0.4, sy=0.5, yaw=0.3, z0=0.1, z1=0.8), B); assert b["sy"] == 0.68 and b["cy"] + b["sy"] / 2 == pytest.approx(B["y1"], abs=0.01) and b["yaw"] == 0
    assert eo.medida_sanitario("inodoro", dict(cx=2.5, cy=2.0, sx=0.4, sy=0.5, yaw=0, z0=0, z1=0.8), B)["suelto"]      # lejos de la caja de la casa: se espera a la planta
    T = type("T", (), dict(log=lambda s, m: None))(); MU = [[0, 3, 4, 3], [4, 3, 4, 1.7], [4, 1.7, 0, 1.7], [0, 1.7, 0, 3]]; o = lambda y, **k: dict(tipo="inodoro", caja=dict(cx=2.0, cy=y, sx=0.38, sy=0.68, yaw=0.0, z0=0.0, z1=0.8, suelto=True), **k)
    q = eo.arrimar_inodoros(T, [o(2.1, mira=[0.0, 1.0]), dict(tipo="silla", caja={})], MU); assert len(q) == 2 and abs(q[0]["caja"]["cy"] - 2.045) < 1e-6 and q[0]["frente"] == "y0" and abs(np.cos(q[0]["caja"]["yaw"]) + 1) < 1e-6      # contra la pared de abajo, mirando hacia arriba
    assert eo.arrimar_inodoros(T, [o(9.0)], MU) == []; P = np.r_[np.c_[np.full(80, 1.0), np.full(80, 0.1), np.full(80, 0.7)], np.c_[np.full(80, 1.0), np.full(80, 0.5), np.full(80, 0.35)]]; assert eo.rumbo_inodoro(P) == [0.0, 1.0] and eo.rumbo_inodoro(P[:80]) is None
    b = eo.medida_sanitario("banera", dict(cx=0.9, cy=0.3, sx=1.6, sy=0.6, yaw=0, z0=0, z1=0.55), B); assert b["cy"] - b["sy"] / 2 >= 0


def test_quita_lo_de_los_lados_y_encuentra_el_tirador():
    im = frente(1.2, 1.0, vert=(0.3,), hor=(0.5,)); im[:, :47] = (40, 45, 60)               # 30 cm de chaqueta oscura a la izquierda
    for z in (0.75, 0.25): r = int((1.0 - z) * 160); im[r - 2:r + 2, 110:132] = 70
    P, u0, u1 = ed.frente_de_foto(im, 1.2, 1.0); assert u0 == pytest.approx(0.25, abs=0.03) and u1 == 1.0
    ca = [p for p in P if p["tipo"] != "hueco"]; assert len(ca) == 2 and all(p.get("tiradores") and p["tiradores"][0][2] for p in ca) and ca[0]["tiradores"][0][0] == pytest.approx((121 - 48) / 144, abs=0.05)


def test_cuadro_recortado_por_su_marco():
    im = np.full((300, 300, 3), 220, np.uint8); im[60:240, 50:250] = (60, 50, 40); im[70:230, 60:240] = (120, 160, 90); r = ed.ajustar_cuadro(im, np.ones((300, 300), bool), 500, 0.07)
    assert r[0].shape[0] == pytest.approx(180, abs=5) and r[0].shape[1] == pytest.approx(200, abs=5); v = np.ones((300, 300), bool); v[:, 200:] = False; assert ed.ajustar_cuadro(im, v, 500, 0.07) is None


def test_el_techo_corta_el_jardin():
    import etapa_medidas as em
    r = np.random.default_rng(0); T_ = np.c_[r.uniform(-2, 2.8, 9000), r.uniform(-1.8, 2.1, 9000), np.full(9000, 2.5)]; J = np.c_[r.uniform(2.8, 6.5, 4000), r.uniform(-1, 1, 4000), r.uniform(0.3, 2, 4000)]
    X = np.r_[T_, J]; N = np.zeros_like(X); N[:9000, 2] = -1; N[9000:, 0] = 1; C = np.zeros((20, 2)); caja = dict(x0=-2.0, x1=6.5, y0=-1.8, y1=2.1); pic = dict(x=[(-2.0, 900), (2.8, 800)], y=[(-1.8, 900), (2.1, 900)])
    n, h = em.recortar_por_techo(caja, X, N, 2.5, C, pic); assert n["x1"] == pytest.approx(2.8) and n["x0"] == -2.0 and len(h) == 1
    lejos = np.tile([[5.0, 0.0]], (20, 1)); assert em.recortar_por_techo(caja, X, N, 2.5, lejos, pic)[0] == caja   # se grabó desde ahí: no se recorta


def test_rodapie_y_pared_a_dos_colores():
    im = np.full((400, 640, 3), (130, 115, 95), np.uint8); im[-32:] = (235, 233, 228); im[:60] = (225, 215, 200); v = np.ones((400, 640), bool); r, f = ed.franjas(im, v, [], 2.5)
    assert r["alto"] == pytest.approx(0.2, abs=0.02) and min(r["color"]) > 220 and f["z"] == pytest.approx(2.125, abs=0.05); r, f = ed.franjas(np.full((400, 640, 3), 210, np.uint8), v, [], 2.5); assert r is None and f is None


def test_el_techo_a_medias_o_con_muebles_detras_no_recorta():
    import etapa_medidas as em
    r = np.random.default_rng(1); sup = lambda x0, x1, z, n: np.c_[r.uniform(x0, x1, n), r.uniform(-1.8, 2.1, n), np.full(n, z)]
    caja = dict(x0=-2.0, x1=6.5, y0=-1.8, y1=2.1); pic = dict(x=[(-2.0, 900), (2.8, 800)], y=[(-1.8, 900), (2.1, 900)]); C = np.zeros((20, 2))
    X = np.r_[sup(-2, 2.8, 2.5, 9000), sup(2.8, 6.5, 0.0, 5000), sup(3, 5, 0.75, 3000)]; N = np.zeros_like(X); N[:, 2] = 1
    assert em.recortar_por_techo(caja, X, N, 2.5, C, pic)[0] == caja                  # suelo y mesas al otro lado: sigue siendo la habitación


def test_hojas_de_cajas_del_detector():
    D = [("cabinet door", .49, .44, .59, .21, .96), ("cabinet door", .49, .26, .41, .22, .97), ("drawer", .4, .09, .78, .04, .99), ("cabinet door", .48, .59, .74, .21, .95), ("cabinet door drawer", .29, .11, .42, .21, .97), ("cabinet door", .49, .12, .26, .22, .97), ("wardrobe", .42, .09, .78, .05, .98), ("wardrobe", .27, .44, .76, .2, .96)]
    M, h = ed.hojas_de_cajas(D, 1.93, 0.54); assert len(h) == 4 and M[0] == .09 and M[1] == .78      # cuatro puertas y el mueble, sin la pared de al lado
    assert ed.hojas_de_cajas([("open shelf", .5, 0, 1, 0, 1)], 1, 1) is None


def test_girar_caja_igual_que_la_foto():
    import verificador as ve
    im = np.zeros((40, 60), int); im[5:12, 20:31] = 1
    for k in range(4): z = np.argwhere(np.rot90(im, k)); u0, v0, u1, v1 = ve.girar_caja((20, 5, 31, 12), 60, 40, k); assert (z[:, 1].min(), z[:, 0].min(), z[:, 1].max() + 1, z[:, 0].max() + 1) == (u0, v0, u1, v1)


def test_pieza_de_baldosa():
    import baldosas
    n = 72; y, x = np.mgrid[:n, :n]; T = np.where((np.abs(x - 36) + np.abs(y - 36) < 20)[..., None], np.array([40, 60, 120]), np.array([225, 222, 215])); T[0] = T[:, 0] = 90; im = np.tile(T, (8, 10, 1)).astype(np.uint8); v = np.ones(im.shape[:2], bool); v[:200, :200] = False
    r = baldosas.pieza(im, v, 360); assert r and r["ancho"] == pytest.approx(0.2, abs=0.004) and r["alto"] == pytest.approx(0.2, abs=0.004)
    assert baldosas.pieza(np.full((500, 500, 3), 200, np.uint8), np.ones((500, 500), bool), 360) is None


def test_rejilla_de_azulejo():
    import cocina
    im = np.full((160, 720, 3), (100, 100, 104), np.uint8); im[::54] = 190; im[1::54] = 190; im[:, ::54] = 190; im[:, 1::54] = 190; r = cocina.rejilla(im, np.ones(im.shape[:2], bool), 360)
    assert r and r["ancho"] == pytest.approx(0.15, abs=0.006) and min(r["junta"]) > 150; ru = np.random.default_rng(0).normal(180, 4, (160, 720, 3)).clip(0, 255).astype(np.uint8); assert cocina.rejilla(ru, np.ones(ru.shape[:2], bool), 360) is None


def test_la_puerta_negra_de_al_lado_no_es_del_mueble():
    im = np.full((300, 400, 3), (190, 160, 120), np.uint8); im[:, 300:] = (35, 28, 22); H_ = [(.05, .73, .05, .35), (.05, .73, .36, .65), (.05, .73, .66, .95), (.76, 1.0, 0, 1)]
    U0, U1, h = ed.sin_lo_del_lado(im, .02, 1.0, H_); assert len(h) == 3 and U1 == .73 and U0 == .02
    im[:, 300:] = (170, 145, 110); assert len(ed.sin_lo_del_lado(im, .02, 1.0, H_)[2]) == 4


def test_el_rodapie_delata_el_color_de_la_luz():
    g_ = ed.tinte_de_la_luz([160, 147, 131]); r = np.array([160, 147, 131]) * g_; assert (r.max() - r.min()) / r.max() < .04 and g_[0] < 1 < g_[2]
    assert ed.tinte_de_la_luz([150, 100, 60]) is None and ed.tinte_de_la_luz([200, 200, 199]) is None and ed.tinte_de_la_luz([140, 150, 165]) is None


def test_quitar_la_bombilla_no_vuelve_nada_azul():
    luz = np.array([.94, 1.01, 1.12])
    for c in ([182, 186, 188], [190, 186, 180], [178, 172, 160], [150, 131, 108], [90, 100, 130]):
        d = ed.sin_tono_de_bombilla(c, luz); assert d[2] <= d[0] + 1 or c[2] >= c[0] - 3
    assert ed.sin_tono_de_bombilla([90, 100, 130], luz) == [90, 100, 130]
    d = ed.sin_tono_de_bombilla([140, 114, 86], luz); assert abs((d[1] - d[2]) / (d[0] - d[2]) - 28 / 54) < .01      # un marrón no se vuelve oliva


def test_misma_pintura_iguala_paredes_y_respeta_la_de_acento():
    P = [dict(color_liso=[132, 115, 95]), dict(color_liso=[127, 123, 116]), dict(color_liso=[123, 116, 100]), dict(color_liso=[60, 90, 130]), {}]
    ed.misma_pintura(P); assert P[0]["color_liso"] == P[1]["color_liso"] == P[2]["color_liso"] and P[3]["color_liso"] == [60, 90, 130] and P[4] == {}


def test_tiradores_donde_estan_y_hermanas_igual():
    P = [dict(u0=0, u1=.5, v0=.75, v1=1, tipo="cajon"), dict(u0=.5, u1=1, v0=.75, v1=1, tipo="cajon"), dict(u0=0, u1=.5, v0=0, v1=.75, tipo="puerta"), dict(u0=.5, u1=1, v0=0, v1=.75, tipo="puerta")]
    T = [dict(u=.25, v=.70, an=.16, al=.05, voto=.5), dict(u=.46, v=.5, an=.03, al=.16, voto=.4)]
    assert ed.poner_tiradores(P, T, 1.0, 0.8) == "arco"; assert P[0]["tiradores"][0][2] is True and P[1]["tiradores"][0][0] == .5     # cajones: horizontal; el que no se ve, centrado
    a, b = P[2]["tiradores"][0], P[3]["tiradores"][0]; assert a[2] is False and a[0] > .85 and b[0] < .15 and abs(a[1] - b[1]) < .01                                   # dos puertas juntas: tiradores enfrentados
    assert ed.poner_tiradores(P, [], 1, .8) is None


def test_paneles_oscuros_no_son_ventanas():
    im = np.full((400, 300, 3), 190, np.uint8); v = np.ones((400, 300), bool); im[80:180, 40:140] = 95; im[80:180, 180:280] = 235   # un panel gris liso y una ventana con luz
    ven = [dict(u0=.25, u1=.875, z0=1.375, z1=2.0, voto=.34), dict(u0=1.125, u1=1.75, z0=1.375, z1=2.0, voto=.34)]
    F = ed.paneles_oscuros((im, v, 160), ven); assert len(F) == 1 and ven[0].get("_panel") and not ven[1].get("_panel") and F[0]["color"] == [95, 95, 95]
    assert ed.paneles_oscuros((im, v, 160), [dict(u0=.25, u1=.875, z0=1.375, z1=2.0, voto=.34)], de_dia=False) == []      # de noche todas las ventanas son oscuras


def test_la_misma_pintura_en_sombra_sale_mas_oscura_y_mas_viva():
    L = [131, 107, 85]
    assert all(ed.es_la_misma_pintura(L, c) for c in ([94, 68, 41], [141, 123, 85], [128, 110, 89])); assert not ed.es_la_misma_pintura([215, 210, 200], [150, 110, 80]) and not ed.es_la_misma_pintura([215, 212, 205], [120, 140, 165])
    P = [dict(nombre=str(k), _crudo=c, color_liso=c, l=l) for k, (c, l) in enumerate((([131, 107, 85], 4.4), ([94, 68, 41], 1.4), ([128, 110, 89], 4.0), ([70, 100, 160], 2.0)))] + [dict(nombre="x", color_liso=[1, 1, 1], l=1)]
    assert ed.repartir_pinturas(P, lambda w: w["l"]) == 2 and P[0]["_crudo"] == P[1]["_crudo"] == P[2]["_crudo"] == P[4]["_crudo"] and P[3]["_crudo"] == [70, 100, 160]


def test_la_galeria_sigue_por_el_mirador():
    import math
    W = [dict(nombre="a", a=[0, 0], b=[2, 0]), dict(nombre="b", a=[2, 0], b=[2, -.6]), dict(nombre="c", a=[2, -.6], b=[0, -.6]), dict(nombre="d", a=[0, -.6], b=[0, 0])]
    def cor(p, eu, an): nor = (eu[1], -eu[0]); return dict(tipo="cortina", caja=dict(cx=p[0] + .09 * nor[0], cy=p[1] + .09 * nor[1], sx=an, sy=.1, yaw=math.atan2(eu[1], eu[0]), z0=.02, z1=2.0))
    N = [cor((1.75, 0), (1, 0), .4), cor((2, -.2), (0, -1), .3)]
    class T: log = staticmethod(lambda *a: None)
    esc = dict(paredes=W, medidas=dict(alto=2.5)); im = np.full((400, 320, 3), 90, np.uint8)
    ed.galeria_de_cortinas(T, esc, N, {"a": dict(u0=1.5, u1=1.95, z0=2.0, z1=2.35, voto=.4)}, {"a": (im, np.ones((400, 320), bool), 160)})
    assert W[0]["galerias"][0]["u1"] == 2 and W[1]["galerias"][0]["u0"] == 0 and all(o["con_galeria"] for o in N) and not W[3].get("galerias")


def test_cocina_a_juego_con_luz_fria_y_calida():
    fr = lambda c, m: dict(tipo="puerta", color=c, madera=m, u0=0, u1=1, v0=0, v1=1)
    O = [dict(id=k, tipo="armario", nombre=str(k), bajo_encimera=True, caja=dict(sx=1.2, sy=.6, z0=0, z1=.9), paneles=[fr(c, m), fr(c, m)]) for k, (c, m) in enumerate((([161, 126, 82], True), ([197, 173, 147], False), ([165, 128, 86], True)))]
    class T: log = staticmethod(lambda *a: None)
    ed.cocina_a_juego(T, dict(encimeras=[1], objetos=O)); C = {tuple(p["color"]) for o in O for p in o["paneles"]}; assert len(C) == 1 and all(o["madera"] for o in O)


def test_dos_pomos_juntos_en_la_junta():
    P = [dict(tipo="puerta", u0=0, u1=.5, v0=0, v1=1), dict(tipo="puerta", u0=.5, u1=1, v0=0, v1=1)]; f = ed.poner_tiradores(P, [dict(u=.5, v=.4, an=.11, al=.04, voto=.6)], 1.0, .7)
    assert f == "pomo" and P[0]["tiradores"][0][0] > .85 and P[1]["tiradores"][0][0] < .15


def test_la_pared_es_tan_clara_como_su_rodapie_blanco():
    import etapa_detalle as ed
    W = [dict(nombre="a", color_liso=[179, 172, 162]), dict(nombre="b", color_liso=[179, 172, 162]), dict(nombre="c", color_liso=[135, 116, 96])]; R = [dict(pared="a", claro=.97, largo=1.5), dict(pared="c", claro=1.95, largo=2.0)]
    r = ed.paredes_por_rodapie(W, R); assert len(r) == 1 and sum(W[0]["color_liso"]) / 3 > 228 and W[1]["color_liso"] == W[0]["color_liso"] and W[2]["color_liso"] == [135, 116, 96]      # la de color, junto a su rodapié sale oscura: se queda
    assert ed.paredes_por_rodapie([dict(nombre="a", color_liso=[179, 172, 162])], [dict(pared="a", claro=.97, largo=.3)]) == []      # visto en un palmo no basta


def test_el_techo_gris_de_las_fotos_es_blanco():
    import etapa_detalle as ed
    a = ed.techo_blanco([202, 193, 177], [[236, 228, 215]]); assert min(a) > 215 and a[0] >= a[2]
    assert ed.techo_blanco([150, 105, 70], [[230, 225, 215]]) is None and ed.techo_blanco([95, 95, 100], [[230, 225, 215]]) is None and ed.techo_blanco([130, 150, 190], [[230, 225, 215]]) is None      # madera, oscuro, azul


def test_una_franja_del_mismo_color_es_la_luz():
    import etapa_detalle as ed
    assert ed.franja_es_luz([[166, 153, 133], [168, 155, 136]], [[164, 152, 141], [170, 161, 145], [160, 151, 137], [117, 113, 107]])
    assert not ed.franja_es_luz([[225, 222, 215], [228, 224, 218]], [[150, 146, 138], [155, 150, 141]])


def test_un_botellero_en_la_pared_no_es_una_escalera():
    import etapa_objetos as eo
    assert eo.no_puede_ser_escalera(dict(sx=.5, sy=.28, z0=1.16, z1=2.39)) and not eo.no_puede_ser_escalera(dict(sx=2.4, sy=.9, z0=.02, z1=2.6)) and not eo.no_puede_ser_escalera(dict(sx=.9, sy=.8, z0=.0, z1=.7))


def test_el_color_de_la_pared_con_la_luz_del_techo():
    """(25 dic) un verde salvia salía crema y un granate, marrón; una pared blanca con luz de bombilla tiene que seguir saliendo blanca o gris"""
    try:
        ed.LUZ_TECHO[0] = ed.luz_del_techo([200, 175, 157]); r, g_, b = ed.pintura([160, 145, 100]); assert g_ >= r - 3 and r - b > 14      # verde salvia (en las fotos, oliva)
        ed.LUZ_TECHO[0] = ed.luz_del_techo([178, 159, 138]); c = ed.pintura([174, 160, 142]); assert max(c) - min(c) < 12      # blanca con la misma luz que el techo
        ed.LUZ_TECHO[0] = None; r, g_, b = ed.pintura([129, 32, 24]); assert r > 120 and g_ < 40      # granate
        r, g_, b = ed.pintura([218, 149, 96]); assert r - b < 80      # una crema junto a una lámpara
    finally: ed.LUZ_TECHO[0] = None
    assert ed.luz_del_techo([90, 80, 70]) is None and ed.luz_del_techo([200, 120, 60]) is None and ed.luz_del_techo([150, 170, 210]) is None      # a oscuras, de madera, azulado
    P = [dict(nombre="a", color_liso=[150, 145, 125])]; ed.paredes_por_rodapie(P, [dict(pared="a", claro=1.0, largo=4)], techo={"a": 0.75}); assert 190 < sum(P[0]["color_liso"]) / 3 < 206      # ni más clara de lo que se ve junto al techo


def test_rodapie_de_madera_por_su_pared():
    """(25 dic, casa 41159465) roble claro que en la sombra del suelo sale marrón oscuro"""
    c = ed.rodapie_de_madera([dict(pared="pared_s", largo=3.1, claro=.58, tinte=1.93, color=[162, 93, 48]), dict(pared="pared_n", largo=2.8, claro=1.71, tinte=.89, color=[120, 66, 33])], [dict(nombre="pared_s", color_liso=[240, 228, 195]), dict(nombre="pared_n", color_liso=[240, 228, 195])])
    assert 170 < c[0] < 215 and 115 < c[1] < 150 and 65 < c[2] < 100 and ed.rodapie_de_madera([dict(pared="x", largo=2, claro=1.0, tinte=1.1)], []) is None
