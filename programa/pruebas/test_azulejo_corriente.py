"""(1 ene) un baño de azulejo al que no se le ven las juntas lleva azulejo igualmente, con el color de su pared; un baño pintado o una cocina, no"""
import os, sys, tempfile, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import azulejo_fotos as af

D = tempfile.mkdtemp(); t = types.SimpleNamespace(log=lambda s: None, ruta=lambda *a: os.path.join(D, *a))


def casa(lado=2.4, tipo="inodoro", **k):
    P = [(0, 0), (lado, 0), (lado, lado), (0, lado)]; return dict(medidas=dict(alto=2.5), objetos=[dict(tipo=tipo, caja=dict(cx=0.4, cy=0.4))], paredes=[dict(nombre=f"p{i}", a=list(P[i]), b=list(P[(i + 1) % 4]), color_liso=[206, 200, 190], **k) for i in range(4)])


def test_con_su_color_y_su_medida():
    e = casa(); assert af.corriente(t, e, [], [.95, .9, .9, 0], (0.21, 0.25, 0.5)) == 4
    q = e["paredes"][0]["alicatado"]; assert q["color"] == [206, 200, 190] and q["pieza"] == [0.21, 0.25] and abs(q["alto"] - 0.5) < 1e-6 and q["medida"] and max(q["junta"]) < 180 and os.path.exists(t.ruta("texturas", q["img"]))
    e = casa(); af.corriente(t, e, [], [.95, .9, .9], False); q = e["paredes"][0]["alicatado"]; assert q["pieza"] == [0.20, 0.30] and not q["medida"]


def test_donde_no_toca():
    assert af.corriente(t, casa(), [], [.3, .2, .1], False) == 0 and af.corriente(t, casa(tipo="mesa"), [], [1, 1, 1], False) == 0
    e = casa(); e["paredes"][2]["alicatado"] = dict(img="x"); assert af.corriente(t, e, [], [1, 1, 1], False) == 0
    e = casa(); e["paredes"][1]["papel"] = "x"; assert af.corriente(t, e, [], [1, 1, 1], False) == 3


def test_en_un_bano_grande_solo_junto_a_los_sanitarios():
    e = casa(4.0); assert af.corriente(t, e, [], [1, 1, 1], False) == 2 and not e["paredes"][1].get("alicatado")


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("bien")
