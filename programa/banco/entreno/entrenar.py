# Entrena el detector de muebles PROPIO de Nexora con las fotos que saca preparar.py (casas de Apple con cajas etiquetadas).
# Modelo: Faster R-CNN (torchvision, licencia BSD) que parte de lo que ya sabe de fotos normales (COCO) y se especializa
# en los 17 tipos de mueble de Apple vistos desde un móvil dentro de casas reales.
#   python banco/entreno/entrenar.py <carpeta_datos> [épocas]
# Lee <datos>/parte*/anotaciones.jsonl; aparta un 5 % de las casas para comprobar; guarda <datos>/modelo.pth al final de
# cada época (y modelo_mejor.pth, el de menos error en las casas apartadas). Se puede cortar: sigue desde modelo.pth.
import sys, os, json, glob, random, time, math
import torch, torchvision
from PIL import Image
import torchvision.transforms.functional as TF
from torchvision.models.detection import fasterrcnn_resnet50_fpn_v2
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preparar import CLASES


class Datos(torch.utils.data.Dataset):
    def __init__(self, filas, girar):
        self.filas, self.girar = filas, girar
    def __len__(self): return len(self.filas)
    def __getitem__(self, i):
        dirr, a = self.filas[i]
        im = TF.to_tensor(Image.open(os.path.join(dirr, "imgs", a["archivo"])).convert("RGB"))
        b = torch.tensor([c[:4] for c in a["cajas"]], dtype=torch.float32).reshape(-1, 4)
        l = torch.tensor([c[4] + 1 for c in a["cajas"]], dtype=torch.int64)   # 0 = fondo
        if self.girar and random.random() < 0.5:
            im = im.flip(-1); W = im.shape[-1]; b = b[:, [2, 1, 0, 3]]; b[:, [0, 2]] = W - b[:, [0, 2]]
        if self.girar:   # algo de color/luz distinta (casas de clientes: luz de tarde, bombillas cálidas…)
            im = TF.adjust_brightness(im, random.uniform(0.75, 1.25)); im = TF.adjust_saturation(im, random.uniform(0.8, 1.2))
        return im, dict(boxes=b, labels=l)


def juntar(b):
    return tuple(zip(*b))


def modelo(n_clases=len(CLASES) + 1):
    m = fasterrcnn_resnet50_fpn_v2(weights="DEFAULT", min_size=480, max_size=640)
    m.roi_heads.box_predictor = FastRCNNPredictor(m.roi_heads.box_predictor.cls_score.in_features, n_clases)
    return m


def main(datos, epocas=10, salida=None, desde=None):
    salida = salida or datos; os.makedirs(salida, exist_ok=True)
    filas = []
    for f in sorted(glob.glob(os.path.join(datos, "parte*", "anotaciones.jsonl"))):
        d_ = os.path.dirname(f)
        for l in open(f):
            try: filas.append((d_, json.loads(l)))
            except Exception: pass
    videos = sorted({a["video"] for _, a in filas}); random.Random(3).shuffle(videos)
    aparte = set(videos[:min(len(videos) - 1, max(5, len(videos) // 20))])
    tr = [x for x in filas if x[1]["video"] not in aparte]; va = [x for x in filas if x[1]["video"] in aparte]
    print(f"{len(tr)} fotos de entreno ({len(videos) - len(aparte)} casas), {len(va)} de comprobación", flush=True)
    dl = torch.utils.data.DataLoader(Datos(tr, True), batch_size=6, shuffle=True, num_workers=4, collate_fn=juntar, persistent_workers=True)
    dv = torch.utils.data.DataLoader(Datos(va, False), batch_size=6, shuffle=False, num_workers=2, collate_fn=juntar)
    dev = "cuda"
    m = modelo().to(dev)
    opt = torch.optim.SGD([p for p in m.parameters() if p.requires_grad], lr=float(os.environ.get("LR", "0.005" if desde else "0.02")), momentum=0.9, weight_decay=1e-4)
    pasos = epocas * len(dl); sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 500) * 0.5 * (1 + math.cos(math.pi * min(1, s / pasos))))
    ini, mejor = 0, 1e9
    ck = os.path.join(salida, "modelo.pth")
    if desde and not os.path.exists(ck):   # 2.º entrenamiento: parte del modelo anterior (ya sabe mucho), con más casas
        m.load_state_dict(torch.load(desde, map_location=dev)); print("parto de", desde, flush=True)
    if os.path.exists(ck):
        c = torch.load(ck, map_location=dev); m.load_state_dict(c["modelo"]); opt.load_state_dict(c["opt"]); sch.load_state_dict(c["sch"])
        ini, mejor = c["epoca"] + 1, c.get("mejor", 1e9); print("sigo desde la época", ini, flush=True)
    esc = torch.amp.GradScaler()
    for ep in range(ini, epocas):
        m.train(); t0 = time.time(); tot = 0
        for k, (ims, obj) in enumerate(dl):
            ims = [i.to(dev) for i in ims]; obj = [{a: b.to(dev) for a, b in o.items()} for o in obj]
            with torch.autocast("cuda", dtype=torch.float16):
                perd = sum(m(ims, obj).values())
            opt.zero_grad(); esc.scale(perd).backward(); esc.step(opt); esc.update(); sch.step(); tot += perd.item()
            if k % 200 == 0: print(time.strftime("%H:%M:%S"), f"época {ep} paso {k}/{len(dl)} error {tot / (k + 1):.3f}", flush=True)
        with torch.no_grad():   # error en las casas apartadas (el modelo en modo entreno devuelve el error)
            ev = 0
            for ims, obj in dv:
                ims = [i.to(dev) for i in ims]; obj = [{a: b.to(dev) for a, b in o.items()} for o in obj]
                with torch.autocast("cuda", dtype=torch.float16): ev += sum(m(ims, obj).values()).item()
            ev /= max(1, len(dv))
        print(time.strftime("%H:%M:%S"), f"FIN época {ep}: entreno {tot / len(dl):.3f}, comprobación {ev:.3f}, {round((time.time() - t0) / 60)} min", flush=True)
        if ev < mejor: mejor = ev; torch.save(m.state_dict(), os.path.join(salida, "modelo_mejor.pth"))
        torch.save(dict(modelo=m.state_dict(), opt=opt.state_dict(), sch=sch.state_dict(), epoca=ep, mejor=mejor), ck)
    print("ENTRENADO", flush=True)


if __name__ == "__main__":
    a = sys.argv   # entrenar.py <datos> [épocas] [carpeta_salida] [modelo_del_que_partir]
    main(a[1], int(a[2]) if len(a) > 2 else 10, a[3] if len(a) > 3 else None, a[4] if len(a) > 4 else None)
