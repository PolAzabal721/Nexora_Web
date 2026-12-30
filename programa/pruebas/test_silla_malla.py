import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sillas


class T: log = staticmethod(lambda *a: None)


def test_solo_las_de_malla():
    S = [dict(tipo="silla", estilo="oficina", color=[97, 88, 71], n=.78), dict(tipo="silla", estilo="oficina", color=[82, 71, 56], n=.15), dict(tipo="silla", estilo="madera", color=[1, 2, 3], n=.9)]; assert sillas.de_malla(T, S, None, None, lambda o: o["n"]) == 1; assert S[0]["respaldo_red"] and S[0]["color"] == [34, 34, 36] and not S[1]["respaldo_red"] and S[1]["color"] == [82, 71, 56] and "respaldo_red" not in S[2]
