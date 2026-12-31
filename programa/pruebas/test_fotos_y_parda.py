import sys, os; P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [P, os.path.join(P, "banco")]
from types import SimpleNamespace as S
import mesas


def test_parda(): assert mesas.parda([123, 101, 77]) and not mesas.parda([228, 199, 164]) and not mesas.parda([103, 100, 92]) and not mesas.parda([120, 112, 93])


def test_las_mismas_fotos():
    import dibujar
    C = [S(nombre=f"v00/v00_{i:04d}.jpg") for i in range(20)]; R = {"1": ["v00/v00_0007.jpg", "v00/v00_0003.jpg", "v00/v00_0011.jpg"]}; assert dibujar.las_de_siempre("1", C, R) == [3, 7, 11] and dibujar.las_de_siempre("2", C, R) is None
