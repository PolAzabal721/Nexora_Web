"""(24 dic) lo que las fotos dicen que no está no se dibuja"""
import numpy as np
import comprobar as cp


class T:
    def __init__(s): s.L = []
    def log(s, x): s.L.append(x)


def _o(tipo, p=None, **k): c = dict(cx=0.0, cy=0.0, sx=0.6, sy=0.6, yaw=0.0, z0=1.9, z1=2.5); c.update(k.pop("caja", {})); return dict(tipo=tipo, nombre=tipo, caja=c, _p=p, **k)


def test_con_una_foto_hace_falta_mas_para_quitarlo():
    assert cp.no_esta(0.2, 3, 0.35) and not cp.no_esta(0.2, 1, 0.35) and cp.no_esta(0.05, 1, 0.35) and not cp.no_esta(None, 0, 0.35)


def test_se_quita_la_escalera_inventada_y_se_queda_lo_demas(monkeypatch):
    monkeypatch.setattr(cp, "nota", lambda cams, b, k, n=4: {"escalera": (0.0, 4, "a fireplace"), "radiador": (0.9, 4, "a window"), "alfombra": (None, 0, None)}[k])
    O = [_o("escalera"), _o("radiador"), _o("alfombra"), _o("sofa")]; assert cp.objetos(T(), O, []) == 1 and [o["tipo"] for o in O] == ["radiador", "alfombra", "sofa"]


def test_la_misma_lampara_dos_veces():
    a, b, c = _o("lampara_techo", detecciones=6, comprobado=0.99), _o("lampara_techo", detecciones=2, comprobado=0.73, caja=dict(cy=1.1)), _o("lampara_techo", detecciones=2, comprobado=0.9, caja=dict(cy=4.0)); r = cp.repetidas([a, b, c]); assert len(r) == 1 and r[0] is b


def test_un_foco_se_compara_con_focos():
    assert cp.clase(_o("lampara_techo", caja=dict(sx=0.1, sy=0.1))) == "foco" and cp.clase(_o("lampara_techo")) == "lampara_techo"


def test_trozos_de_moldura_por_toda_la_pared():
    e = dict(paredes=[dict(a=[0, 0], b=[3.4, 0]), dict(a=[3.4, 0], b=[3.4, 0.5])]); C = cp.cajas_de_moldura(e, 2.4); assert len(C) == 3 and all(abs(b["cy"]) < 1e-6 for b in C) and abs(C[0]["cx"] - 3.4 / 6) < 1e-6


class _Camara:
    """a 3 m de la pared, mirando de frente (x a la derecha, y hacia abajo, z hacia delante)"""
    w, h, fx, fy, cx, cy, d = 640, 480, 500.0, 500.0, 320.0, 240.0, dict(escala=1.0)
    R = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]); t = np.array([0.0, 1.0, 3.0])      # el origen, a 1 m por debajo de la cámara

    def __init__(s, tapa): s.D = np.full((240, 320), 3.1, np.float32); s.D[int(240 * tapa):] = 1.6

    def profundidad(s): return s.D

    def libre(s): pass


def test_un_radiador_detras_de_la_cama_se_mira_por_lo_que_asoma():
    b = dict(cx=0.0, cy=0.05, sx=1.2, sy=0.1, yaw=0.0, z0=0.1, z1=0.75); entero = cp.vistas([_Camara(1.0)], b); assert len(entero) == 1; r = entero[0][2]; mitad = (r[1] + r[3]) / 2 / 480
    v = cp.vistas([_Camara(mitad)], b); assert len(v) == 1 and v[0][2][3] < 480 * mitad + 12 and v[0][2][1] < r[1] + 12 and v[0][0] < entero[0][0]      # solo el trozo de arriba, y con menos nota que si se viera entero
    assert not cp.vistas([_Camara(r[1] / 480 + 0.02)], b)                       # si no asoma casi nada, no vale


def test_el_marco_que_pasaba_por_lamparita(monkeypatch):
    class T:
        def log(self, m): pass
    b = dict(cx=0, cy=0, sx=0.2, sy=0.2, yaw=0, z0=0.9, z1=1.2); O = [dict(id=1, tipo="lampara_pie", nombre="lámpara de mesa", caja=b), dict(id=2, tipo="lampara_pie", nombre="lámpara de pie", caja=b), dict(id=3, tipo="alfombra", nombre="alfombra", caja=b)]
    n = {1: (0.20, 4, "a picture frame standing on a shelf"), 2: (0.56, 4, "a plain wall"), 3: (0.0, 4, "a bare wooden floor")}; k = iter((1, 2)); monkeypatch.setattr(cp, "nota", lambda cams, c, q, n_=4: n[next(k)])
    assert cp.objetos(T(), O, None, solo=("lampara_pie",)) == 1 and [o["id"] for o in O] == [2, 3] and "comprobado" not in O[1]      # la alfombra se mira luego, con su medida buena


def test_la_moqueta_no_es_una_alfombra():
    for p, n, suelo, fuera in ((0.40, 1, "moqueta", True), (0.31, 3, "pieza", True), (0.34, 1, "pieza", False), (0.67, 4, "moqueta", False), (0.73, 4, "vinilo", False)): assert cp.no_esta(p, 9 if suelo == "moqueta" else n, cp.minimo("alfombra", n, suelo)) == fuera, (p, n, suelo)


def test_en_un_bano_la_cortina_tiene_que_verse_mejor():
    """(26 dic) unas toallas colgadas salían como dos cortinas grises hasta el suelo (0,51 en una foto)"""
    import comprobar
    assert comprobar.minimo("cortina", 1, None, True) == 0.65 and comprobar.minimo("cortina", 1) < 0.5 and comprobar.minimo("alfombra", 3) == 0.45
