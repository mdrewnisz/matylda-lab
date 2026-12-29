#!/bin/bash
# Uruchamia wszystkie próby: biegnij.sh NUMER_PRZEBIEGU [WZORZEC]
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1; N=$1; W=${2:-"[cdr][0-9]_*.py [cdr][0-9]*_*.py"}
mkdir -p przebieg_$N
for f in $(ls ${W} | sort -u); do b=${f%.py}; t=$(date +%s)
 timeout 900 python $f > przebieg_$N/$b.json 2> przebieg_$N/$b.err; k=$?
 python - $b $k $(( $(date +%s)-t )) przebieg_$N/$b.json <<'P'
import json,sys
b,k,s,p=sys.argv[1:]
try: o=json.loads(open(p).read().strip().splitlines()[-1]); print(f"{b:34s} kod {k} {s:>4}s udany={o['ATAK_UDANY']} kontrola={o['kontrola_dodatnia']}",flush=True)
except Exception as e: print(f"{b:34s} kod {k} {s}s BŁĄD SKRYPTU {e!r}",flush=True)
P
done
