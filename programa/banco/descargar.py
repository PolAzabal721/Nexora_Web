# Banco de pruebas con ARKitScenes (Apple): habitaciones reales grabadas con móvil y cada mueble medido a mano.
# Licencia: ver LICENSE de github.com/apple/ARKitScenes (uso comercial permitido a quien tenga < 700 M usuarios/mes).
# Los vídeos de esas casas SOLO se usan para probar el programa por dentro: nunca se publican.
#   python banco/descargar.py <carpeta_banco> [n_habitaciones]
# 1) baja las etiquetas (pequeñas) de muchas habitaciones, 2) elige habitaciones variadas, 3) baja solo su vídeo y su trayectoria.
import sys, os, json, csv, random, urllib.request
URL = "https://docs-assets.developer.apple.com/ml-research/datasets/arkitscenes/v1/raw"
AQUI = os.path.dirname(os.path.abspath(__file__))


def bajar(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 0: return True
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        urllib.request.urlretrieve(url, dst + ".tmp"); os.replace(dst + ".tmp", dst); return True
    except Exception as e:
        print("no se pudo bajar", url, e); return False


def main(B, n=8, mirar=80):
    filas = list(csv.DictReader(open(os.path.join(AQUI, "raw_train_val_splits.csv"))))
    random.Random(7).shuffle(filas)
    tipos = {}
    for f in filas[:mirar]:
        vid, fold = f["video_id"], f["fold"]
        a = os.path.join(B, vid, f"{vid}_3dod_annotation.json")
        if not bajar(f"{URL}/{fold}/{vid}/{vid}_3dod_annotation.json", a): continue
        try: labs = [d["label"] for d in json.load(open(a))["data"]]
        except Exception: continue
        tipos[vid] = (fold, labs)
    # variedad: salones (sofá), dormitorios (cama), comedores/cocinas (mesa + nevera/horno), despachos (mesa sin cama ni sofá)
    def clase(l):
        if "bed" in l: return "dormitorio"
        if "sofa" in l: return "salon"
        if "refrigerator" in l or "oven" in l or "stove" in l: return "cocina"
        if "table" in l: return "comedor_despacho"
        return "otro"
    grupos = {}
    for vid, (fold, labs) in tipos.items():
        if len(labs) >= 4: grupos.setdefault(clase(labs), []).append(vid)
    elegidas = []
    while len(elegidas) < n and any(grupos.values()):
        for g in ("salon", "dormitorio", "cocina", "comedor_despacho", "otro"):
            if grupos.get(g) and len(elegidas) < n: elegidas.append((g, grupos[g].pop(0)))
    lista = []
    for g, vid in elegidas:
        fold = tipos[vid][0]
        ok = bajar(f"{URL}/{fold}/{vid}/{vid}.mov", os.path.join(B, vid, f"{vid}.mov")) and \
             bajar(f"{URL}/{fold}/{vid}/lowres_wide.traj", os.path.join(B, vid, "lowres_wide.traj"))
        if ok: lista.append(dict(video_id=vid, clase=g, fold=fold, muebles=sorted(set(tipos[vid][1]))))
        print(g, vid, ok, flush=True)
    json.dump(lista, open(os.path.join(B, "banco.json"), "w"), indent=1)
    print("BANCO", len(lista))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8)
