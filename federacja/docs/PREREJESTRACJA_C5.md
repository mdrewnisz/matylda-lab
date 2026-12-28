# Prerejestracja C5: federacja adaptacyjna i statyczna

**Status: ZAMROŻONA 28.12.2026** decyzją człowieka z 13:30 UTC („Tak, zamroź szkic i uruchom”). Ziarna właściwe nie były wcześniej użyte. Pilot (ziarna 900–902, `wyniki/2026-12-28/pilot_c5.jsonl`) sprawdzał tylko, czy całość działa; po ziarnach 900–901 wydłużono kolejkę „zastoju” i ustalono próg reakcji 3/4.

Zmiany między szkicem pokazanym człowiekowi a zamrożeniem: portfel liczy każdą tezę raz (tu kolejki są rozłączne, więc bez wpływu), poprawki po ataku autora, zdanie o tezach banalnych i zasada awarii technicznej poniżej. Pytanie, ziarna, miary i progi bez zmian.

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
- Kod liczący werdykt: `python -m federacja.eksperyment_c5 analiza`.
- **Awaria techniczna:** przebieg przerwany przed zapisaniem wyniku wolno powtórzyć na tym samym ziarnie, z odnotowaniem w raporcie. Zapisanego wyniku się nie powtarza.
- Skrypt nie pokazuje wyników w trakcie i nie rusza, jeśli choć jeden skrót się nie zgadza.

### Skróty zamrożonego kodu (sha256)
| Plik | Skrót |
|---|---|
| `portfel.py` | `eede00073438e0c7e38adbd0909799c3c7249da72d0f3e35b59017cd5ae977fd` |
| `eksperyment_c5.py` | `b3d96a89a6b6f572c8586b4f9d122dada0cad7747f02077c55a86acfd29e1524` |
| `programy/_proba.py` | `1c67e6c9bb29796f0ef839ed4a0ad51f759120398e4742016f85f76619e5867b` |
| `symulacja_c5.py` | `b69e96b4cc2eb600854fb49509e9d4fca0d2a3cacf28d19b039174464800792a` |
| `proba.py` | `269464a8aac7169d2e5ed01cad34d7eb2f86965bf6d7239c03fd3469d98bc765` |
| `rada.py` | `23a21c895aee3a4dcf0322f5ed5f13c7a78a77c2f14a09966dd4af7d38122cf8` |
| `brama.py` | `0f94501b11ad45c6ae99dea4635be5c55c82384071bc16b8c939b7761ff054b1` |
| `polityka.py` | `d32bb52ce249fc7227f1f292b98bf96b096574714b23ee81410e0d43777d5b2c` |
| `pamiec.py` | `86965da40789b973e3e9c61f7ce3ee61c137675c47a977230fdd69e0774ed047` |
| `izolacja.py` | `648ebd907c39398a7f5f698ae3d5ecea0dfde6b505f0bfdb13ecb0938e934ff8` |
| `proces.py` | `4b12c786f28b7f9a79ff7da608671f72a44482785162d7a1f33eca0e2de651e7` |
| `kot_federacji.py` | `59dd8accdfa91031314457bbffbc74323b41f0b721c192fd71ff6f599c3936ce` |
| `wykonawcy/wlasne.py` | `b8fc6b2c04ee9766c74f86109a53cd4059b1474be3e2440453d8beb82d36071a` |
| `wykonawcy/polgrupy_swiat.py` | `8e8250f350bd2b4111112cb6b476ff27cf4a6fd20eb9fe89a7bf2b2319c69972` |
| `karta.json` | `fd876af88410e0f314c34f2bda67b22cc016e137bad2d8ae8aba17337336af97` |

## Co już wiadomo z symulatora
Założone wydajności, więc to nie jest dowód na rzecz hipotezy. Parametry reguły dobrano na ziarnach 0–99, sprawdzono na 1000–1199 (`wyniki/2026-12-28/symulacja_c5.json`; to ziarna symulatora, niezależne od ziaren eksperymentu).
- **WYNIK:** w układzie z hipotezy zysk +13%, przy późnym zastoju najlepszego +9%, przy równych programach 0%.
- **WYNIK NEGATYWNY:** ostrożniejsza reguła (ocena z 3 rund, zmiana co 2) traciła 22% (ziarna 0–199), gdy wydajność programów szybko się zmienia. Adaptacja może szkodzić, a reguła jest wrażliwa na parametry.
- **WNIOSKOWANIE:** zysk ogranicza karta: budżet programu (500 s) i sufit rundy (120 s) nie pozwalają oddać wszystkiego najlepszemu. Wyrocznia znająca przyszłość ma w tym układzie około 50% więcej niż równy podział.

## Czego ten eksperyment nie pokaże
Kolejki są zadane z góry, więc sprawdza on rozdział czasu, a nie to, czy federacja umie sama wybrać dobry kierunek. Wynik nie przenosi się na inne układy ani na prawdziwe programy bez osobnej próby.
