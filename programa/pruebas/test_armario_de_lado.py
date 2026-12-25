"""(25 dic) Un armario sigue de puerta en puerta hacia los lados, saltando la hoja de espejo; y una cómoda lisa saca sus cajones de los tiradores."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import frentes

BL, MA = (92.0, 0.0, 6.0), (48.0, 14.0, 30.0)


def test_salta_el_espejo_y_se_para_en_lo_de_otro_color():
    P = [(1.02, 1.55, BL), (1.90, 2.44, BL), (2.50, 3.10, MA)]; a, b, E = frentes.seguir_de_lado(P, 1.0, 1.58, lambda p, q: True); assert (a, round(b, 2)) == (1.0, 2.44) and E == [(1.58, 1.90)]
    a, b, E = frentes.seguir_de_lado(P, 1.0, 1.58, lambda p, q: False); assert (a, b, E) == (1.0, 1.58, [])      # si lo de en medio no es un espejo, son dos muebles


def test_pegadas_hacia_los_dos_lados():
    P = [(0.40, 0.98, BL), (1.02, 1.55, BL), (1.60, 2.15, BL)]; a, b, E = frentes.seguir_de_lado(P, 1.0, 1.58, lambda p, q: False); assert a == 0.40 and b == 2.15 and not E
    assert frentes.seguir_de_lado([(1.02, 1.55, BL)], 1.0, 1.58, lambda p, q: True)[:2] == (1.0, 1.58)


def test_las_hojas_en_su_sitio():
    pu = lambda a, b, v1=1.0: dict(u0=a, u1=b, v0=0.03, v1=v1, tipo="puerta", color=[230, 228, 222]); P = frentes.con_espejos([pu(0.0, 0.41), pu(0.60, 1.0, 0.6)], [(0.58, 0.85)], 1.47)
    assert [p["tipo"] for p in P] == ["puerta", "espejo", "puerta"] and abs(P[1]["u0"] - 0.58 / 1.47) < 1e-6 and P[0]["u1"] <= P[1]["u0"] + 1e-6 and P[2]["v1"] == 1.0


def comoda(n=4, W=0.74, H=0.76, px=400):
    im = np.full((int(H * px), int(W * px), 3), (232, 230, 224), np.uint8)
    for i in range(n): y = int((i + 0.5) / n * H * px); x = int(W * px / 2); im[y - 4:y + 4, x - 32:x + 32] = (70, 70, 74)
    return im


def test_cuatro_tiradores_son_cuatro_cajones():
    im = comoda(); T = [dict(u=0.37, v=0.76 * (1 - (i + 0.5) / 4), an=0.16, al=0.03, voto=0.5) for i in range(4)]; P, TI = frentes.por_tiradores(im, T, 0.74, 0.76); assert P and [p["tipo"] for p in P] == ["cajon"] * 4 and abs(P[0]["v1"] - 1) < 1e-6 and len(TI) == 4
    P, _ = frentes.por_tiradores(np.full((300, 296, 3), 230, np.uint8), [], 0.74, 0.76); assert P is None                      # sin tiradores no se inventa nada


def test_dos_de_pie_en_medio_son_dos_puertas():
    T = [dict(u=u, v=0.45, an=0.02, al=0.14, voto=0.5) for u in (0.44, 0.54)]; P, _ = frentes.por_tiradores(np.full((300, 392, 3), 230, np.uint8), T, 0.98, 0.76); assert P and [p["tipo"] for p in P] == ["puerta", "puerta"]


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("bien", k)
