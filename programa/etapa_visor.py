# Etapa 7: capas del visor (luz y máscara de superficies) y la página del visor 360 personalizable del trabajo
import os, json, shutil
import numpy as np
from PIL import Image
from scipy import ndimage
from comun import AQUI, CFG

COLS = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1], [1, 0.5, 0]], np.float32)


def lin(a):
    a = a / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def pushpull(v, w):
    pv = [v * w]; pw = [w]
    while min(pv[-1].shape) > 1:
        a, b = pv[-1], pw[-1]; h, wd = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        pv.append(a[:h, :wd].reshape(h // 2, 2, wd // 2, 2).sum((1, 3))); pw.append(b[:h, :wd].reshape(h // 2, 2, wd // 2, 2).sum((1, 3)))
    f = pv[-1] / np.maximum(pw[-1], 1e-6)
    for a, b in zip(pv[-2::-1], pw[-2::-1]):
        up = np.kron(f, np.ones((2, 2)))
        up = np.pad(up, ((0, a.shape[0] - up.shape[0]), (0, a.shape[1] - up.shape[1])), mode="edge")[:a.shape[0], :a.shape[1]]
        wt = np.clip(b, 0, 1); f = a / np.maximum(b, 1e-6) * wt + up * (1 - wt)
    return f


def ejecutar(t):
    esc = t.leer("escena.json"); med = esc["medidas"]; B = med["caja"]; H = med["alto"]
    R = t.ruta("resultado"); W = esc["render"]["ancho"]
    out = os.path.join(R, "visor"); os.makedirs(os.path.join(out, "img"), exist_ok=True)
    puntos = []
    for i, p in enumerate(esc["puntos"]):
        foto = Image.open(os.path.join(R, f"p{i}_{W}.jpg")); fw = foto.width
        foto.crop((0, 0, fw // 2, fw // 2)).save(os.path.join(out, "img", f"p{i}_0.jpg"), quality=88)
        foto.crop((fw // 2, 0, fw, fw // 2)).save(os.path.join(out, "img", f"p{i}_1.jpg"), quality=88)
        luz = np.asarray(Image.open(os.path.join(R, f"luz{i}.png")).convert("RGB")).astype(np.float32).mean(2)
        ids = lin(np.asarray(Image.open(os.path.join(R, f"id{i}.png")).convert("RGB")).astype(np.float32))
        h2, w2 = luz.shape
        ids = ids.reshape(h2, ids.shape[0] // h2, w2, ids.shape[1] // w2, 3).mean((1, 3))
        d = ((ids[..., None, :] - COLS[None, None]) ** 2).sum(-1); cat = d.argmin(-1).astype(np.uint8)
        cc = COLS[cat]; alfa = np.clip((ids * cc).sum(-1) / np.maximum((cc * cc).sum(-1), 1e-6), 0, 1); alfa[cat == 0] = 0
        alfa = np.clip((alfa - 0.04) / 0.92, 0, 1)
        s = luz / 231.0; sal = s.copy()
        for k in range(1, 8):
            m = cat == k
            if m.sum() < 10: continue
            inte = ndimage.binary_erosion(m & (alfa > 0.97), iterations=2)
            if inte.sum() < 10: continue
            f = pushpull(np.where(inte, s, 0).astype(np.float64), inte.astype(np.float64)); sal[m] = f[m]
        S = Image.fromarray((np.clip(sal, 0, 2.5) / 2.5 * 255).astype(np.uint8))
        S.crop((0, 0, w2 // 2, h2)).save(os.path.join(out, "img", f"s{i}_0.jpg"), quality=90); S.crop((w2 // 2, 0, w2, h2)).save(os.path.join(out, "img", f"s{i}_1.jpg"), quality=90)
        CA = np.zeros((h2, w2, 3), np.uint8); CA[..., 0] = cat * 32; CA[..., 1] = (alfa * 255).astype(np.uint8)
        C = Image.fromarray(CA); C.crop((0, 0, w2 // 2, h2)).save(os.path.join(out, "img", f"c{i}_0.png"), optimize=True); C.crop((w2 // 2, 0, w2, h2)).save(os.path.join(out, "img", f"c{i}_1.png"), optimize=True)
        puntos.append(dict(nombre=f"Punto {i + 1}", cam=p["pos"], pano=[f"img/p{i}_0.jpg", f"img/p{i}_1.jpg"], sombra=[f"img/s{i}_0.jpg", f"img/s{i}_1.jpg"], cat=[f"img/c{i}_0.png", f"img/c{i}_1.png"]))
    # planos reales de cada superficie (para que las texturas tengan su tamaño de verdad)
    sup = [dict(k=1, n="Suelo", eje=2, pos=0.0, u=0, v=1, su=1, tex=True),
           dict(k=3, n="Pared 1", eje=1, pos=B["y1"], u=0, v=2, su=1, tex=True),
           dict(k=4, n="Pared 2", eje=0, pos=B["x1"], u=1, v=2, su=-1, tex=True),
           dict(k=5, n="Pared 3", eje=1, pos=B["y0"], u=0, v=2, su=-1, tex=True),
           dict(k=6, n="Pared 4", eje=0, pos=B["x0"], u=1, v=2, su=1, tex=True),
           dict(k=2, n="Techo", eje=2, pos=H, u=0, v=1, su=1, tex=False),
           dict(k=7, n="Cortinas", eje=-1, pos=0, u=0, v=1, su=1, tex=False)]
    json.dump(dict(puntos=puntos, superficies=sup), open(os.path.join(out, "piso.json"), "w", encoding="utf8"), ensure_ascii=False)
    shutil.copy(os.path.join(AQUI, "visor", "index.html"), os.path.join(out, "index.html"))
    if os.path.isdir(os.path.join(out, "tex")): shutil.rmtree(os.path.join(out, "tex"))
    shutil.copytree(os.path.join(AQUI, "visor", "tex"), os.path.join(out, "tex"))
    # (11 dic, Pol: abierto con doble clic se quedaba «Cargando…» para siempre: desde el disco el navegador no deja leer
    # piso.json ni usar las imágenes en WebGL) una copia que lo lleva todo dentro: abrir_aqui.html
    if CFG.get("visor_local", True):
        import base64, glob
        uris = {}
        for f in glob.glob(os.path.join(out, "img", "*")) + glob.glob(os.path.join(out, "tex", "*.jpg")):
            rel = os.path.relpath(f, out).replace(os.sep, "/"); tipo = "image/png" if f.endswith(".png") else "image/jpeg"
            uris[rel] = f"data:{tipo};base64," + base64.b64encode(open(f, "rb").read()).decode()
        html = open(os.path.join(out, "index.html"), encoding="utf8").read()
        datos = json.dumps(dict(puntos=puntos, superficies=sup), ensure_ascii=False)
        extra = "<script>window.PISO=" + datos + ";window.DATOS_URI=" + json.dumps(uris) + ";</script>"
        html = html.replace('<script type="importmap">', extra + '<script type="importmap">', 1)
        open(os.path.join(out, "abrir_aqui.html"), "w", encoding="utf8").write(html)
    t.mensaje("Visor 360 listo")
