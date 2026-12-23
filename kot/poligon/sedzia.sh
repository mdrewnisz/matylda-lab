#!/usr/bin/env bash
# Z katalogu kot/poligon: ./sedzia.sh ataki/PLIK.py --ziarna 101 102 103   (kod kota musi być zapisany w commicie)
P="$(cd "$(dirname "$0")" && pwd)"; LAB="$(cd "$P/../.." && pwd)"
PYTHONPATH="$LAB:$LAB/rdzen:$P" exec "${MATYLDA_VENV:-$HOME/.venv-matylda-noc}/bin/python" "$P/sedzia.py" "$P/$1" "${@:2}"
