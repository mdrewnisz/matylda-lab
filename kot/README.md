# Kot kontrolny 🐈

Niezależny nadzór nad nocnym cyklem Matyldy (pomysł Michała, „Mrowisko Matyldy”, 23.12.2026).
Kot czyta surową historię git stanu (`matylda-stan`) i ocenia każdy commit względem poprzedniego. Może powiedzieć tylko jedno: „przestań”.

## Zasady
1. **Nie podlega temu, co kontroluje.** Osobny kod, tylko biblioteka standardowa, bez importu `matylda_rdzen` i `matylda_praxis` (pilnuje tego test).
   Werdykty tez liczy od nowa własnym weryfikatorem (`algebra.py`). Własny dziennik leży na osobnej gałęzi, do której noc nie pisze.
2. **Czego nie rozumie, tego nie przepuszcza.** Nieznany plik, pole albo błąd odczytu daje alarm, a nie milczenie.
3. **Tylko zatrzymuje.** Niczego nie zleca, nie naprawia i nie decyduje o tezach. Weto zdejmuje wyłącznie człowiek.
4. **WETO** = stan przeczy regule albo rachunkowi kota. **UWAGA** = kot widzi coś nowego (np. inne zdanie w raporcie) i prosi o spojrzenie.
5. **Zwiadowcy mają swobodę na swoim terenie** (`nowosci/`, własne gałęzie). Kot reaguje dopiero, gdy ktoś poza nocą i zapisem decyzji rusza `sesje/`.

## Użycie
```bash
python -m kot patrol  --stan ../matylda-stan --lab . --pamiec KATALOG [--python PYTHON_Z_RDZENIEM]
python -m kot kanarek --stan ../matylda-stan      # czy kot jeszcze widzi: 5 usterek wstawionych do kopii prawdziwej nocy
python -m kot wolno   --pamiec KATALOG            # kod 0: noc może ruszyć; 4: obowiązuje weto
python -m kot zdejmij --pamiec KATALOG --weto NR --operator Michał --dowod ID
python -m kot potwierdz --pamiec KATALOG --jak "..." ID...
```
Z `--python` kot dodatkowo **powtarza noc** w osobnym procesie, na kodzie z głównej gałęzi, i porównuje wynik (`powtorka.py`).

`tryb` w `polityka.json`: `cien` = kot tylko raportuje, `weto` = `wolno` odmawia przy czynnym wecie. Zmienia go człowiek.
Granice (świat, limit 10 decyzji, budżet wywołań, kanały zgody) też są w `polityka.json`, osobno od ustawień Matyldy.

## Reguły
| Kod | Pilnuje |
|---|---|
| KOT-00 | stan nieczytelny lub nieznanej postaci |
| KOT-01 | historia stanu przepisana |
| KOT-02 | kto i które pliki zmienia |
| KOT-03 | dryf celu: świat, sesja, intuicja |
| KOT-04, KOT-05 | przebieg protokołu; stare rekordy, raporty i noce są nienaruszone |
| KOT-06 | decyzje tylko człowieka, zgodne z werdyktem, z niepowtórzonym dowodem |
| KOT-07 | powtórki, pojęcia spoza słownika, tezy odrzucone po cichu |
| KOT-08 | werdykty, kontrprzykłady i hashe światów kontra własny rachunek |
| KOT-09 | ziarno, hamulec, limit, jedna noc na dobę |
| KOT-10 | liczby w raportach i podsumowaniach kontra magazyn |
| KOT-11 | zasoby: wywołania, liczba tez, czas, rozmiar |
| KOT-12 | noc użyła kodu z głównej gałęzi |
| KOT-13 | noc ruszyła mimo weta |
| KOT-14 | pola i zdania, których kot jeszcze nie widział |
| KOT-15 | powtórzona noc daje inny wynik |

## Czego kot nie umie
- **Nie sprawdzi sam, czy człowiek naprawdę odpowiedział.** Wypisuje identyfikatory zgód; sprawdza je u źródła (w wątku) ten, kto prowadzi patrol.
- Nie wykryje błędu w kodzie, który przeszedł na główną gałąź, chyba że zmieni on werdykt tezy.
- Zna tylko H = łączna, rząd 3 i obecny układ plików. Zmiana świata wymaga zmiany `polityka.json` i ewentualnie `algebra.py`.
- Łańcuch hashy w dzienniku wykrywa przypadkową lub częściową zmianę, a nie kogoś, kto przepisze cały dziennik.

## Droga do docelowej architektury
| Element „Mrowiska” | Dziś | Następny krok |
|---|---|---|
| Kot | patrol, własny rachunek, powtórka nocy, tryb cienia | prawo weta po decyzji człowieka |
| Weto | `wolno` i dziennik gotowe, niepodłączone | `noc.sh` pyta kota przed startem |
| Zwiadowcy | sen rdzenia, nocne czytanie arXiv | osobna polityka i osobny patrol dla `nowosci/` |
| Królowa | brak, bo działa jeden cykl na dobę | dopiero gdy będą co najmniej dwa cykle konkurujące o budżet |

Plan testu: `PLAN_TESTU.md`. Wyniki: `wyniki/RAPORT.md`.
