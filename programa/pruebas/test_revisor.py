"""El revisor: de los recuadros de muchas fotos a las cajas 3D, y elegir sin repetir."""
import os, sys, math, types, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco"))
import revisor as rv


def camara(ang, r=2.6, alto=1.5, a=(0, 0, .45)):
    C = np.array([r * math.cos(ang), r * math.sin(ang), alto]); z = np.array(a) - C; z = z / np.linalg.norm(z); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x); R = np.stack([x, y, z])
    return types.SimpleNamespace(R=R, t=-R @ C, C=C, w=640, h=480, fx=520.0, fy=520.0, cx=320.0, cy=240.0, k1=0, k2=0, p1=0, p2=0, d=dict(escala=1.0))


V = rv.Vistas([camara(a) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)])


def vistos(b, l, s=.9):
    r, _, ok = rv.recuadros(V, b); return [(f, l, s, r[f], np.array([b[0], b[1], (b[5] + b[6]) / 2])) for f in range(12) if ok[f]]


def test_la_caja_sale_de_los_recuadros():
    b = (.1, -.2, 1.2, .7, 0.0, 0.0, .74); D = vistos(b, 14); k = np.arange(len(D)); a = rv.ajustar(V, np.array([d[0] for d in D]), np.array([d[3] for d in D]), np.array([d[2] for d in D]), (.25, 0.0, .4), "table")
    assert a[1].min() > .9 and np.abs(np.array(a[0])[[0, 1, 2, 3, 6]] - np.array(b)[[0, 1, 2, 3, 6]]).max() < .06


def test_dos_sillas_pegadas_son_dos():
    B = dict(x0=-3, x1=3, y0=-3, y1=3); A = [(-.3, 0, .5, .5, 0.0, 0.0, .85), (.3, 0, .5, .5, 0.0, 0.0, .85)]; E = rv.cajas(V, sum([vistos(b, 13) for b in A], []), B, "chair")
    assert len(E) == 2 and abs(sorted(e["b"][0] for e in E)[0] + .3) < .06 and abs(sorted(e["b"][0] for e in E)[1] - .3) < .06


def test_area_comun_y_pisar():
    assert abs(rv.pisar((0, 0, 1, 1, 0, 0, 1), (.5, 0, 1, 1, 0, 0, 1))[0] - 1 / 3) < 1e-6 and abs(rv.pisar((0, 0, 2, 2, .3, 0, 1), (0, 0, 1, 1, .3, 0, 1))[1] - 1) < 1e-6
    assert rv.pisar((0, 0, 1, 1, 0, 0, .9), (0, 0, 1, 1, 0, 1.4, 2.2)) == (0.0, 0.0)   # el armario de arriba no pisa al de abajo


def test_elegir_no_repite():
    G = np.array([[1, 1, 1, 0], [1, 1, .9, 0], [0, 0, 0, 1.0]]); O = np.zeros((3, 3)); O[0, 1] = O[1, 0] = .1; S = rv.elegir(dict(G=G, O=O), np.array([.9, .85, .7])); assert S == [0, 2]


def test_los_arboles_se_leen_igual():
    m = dict(base=0.0, paso=1.0, arboles=[dict(f=[0, -1, -1], t=[.5, -2, -2], i=[1, -1, -1], d=[2, -1, -1], v=[0, -2.0, 2.0])]); p = rv.seguridad(m, np.array([[.2], [.8]])); assert p[0] < .13 and p[1] > .87


def test_mezclar_respeta_el_giro_de_la_caja():
    p = dict(cx=0, cy=0, sx=1.0, sy=.4, yaw=math.pi / 2, z0=0, z1=.8); u = dict(cx=0, cy=0, sx=.4, sy=1.2, yaw=0.0, z0=0, z1=.8); m = rv.mezclar(p, u, "cabinet"); assert abs(m["sx"] - 1.1) < .02 and abs(m["sy"] - .4) < .02 and m["yaw"] == p["yaw"]


def test_modelo_guardado():
    import levantar as lv
    import segundo
    m = rv.modelo(); base = len(rv.NOMBRES) + len(rv.RELACION); de = lambda q: base + (len(lv.RASGOS) if q.get("levantadas") else 0) + (len(segundo.RASGOS) if q.get("ojos") else 0) + (len(rv.MIRADA) if q.get("mirada") else 0); assert m and m.get("levantadas") and m["elegir"]["corte"] >= .2; n = m.get("sin_ojos", m)
    for q in (m, n, n["sin_mirada"], n["sin_levantar"], n["sin_levantar"]["sin_mirada"]): assert max(max(a["f"]) for z in q["partes"] for a in z["arboles"]) < de(q) == len(q["rasgos"])


def test_la_tapa_a_su_altura():
    g = np.stack(np.meshgrid(np.arange(-.5, .5, .02), np.arange(-.3, .3, .02)), -1).reshape(-1, 2); X = np.c_[g, np.full(len(g), .592)]; N = np.tile([0, 0, 1.0], (len(X), 1)); b = dict(cx=0, cy=0, sx=1.0, sy=.6, yaw=0.0, z0=0, z1=.55)
    assert rv.afinar_tapa(b, X, N) and abs(b["z1"] - .592) < .004; b = dict(b, z1=.9); assert not rv.afinar_tapa(b, X, N) and b["z1"] == .9


def test_dar_fondo_hacia_la_pared():
    o = dict(tipo="armario", caja=dict(cx=0, cy=1.0, sx=1.2, sy=.04, yaw=0.0, z0=1.4, z1=2.3)); assert rv.dar_fondo(o, np.array([[0, -1.0, 1.5]] * 3)) and abs(o["caja"]["sy"] - .30) < 1e-6 and abs(o["caja"]["cy"] - .15 - .98) < 1e-6


def test_el_frente_va_en_su_plano():
    y, z = np.meshgrid(np.arange(-.5, .5, .015), np.arange(0, .9, .015)); X = np.c_[np.full(y.size, .60), y.ravel(), z.ravel()]; N = np.tile([1.0, 0, 0], (len(X), 1)); o = dict(tipo="armario", caja=dict(cx=.27, cy=0, sx=.54, sy=1.0, yaw=0.0, z0=0, z1=.9))
    assert rv.afinar_caras(o, X, N, np.array([[2.5, 0, 1.5]] * 3)) == 1 and abs(o["caja"]["cx"] + o["caja"]["sx"] / 2 - .60) < .006 and abs(o["caja"]["cx"] - o["caja"]["sx"] / 2) < .006


def test_unir_mesas():
    import revisor as rv
    class T:
        def log(s, x): s.x = x
    m = lambda i, cx, cy, sx, sy, z1=.75, t="mesa": dict(id=i, tipo=t, nombre=f"mesa {i}", idx=[i], caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=0.0, z0=0.0, z1=z1))
    O = [m(1, 1.57, -.5, 1.62, 1.04), m(2, .31, -.4, 2.25, 1.0), m(3, 0, 3, 1, .6)]; assert rv.unir_mesas(T(), O) == 1 and len(O) == 2 and abs(max(o["caja"]["sx"] for o in O) - 3.195) < .01
    O = [m(1, 0, 0, 1.6, .8), m(2, 1.4, .9, .8, 1.6)]; assert rv.unir_mesas(T(), O) == 0      # en ele: son dos
    O = [m(1, 0, 0, 1.6, .8), m(2, 0, .8, 1.6, .8, z1=.45)]; assert rv.unir_mesas(T(), O) == 0      # una baja y una alta
    O = [dict(m(1, 0, 0, 2.0, .96), levantado=22, levantado_acuerdo=.74), dict(m(2, 1.28, 0, .40, 1.0), levantado=8, levantado_acuerdo=.78)]; assert rv.unir_mesas(T(), O) == 0      # la de despacho y la consola de al lado, vistas enteras cada una por su cuenta
    O[1]["levantado"] = 2; assert rv.unir_mesas(T(), O) == 1


def test_lo_aprendido_se_guarda_igual():
    """los árboles guardados en el archivo dan las mismas probabilidades que el modelo con el que se aprendió"""
    import pytest; pytest.importorskip("sklearn"); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco", "entreno"))
    import aprender_revisor as ar, revisor as rv
    r = np.random.default_rng(0); X = r.normal(size=(600, 8)); y = (X[:, 0] * X[:, 1] + X[:, 2] > 0.2).astype(int); ms = [ar.aprende(X, y, s, 40) for s in range(2)]; j = json.loads(json.dumps(ar.a_json(ms)))
    z = np.mean([m.decision_function(X) for m in ms], 0); p = rv.seguridad(j, X); assert np.abs(p - 1 / (1 + np.exp(-z))).max() < 1e-3
    assert np.abs(rv.seguridad(dict(partes=[j, j]), X) - p).max() < 1e-9


def test_la_segunda_vuelta():
    """(26 dic) la segunda vuelta mira cada caja sabiendo cómo de seguras son las demás; si al revisor le faltan datos (o el modelo guardado es de otra medida), se queda con la primera"""
    import revisor as rv
    r = np.random.default_rng(0); n = 6; K = [dict(cx=float(i), cy=0.0, sx=.5, sy=.5, yaw=0.0, z0=0.0, z1=.9 if i % 2 else .45) for i in range(n)]; O = np.eye(n); O[0, 1] = O[1, 0] = .6; G = (r.random((n, 40)) > .5).astype(float)
    q = dict(gr=["chair", "chair", "table", "sofa", "cabinet", "bed"], O=O, G=G, K=K, F=r.random((n, 4)), L=r.random((n, 3)), D=r.random((n, 2)), S=r.random((n, 1))); p = np.array([.9, .8, .7, .6, .2, .1]); re_ = dict(corte=.3, repetir=.8, pisado=.2)
    C = rv.contexto(q, p, **re_); assert C.shape == (n, 28) and np.isfinite(C).all() and (C[:, 0] == p).all() and C[1, 4] == 1 and C[0, 4] == 0      # a la segunda silla le gana otra que ocupa lo mismo; a la primera, ninguna
    a = dict(elegir=dict(corte=.25)); assert rv.con_segunda(a, q, p) == (p, a["elegir"]) or (rv.con_segunda(a, q, p)[0] is p)
    b = dict(elegir=dict(corte=.25), segunda=dict(rasgos=999, reglas=re_, elegir=re_)); assert rv.con_segunda(b, q, p)[0] is p and rv.con_segunda(b, dict(q, S=None), p)[0] is p
    m = rv.modelo()
    if m and m.get("segunda"): assert m["segunda"]["rasgos"] == len(m["rasgos"]) + 28 and len(m["segunda"]["partes"]) == 3
