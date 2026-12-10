# Retoma en el PC de Pol todo lo de la noche, en orden, sin que nadie mire (se lanza una vez al encender):
#   1) baja el código de la rama subir-video a banco_pc/codigo_noche
#   2) sigue bajando fotos de entrenamiento de Apple (4 partes a la vez, siguen por hecho.txt) — en segundo plano
#   3) termina el entrenamiento del detector propio (sigue desde la última época guardada en modelo.pth)
#   4) el detector propio mira las fotos de las 40 casas (umbral bajo, 0,3) y se comparan combinaciones → comparar_propio.json
# El bucle de rondas NO se relanza aquí (la gráfica es para esto); lo relanza la sesión cuando vea el resultado.
#   python reanudar_pc.py      (desde banco_pc; deja reanudar.log)
import os, sys, json, time, shutil, zipfile, subprocess, urllib.request
R = os.environ.get("BANCO_PC", r"C:\Users\Pol\Videos\pillao-render\banco_pc")
PY = r"C:\Users\Pol\Videos\pillao-render\ComfyUI_windows_portable\python_embeded\python.exe"
DATOS = r"E:\nexora_entreno"
ENV = dict(os.environ, PYTHONIOENCODING="utf8", TRANSFORMERS_VERBOSITY="error")
NO_APPLE = ["cortina", "lampara_techo", "lampara_pie", "radiador", "planta", "alfombra", "escalera", "sillon"]
EST = ["estorbo_gato", "estorbo_perro", "estorbo_rascador", "estorbo_cama", "estorbo_juguete", "estorbo_peluche",
       "estorbo_caja", "estorbo_bolsa", "estorbo_ropa", "estorbo_persona", "estorbo_cesto"]
COMBIS = [{}, {"detector": "propio"}, {"detector": "propio", "umbral_propio_nota": 0.44}, {"detector": "propio", "umbral_propio_nota": 0.56},
          {"detector": "gdino+propio", "gdino_tipos": NO_APPLE + EST}, {"detector": "gdino+propio", "gdino_tipos": NO_APPLE + EST, "umbral_propio_nota": 0.44},
          {"detector": "gdino+propio", "gdino_tipos": NO_APPLE + EST, "umbral_propio_nota": 0.56},
          {"detector": "gdino+propio", "umbral_propio_nota": 0.5}, {"detector": "gdino+propio", "umbral_propio_nota": 0.6}]


def log(*a):
    l = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(l, flush=True)
    open(os.path.join(R, "reanudar.log"), "a", encoding="utf8").write(l + "\n")


def codigo():
    z = os.path.join(R, "noche.zip")
    urllib.request.urlretrieve("https://codeload.github.com/PolAzabal721/Nexora_Web/zip/refs/heads/subir-video?t=%d" % time.time(), z)
    tmp = os.path.join(R, "tmp_noche"); shutil.rmtree(tmp, ignore_errors=True); zipfile.ZipFile(z).extractall(tmp)
    dst = os.path.join(R, "codigo_noche"); shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(tmp, os.listdir(tmp)[0], "programa"), dst); shutil.rmtree(tmp); os.remove(z)
    cfg = json.load(open(os.path.join(dst, "config.ejemplo.json"), encoding="utf8"))
    cfg.update(trabajos=os.path.join(R, "trabajos"), umbral_propio=0.3, modelo_propio=os.path.join(DATOS, "modelo_mejor.pth"))
    json.dump(cfg, open(os.path.join(dst, "config.json"), "w"), indent=1)
    return dst


if __name__ == "__main__":
    dst = codigo(); log("código al día en", dst)
    for k in range(4):   # 2) descargas (en segundo plano)
        subprocess.Popen([PY, "-u", os.path.join("banco", "entreno", "preparar.py"), os.path.join(DATOS, f"parte{k}"), "2700", "25", str(k), "4"],
                         cwd=dst, stdout=open(os.path.join(R, f"preparar{k}.out"), "a"), stderr=subprocess.STDOUT, env=ENV)
    log("descargas relanzadas")
    if "ENTRENADO" not in open(os.path.join(R, "entrenar.out"), encoding="utf8", errors="ignore").read():   # 3) entrenamiento
        log("sigo el entrenamiento")
        subprocess.run([PY, "-u", os.path.join("banco", "entreno", "entrenar.py"), DATOS, "6"], cwd=dst,
                       stdout=open(os.path.join(R, "entrenar.out"), "a"), stderr=subprocess.STDOUT, env=ENV)
    log("entrenamiento terminado")
    subprocess.run([PY, "-u", os.path.join("banco", "owl_precalcular.py"), "propio", os.path.join(DATOS, "modelo_mejor.pth")], cwd=dst,   # 4)
                   stdout=open(os.path.join(R, "propio_precalc.out"), "w"), stderr=subprocess.STDOUT, env=ENV)
    log("detector propio pasado por las 40 casas")
    subprocess.run([PY, "-u", os.path.join("banco", "comparar.py"), json.dumps(COMBIS)], cwd=dst,
                   stdout=open(os.path.join(R, "comparar_propio.out"), "w"), stderr=subprocess.STDOUT, env=ENV)
    if os.path.exists(os.path.join(R, "comparar.json")): os.replace(os.path.join(R, "comparar.json"), os.path.join(R, "comparar_propio.json"))
    log("COMPARACIÓN TERMINADA")
