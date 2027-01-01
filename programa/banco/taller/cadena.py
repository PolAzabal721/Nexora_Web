import sys; sys.path[:0]=["/home/claude/polazabal721/sv/programa","/home/claude/polazabal721/sv/programa/banco"]
from comun import Trabajo
import etapa_escena
t=Trabajo("arkit-"+sys.argv[1]); etapa_escena.ejecutar(t); print("FIN")
