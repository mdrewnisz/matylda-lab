# Kot kontrolny: limit decyzji po nocy i zapas odłożonych tez (28.12.2026)

Pull request 40 zmienia nocny cykl: po nocy może czekać najwyżej 10 decyzji, a nadmiar tez trafia do `zapas.json` i wchodzi w następne noce (stan ZAPAS).
Bez tej poprawki kot dałby weto pierwszej uczciwej nocy z nadmiarem, bo nie znał ani pliku, ani stanu.

## Czego kot teraz pilnuje
- Po nocy czeka najwyżej limit decyzji (albo tyle, ile czekało przed nią). Obowiązuje od 29.12.2026 (`limit_po_nocy_od`); wcześniejsze noce liczył kod, który sprawdzał limit tylko przed cyklem.
- Kolejność: hamulec, zapas, świat wyczerpany, cykl. Noc z zapasem nie rusza rdzenia i nie zmienia historii cykli.
- Każda teza z zapasu po nocy jest w magazynie, ma prawdziwy powód odrzucenia albo nadal czeka w zapasie, w niezmienionej postaci.
- Odłożyć wolno tylko tezę, która się nie mieści: kolejka jest pełna, a teza nie należy do grupy, która już czeka.
- Noc z hamulcem i zapis decyzji nie ruszają zapasu.

Reguły są zapisane osobno od kodu nocy; kot nadal nie importuje rdzenia. Zdania i pola nowych plików poznał z 32 czystych historii (ziarno 10).

## Wyniki (WYNIK, symulacja na kodzie z PR 40, ziarno 13)
| Co | Wynik |
|---|---|
| Uczciwe historie (34, razem 478 commitów, w tym 44 noce z zapasem) | 0 wet, 0 uwag |
| Losowe usterki | 198/200 samym kotem, 199/200 z powtórką nocy; obecne zabezpieczenia 24/200 |
| Celowe usterki, które kot ma widzieć sam (23 rodzaje po 5) | 115/115 |
| Teza odłożona w tej samej nocy, zgubiona albo podmieniona spójnie we wszystkich plikach (2 rodzaje po 5) | kot sam 0/10, powtórka nocy 10/10 |
| Powtórka 16 uczciwych nocy (6 cykli z nadmiarem, 4 z zapasem, 1 hamulec z zapasem, 5 zwykłych) | 16/16 zgodnych |
| Prawdziwa historia 21–28.12 | bez zmian: 0 wet, ta sama 1 nieszkodliwa uwaga |

Niewykryta losowa usterka: przestawiony znak w dacie utworzenia sesji (`sesja.json: utworzona`).

## Ograniczenia
- Próbę policzono przed dołączeniem PR 41 (zgoda z komentarza GitHuba i nowe dozwolone pliki). Po dołączeniu powtórzono testy kota i ocenę prawdziwej historii, nie całą próbę.
- Spójnie zgubioną tezę z tej samej nocy widać tylko w powtórce, więc patrol trzeba uruchamiać z `--python`. Od następnej nocy kot porównuje zapas sam.
- Usterki wymyślił ten sam autor, który pisał reguły. Niezależnego ataku na te reguły nie było.
- Symulacja zna tylko H = łączna, rząd 3. Prawdziwej nocy z zapasem jeszcze nie było, bo nocny cykl jest wyłączony.
- Pierwsze dwa przebiegi (ziarna 11 i 12) przerwano z powodu błędów w generatorze usterek, nie w kocie. Ich wyników nie użyto.
