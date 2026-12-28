"""(26 dic) Dos hornos uno al lado del otro debajo de un armario hondo: son una columna del suelo al techo, y la encimera acaba donde empieza. Y el copete de la encimera."""
import os, sys, types, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cocina


class T:
    def log(s, *a): pass


def cocina_de_prueba(yaw=0.0):
    """la de 42444751, con la pared a lo largo de x (o girada): base de 1,68 y dos hornos medidos a distinta altura"""
    c, s = math.cos(yaw), math.sin(yaw); g = lambda q: dict(q, cx=c * q["cx"] - s * q["cy"], cy=s * q["cx"] + c * q["cy"], yaw=q["yaw"] + yaw)
    O = [dict(id=20, tipo="mueble_bajo", nombre="base", color=[200] * 3, caja=dict(cx=1.12, cy=0.30, sx=1.68, sy=0.60, yaw=0.0, z0=0.0, z1=0.85)), dict(id=25, tipo="armario", nombre="de arriba", color=[200] * 3, caja=dict(cx=0.97, cy=0.31, sx=1.21, sy=0.61, yaw=0.0, z0=1.44, z1=2.11)),
         dict(id=23, tipo="electrodomestico", nombre="h1", color=[246] * 3, caja=dict(cx=0.65, cy=0.32, sx=0.60, sy=0.63, yaw=0.0, z0=0.98, z1=1.92)), dict(id=27, tipo="electrodomestico", nombre="h2", color=[83] * 3, caja=dict(cx=1.29, cy=0.32, sx=0.59, sy=0.62, yaw=0.0, z0=0.66, z1=1.58))]
    for o in O: o["caja"] = g(o["caja"])
    return O, [types.SimpleNamespace(C=np.array([c * 1.0 - s * 2.5, s * 1.0 + c * 2.5, 1.5]))]


def test_dos_hornos_en_su_columna():
    for y in (0.0, 1.57):
        O, C = cocina_de_prueba(y); assert cocina.columna_de_hornos(T(), O, C) == 1; q = {o["id"]: o for o in O}; b = q[25]["caja"]; assert b["z0"] == 0.0 and 1.15 < b["sx"] < 1.35
        a, d = q[23]["caja"], q[27]["caja"]; assert a["z0"] == d["z0"] and a["z1"] == d["z1"] and 0.6 < a["z0"] < 0.7 and abs(a["z1"] - 1.47) < 0.04 and q[23]["empotrado"]      # a la misma altura, y sin meterse en el armario de arriba
        ej = np.array([math.cos(y), math.sin(y)]); base = q[20]["caja"]; assert abs(base["sx"] - 0.40) < 0.12 and (np.array([base["cx"], base["cy"]]) @ ej) > (np.array([b["cx"], b["cy"]]) @ ej) + 0.6      # lo que queda de base, fuera de la columna
        n = np.array([-math.sin(y), math.cos(y)]); fr = lambda z: np.array([z["cx"], z["cy"]]) @ n + z["sy"] / 2; assert 0.005 < fr(a) - fr(b) < 0.02                                   # asoman un centímetro


def test_un_armario_de_colgar_no_es_una_columna():
    O, C = cocina_de_prueba(); O[1]["caja"].update(sy=0.35, cy=0.18); assert cocina.columna_de_hornos(T(), O, C) == 0 and O[0]["caja"]["sx"] == 1.68


def test_el_frente_sin_nada_detras_de_los_hornos():
    O, C = cocina_de_prueba(); cocina.columna_de_hornos(T(), O, C); c = O[1]; c["paneles"] = [dict(u0=0.0, u1=1.0, v0=0.0, v1=1.0, tipo="puerta", color=[220] * 3, tiradores=[(0.5, 0.5, True, 0.16)])]; cocina.limpiar_columnas(O); H = c["caja"]["z1"]; a, b = c["hornos"][0][2] / H, c["hornos"][0][3] / H
    assert len(c["paneles"]) >= 2 and all(p["v1"] <= a or p["v0"] >= b for p in c["paneles"]) and not any(p["tiradores"] for p in c["paneles"] if p.get("tiradores")); c["paneles"] = []; cocina.limpiar_columnas(O); assert len(c["paneles"]) == 4


def test_copete():
    r = np.random.default_rng(0); im = np.full((190, 700, 3), (205, 202, 190), np.uint8); im[190 - 36:] = (22, 22, 20); im[60:, 100:160] = (180, 40, 40); im = np.clip(im + r.normal(0, 3, im.shape), 0, 255).astype(np.uint8); v = np.ones((190, 700), bool); q = cocina.copete(im, v, [41, 38, 31]); assert q and abs(q[0] - 0.12) < 0.015      # diez centímetros más los dos de abajo
    assert cocina.copete(im, v, [200, 190, 170]) is None and cocina.copete(np.full((190, 700, 3), 200, np.uint8), v, [200, 198, 190]) is None      # si no es del color de la tapa, o no cambia, no hay


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
