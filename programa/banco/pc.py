# Banco de casas en el PC de Pol (con su gráfica): lo mismo que el flujo de GitHub, pero una casa tras otra y mucho más rápido.
#   python pc.py bajar    -> baja el código de la rama subir-video y los datos de Apple de las casas de lista.json
#   python pc.py bucle    -> rondas sin parar: código al día -> todas las casas -> resultados; hasta que exista el archivo PARAR
# Todo queda en C:\Users\Pol\Videos\pillao-render\banco_pc (código, datos de Apple, trabajos y resultados por ronda).
# Para pararlo: crear el archivo banco_pc\PARAR (o cerrar la ventana). Los vídeos de Apple solo sirven para probar.
import sys, os, json, time, shutil, zipfile, subprocess, urllib.request, datetime
RAIZ = os.environ.get("BANCO_PC", r"C:\Users\Pol\Videos\pillao-render\banco_pc")
CODIGO = os.path.join(RAIZ, "codigo"); DATOS = os.path.join(RAIZ, "arkit"); RES = os.path.join(RAIZ, "resultados")
ZIP = "https://codeload.github.com/PolAzabal721/Nexora_Web/zip/refs/heads/subir-video"
APPLE = "https://docs-assets.developer.apple.com/ml-research/datasets/arkitscenes/v1/raw"
PY = sys.executable


def log(*a):
    l = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(l, flush=True)
    os.makedirs(RAIZ, exist_ok=True); open(os.path.join(RAIZ, "pc.log"), "a", encoding="utf8").write(l + "\n")


def codigo_al_dia():
    """baja la rama subir-video y deja programa/ en banco_pc/codigo (con su config para el PC)"""
    z = os.path.join(RAIZ, "rama.zip"); urllib.request.urlretrieve(ZIP, z)
    tmp = os.path.join(RAIZ, "tmp_codigo"); shutil.rmtree(tmp, ignore_errors=True); zipfile.ZipFile(z).extractall(tmp)
    src = os.path.join(tmp, os.listdir(tmp)[0], "programa")
    libs = os.path.join(CODIGO, "libs")
    guardar_libs = os.path.isdir(libs)
    if guardar_libs: shutil.move(libs, os.path.join(RAIZ, "_libs"))
    shutil.rmtree(CODIGO, ignore_errors=True); shutil.copytree(src, CODIGO)
    if guardar_libs: shutil.move(os.path.join(RAIZ, "_libs"), libs)
    cfg = json.load(open(os.path.join(CODIGO, "config.ejemplo.json"), encoding="utf8"))
    cfg["trabajos"] = os.path.join(RAIZ, "trabajos")
    for m_ in (r"E:\nexora_entreno\rtdetr\rtdetr_u15", r"E:\nexora_entreno\v2\modelo_mejor_v2.pth", r"E:\nexora_entreno\modelo_ep5.pth", r"E:\nexora_entreno\modelo_mejor.pth"):   # detector propio: el mejor en el banco primero
        if os.path.exists(m_): cfg["modelo_propio"] = m_; break
    json.dump(cfg, open(os.path.join(CODIGO, "config.json"), "w"), indent=1)
    shutil.rmtree(tmp, ignore_errors=True); os.remove(z)
    return json.load(open(os.path.join(CODIGO, "banco", "lista.json")))


def bajar_casa(h):
    vid, fold = h["video_id"], h["fold"]; H = os.path.join(DATOS, vid); os.makedirs(H, exist_ok=True)
    for f in (f"{vid}_3dod_annotation.json", "lowres_wide.traj"):
        d = os.path.join(H, f)
        if not os.path.exists(d): urllib.request.urlretrieve(f"{APPLE}/{fold}/{vid}/{f}", d + ".tmp"); os.replace(d + ".tmp", d)
    for zn in ("vga_wide", "vga_wide_intrinsics", "lowres_depth", "lowres_wide_intrinsics"):
        if os.path.isdir(os.path.join(H, zn)): continue
        zp = os.path.join(H, zn + ".zip"); urllib.request.urlretrieve(f"{APPLE}/{fold}/{vid}/{zn}.zip", zp + ".tmp"); os.replace(zp + ".tmp", zp)
        zipfile.ZipFile(zp).extractall(H); os.remove(zp)


def bajar():
    lista = codigo_al_dia(); log("código al día;", len(lista), "casas")
    for h in lista:
        t0 = time.time()
        try: bajar_casa(h); log("bajada", h["video_id"], h["clase"], round(time.time() - t0), "s")
        except Exception as e: log("NO se pudo bajar", h["video_id"], e)
    log("DESCARGA TERMINADA")


def ronda(n):
    lista = codigo_al_dia(); sal = os.path.join(RES, f"ronda_pc_{n:03d}"); os.makedirs(sal, exist_ok=True)
    env = dict(os.environ, RUNNER_TEMP=RAIZ, PYTHONIOENCODING="utf8")   # nube.py busca los datos en RUNNER_TEMP\arkit\<id>
    log(f"== ronda {n}: {len(lista)} casas")
    for h in lista:
        if os.path.exists(os.path.join(RAIZ, "PARAR")): return None
        t0 = time.time()
        try: bajar_casa(h)
        except Exception as e: log("no se pudo bajar", h["video_id"], e); continue
        with open(os.path.join(sal, f"{h['video_id']}.log"), "w", encoding="utf8") as f:
            subprocess.run([PY, "-u", os.path.join("banco", "nube.py"), h["video_id"], h["fold"], sal], cwd=CODIGO, env=env, stdout=f, stderr=subprocess.STDOUT)
        r = json.load(open(os.path.join(sal, f"{h['video_id']}.json"))) if os.path.exists(os.path.join(sal, f"{h['video_id']}.json")) else {"error": "sin resultado"}
        log("casa", h["video_id"], h["clase"], "nota", r.get("nota"), r.get("error", ""), round((time.time() - t0) / 60, 1), "min")
    filas = []
    for h in lista:
        f = os.path.join(sal, f"{h['video_id']}.json"); r = json.load(open(f)) if os.path.exists(f) else {"error": "sin resultado"}
        r.pop("muebles", None); r.pop("cajas_apple", None); r.pop("cajas_programa", None); r["clase"] = h["clase"]; filas.append(r)
    notas = [r["nota"] for r in filas if "nota" in r]
    res = {"ronda": n, "hora": datetime.datetime.now().isoformat(timespec="minutes"), "nota_media": round(sum(notas) / max(1, len(notas)), 1), "habitaciones": filas}
    json.dump(res, open(os.path.join(sal, "resultados.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(res, open(os.path.join(RES, "ultima.json"), "w"), ensure_ascii=False, indent=1)
    log(f"== fin ronda {n}: nota media {res['nota_media']}")
    return res


def huella_codigo():
    import hashlib
    h = hashlib.sha1()
    for raiz, _, fs in sorted(os.walk(CODIGO)):
        if "libs" in raiz or "__pycache__" in raiz: continue
        for f in sorted(fs):
            if f.endswith((".py", ".json")) and f != "config.json": h.update(open(os.path.join(raiz, f), "rb").read())
    return h.hexdigest()


def bucle():
    n = len([d for d in os.listdir(RES) if d.startswith("ronda_pc_")]) + 1 if os.path.isdir(RES) else 1
    ultima = None
    while not os.path.exists(os.path.join(RAIZ, "PARAR")):
        try:
            codigo_al_dia(); h = huella_codigo()
            if h == ultima:   # el código no ha cambiado: repetir la ronda daría lo mismo (las detecciones están en caché)
                time.sleep(600); continue
            if ronda(n) is None: break
            ultima = h; n += 1
        except Exception as e:
            log("fallo en la ronda", n, e); time.sleep(60)
    log("PARADO (existe el archivo PARAR)")


if __name__ == "__main__":
    {"bajar": bajar, "bucle": bucle}[sys.argv[1]]()
