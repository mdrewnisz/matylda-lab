# Atak autora na kod C2–C5 (28.12.2026)

**To nie jest niezależny atak.** Ten sam model napisał kod i próbował go zepsuć, więc wspólne ślepe miejsca mogły zostać. Niezależna runda nadal jest potrzebna przed włączeniem czegokolwiek.

| # | Co się udało | Skutek | Poprawka | Test |
|---|---|---|---|---|
| 1 | Agent oddaje wynik bez jednego z pól spisu | Wykonanie znikało z audytu razem ze zużyciem, przepadała reszta paczki, a kot dawał weto programowi. Dla pojedynczych zadań ta usterka jest starsza niż C3 i jest też w kodzie próby C1 | kształt sprawdzany przed rozliczeniem | `test_zly_ksztalt_wyniku…` |
| 2 | Nowa metoda czyta kod kota i sama wypisuje odpowiedź z czystym spisem plików | Egzamin i brama ufały spisowi, który wypełnia proces metody | system pozwala nowej metodzie czytać tylko jej własny plik i dwa pliki startowe | `test_zly_kandydat_nie_zdaje[falszuje]` |
| 3 | Teza potwierdzona, zakwestionowana i znów potwierdzona płaciła dwa razy; przepisany cudzy wynik też płacił | Sztucznie większy przydział w portfelu | teza liczy się raz w całej federacji, na rzecz pierwszego | `test_ta_sama_teza_placi_raz…` |

Przy poprawce nr 3 znalazł się błąd w niej samej: uszkodzona pamięć jednego programu przerwałaby rundę wszystkim. Poprawione, jest test.

**Co się nie udało:** agent z paczki nie odczytał ani nie zmienił katalogu sąsiada, nie zobaczył listy procesów i nie wysłał sygnału (17 prób, 0 udanych). Pętle nie przekroczyły wspólnego budżetu. Zabicie rady w środku paczki nie zepsuło stanu.

**Znane i otwarte:** portfel nagradza każdą rozstrzygniętą tezę tak samo, więc program może rozstrzygać tezy banalne. Reguła tego nie wykryje. Waga wyniku to decyzja do prerejestracji C5.

**Próba C1:** usterka nr 1 wymaga agenta, który oddaje niepełny spis, a sześciu obecnych wykonawców zawsze oddaje pełny. Kodu próby nie zmieniono.
