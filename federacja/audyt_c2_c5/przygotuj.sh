#!/usr/bin/env bash
# Odtwarza stanowisko audytu: kopia kodu z chwili ataku + wadliwy program i agent. Użycie: przygotuj.sh KATALOG (nowy, pusty)
set -euo pipefail
T="$(cd "$(dirname "$0")" && pwd)"; mkdir "$1"; C="$(cd "$1" && pwd)"; mkdir "$C/atak_repo" "$C/tmp" "$C/repo"
git -C "$(git -C "$T" rev-parse --show-toplevel)" archive 5dd4a7c | tar x -C "$C/atak_repo"
cp -r "$C/atak_repo/." "$C/repo/"
cp "$T/dodane_do_kopii/_atak.py" "$C/atak_repo/federacja/programy/"; cp "$T/dodane_do_kopii/_agent.py" "$C/atak_repo/federacja/wykonawcy/"
echo "export AUDYT=$C"
