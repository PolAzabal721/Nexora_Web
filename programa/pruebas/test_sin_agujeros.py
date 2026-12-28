"""(26 dic) un trozo del frente sin hoja, entre las demás, no se queda como un agujero negro"""
import os, sys, copy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import frentes

ca = lambda u0, u1, v0, v1, ti=((.5, .5, True, .06),), tipo="cajon": dict(u0=u0, u1=u1, v0=v0, v1=v1, tipo=tipo, color=[93, 96, 103], visto=1.0, madera=False, tiradores=[list(k) for k in ti])
libre = lambda P, W, H: [r for r in frentes._sin_cubrir(P, W, H) if (r[1] - r[0]) * W > .1 and (r[3] - r[2]) * H > .08]


def test_el_cajon_que_faltaba_como_su_pareja():
    """la cómoda de 44796579: dos cajones anchos y, encima, uno pequeño a la izquierda; faltaba el de la derecha"""
    P = [ca(.107, .907, .285, .536), ca(.107, .907, 0, .285), ca(.11, .492, .536, .781, ((.40, .127, True, .058),)), dict(u0=0, u1=1, v0=.781, v1=1, tipo="hueco", lleno=True, color=[97, 99, 90])]
    Q, n = frentes.sin_agujeros(copy.deepcopy(P), 1.348, 1.19); N = [q for q in Q if q.get("tapado")]; m = [q for q in N if q["u0"] > .45 and q["v0"] > .5]
    assert n >= 1 and len(m) == 1 and m[0]["tipo"] == "cajon" and abs(m[0]["u1"] - .907) < .02 and abs(m[0]["tiradores"][0][0] - .60) < .01 and not [r for r in libre(Q, 1.348, 1.19) if r[0] > .1 and r[1] < .91]


def test_media_puerta_llega_abajo_como_la_de_al_lado():
    """el armario: la hoja izquierda va de .147 a .933 con un cajón debajo; la derecha se quedaba en .519"""
    P = [ca(.14, .528, 0, .147), ca(.14, .527, .147, .933, ((.9, .45, False, .062),), "puerta"), ca(.527, .85, .519, .928, ((.1, .10, False, .062),), "puerta")]; z = .519 + .10 * (.928 - .519)
    Q, n = frentes.sin_agujeros(copy.deepcopy(P), 1.16, 2.0); d = [q for q in Q if q["u0"] > .5]; pu = [q for q in d if q["tipo"] == "puerta"]; cj = [q for q in d if q["tipo"] == "cajon"]
    assert len(pu) == 1 and abs(pu[0]["v0"] - .147) < .01 and abs(pu[0]["v0"] + pu[0]["tiradores"][0][1] * (pu[0]["v1"] - pu[0]["v0"]) - z) < .01 and len(cj) == 1 and not libre(Q, 1.16, 2.0)      # el tirador sigue a su altura


def test_no_toca_lo_que_esta_bien_ni_tapa_un_hueco_de_verdad():
    P = [ca(0, .5, 0, 1, tipo="puerta"), ca(.5, 1, 0, 1, tipo="puerta")]; assert frentes.sin_agujeros(P, 1.0, 2.0) == (P, 0)
    P = [ca(0, .5, 0, 1, tipo="puerta"), ca(.5, 1, 0, .6, tipo="puerta")]; r = np.random.default_rng(0); im = np.full((200, 100, 3), 95, np.uint8); im[:80, 50:] = r.integers(0, 90, (80, 50, 3)); Q, n = frentes.sin_agujeros(copy.deepcopy(P), 1.0, 2.0, im); assert n == 1 and Q[-1]["tipo"] == "hueco" and Q[-1]["lleno"]
    assert frentes.sin_agujeros(copy.deepcopy(P), 1.0, 2.0, None, [(.5, 1, .6, 1)])[1] == 0      # ahí hay un horno


def test_donde_cae_el_aparato():
    o = dict(tipo="mueble_bajo", caja=dict(cx=0, cy=0, sx=2.0, sy=.6, yaw=0.0, z0=0, z1=.9)); q = dict(tipo="electrodomestico", caja=dict(cx=.7, cy=-.02, sx=.6, sy=.6, yaw=0.0, z0=0, z1=.85))
    assert np.allclose(frentes.aparatos_en(o, [o, q], "y0", 2.0, .9)[0], (.7, 1.0, 0, .944), atol=.01) and np.allclose(frentes.aparatos_en(o, [o, q], "y1", 2.0, .9)[0][:2], (0, .3), atol=.01)
    q["caja"]["cy"] = 1.5; assert frentes.aparatos_en(o, [o, q], "y0", 2.0, .9) == []


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
