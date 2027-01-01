"""(1 ene) el borde de una tapa redondeada tiene los mismos puntos por fuera que metido hacia dentro: si no, Blender se cierra y la casa se queda sin dibujos (47333005)"""
import math, os

AQ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); G = dict(math=math); exec(open(os.path.join(AQ, "modelos_tapas.py"), encoding="utf8").read(), G)


def test_mismos_puntos():
    for k in range(13, 400):
        for a, b in ((0.32, 0.153), (0.6, 0.4), (1.1, 0.5)):
            o = dict(tapa_forma="redondeada", esquina_r=k / 1000); n = len(G["contorno_tapa"](o, a, b))
            for d in (0.0018, 0.004, 0.006, 0.0108): assert len(G["contorno_tapa"](o, a, b, d)) == n, (k, a, b, d)


if __name__ == "__main__": test_mismos_puntos(); print("bien")
