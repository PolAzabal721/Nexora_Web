# Amplía el banco de casas (lista.json) hasta N habitaciones, eligiendo casas NUEVAS de ARKitScenes (Apple).
# Corre en GitHub Actions (job «lista»), que sí llega a los servidores de Apple. Solo baja las etiquetas (pequeñas)
# y comprueba que existan los zips que necesita nube.py. Las casas que ya están en la lista NO se tocan ni se reordenan.
# Si la lista ya tiene N o más, no hace nada.
#   python banco/elegir.py <n_total> [lista.json]
# Reparto de las nuevas: sobre todo salones y dormitorios (lo que más va a usar Nexora), alguna de comedor/despacho.
import sys, os, json, csv, random, urllib.request
AQUI = os.path.dirname(os.path.abspath(__file__))
URL = "https://docs-assets.developer.apple.com/ml-research/datasets/arkitscenes/v1/raw"
ZIPS = ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics")
CUPO = {"salon": 4, "dormitorio": 3, "comedor_despacho": 1}   # por cada 8 nuevas


def clase(labs):
    # igual que descargar.py
    if "bed" in labs: return "dormitorio"
    if "sofa" in labs: return "salon"
    if "refrigerator" in labs or "oven" in labs or "stove" in labs: return "cocina"
    if "table" in labs: return "comedor_despacho"
    return "otro"


def etiquetas(vid, fold):
    try:
        with urllib.request.urlopen(f"{URL}/{fold}/{vid}/{vid}_3dod_annotation.json", timeout=30) as f:
            return [d["label"] for d in json.load(f)["data"]]
    except Exception:
        return None


def existe(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as f:
            return f.status == 200
    except Exception:
        return False


def elegir(lista, n, filas, etiq=etiquetas, hay=existe, mirar=400):
    if len(lista) >= n: return lista
    ya = {h["video_id"] for h in lista}
    falta = n - len(lista)
    cupo = {g: max(1, round(c * falta / 8)) for g, c in CUPO.items()}
    filas = [f for f in filas if f["video_id"] not in ya and f["fold"] == "Training"]
    random.Random(11).shuffle(filas)
    nuevas = []
    for f in filas[:mirar]:
        if len(nuevas) >= falta: break
        vid, fold = f["video_id"], f["fold"]
        labs = etiq(vid, fold)
        if not labs or len(labs) < 4: continue
        g = clase(labs)
        if cupo.get(g, 0) <= 0: continue
        if not all(hay(f"{URL}/{fold}/{vid}/{z}.zip") for z in ZIPS): continue
        cupo[g] -= 1; nuevas.append(dict(video_id=vid, clase=g, fold=fold))
        print("nueva", g, vid, len(labs), "muebles", flush=True, file=sys.stderr)
    return lista + nuevas


if __name__ == "__main__":
    n = int(sys.argv[1]); ruta = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, "lista.json")
    lista = json.load(open(ruta))
    filas = list(csv.DictReader(open(os.path.join(AQUI, "raw_train_val_splits.csv"))))
    nueva = elegir(lista, n, filas)
    json.dump(nueva, open(ruta, "w"), ensure_ascii=False, indent=1)
    print("BANCO", len(nueva), "casas", file=sys.stderr)
