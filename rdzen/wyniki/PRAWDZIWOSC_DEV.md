# Rozpoznawanie prawdziwości kandydatur w puli snu: dewelopment (28.11)

Kontekst: recenzja po ROZMIAR3 (`wyniki/ROZMIAR3_RECENZJA_PO.md` §3–4) pokazała, że efekt `heur_przyrostu` zależy od trafności puli snu
(od 31% do 86% prawdziwych kandydatur), a sama wiedza o prawdzie daje w prawach „zerowych” ok. 90% przewagi wyroczni.
Cel dev: znaleźć sygnał prawdziwości dostępny badaczowi (bez świata i weryfikatora).

Wszystko poniżej to **dane deweloperskie**, nie walidacja. Rząd 3, słownik „literaly”, protokół S-1b (dzień 1 do 300, sen 50, cex_cap 1).
Światy: klasa większych termów, generator praw 9595 (nowy), 12 światów < 300 magm i 12 ≥ 300 magm.
Ziarna: 2090–2099 (dev, 24 światy) i 5000–5009 (potwierdzenie, kolejne 24 światy). Kod: `matylda_rdzen/prawdziwosc_dev.py`, `matylda_rdzen/prawdziwosc.py`.

## 1. Skład puli i proste cechy (krok --log)

Zapisano każdy sen na ścieżce `heur_przyrostu` (24 światy × 10 ziaren, 45 854 kandydatury; plik `prawdziwosc_dev_pule.json.gz`).
Prawdziwych jest 65% kandydatur, w światach od 29% do 100%; udział prawdy maleje z rozmiarem świata.

| Cecha (widoczna dla badacza) | AUC prawdy wewnątrz snu |
|---|---|
| wsparcie A na znanych magmach | 0,51 |
| wsparcie A na obserwacjach (losowe okno) | 0,50 |
| wsparcie A na kontrprzykładach | 0,50 |
| częstość B na znanych | 0,46 |
| źródło „śmiałe” (wsparcie 1) | 0,47 |
| **obalona przez obraz izomorficzny znanej magmy** | **0,21** (czyli 0,79 jako sygnał fałszu) |

**WYNIK (dev):** żadna z prostych cech statystycznych nie odróżnia prawdy od fałszu w obrębie puli (AUC 0,46–0,51).
Wsparcie przesłanki, którego używały dotychczasowe heurystyki, nie niesie tu informacji o prawdzie.

## 2. Sygnał symetrii

Świat W_H to magmy rzędu 3 spełniające równość H, więc jest **zamknięty na izomorfizm**: jeśli m ∈ W_H, to σ(m) ∈ W_H dla każdej permutacji σ zbioru {0, 1, 2}.
Wszystkie 24 pojęcia bazowe są niezmiennicze (sprawdzone testem), a literał a·b=c przechodzi w σa·σb=σc.
Badacz, który zna m, zna więc za darmo do 5 kolejnych magm świata (orbita znanych magm jest średnio 3,7 razy większa od zbioru znanych).

To jest **założenie strukturalne o klasie światów** (świat zadany równością), a nie dostęp do świata. Dotyczy wyłącznie rzędu 3 na pełnym M3:
uniwersum rzędu 4 (U4) jest próbką i nie musi być zamknięte na izomorfizm, więc tam sygnału nie stosujemy.

| | dev (2090–2099) | potwierdzenie (5000–5009) |
|---|---|---|
| kandydatury obalone przez orbitę | 20% puli (wszystkie fałszywe) | 20% puli (wszystkie fałszywe) |
| udział prawdziwych w puli: przed → po filtrze | 0,65 → 0,82 | 0,64 → 0,80 |
| najtrudniejsze światy | ≥ 1400 magm: 0,29–0,41 → 0,55–0,56 | brak światów > 750 magm; najniższy udział po filtrze 0,58 |
| wynikające z obrazów krawędzi potwierdzonych | 1,6% puli, 100% prawdziwych | 1,0% puli, 100% prawdziwych |

Po filtrze orbity proste cechy słabo rozróżniają resztę (AUC 0,38–0,63; najlepsza częstość B: 0,58 dev, 0,63 potw.). Wsparcie przesłanki ma AUC < 0,5 (0,39–0,44): większe wsparcie, mniej prawdy.

## 3. Ramiona (M1 = pole pod krzywą pokrycia TR przy równym budżecie, różnica względem `heur_przyrostu`)

`prz_sym[FE]` = `HeurystykaPrzyrostuSym(filtr=True, ehat=True)`: kandydatury obalone przez orbitę idą na koniec, a Ê (szacowany porządek) liczony jest na orbicie znanych magm.
`prawda_TRh` = ramię kalibracyjne: zna prawdę kandydatur, kolejność z Ê jak `heur_przyrostu` (sufit samego rozpoznawania prawdy).
Ułamek luki = (ramię − heur_przyrostu) / (wyrocznia przyrostu − heur_przyrostu), mediana po światach z luką > 0,3.

| Ramię − heur_przyrostu | dev: śr. M1 | dev: istotnie > 0 / < 0 (z 24) | dev: ułamek luki | potw.: śr. M1 | potw.: > 0 / < 0 | potw.: ułamek luki |
|---|---|---|---|---|---|---|
| heur_grafu (stara domyślna) | −1,52 | 1 / 15 | −0,39 | −1,31 | 1 / 15 | −0,83 |
| wyrocznia przyrostu (bramka) | +1,76 | 19 / 0 | 1,00 | +1,50 | 19 / 0 | 1,00 |
| prawda_TRh (sufit prawdy) | +1,03 | 18 / 1 | 0,75 | +0,97 | 17 / 0 | 0,71 |
| prz_sym[F] (tylko filtr) | +0,76 | 20 / 0 | 0,43 | +0,86 | 18 / 0 | 0,53 |
| prz_sym[E] (tylko Ê na orbicie) | +0,55 | 20 / 0 | 0,33 | +0,62 | 18 / 0 | 0,39 |
| **prz_sym[FE]** | **+0,83** | **20 / 0** | **0,42** | **+0,98** | **19 / 0** | **0,60** |

Runda 2 (te same światy i ziarna dev, `--r2`): mnożniki przyrostu P̂ (stałe 0,5 i 0,2, kalibracja z własnej historii badacza, 0,5 + 0,5·f_B)
oraz dopisanie obrazów potwierdzonych krawędzi do Ê zmieniają średnie M1 o ≤ 0,06. **WYNIK NEGATYWNY (dev)** dla wag P̂: nic nie dodają ponad filtr.
Do walidacji idzie najprostszy wariant FE, bez wag.

## 4. Ustalenia

| Ustalenie | Status |
|---|---|
| Proste cechy statystyczne kandydatury (wsparcie, częstości, źródło) nie rozpoznają prawdy w puli (AUC 0,46–0,51) | WYNIK (dev, 48 światów) |
| Orbita izomorfizmów znanych magm obala za darmo 20% puli; udział prawdy rośnie z ok. 0,65 do ok. 0,81 | WYNIK (dev + potw.) |
| prz_sym[FE] lepsza od heur_przyrostu w 20/24 i 19/24 światach, nigdzie istotnie gorsza; zamyka 0,42–0,60 luki | WYNIK deweloperski (do walidacji) |
| Sufit samej prawdy przy kolejności Ê: 0,71–0,75 luki; filtr orbity osiąga ok. 60–80% tego sufitu | WNIOSKOWANIE (dev) |
| Wagi P̂ ponad filtr nie pomagają | WYNIK NEGATYWNY (dev) |
| Reszta niepewności po filtrze (ok. 20% fałszu) wymaga innego sygnału niż statystyka puli | HIPOTEZA |
| Ten sam filtr w samym śnie (przycinanie puli zamiast kolejności) dałby dodatkowy zysk także innym ramionom | SPEKULACJA (zmienia protokół; poza testem) |

## 5. Ziarna i światy

Zużyte: 2090–2099 (dev, światy 1–12 obu przedziałów z generatora 9595), 5000–5009 (potwierdzenie, światy 13–24), 2090–2095 (próba runnera walidacji na światach dev).
Od tego testu rdzeń używa bloku 5000+ (pule 2000–3999 zajmuje benchmark GSI). Generator praw 9595 zużyty na dev.
