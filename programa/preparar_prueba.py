# Prepara un trabajo de prueba con los datos ya calculados del salón (salta fotogramas y COLMAP)
import os, shutil, json, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import CFG, Trabajo
S = r"C:\Users\Pol\Videos\pillao-render\piso3d\real\salon5\denso2"
txt = os.path.join(S, "sparse_txt"); os.makedirs(txt, exist_ok=True)
if not os.path.exists(os.path.join(txt, "images.txt")):
    subprocess.run([CFG["colmap"], "model_converter", "--input_path", os.path.join(S, "sparse"), "--output_path", txt, "--output_type", "TXT"])
t = Trabajo("prueba-salon")
if not os.path.isdir(t.ruta("fotos")):
    shutil.copytree(os.path.join(S, "images"), t.ruta("fotos"))
t.escribir("colmap.json", {"txt": txt, "fused": os.path.join(S, "fusion.ply"), "dense": S, "imagenes": 0, "total": 0})
t.guardar_estado(id="prueba-salon", nombre="Salón de prueba", altura_techo=2.5, fase="preparado", mensajes=[], peticiones=[], objetos=[])
print("ok", len(os.listdir(t.ruta("fotos"))))
