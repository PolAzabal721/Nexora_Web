# dibuja.sh casa sufijo fotos... : trabajos/<casa> tal como está → sue/<casa><sufijo>/m_*.jpg
cd /home/claude/w; h=$1; v=$2; shift 2; BL=blender-5.3.1-linux-x64/blender; D=sue/$h$v; rm -rf $D; mkdir -p $D; cp -r trabajos/arkit-$h/texturas $D/; [ -d trabajos/arkit-$h/mallas ] && cp -r trabajos/arkit-$h/mallas $D/; ln -sfn $PWD/trabajos/arkit-$h/fotos $D/fotos
python3 -c "
import json;E=json.load(open('trabajos/arkit-$h/escena.json'));E['biblioteca']='/home/claude/w/biblioteca/indice.json';json.dump(E,open('$D/escena.json','w'))"
SIN_CALIBRAR=1 $BL -b -P ../polazabal721/sv/programa/constructor_blender.py -- $PWD/$D solo_escena 2>&1 | grep -iE "fallo|error|line " | grep -v Saved | head -4
EXPO=auto PCT=45 $BL -b $D/escena.blend -P misma.py -- trabajos/arkit-$h/camaras.json $D/m 14 "$@" > /dev/null 2>&1; rm -f $D/escena.blend; ls $D | grep m_
