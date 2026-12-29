# Wynik eksperymentu C5 (28.12.2026)

**Werdykt według zamrożonej reguły: ADAPTACYJNA LEPSZA w tym układzie.**

| Miara | Statyczna | Adaptacyjna |
|---|---|---|
| rozstrzygnięte tezy na przebieg | 89,2 | 101,6 |
| zużycie procesora | punkt odniesienia | −0,6% (dopuszczalne ±5%) |
| tezy na sekundę | punkt odniesienia | **+14,6%** (próg +10%) |
| wygrane pary | 0 z 12 | 12 z 12 (p = 0,0002, próg 0,05) |

12 par, ziarna 1000–1011, każda uruchomiona raz. Bez weta kota, awarii i powtórek. Skróty kodu zgodne z prerejestracją także po zakończeniu. Zysk w pojedynczych parach: od +8,9% do +27,6%.

Miary drugorzędne: reakcja na zastój po 0–1 rundy we wszystkich parach; średnio 1,6 błędnej zmiany podziału na przebieg; przesunięte średnio 5,9 s z puli 96 s.

## Co z tego wynika
- **WYNIK:** przy tej samej puli obliczeń federacja, która sama przesuwa czas, rozstrzygnęła w tym układzie więcej tez.
- **WNIOSKOWANIE:** zysk bierze się z odebrania czasu programowi w zastoju. Układ był pod to zbudowany: jeden program zawsze stoi, drugi zawsze ma pracę. Symulator zapowiadał dla niego +13%.
- **HIPOTEZA, niesprawdzona:** podobny zysk wystąpi w prawdziwych programach.

## Czego to nie pokazuje
- Że federacja umie sama wybrać kierunek badań. Kolejki tez były zadane z góry.
- Że adaptacja pomaga zawsze. W symulatorze przy równych programach zysk wynosił 0%, a ostrożniejsza wersja reguły traciła 22%, gdy wydajność szybko się zmieniała.
- Że wyniki są cenniejsze. Każda teza liczyła się tak samo, także banalna.
- Niezależności: regułę, eksperyment i analizę napisał ten sam autor. Powtórzenie przez nowego agenta na ziarnach 1100–1111 wykonano 29.12.2026: +13,1%, 12 z 12 par (`ATAK_NIEZALEZNY_C2-C5.md`).

Portfel pozostaje wyłączony. Dane: `wyniki/2026-12-28/eksperyment_c5.jsonl`, analiza: `eksperyment_c5_analiza.json`, plan: `PREREJESTRACJA_C5.md`.
