import sys, os, math, copy; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sofas_esquina as se


class T:
    def log(self, *a): pass


def _s(cx, cy, sx, sy, yaw, r=1, i=1): return dict(tipo="sofa", id=i, nombre=f"sofá {i}", color=[135, 130, 119], sofa_estilo="recto", respaldo=r, sofa=dict(plazas=2), caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=yaw, z0=0.0, z1=0.84))


def _L():      # uno contra la pared de arriba (+y), el otro contra la de la derecha (+x)
    return _s(0.0, 2.0, 2.2, 0.9, 0.0), _s(1.0, 0.7, 1.6, 0.9, -math.pi / 2, i=2)


def test_se_unen_en_el_rincon():
    p, q = _L(); assert se.poner(T(), [p, q], [], None, lambda a, b: .64) == 1
    assert p["esquina"] == 1 and q["sin_brazo"] == -1 and abs(p["caja"]["cx"] + p["caja"]["sx"] / 2 - 1.45) < 0.01 and abs(q["caja"]["cy"] + q["caja"]["sx"] / 2 - 1.55) < 0.01      # el frente de p está en 1.55


def test_dos_sofas_sueltos_no():
    p, q = _L(); assert se.poner(T(), [p, q], [], None, lambda a, b: .07) == 0 and "esquina" not in p
    p, q = _L(); q["color"] = [180, 40, 40]; assert not se.en_angulo(p, q)
    p, q = _L(); q["respaldo"] = -1; assert not se.en_angulo(p, q)      # el respaldo, hacia dentro
    p, q = _L(); q["caja"]["cy"] -= 1.5; q["caja"]["cx"] += 1.2; assert not se.en_angulo(p, q)
