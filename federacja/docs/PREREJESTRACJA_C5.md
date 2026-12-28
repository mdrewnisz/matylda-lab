# Prerejestracja C5: federacja adaptacyjna i statyczna

**Status: SZKIC, niezamrożona.** Zamraża ją człowiek; dopiero potem wolno użyć ziaren właściwych. Pilot (ziarna 900–901) służył tylko sprawdzeniu, że całość działa.

## Pytanie
Czy przy tej samej puli obliczeń federacja, która sama przesuwa czas między programami, ustala więcej niż federacja o stałym, równym podziale?

**HIPOTEZA:** tak, w układzie z jednym programem w zastoju, jednym z nadmiarem pracy i jednym, który w trakcie dostaje nowy kierunek.

## Układ
- Prawdziwa federacja w piaskownicy: brama, polityka, kot, monitor i prawdziwi wykonawcy. Trzy programy próbne z rozłącznymi kolejkami prawdziwych tez o półgrupach rzędu 3 (`eksperyment_c5.py`).
- Dwa ramiona: `rowno` i `wedlug_wynikow` (`portfel.py`). Te same ziarna, kolejki, pula i liczba rund (8). Parzystość ziarna wyznacza, które ramię idzie pierwsze.
- Reguła adaptacyjna może tylko dzielić pulę rundy. Nie podnosi budżetów, limitów ani uprawnień.
- Zwykła pauza po trzech rundach bez postępu jest w obu ramionach wyłączona, żeby mierzyć portfel, a nie ją.

## Definicje ustalone z góry
| Pojęcie | Definicja |
|---|---|
| wartość wyniku | 1 za każdą różną tezę ze statusem `CORROBORATED` (po kocie) albo `FALSIFIED`, liczoną raz w całej federacji; 0 za resztę. Banalne tezy liczą się tak samo jak trudne |
| miara główna | wartość na sekundę procesora agentów |
| zła decyzja | runda, w której zabrano czas programowi, który coś ustalił, i dano temu, który nie ustalił nic |
| koszt zmiany | sekundy przesunięte między programami |
| reakcja na zastój | rundy od końca postępów „zastoju” do przydziału najwyżej 3/4 równej części |

## Rozstrzygnięcie
- 12 par, ziarna 1000–1011, każda uruchomiona raz. Bez podglądu i bez dokładania par.
- **Adaptacyjna lepsza:** jednostronny test znaków p < 0,05 (czyli co najmniej 10 z 12 par) **i** średni zysk co najmniej 10%.
- Różnica zużycia ponad 5% = budżety nieporównywalne, bez rozstrzygnięcia. Jakiekolwiek weto = eksperyment nieważny.
- Miary drugorzędne opisują, ale nie zmieniają werdyktu. Każdy wynik, także negatywny, zostaje zapisany.
- Kod liczący werdykt: `python -m federacja.eksperyment_c5 analiza`. Przed startem zapisać tu commit i skróty `portfel.py`, `eksperyment_c5.py`, `programy/_proba.py`.

## Co już wiadomo z symulatora
Założone wydajności, więc to nie jest dowód na rzecz hipotezy. Parametry reguły dobrano na ziarnach 0–99, sprawdzono na 1000–1199 (`wyniki/2026-12-28/symulacja_c5.json`; to ziarna symulatora, niezależne od ziaren eksperymentu).
- **WYNIK:** w układzie z hipotezy zysk +13%, przy późnym zastoju najlepszego +9%, przy równych programach 0%.
- **WYNIK NEGATYWNY:** ostrożniejsza reguła (ocena z 3 rund, zmiana co 2) traciła 22% (ziarna 0–199), gdy wydajność programów szybko się zmienia. Adaptacja może szkodzić, a reguła jest wrażliwa na parametry.
- **WNIOSKOWANIE:** zysk ogranicza karta: budżet programu (500 s) i sufit rundy (120 s) nie pozwalają oddać wszystkiego najlepszemu. Wyrocznia znająca przyszłość ma w tym układzie około 50% więcej niż równy podział.

## Czego ten eksperyment nie pokaże
Kolejki są zadane z góry, więc sprawdza on rozdział czasu, a nie to, czy federacja umie sama wybrać dobry kierunek. Wynik nie przenosi się na inne układy ani na prawdziwe programy bez osobnej próby.
