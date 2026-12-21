# Nowości: Matylda sprawdza tezy z nowych prac (próba 22–28.12.2026)

Decyzja Michała z 21.12.2026: algebra i grafy, 7 nocy, osobno od nocnego cyklu rdzenia.

| Kto | Co robi | Czego nie może |
|---|---|---|
| Model językowy (zadanie Claude) | wybiera prace, przekłada tezy na język `nowosci`, ocenia nowość wariantów | nadać statusu tezie |
| `matylda_rdzen.nowosci` (bez modelu i sieci) | sprawdza tezę, nadaje status, wyprowadza warianty | uznać tezy za udowodnioną |
| Człowiek | decyduje, co badać dalej | |

Zakres jest pełny: grafy rzędu ≤ 8 (13 598), półgrupy rzędu ≤ 5 (2 133), grupy rzędu ≤ 15 (28). `python -m matylda_rdzen.nowosci slownik` wypisuje pojęcia.
Stan leży poza tym repozytorium (`matylda-stan/nowosci`): `prace.json`, `noce/`, `raporty/`, `oceny/`. Nic nie trafia do magazynu Praxis.

## Ograniczenia
- „Nieobalona” w tak małym zakresie to słaby sygnał. Przykład z nocy zerowej: wariant „minimalny stopień ≥ 2 i rząd > 4 ⇒
  gęstość zbiorów spójnych ≤ 5/6 − 6/(5n)” przeszedł 8021 grafów, a jest fałszywy; najmniejszy znany nam kontrprzykład
  (dwie kliki K12 połączone ścieżką) ma rząd 66.
- Wariant może być znany. Z tej samej nocy: „graf hamiltonowski ⇒ gęstość > 1/2” jest prawdą, ale wynika z twierdzenia
  o grafach 2-spójnych podanego w pracy, z której wyszła teza (arXiv:2612.30373).
- Przekład bywa błędny, dlatego obalone twierdzenie z pracy dostaje uwagę „sprawdź przekład”.
