"""El armario de correderas con espejo: cada hoja donde se ve, con su perfil del color que tiene."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import frentes


def _armario(c=(120, 120, 124), W=1.86, H=2.4):
    h, w = int(H * 200), int(W * 200); I = np.random.default_rng(2).integers(120, 240, (h, w, 3)).astype(np.uint8)
    for u in (0.06, 0.56, 0.985): x = int(u * w); I[:, max(0, x - 6):x + 7] = c
    return I, W, H


def test_las_hojas_van_donde_se_ven_y_con_su_perfil():
    I, W, H = _armario(); P, u0, u1 = frentes.hojas_de_espejo(I, [(0.573, 0.998, 0.05, 0.945), (0.053, 0.573, 0.04, 0.954)], W, H)
    assert len(P) == 2 and abs(u0 - 0.053) < 1e-6 and abs(P[0]["u1"] - (0.573 - 0.053) / (0.998 - 0.053)) < 1e-6 and P[1]["u1"] == 1.0 and P[0]["perfil"]["que"] == "aluminio"
    assert frentes.hojas_de_espejo(_armario((22, 22, 24))[0], [(0.053, 0.573, 0.04, 0.954), (0.573, 0.998, 0.05, 0.945)], W, H)[0][0]["perfil"]["que"] == "negro"


def test_si_las_hojas_no_cuadran_se_reparte_como_antes():
    I, W, H = _armario(); assert frentes.hojas_de_espejo(I, [(0.05, 0.25, 0.05, 0.95), (0.30, 0.99, 0.05, 0.95)], W, H) is None and frentes.hojas_de_espejo(I, [(0.30, 0.62, 0.05, 0.95), (0.62, 0.95, 0.05, 0.95)], W, H) is None


def test_un_espejo_de_chimenea_no_se_lleva_media_casa():
    import espejos_grandes as eg
    assert not eg.es_grande(0.40, 0.56) and not eg.es_grande(0.90, 0.60) and eg.es_grande(1.90, 1.57) and eg.es_grande(0.55, 1.50)
