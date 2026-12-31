"""(31 dic) tres cosas o más en fila, a la misma altura y a un palmo de la pared: ahí hay un estante"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import estantes_deducidos as ed


def _q(x, y, zb, tipo="bote", al=0.2, veces=5): return dict(tipo=tipo, X=[x, y, zb + al / 2], an=0.08, al=al, veces=veces)


def _esc(*O, **w): return dict(objetos=list(O), encimeras=[], paredes=[dict(nombre="n", a=[0, 0], b=[-0.0, 3.0], **w)])      # hacia dentro: +x


FILA = [_q(0.1, y, z) for y, z in ((1.0, 1.20), (1.2, 1.22), (1.5, 1.21))]


def test_sale_el_estante():
    R = ed.deducir(_esc(), FILA); assert len(R) == 1
    r = R[0]; assert abs(r["z"] - 1.21) < 0.02 and 0.9 < r["u0"] < 1.0 and 1.5 < r["u1"] < 1.62 and 0.12 <= r["fondo"] <= 0.32


def test_dos_no_bastan_ni_lo_que_cuelga_ni_lo_desparejo():
    assert not ed.deducir(_esc(), FILA[:2]) and not ed.deducir(_esc(), [dict(q, tipo="marco") for q in FILA])
    assert not ed.deducir(_esc(), [_q(0.1, 1.0, 1.0), _q(0.1, 1.2, 1.2), _q(0.1, 1.4, 1.4)])


def test_dentro_de_un_mueble_o_sobre_la_chimenea_no():
    v = dict(id=1, tipo="armario", caja=dict(cx=0.2, cy=1.2, sx=0.4, sy=1.2, yaw=0.0, z0=0.0, z1=1.9)); assert not ed.deducir(_esc(v), FILA)
    assert not ed.deducir(_esc(chimeneas=[dict(u0=0.9, u1=1.8)]), FILA)


def test_lo_apilado_no_es_otro_estante():
    assert len(ed.deducir(_esc(), FILA + [_q(0.1, y, 1.36) for y in (1.0, 1.2, 1.5)])) == 1


def test_la_balda_que_ya_esta_sube_a_sus_cosas():
    class T:
        def log(s, m): pass
    b = dict(id=1, nombre="balda 1", tipo="estanteria", balda=True, desde_fotos=True, caja=dict(cx=0.12, cy=1.25, sx=1.0, sy=0.24, yaw=1.5708, z0=1.04, z1=1.08)); e = _esc(b); assert ed.poner(T(), e, [], FILA) == 1 and len(e["objetos"]) == 1 and abs(b["caja"]["z1"] - 1.21) < 0.02 and abs(b["caja"]["z1"] - b["caja"]["z0"] - 0.04) < 0.002
    assert ed.poner(T(), e, [], FILA) == 0                                    # ya está en su sitio
