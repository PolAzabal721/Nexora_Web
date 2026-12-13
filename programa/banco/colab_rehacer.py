# Volver a hacer texturas y render de una casa ya preparada en Colab (los muebles se quedan como están)
#   python programa/banco/colab_rehacer.py [video_id]
import sys, os
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(AQUI))
import tuberia, etapa_escena
from comun import Trabajo

t = Trabajo("arkit-" + (sys.argv[1] if len(sys.argv) > 1 else "41254555"))
etapa_escena.ejecutar(t); tuberia.blender(t, "previa")
print("RENDER OK", t.ruta("resultado"))
