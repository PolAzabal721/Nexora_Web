import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image
import alfombras


def test_el_parquet_iluminado(tmp_path=None):
    import tempfile
    d = tempfile.mkdtemp(); Image.new("RGB", (40, 40)).save(d + "/a.jpg")
    class T:
        def log(self, *a): pass
        def ruta(self, *a): return os.path.join(d, a[-1])
    o = dict(tipo="alfombra", caja=dict(z1=.01), texturas=dict(arriba="a.jpg")); assert alfombras.es_parquet(T(), o, lambda i: dict(parquet=.86)) == .86 and alfombras.es_parquet(T(), dict(o, texturas={})) == 0.0
