import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
import frentes


def caoba(sigue=True):
    r = np.random.default_rng(0); I = np.full((280, 170, 3), (226, 214, 196), float); I[:, 16:154] = (104, 58, 38)      # la pared y el mueble, de 16 a 154
    if not sigue: I[:, 16:20] = I[:, 128:132] = (20, 18, 18); I[:, 132:154] = (60, 74, 92)      # con su raya en medio: al lado hay otra cosa
    I[:, 136:142] *= 0.6 if sigue else 1.0; return np.clip(I + r.normal(0, 3, I.shape), 0, 255).astype(np.uint8)      # una columna torneada, más oscura


def test_las_columnas_son_del_mueble():
    u0, u1 = frentes.hasta_el_canto(caoba(), 0.20, 0.76, 0.45); assert abs(u0 - 16 / 170) < 0.03 and abs(u1 - 154 / 170) < 0.03
    assert frentes.hasta_el_canto(caoba(False), 0.20, 0.75, 0.45)[1] < 0.79      # al otro lado de la raya hay otra cosa
    B = np.full((280, 170, 3), 232, np.uint8); assert frentes.hasta_el_canto(B, 0.2, 0.76, 0.45) == (0.2, 0.76)      # blanco sobre blanco: no se toca
