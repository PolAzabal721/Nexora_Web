"""(29 dic) los huecos sueltos de una librería con cajones, en orden y de lado a lado"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
C = [[0.07, 0.5, 0.0, 0.37, "cajon"], [0.5, 1.0, 0.0, 0.37, "cajon"]]
G = [[0.24, 0.36, 0.65, 0.78], [0.36, 0.53, 0.64, 0.81], [0.53, 0.75, 0.64, 0.8], [0.75, 0.88, 0.63, 0.78], [0.19, 0.35, 0.44, 0.65], [0.35, 0.53, 0.44, 0.61], [0.37, 0.53, 0.85, 1.0], [0.75, 0.85, 0.44, 0.63], [0.2, 0.37, 0.85, 1.0], [0.53, 0.94, 0.78, 1.0], [0.53, 0.75, 0.43, 0.64]]
P = [dict(zip(("u0", "u1", "v0", "v1", "tipo"), c)) for c in C] + [dict(zip(("u0", "u1", "v0", "v1"), g), tipo="hueco") for g in G]


def test_sin_agujeros_macizos():
    import frentes
    R = frentes.libreria_con_cajones(P, 1.84, 1.79); H = [p for p in R if p["tipo"] == "hueco"]; assert R[:2] == P[:2] and abs(sum((p["u1"] - p["u0"]) * (p["v1"] - p["v0"]) for p in H) - 0.93 * 0.63) < 0.02


def test_una_puerta_en_medio_se_respeta():
    import frentes
    Q = P + [dict(u0=0.0, u1=0.07, v0=0.5, v1=0.9, tipo="puerta")]; assert frentes.libreria_con_cajones(Q, 1.84, 1.79) is Q
