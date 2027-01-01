# Biblioteca de materiales y objetos gratis (CC0) de Poly Haven: texturas PBR (color, relieve y brillo),
# cielos HDRI para las ventanas y modelos 3D (plantas, jarrones, libros…). Se descarga una vez y queda en caché.
import os, sys, json, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import CFG, AQUI

API = "https://api.polyhaven.com"
CARPETA = CFG.get("biblioteca", os.path.join(os.path.dirname(AQUI), "herramientas", "biblioteca"))

# material de cada parte de las plantillas -> textura de Poly Haven
MATERIALES = {
    "tela_sofa": "cotton_jersey", "tela_cojin": "poly_wool_herringbone", "manta": "curly_teddy_natural",
    "roble": "oak_veneer_01", "roble_claro": "white_oak_veneer", "madera_gris": "washed_grey_oak_veneer",
    "laminado": "laminate_floor_03", "granito": "granite_tile", "yeso": "white_stucco", "pintura": "beige_wall_001",
    "cuero_blanco": "leather_white", "lino": "rough_linen",
    "terciopelo": "velour_velvet", "pana": "ribbed_corduroy", "gruesa": "hessian_230", "borrego": "wool_boucle", "lisa": "terlenka", "cuero": "leather_red_03", "cuero_gastado": "brown_leather", "tablones": "hinoki_planks", "pulida": "sapele_veneer_02",   # tapicerías (31 dic)
    "espiga": "herringbone_parquet", "baldosa": "large_grey_tiles", "marmol": "marble_01", "terrazo": "terrazzo_tiles", "cemento": "concrete_floor_painted",   # suelos (23 dic)
}
CIELO = "kloofendal_48d_partly_cloudy_puresky"
MODELOS = {"planta": "potted_plant_02", "planta_pequena": "potted_plant_04", "jarron": "ceramic_vase_02", "libros": "decorative_book_set_01"}


def _json(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "salon3d"}), timeout=60))


def _bajar(url, destino):
    if os.path.exists(destino) and os.path.getsize(destino) > 0: return destino
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    tmp = destino + ".parte"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "salon3d"}), timeout=300) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)
    os.replace(tmp, destino)
    return destino


def textura(id_, res="2k"):
    """descarga color, normal y rugosidad de una textura; devuelve dict con rutas"""
    d = os.path.join(CARPETA, "tex", id_)
    hecho = os.path.join(d, "mapas.json")
    if os.path.exists(hecho):
        out = json.load(open(hecho))
        if "media" in out or "color" not in out: return out
        try:
            from PIL import Image
            im = Image.open(out["color"]).convert("RGB").resize((64, 64))
            out["media"] = [int(sum(c) / len(c)) for c in zip(*im.getdata())]; json.dump(out, open(hecho, "w"))
        except Exception: pass
        return out
    f = _json(f"{API}/files/{id_}")
    out = {}
    for clave, nombres in (("color", ("Diffuse", "diff")), ("normal", ("nor_gl",)), ("rugosidad", ("Rough", "rough", "arm"))):
        for n in nombres:
            if n in f and res in f[n]:
                fmt = "jpg" if "jpg" in f[n][res] else list(f[n][res])[0]
                out[clave] = _bajar(f[n][res][fmt]["url"], os.path.join(d, f"{clave}_{res}.{fmt}")); break
    try:   # color medio (para teñir la textura al color real medido en el vídeo)
        from PIL import Image
        im = Image.open(out["color"]).convert("RGB").resize((64, 64))
        out["media"] = [int(sum(c) / len(c)) for c in zip(*im.getdata())]
    except Exception: pass
    json.dump(out, open(hecho, "w"))
    return out


def cielo(id_=CIELO, res="2k"):
    d = os.path.join(CARPETA, "hdri"); dest = os.path.join(d, f"{id_}_{res}.hdr")
    if os.path.exists(dest): return dest
    f = _json(f"{API}/files/{id_}")
    return _bajar(f["hdri"][res]["hdr"]["url"], dest)


def modelo(id_, res="2k"):
    """modelo en .blend (con sus texturas) listo para meter en la escena; devuelve su ruta"""
    d = os.path.join(CARPETA, "modelos", id_)
    hecho = os.path.join(d, "modelo.json")
    if os.path.exists(hecho):   # (23 dic) aquí se había copiado la lectura de las texturas y devolvía un dict: la planta solo salía la 1.ª vez
        ruta = json.load(open(hecho)).get("blend")
        if ruta and os.path.exists(ruta): return ruta
    f = _json(f"{API}/files/{id_}")
    b = f["blend"][res]["blend"]
    ruta = _bajar(b["url"], os.path.join(d, os.path.basename(b["url"])))
    for rel, info in b.get("include", {}).items():   # texturas que usa el .blend
        _bajar(info["url"], os.path.join(d, rel))
    json.dump({"blend": ruta}, open(hecho, "w"))
    return ruta


def preparar():
    """deja todo lo de la biblioteca listo y devuelve el índice que lee Blender"""
    idx = {"materiales": {}, "modelos": {}, "cielo": None}
    for k, id_ in MATERIALES.items():
        try: idx["materiales"][k] = textura(id_)
        except Exception as e: print("sin textura", k, e)
    for k, id_ in MODELOS.items():
        try: idx["modelos"][k] = modelo(id_)
        except Exception as e: print("sin modelo", k, e)
    try: idx["cielo"] = cielo()
    except Exception as e: print("sin cielo", e)
    os.makedirs(CARPETA, exist_ok=True)
    json.dump(idx, open(os.path.join(CARPETA, "indice.json"), "w"), indent=1)
    return idx


if __name__ == "__main__":
    print(json.dumps(preparar(), indent=1))
