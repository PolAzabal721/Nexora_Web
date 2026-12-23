# Detector propio GRANDE y moderno: RT-DETRv2 (Baidu, licencia Apache 2.0; un «transformer» de detección en tiempo real,
# bastante mejor que Faster R-CNN en COCO) entrenado con las mismas fotos de casas de Apple que entrenar.py.
#   python banco/entreno/entrenar_rtdetr.py <datos> [épocas] [carpeta_salida] [modelo_hf]
# modelo_hf por defecto: PekingU/rtdetr_v2_r50vd. Guarda <salida>/rtdetr_mejor/ (formato transformers) y rtdetr_ultimo.pt
# (para seguir si se corta). Se usa en etapa_objetos con CFG «modelo_propio» = la carpeta rtdetr_mejor.
import sys, os, json, glob, random, time, math
import torch
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preparar import CLASES


def filas_de(datos):
    filas = []
    for f in sorted(glob.glob(os.path.join(datos, "parte*", "anotaciones.jsonl"))):
        d_ = os.path.dirname(f)
        for l in open(f):
            try: filas.append((d_, json.loads(l)))
            except Exception: pass
    return filas


def salas():
    """vídeo → sala (Apple graba cada habitación varias veces: visit_id)"""
    import csv
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "raw_train_val_splits.csv")
    return {f["video_id"]: f["visit_id"] for f in csv.DictReader(open(ruta))}


def apartar(videos, parte=20, semilla=3):
    """(23 dic) vídeos de comprobación, apartando SALAS enteras. Antes se apartaban vídeos sueltos y casi todas las salas de comprobación
    salían también en el entreno (221 de 224): el error de comprobación no decía si el modelo generaliza."""
    v2s = salas(); por = {}
    for v in sorted(set(videos)): por.setdefault(v2s.get(v, v), []).append(v)
    ss = sorted(por); random.Random(semilla).shuffle(ss)
    return {v for s in ss[:max(5, len(ss) // parte)] for v in por[s]}


class Datos(torch.utils.data.Dataset):
    def __init__(self, filas, proc, girar):
        self.filas, self.proc, self.girar = filas, proc, girar
    def __len__(self): return len(self.filas)
    def __getitem__(self, i):
        dirr, a = self.filas[i]
        im = Image.open(os.path.join(dirr, "imgs", a["archivo"])).convert("RGB"); W = im.size[0]
        cajas = [c[:4] for c in a["cajas"]]; cls = [c[4] for c in a["cajas"]]
        if self.girar and random.random() < 0.5:
            im = im.transpose(Image.FLIP_LEFT_RIGHT); cajas = [[W - x1, y0, W - x0, y1] for x0, y0, x1, y1 in cajas]
        if self.girar:
            from PIL import ImageEnhance
            im = ImageEnhance.Brightness(im).enhance(random.uniform(0.75, 1.25)); im = ImageEnhance.Color(im).enhance(random.uniform(0.8, 1.2))
            if os.environ.get("AUMENTO", "1") == "1": im, cajas, cls = como_movil(im, cajas, cls)
        anot = dict(image_id=i, annotations=[dict(bbox=[x0, y0, x1 - x0, y1 - y0], category_id=c, area=(x1 - x0) * (y1 - y0), iscrowd=0)
                                             for (x0, y0, x1, y1), c in zip(cajas, cls)])
        e = self.proc(images=im, annotations=anot, return_tensors="pt")
        return e["pixel_values"][0], e["labels"][0]


def como_movil(im, cajas, cls, rnd=random):
    """(23 dic) variedad como la de un vídeo de móvil: acercar (recorte del 60-100 %), desenfoque, tono de la luz y compresión"""
    from PIL import ImageFilter
    import io
    W, H = im.size
    if rnd.random() < 0.6:
        f = rnd.uniform(0.6, 1.0); w, h = int(W * f), int(H * f); x, y = rnd.randint(0, W - w), rnd.randint(0, H - h); cj, cl = [], []
        for (x0, y0, x1, y1), c in zip(cajas, cls):
            a0, b0, a1, b1 = max(x0, x) - x, max(y0, y) - y, min(x1, x + w) - x, min(y1, y + h) - y
            if a1 - a0 > 12 and b1 - b0 > 12 and (a1 - a0) * (b1 - b0) > 0.3 * (x1 - x0) * (y1 - y0): cj.append([a0, b0, a1, b1]); cl.append(c)
        if cj: im, cajas, cls = im.crop((x, y, x + w, y + h)), cj, cl
    if rnd.random() < 0.3: im = im.filter(ImageFilter.GaussianBlur(rnd.uniform(0.4, 1.6)))
    if rnd.random() < 0.4:
        r, b = rnd.uniform(0.88, 1.12), rnd.uniform(0.88, 1.12); R, G, B = im.split(); im = Image.merge("RGB", (R.point(lambda v: min(255, int(v * r))), G, B.point(lambda v: min(255, int(v * b)))))
    if rnd.random() < 0.3: q = io.BytesIO(); im.save(q, "JPEG", quality=rnd.randint(30, 75)); im = Image.open(q).convert("RGB")
    return im, cajas, cls


def juntar(b):
    return torch.stack([x[0] for x in b]), [x[1] for x in b]


def main(datos, epocas=8, salida=None, base="PekingU/rtdetr_v2_r50vd"):
    from transformers import RTDetrImageProcessor, RTDetrV2ForObjectDetection
    salida = salida or os.path.join(datos, "rtdetr"); os.makedirs(salida, exist_ok=True)
    filas = filas_de(datos)
    aparte = apartar([a["video"] for _, a in filas])
    tr = [x for x in filas if x[1]["video"] not in aparte]; va = [x for x in filas if x[1]["video"] in aparte][:2000]
    refuerzo = {CLASES.index(c) for c in os.environ.get("REFUERZO", "").split(",") if c}   # las fotos con estos muebles salen dos veces
    if refuerzo:
        extra = [x for x in tr if any(c[4] in refuerzo for c in x[1]["cajas"])]
        print(f"refuerzo: {len(extra)} fotos repetidas", flush=True); tr = tr + extra
    print(f"{len(tr)} fotos de entreno, {len(va)} de comprobación", flush=True)
    proc = RTDetrImageProcessor.from_pretrained(base)
    id2 = {i: c for i, c in enumerate(CLASES)}
    m = RTDetrV2ForObjectDetection.from_pretrained(base, num_labels=len(CLASES), id2label=id2, label2id={c: i for i, c in id2.items()},
                                                   ignore_mismatched_sizes=True).cuda()
    bs = int(os.environ.get("LOTE", "8"))
    dl = torch.utils.data.DataLoader(Datos(tr, proc, True), batch_size=bs, shuffle=True, num_workers=int(os.environ.get("TRABAJADORES", "4")), collate_fn=juntar, persistent_workers=True)
    dv = torch.utils.data.DataLoader(Datos(va, proc, False), batch_size=bs, shuffle=False, num_workers=2, collate_fn=juntar)
    lr = float(os.environ.get("LR", "1e-4"))
    grupos = [{"params": [p for n, p in m.named_parameters() if "backbone" in n], "lr": lr / 10},
              {"params": [p for n, p in m.named_parameters() if "backbone" not in n], "lr": lr}]
    opt = torch.optim.AdamW(grupos, weight_decay=1e-4)
    pasos = epocas * len(dl)
    sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 1000) * 0.5 * (1 + math.cos(math.pi * min(1, s / pasos))))
    ini, mejor = 0, 1e9; ck = os.path.join(salida, "rtdetr_ultimo.pt")
    if os.path.exists(ck):
        c = torch.load(ck, map_location="cuda"); m.load_state_dict(c["modelo"]); opt.load_state_dict(c["opt"]); sch.load_state_dict(c["sch"])
        ini, mejor = c["epoca"] + 1, c["mejor"]; print("sigo desde la época", ini, flush=True)
    esc = torch.amp.GradScaler()
    for ep in range(ini, epocas):
        m.train(); t0 = time.time(); tot = 0
        for k, (px, lab) in enumerate(dl):
            px = px.cuda(); lab = [{a: b.cuda() for a, b in l.items()} for l in lab]
            with torch.autocast("cuda", dtype=torch.bfloat16):
                perd = m(pixel_values=px, labels=lab).loss
            opt.zero_grad(); esc.scale(perd).backward(); esc.unscale_(opt); torch.nn.utils.clip_grad_norm_(m.parameters(), 0.1)
            esc.step(opt); esc.update(); sch.step(); tot += perd.item()
            if k % 200 == 0: print(time.strftime("%H:%M:%S"), f"época {ep} paso {k}/{len(dl)} error {tot / (k + 1):.3f}", flush=True)
        m.eval(); ev = 0
        with torch.no_grad():
            for px, lab in dv:
                px = px.cuda(); lab = [{a: b.cuda() for a, b in l.items()} for l in lab]
                with torch.autocast("cuda", dtype=torch.bfloat16): ev += m(pixel_values=px, labels=lab).loss.item()
        ev /= max(1, len(dv))
        print(time.strftime("%H:%M:%S"), f"FIN época {ep}: entreno {tot / len(dl):.3f}, comprobación {ev:.3f}, {round((time.time() - t0) / 60)} min", flush=True)
        if ev < mejor:
            mejor = ev; m.save_pretrained(os.path.join(salida, "rtdetr_mejor")); proc.save_pretrained(os.path.join(salida, "rtdetr_mejor"))
        torch.save(dict(modelo=m.state_dict(), opt=opt.state_dict(), sch=sch.state_dict(), epoca=ep, mejor=mejor), ck)
    print("ENTRENADO", flush=True)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], int(a[2]) if len(a) > 2 else 8, a[3] if len(a) > 3 else None, a[4] if len(a) > 4 else "PekingU/rtdetr_v2_r50vd")
