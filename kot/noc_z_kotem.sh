#!/usr/bin/env bash
# Noc Matyldy za zgodą kota: pobierz dziennik kota → `kot wolno` → matylda-stan/noc.sh. Kod 4: kot nie pozwala, stan pozostaje nietknięty.
# Użycie: kot/noc_z_kotem.sh ../matylda-stan [opcje dla noc.sh]
set -euo pipefail
LAB="$(cd "$(dirname "$0")/.." && pwd)"
STAN="$(cd "$1" && pwd)"; shift
GALAZ="${KOT_GALAZ:-claude/project-thread-g4ejtg}"       # gałąź z dziennikiem kota w matylda-stan
PAM="$(mktemp -d)"; trap 'rm -rf "$PAM"' EXIT
git -C "$STAN" fetch -q origin main:refs/remotes/origin/main "$GALAZ:refs/remotes/origin/$GALAZ"
git -C "$STAN" show "origin/$GALAZ:kot/dziennik.jsonl" > "$PAM/dziennik.jsonl"     # brak dziennika = błąd = brak nocy
(cd "$LAB" && python3 -m kot wolno --pamiec "$PAM" --stan "$STAN")
"$STAN/noc.sh" "$LAB" "$@"
