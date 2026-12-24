import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import levantar as lv


def L(f, caja, l=0, s=0.8, p=0.85): return dict(f=f, l=l, s=s, p=p, b=[0, 0, 1, 1], caja=caja)


def test_varias_fotos_del_mismo_mueble_dan_una_caja_y_aguantan_una_mala():
    S = [L(0, (1.0, 2.0, 0.60, 0.62, 0.0, 0.0, 0.92)), L(1, (1.02, 2.0, 0.62, 0.60, math.pi / 2, 0.0, 0.90)), L(2, (0.99, 1.98, 0.58, 0.60, 0.02, 0.01, 0.94)), L(3, (1.2, 2.2, 0.95, 0.9, 0.0, 0.0, 1.3), p=0.5), L(3, (4.0, 2.0, 0.6, 0.6, 0.0, 0.0, 0.9))]
    F = lv.fundir(S); assert sum(q["n"] > 1 or q["peso"] > 0.25 for q in F) == 2 and F[0]["n"] == 3; b = lv.al_eje(F[0]["b"], 0.0); assert abs(b[0] - 1.0) < 0.05 and abs(b[1] - 2.0) < 0.05 and abs(b[2] - 0.6) < 0.06 and abs(b[3] - 0.6) < 0.06 and abs(b[6] - 0.92) < 0.05


def test_girar_90_grados_es_cambiar_largo_por_ancho():
    b = lv.al_eje((0, 0, 2.0, 0.5, 0.1, 0, 1), 0.1 + math.pi / 2); assert b[2:5] == (0.5, 2.0, 0.1 + math.pi / 2) and abs(lv.pisan((0, 0, 2.0, 0.5, 0.1, 0, 1), b)[0] - 1) < 1e-6


def test_pisan_cuenta_tambien_la_altura():
    a = (0, 0, 1, 1, 0, 0, 1); assert lv.pisan(a, (0, 0, 1, 1, 0, 1.2, 2))[0] == 0 and abs(lv.pisan(a, (0, 0, 1, 1, 0, 0, 0.5))[0] - 0.5) < 1e-6 and abs(lv.pisan(a, (0, 0, 1, 1, 0, 0, 0.5))[1] - 1) < 1e-6


def test_rasgos_apoyada_trozo_y_sola():
    S = [L(f, (0, 0, 0.6, 0.6, 0, 0, 0.9)) for f in range(4)] + [L(f, (0.6, 0, 0.6, 0.6, 0, 0, 0.9)) for f in range(4)]; K = [dict(tipo="armario", de=d, cx=x, cy=0.0, sx=w, sy=0.6, yaw=0.0, z0=0.0, z1=0.9) for d, x, w in (("P", 0.0, 0.6), ("U", 0.3, 1.8), ("P", 5.0, 0.6))]
    R = lv.rasgos(K, ["cabinet"] * 3, S, range(4), np.ones((3, 4))); n = {k: i for i, k in enumerate(lv.RASGOS)}; assert R.shape == (3, len(lv.RASGOS)) and np.isfinite(R).all()
    assert R[0, n["lv_fotos"]] == 4 and R[0, n["lv_u1"]] > 0.99 and abs(R[0, n["lv_largo"]]) < 1e-6 and R[1, n["lv_trozos"]] > 1 and R[2, n["lv_fotos"]] == 0 and R[2, n["lv_largo"]] == -9
    V = lv.rasgos(K, ["cabinet"] * 3, [], [], np.ones((3, 4))); assert V.shape == R.shape and np.isfinite(V).all()


def test_foto_derecha_y_su_camara():
    im = np.zeros((480, 640, 3), np.uint8); im[100:110, 200:210] = 255; f, c = (500.0, 510.0), (320.0, 240.0); X = np.array([[(204.5 - c[0]) / f[0] * 2, (104.5 - c[1]) / f[1] * 2, 2.0]])
    for k in range(4):
        I, R, f2, c2 = lv.derecha(im, np.eye(3), f, c, k); y = X @ R.T; u, v = f2[0] * y[0, 0] / y[0, 2] + c2[0], f2[1] * y[0, 1] / y[0, 2] + c2[1]; assert I[int(round(v)), int(round(u))].max() == 255, k


def test_el_revisor_usa_cada_bloque_en_su_sitio():
    """nota_de pone los rasgos en el orden en que se aprendieron (siempre, levantadas, mirada) y, sin cajas levantadas, usa el modelo de sin ellas"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco", "entreno"))
    import json, aprender_revisor as ar, revisor as rv
    r = np.random.default_rng(0); nF, nL, nS = len(rv.NOMBRES) + len(rv.RELACION), len(lv.RASGOS), len(rv.MIRADA); q = dict(F=r.normal(size=(500, nF)), L=r.normal(size=(500, nL)), S=r.normal(size=(500, nS))); y = (q["F"][:, 3] + 2 * q["L"][:, 2] - q["S"][:, 1] > 0).astype(int); T = {}
    for le in (False, True):
        for mi in (False, True): m = ar.aprende(ar.rasgos(q, mi, le), y, 0, 30); T[le, mi] = (json.loads(json.dumps(dict(partes=[ar.a_json([m])], mirada=mi, levantadas=le, rasgos=rv.NOMBRES + rv.RELACION + (lv.RASGOS if le else []) + (rv.MIRADA if mi else [])))), m.predict_proba(ar.rasgos(q, mi, le))[:, 1])
    for le in (False, True): T[le, True][0]["sin_mirada"] = T[le, False][0]
    M = T[True, True][0]; M["sin_levantar"] = T[False, True][0]; f = lambda **k: {a: b for a, b in q.items() if a not in k}
    assert np.allclose(rv.nota_de(M, q), T[True, True][1], atol=1e-3) and np.allclose(rv.nota_de(M, f(S=0)), T[True, False][1], atol=1e-3) and np.allclose(rv.nota_de(M, f(L=0)), T[False, True][1], atol=1e-3) and np.allclose(rv.nota_de(M, f(L=0, S=0)), T[False, False][1], atol=1e-3)


def test_el_detector_lento_solo_mira_lo_que_se_usa():
    from comun import CFG
    import etapa_objetos as eo
    a = {k: CFG.get(k) for k in ("gdino_tipos", "gdino_armario_lampara")}
    try:
        CFG.pop("gdino_tipos", None); assert eo.lo_que_usa_gdino() is None
        CFG["gdino_tipos"] = ["planta", "cortina"]; CFG["gdino_armario_lampara"] = True; u = eo.lo_que_usa_gdino(); assert u == {"planta", "cortina", "armario"} and [i for i, p in enumerate(eo.PASADAS) if u & set(p)] == [1, 2]
    finally:
        for k, v in a.items(): CFG.pop(k, None) if v is None else CFG.__setitem__(k, v)


def test_mas_fotos_busca_las_que_ensenan_lo_poco_visto():
    import revisor as rv
    class C:
        def __init__(s, x): s.R = np.array([[1, 0, 0], [0, 0, -1.0], [0, 1, 0]]); s.C = np.array([x, -3.0, 1.2]); s.t = -s.R @ s.C; s.fx = s.fy = 500.0; s.cx, s.cy = 320.0, 240.0; s.k1 = s.k2 = s.p1 = s.p2 = 0.0; s.w, s.h = 640, 480; s.d = {}
    V = rv.Vistas([C(0.1 * i) for i in range(12)]); b = (0.4, 0.0, 0.6, 0.6, 0.0, 0.0, 0.9); r = rv.recuadros(V, b)[0]; S = [dict(f=0, l=0, s=0.8, p=0.8, b=[0, 0, 1, 1], caja=b)]; rec = [(f, 0, 0.8, r[f]) for f in range(12)]
    F = lv.mas_fotos(S, [0, 6], rec, V); assert F and not {0, 6} & set(F) and len(F) <= 5 and lv.mas_fotos([dict(S[0], f=i) for i in range(6)], range(6), rec, V) == []
