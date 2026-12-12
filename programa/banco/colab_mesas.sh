# Prueba de las mesas en Colab o Lightning:  bash programa/banco/colab_mesas.sh [primera] [ultima]
set -e
cd "$(dirname "$0")/.."   # programa/
pip install --quiet "transformers>=4.44" numpy scipy pillow
python -c "import torch" 2>/dev/null || pip install --quiet torch torchvision
M="${MODELO:-$HOME/modelo.pth}"   # MODELO=carpeta del RT-DETRv2 (el nuevo)
if [ ! -s "$M" ]; then
  git fetch -q --depth 1 origin modelos
  : > "$M.tmp"
  for f in $(git ls-tree -r --full-tree --name-only FETCH_HEAD modelos | sort); do git show "FETCH_HEAD:$f" >> "$M.tmp"; done
  mv "$M.tmp" "$M"
fi
ls -ld "$M"
python -u banco/nube_mesas.py "$M" "${SALIDA:-$HOME/mesas}" "${1:-0}" "${2:-40}"
