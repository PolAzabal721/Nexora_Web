import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import tapas


def test_colores_que_no_son_de_una_tapa():
    for c in ([209, 229, 74], [30, 160, 170], [220, 60, 130]): assert tapas.chillon(c), c
    for c in ([108, 65, 45], [190, 140, 80], [235, 200, 60], [38, 25, 17], [226, 224, 220], [90, 90, 92]): assert not tapas.chillon(c), c      # maderas, blancos, grises y negros
