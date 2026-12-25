"""La segunda opinión: un aparato blanco que el primero llama lavadora y el segundo detector ve nevera en casi todas las fotos; y el inodoro que no salió, a la pared que tiene detrás."""
import os, sys, math
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import menudo, segunda_opinion as so


class T:
    def __init__(s): s.r = []
    def log(s, m): s.r.append(m)


def _con(votos, m):
    a = menudo.que_ve; menudo.que_ve = lambda cams, D, caja, minimo=0.35: (votos, m); return a


def _ap(estilo, z1=0.88): return dict(id=1, tipo="electrodomestico", nombre="electrodoméstico 1", estilo=estilo, caja=dict(cx=0, cy=0, sx=0.6, sy=0.6, yaw=0.0, z0=0.0, z1=z1))


def test_la_nevera_baja_deja_de_ser_lavadora():
    a = _con({"Refrigerator": 4.0, "Washing Machine/Drying Machine": 0.4}, 10)
    try: o = _ap("lavadora"); assert so.aparatos(T(), [o], [], D={1: []}) == 1 and o["estilo"] == "nevera"
    finally: menudo.que_ve = a


def test_con_pocas_fotos_o_en_duda_no_se_toca():
    for v, m in (({"Refrigerator": 1.5}, 2), ({"Refrigerator": 2.0, "Washing Machine/Drying Machine": 1.6}, 10), ({"Refrigerator": 0.8}, 10)):
        a = _con(v, m)
        try: o = _ap("lavadora"); assert so.aparatos(T(), [o], [], D={1: []}) == 0 and o["estilo"] == "lavadora"
        finally: menudo.que_ve = a


def test_un_horno_negro_bajo_encimera_no_pasa_a_nevera():
    a = _con({"Refrigerator": 4.0}, 10)
    try: o = _ap("horno"); assert so.aparatos(T(), [o], [], D={1: []}) == 0
    finally: menudo.que_ve = a


def _esc(objs): return dict(objetos=objs, paredes=[dict(nombre="pared_n", a=[0.0, 3.0], b=[4.0, 3.0]), dict(nombre="pared_e", a=[4.0, 3.0], b=[4.0, 0.0]), dict(nombre="pared_s", a=[4.0, 0.0], b=[0.0, 0.0]), dict(nombre="pared_o", a=[0.0, 0.0], b=[0.0, 3.0])])


def test_el_inodoro_que_falta_va_a_su_pared_y_quita_lo_que_era_el():
    a = menudo.agrupar; menudo.agrupar = lambda cams, D, clases=None, familias=None: [dict(X=np.array([1.5, 2.6, 0.45]), an=0.4, al=0.7, votos={"Toilet": 5}, tipo="Toilet", veces=6, vistas=8, voto=0.8, L=[])]
    try:
        E = _esc([dict(id=3, tipo="silla", nombre="silla 1", caja=dict(cx=1.52, cy=2.6, sx=0.45, sy=0.5, yaw=0.0, z0=0.0, z1=0.8))]); assert so.inodoros(T(), E, [], D={1: []}) == 1
        q = [o for o in E["objetos"] if o["tipo"] == "inodoro"]; assert len(q) == 1 and len(E["objetos"]) == 1 and abs(q[0]["caja"]["cx"] - 1.5) < 0.02 and 2.6 < q[0]["caja"]["cy"] < 2.7
        assert so.inodoros(T(), E, [], D={1: []}) == 0                          # la segunda vez ya está
    finally: menudo.agrupar = a


def test_se_quita_la_silla_que_nadie_ve_y_se_queda_la_dudosa():
    S = lambda i, tipo="silla", **k: dict(id=i, tipo=tipo, nombre=f"{tipo} {i}", caja=dict(cx=i, cy=0, sx=0.5, sy=0.5, yaw=0.0, z0=0.0, z1=0.9), **k); T_ = {1: ({"Desk": 2.0, "Chair": 0.4}, 10), 2: ({"Chair": 2.6}, 10), 3: ({"Desk": 1.0}, 3), 4: ({"Cabinet/shelf": 0.9}, 9), 5: ({"Cabinet/shelf": 0.9}, 9)}
    a = menudo.que_ve; menudo.que_ve = lambda cams, D, caja, minimo=0.35, entero=0.7: T_[caja["cx"]]
    try: assert [o["id"] for o in so.inventados(T(), [S(1), S(2), S(3), S(4, "armario"), S(5, "armario", bajo_encimera=True)], [], D={1: []})] == [1, 4]
    finally: menudo.que_ve = a


def test_un_aparato_blanco_a_la_sombra_no_es_de_acero():
    N = {1: dict(blanco=0.73, acero=0.02, negro=0.09, color=0.16), 2: dict(blanco=0.02, acero=0.84, negro=0.07, color=0.07), 3: dict(blanco=0.40, acero=0.30, negro=0.21, color=0.09)}; O = [dict(id=i, tipo="electrodomestico", nombre=f"a{i}", color=[150, 146, 140]) for i in (1, 2, 3)]
    assert so.acabados(T(), O, [], None, notas=lambda o: N[o["id"]]) == 1 and min(O[0]["color"]) > 230 and O[1]["color"] == O[2]["color"] == [150, 146, 140] and O[1]["acabado"] == "acero"


def test_la_tele_de_la_mesilla_que_es_un_altavoz():
    te = lambda i, sx, z0, z1: dict(id=i, tipo="tele", nombre=f"tele {i}", color=[68, 70, 64], caja=dict(cx=1.0, cy=2.7, sx=sx, sy=0.08, yaw=0.0, z0=z0, z1=z1))
    E = dict(_esc([dict(id=5, tipo="mueble_bajo", nombre="mesilla", frente="y0", caja=dict(cx=1.0, cy=2.75, sx=0.5, sy=0.4, yaw=0.0, z0=0.0, z1=0.65)), te(1, 1.1, 0.9, 1.5), te(2, 0.32, 0.65, 0.87), te(3, 0.50, 0.65, 0.95)]), medidas=dict(caja=dict(x0=0, x1=4, y0=0, y1=3), alto=2.5))
    F = so.altavoces(T(), E, [], None, notas=lambda o: dict(tele=0.05, altavoz=0.93, otro=0.02) if o["id"] == 2 else dict(tele=0.87, altavoz=0.07, otro=0.06))
    assert [o["id"] for o in F] == [2] and [o["id"] for o in E["objetos"]] == [5, 1, 3]
    class C: C = np.array([1.2, 0.5, 1.6])
    E["cosas"] = [dict(tipo="altavoz", x=1.02, y=2.7, z=0.65), dict(tipo="taza", x=1.02, y=2.6, z=0.65)]; assert so.poner_altavoces(T(), E, [C()], F) == 1
    a = [q for q in E["cosas"] if q["tipo"] == "altavoz"]; assert len(a) == 1 and len(E["cosas"]) == 2 and a[0]["de"] == 5 and abs(a[0]["z"] - 0.65) < 1e-6 and abs(math.cos(a[0]["yaw"]) - 1) < 1e-6      # de cara a la habitación


def test_lavadora_blanca_a_la_sombra_y_de_carga_por_arriba():
    o = dict(id=1, tipo="electrodomestico", nombre="lavadora", estilo="lavadora", color=[156, 157, 156], caja=dict(cx=0, cy=0, sx=.6, sy=.42, yaw=0, z0=0, z1=.86)); assert so.acabados(T(), [o], [], None, notas=lambda o: dict(blanco=0.44, acero=0.04, negro=0.19, color=0.32)) == 1 and min(o["color"]) > 230
    o2 = dict(o, color=[156, 157, 156]); assert so.acabados(T(), [o2], [], None, notas=lambda o: dict(blanco=0.44, acero=0.40, negro=0.1, color=0.06)) == 0 and o2["color"] == [156, 157, 156]
    assert so.carga(T(), [o], [], None, notas=lambda o: dict(superior=0.7, frontal=0.2, otra=0.1)) == 1 and o["carga"] == "superior"
    o3 = dict(o, caja=dict(o["caja"], sy=.58)); o3.pop("carga"); assert so.carga(T(), [o3], [], None, notas=lambda o: dict(superior=0.9, frontal=0.0, otra=0.1)) == 0      # de 60 de ancho: son todas de ojo de buey
