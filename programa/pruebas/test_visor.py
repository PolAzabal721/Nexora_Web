# Prueba sintética de etapa_visor (punto 5 del plan de noche): con un trabajo inventado (fotos, luz e ids hechos con numpy,
# sin datos de Apple) se genera la carpeta visor y abrir_aqui.html, que tiene que llevar piso.json y las imágenes dentro.
# Se lanza desde la carpeta programa:  python -m pytest -q pruebas
import os, sys, json, re, base64, io
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

import etapa_visor as ev   # noqa: E402

W = 64          # ancho del render de cada punto (equirectangular 2:1)
N_PUNTOS = 2


class TV:
    """trabajo falso para el visor: escena.json en memoria y la carpeta resultado en tmp"""
    def __init__(self, carpeta, esc):
        self.dir = str(carpeta); self.esc = esc; self.mensajes = []

    def leer(self, nombre):
        assert nombre == "escena.json"; return self.esc

    def ruta(self, *p): return os.path.join(self.dir, *p)

    def mensaje(self, m): self.mensajes.append(m)


def preparar(tmp_path):
    rng = np.random.default_rng(3)
    R = tmp_path / "resultado"; R.mkdir()
    esc = dict(medidas=dict(caja=dict(x0=0.0, x1=4.0, y0=0.0, y1=3.0), alto=2.6), render=dict(ancho=W),
               puntos=[dict(pos=[1.0 + i, 1.5, 1.6]) for i in range(N_PUNTOS)])
    for i in range(N_PUNTOS):
        foto = rng.integers(0, 255, (W // 2, W, 3), dtype=np.uint8)
        Image.fromarray(foto).save(R / f"p{i}_{W}.jpg")
        h2, w2 = W // 4, W // 2                       # la luz va a mitad de resolución que los ids
        luz = np.full((h2, w2, 3), 180, np.uint8); luz[:, : w2 // 2] = 90
        Image.fromarray(luz).save(R / f"luz{i}.png")
        ids = np.zeros((h2 * 2, w2 * 2, 3), np.uint8)   # franjas: techo (verde), paredes (azul, amarillo), suelo (rojo)
        ids[: h2 // 2] = (0, 255, 0)
        ids[h2 // 2: h2, : w2] = (0, 0, 255)
        ids[h2 // 2: h2, w2:] = (255, 255, 0)
        ids[h2 + 4:] = (255, 0, 0)
        Image.fromarray(ids).save(R / f"id{i}.png")
    return TV(tmp_path, esc)


def leer_abrir_aqui(out):
    html = open(os.path.join(out, "abrir_aqui.html"), encoding="utf8").read()
    m = re.search(r"<script>window\.PISO=(.*?);window\.DATOS_URI=(.*?);</script>", html, re.S)
    assert m, "abrir_aqui.html no lleva window.PISO / window.DATOS_URI"
    return html, json.loads(m.group(1)), json.loads(m.group(2))


def test_visor_genera_abrir_aqui_con_todo_dentro(tmp_path, monkeypatch):
    monkeypatch.setitem(ev.CFG, "visor_local", True)
    t = preparar(tmp_path)
    ev.ejecutar(t)
    out = os.path.join(t.dir, "resultado", "visor")
    assert t.mensajes == ["Visor 360 listo"]
    for f in ("piso.json", "index.html", "abrir_aqui.html"):
        assert os.path.isfile(os.path.join(out, f)), f
    piso = json.load(open(os.path.join(out, "piso.json"), encoding="utf8"))
    assert len(piso["puntos"]) == N_PUNTOS and len(piso["superficies"]) == 7
    html, piso_html, uris = leer_abrir_aqui(out)
    # piso.json va dentro tal cual
    assert piso_html == piso
    # el script con los datos va antes del importmap (si no, el módulo del visor no lo ve al arrancar)
    assert html.index("window.PISO=") < html.index('<script type="importmap">')
    assert html.count("window.PISO=") == 1
    # todas las imágenes que pide piso.json están dentro y se pueden abrir con su tamaño
    pedidas = [r for p in piso["puntos"] for k in ("pano", "sombra", "cat") for r in p[k]]
    assert len(pedidas) == 6 * N_PUNTOS
    for r in pedidas:
        assert r in uris, r
        tipo, b64 = uris[r].split(",", 1)
        assert tipo == ("data:image/png;base64" if r.endswith(".png") else "data:image/jpeg;base64")
        im = Image.open(io.BytesIO(base64.b64decode(b64)))
        assert im.size == Image.open(os.path.join(out, r)).size
    # y también las texturas del visor
    texs = sorted(f for f in os.listdir(os.path.join(out, "tex")) if f.endswith(".jpg"))
    assert texs and all(f"tex/{f}" in uris for f in texs)
    # la máscara: el suelo (rojo, categoría 1) y el techo (verde, 2) quedan con su categoría y alfa lleno
    c = np.asarray(Image.open(os.path.join(out, "img", "c0_0.png")).convert("RGB"))
    cats = set(np.unique(c[..., 0]) // 32)
    assert {1, 2, 3}.issubset(cats)
    assert c[-1, 0, 1] == 255 and c[0, 0, 1] == 255


def test_visor_sin_copia_local(tmp_path, monkeypatch):
    monkeypatch.setitem(ev.CFG, "visor_local", False)
    t = preparar(tmp_path)
    ev.ejecutar(t)
    out = os.path.join(t.dir, "resultado", "visor")
    assert os.path.isfile(os.path.join(out, "piso.json"))
    assert not os.path.exists(os.path.join(out, "abrir_aqui.html"))
