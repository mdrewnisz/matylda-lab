# Recenzja po wyniku: PRAWDZIWOSC4 (prz_sym vs heur_przyrostu, rząd 4 na U4S)

Recenzję pisał niezależny, wrogi recenzent, nie autor eksperymentu. Przedmiot: `PREREJESTRACJA_PRAWDZIWOSC4.md` (zamrożona w f6ef1f3), runner `matylda_rdzen/prawdziwosc4_walidacja.py`,
wynik `wyniki/prawdziwosc4_walidacja.{json,log}` (commit 5e9fb84), recenzja przed (`wyniki/PRAWDZIWOSC4_RECENZJA_PRZED.md`).
Przebiegi pętli w tej recenzji: **tylko ziarna 5250–5259** (10 ziaren, zarezerwowane w §5 na recenzję po), 5 praw × 6 ramion = 300 przebiegów przez `prawdziwosc4_walidacja.zbierz(..., procesy=3)`, 129 s.
Skrypt diagnostyki: scratchpad (`po.py`, wynik `po.json`), poza repozytorium. Kodu ani innych plików nie zmieniałem. `tests/test_u4s.py` przechodzi.

Poziomy pewności: WYNIK / WNIOSKOWANIE / HIPOTEZA / SPEKULACJA / WYNIK NEGATYWNY.

---

## 1. Integralność: werdykt **ZACHOWANA**

- **Commit wyniku** (WYNIK): `git diff f6ef1f3 5e9fb84 --stat` pokazuje tylko `wyniki/prawdziwosc4_walidacja.json` i `.log` (1 874 linii dodanych). Kod, prerejestracja i lista praw się nie zmieniły. Drzewo `rdzen/` jest czyste.
- **Hashe** (WYNIK): pole `commit` w JSON to f6ef1f3, czyli runner szedł na zamrożonym drzewie. Wszystkie 23 hashe z `kod_sha256` zgadzają się z plikami w f6ef1f3 i w HEAD oraz z mapą `SHA` w runnerze. Lista `KOD` zawiera już `heurystyki4.py`, `heur4_dev.py` i `__init__.py`, więc poprawka B2 z recenzji przed weszła.
  Runner ma hash 0cba47a3…, zgodny z RUNNER_SHA256 w §9. Prerejestracja ma hash 459b98cb…, zgodny z f6ef1f3. U4S ma hash aa5ccbed…, a lista praw e56e8370…; oba zgadzają się z §1 i §2.
- **Jedno uruchomienie** (WNIOSKOWANIE): między zamrożeniem (08:39) a commitem wyniku (08:53) minęło 14 minut. To zgadza się z czasem jednego przebiegu 2 880 uruchomień, który recenzja przed szacowała na 12–20 min. Wcześniejszego uruchomienia z usuniętym wynikiem nie da się wykluczyć z samego repozytorium (runner nie prowadzi rejestru prób). Czas na to nie wskazuje. Ryzyko resztkowe jest niskie.
- **Reguła zastąpienia** (WYNIK): w walidacji prawo 2 `((x*y)*((x*x)*x))=y` miało pulę 0,75 < 0,9, więc jest nieważne. Pozostałe 11 praw jest ważnych. Runner bierze `wazne_all[:10]`, więc wchodzi rezerwa 1, a rezerwa 2 zostaje niewykorzystana. To zgadza się z §2 („prawo nieważne zastępuje rezerwa w kolejności”) i z §4.
  Ważność liczono wyłącznie z puli 1. snu ramienia BAZY. Dzień 1 jest wspólny dla wszystkich ramion (`roznice` sprawdza to asercją), więc nie zależy od ramienia testowanego. Kryterium mediany snu ≥ 10 dotyczyło tylko kwalifikacji, zgodnie z §2.
  Uwaga: prawo 1 ma pulę **dokładnie 0,9** (36/40) i weszło na granicy (≥).
- **Werdykt z tabeli §4** (WYNIK): n = 10, próg 0,6·n = 6. Gorsza 0 < 6, bramka 10 ≥ 6, lepsza 10 ≥ 6, więc `kategoria` daje „lepsza”. Werdykt zależy od praw w małym stopniu: kategoria nie zmieniłaby się nawet bez czterech dowolnych praw.

## 2. Poprawność

- **Dostęp do informacji** (WYNIK, z czytania kodu): `prz_sym`, `sym_F` i `sym_E` są tworzone bez obiektu świata (`HeurystykaPrzyrostuSym(filtr, ehat)`). `ocen` korzysta tylko z `ctx.pamiec` (nazwy, definicje pojęć na całym uniwersum, krawędzie potwierdzone), z `ctx.znane_magmy` (obserwacje i kontrprzykłady, `fazy.py:95`) i z `u4s.obrazy()`. Ta ostatnia tablica to permutacje uniwersum, niezależne od H.
  Świat (`sw.world`) widzą tylko `wyrocznia_przyrostu`, `prawda_TRh_orb` i opakowanie `_Sklad`. `_Sklad` tylko loguje i zwraca oceny wewnętrznej intuicji bez zmian. Przecieku nie znalazłem.
  Jedyną wiedzą spoza obserwacji jest założenie strukturalne, że świat jest zamknięty na izomorfizm. Na U4S jest ono prawdziwe z konstrukcji (zob. §3c).
- **`prawdziwe_obalone_BLAD`** (WYNIK): 0 we wszystkich 12 prawach × {BAZA, TEST} w walidacji. Sumy po wszystkich snach z 40 ziaren wynoszą 0. W mojej diagnostyce (5250–5259) jest 0 we wszystkich 6 ramionach i 5 prawach.
  Zastrzeżenie (WNIOSKOWANIE): kontrola nie mierzy zachowania heurystyki. `_Sklad` liczy orbitę znanych magm niezależnie od ramienia, więc sprawdza własność uniwersum (orbita(W) ⊆ W). To test zamknięcia U4S i konstrukcji świata, nie „ostrożności” odsiewu. Przy zamkniętym U4S BŁĄD = 0 jest logiczną koniecznością. Do tego `sklad_puli` w JSON zawiera tylko BAZĘ i TEST; sym_F i sym_E nie są tam logowane, w diagnostyce też dają 0.
- **Równy budżet** (WYNIK): wszystkie ramiona mają ten sam BUDZET_DNIA = 300, BUDZET_SNU = 50 i to samo czuwanie 1 (`d1`, asercja). M1 liczy pole na [d1, min(wyw_x, wyw_y)].
  W praktyce budżet snu **nie wiąże**. W diagnostyce sen zużywa 14–35 z 50 wywołań, bo pula się wyczerpuje. „Równy budżet” oznacza więc obcięcie do krótszego przebiegu, a nie wspólny limit. Jest to uczciwe, ale znaczy, że M1 mierzy kolejność sprawdzania w niemal wyczerpanej puli.
- **Kruchość** (WNIOSKOWANIE, znane, Z5): `_uniwersum` rozpoznaje U4S po liczbie magm. W tym teście chroni przed tym hash U4S w runnerze. W domyślnej intuicji tej ochrony nie będzie.

## 3. Interpretacja

**a) Wielkość efektu** (WYNIK). M1 (prz_sym − BAZA, średnia ± CI95) wynosi według kolejności analizy: 0,03 · 1,90 · 2,74 · 0,42 · 1,39 · 0,94 · 1,52 · 3,71 · 1,38 · 1,65. Ułamek luki do wyroczni przyrostu: 1,00 · 1,00 · 1,00 · 0,87 · 1,00 · 1,07 · 0,86 · 0,95 · 0,86 · 0,76.
Na ziarnach walidacji jest tylko 4 ujemne różnice na 400 par (prawa 6, 7, 10). Jednostką pola jest liczba krawędzi TR, uśredniona na wywołanie.
W diagnostyce (5250–5259) pole BAZY wynosi 62–84 krawędzie, a przyrost prz_sym **0,0–4,7% względnie** (rezerwa 2: +2,3%, prawo 9: +4,7%, prawo 10: +1,1%). Efekt jest więc pewny i konsekwentny, ale bezwzględnie mały. Prz_sym zamyka dużą część luki, a sama luka to kilka krawędzi w końcówce snu (WNIOSKOWANIE).

**b) Prawo 1 `((x*((z*y)*z))*x)=y`** (WYNIK + WNIOSKOWANIE). M1 wynosi 0,03 [0,01; 0,07] przy 35 zerach na 40 ziaren, 5 dodatnich i 0 ujemnych. Etykieta „lepsza” wynika z budowy percentylowego bootstrapu: przy 5 dodatnich i 0 ujemnych P(średnia próbki = 0) ≈ (35/40)^40 ≈ 0,5%, więc dolna granica jest > 0. Na nowych ziarnach 5250–5259 różnica wynosi 0 we wszystkich 10 (oczekiwane ~1,25 niezerowych, zgodne).
Formalnie to „lepsza”, merytorycznie efekt jest pomijalny (≈ 0,04% pola). Kryterium „dolna granica > 0” premiuje prawa z różnicami nieujemnymi, nawet bardzo rzadkimi. To słabość reguły, nie tego wyniku. Bez prawa 1 jest 9/9, więc werdykt się nie zmienia.

**c) Mechanizm: w małych światach orbita odtwarza cały świat** (WYNIK + WNIOSKOWANIE, główne zastrzeżenie). Porównanie średniej orbity znanych magm (ramię BAZY) z |W_H(U4S)|:

| prawo | \|W\| | orbita | orbita/\|W\| | ułamek luki |
|---|---|---|---|---|
| 1 | 48 | 47,7 | 0,99 | 1,00 |
| 3 | 82 | 81,2 | 0,99 | 1,00 |
| 4 | 158 | 151 | 0,96 | 1,00 |
| 5 | 66 | 65,7 | 1,00 | 0,87 |
| 6 | 142 | 136 | 0,96 | 1,00 |
| rez. 1 | 918 | 580 | 0,63 | 0,76 |
| 7 | 1 460 | 664 | 0,45 | 1,07 |
| 8 | 1 344 | 584 | 0,43 | 0,86 |
| 10 | 3 896 | 939 | 0,24 | 0,86 |
| 9 | 4 336 | 1 123 | 0,26 | 0,95 |

W pięciu najmniejszych światach agent po dniu 1 zna (przez orbitę) 96–100% świata. Wtedy odsiew to dokładna wiedza o prawdzie, a Ê na orbicie to Ê na świecie, czyli prz_sym **jest** wyrocznią. W diagnostyce prawa 1 i 2 mają krzywe prz_sym identyczne z wyrocznią w 10/10 ziaren.
W dużych światach (24–63% pokrycia orbitą) efekt utrzymuje się, z ułamkiem luki 0,76–1,07. Mechanizm nie sprowadza się więc do odtworzenia świata. Jego siła zależy jednak od stosunku orbita/|W|. Na U4S ten stosunek jest sztucznie wysoki, bo U4S to domknięcie 7 000-magmowej próbki: świat to kilka–kilkadziesiąt orbit, a jedna widziana magma daje do 24 kolejnych.
W prawdziwym M4 (4^16 magm) albo w większej próbce ten stosunek byłby o rzędy wielkości mniejszy. Skala efektu na U4S **nie przenosi się** na rząd 4 w ogóle (SPEKULACJA co do wielkości poza U4S; kierunek, czyli brak szkody, wynika z logiki filtra i jest WNIOSKOWANIEM).

**d) Ablacja sym_F / sym_E** (WYNIK, opisowo). Efekt niesie głównie **odsiew**. sym_F ma dolną granicę > 0 w 9/10 praw (nie ma jej w prawie 1, gdzie M1 = −0,04 [−0,11; 0,01]) i daje 60–100% efektu FE w 8/10 praw. W prawie 4 F = FE (2,75 wobec 2,74), w prawie 9 3,64 wobec 3,71.
Samo Ê na orbicie (sym_E) jest dodatnie w 9/10 praw (dolna granica > 0), ale wyraźnie mniejsze: 0,18–1,97. Składniki nie sumują się. W prawie 3 F + E = 1,16 < FE = 1,90 (synergia). W prawie 1 F i E osobno dają ≤ 0, a razem dają +0,03.
Diagnostyka potwierdza ten obraz: na rezerwie 2 sym_F = FE = 1,80, sym_E = 1,00; na prawie 9 F 3,60, FE 3,72.
Wniosek (WNIOSKOWANIE): to głównie odsiew fałszu, czyli mniej marnowanych wywołań na kandydatury już obalone przez obrazy znanych magm. Zmiana rankingu przez Ê jest drugorzędna.

**e) Tylko tempo** (WYNIK). Pokrycie końcowe wynosi 0,00 [0; 0] w 8/10 praw. Prawo 4 ma 0,03 [0,00; 0,07], prawo 10 0,03 [−0,23; 0,30]. Stałe okno daje ten sam kierunek co pole. Przewaga dotyczy wyłącznie kolejności i tempa w śnie, nie zasięgu. Zgadza się to z §4 i z rzędem 3.

**f) Granice uogólnienia (B1)** (WNIOSKOWANIE). Wynik obejmuje: U4S (nie U4, nie M4), klasę większych termów (generator 10202), |W| ≥ 20, |TR| ≥ 15, pulę ≥ 90%, medianę snu BAZY ≥ 10, słownik „literaly” i S-1b.
Prawo 2 (wypadło z ważności) pokazuje, gdzie efekt znika. Orbita obala tam tylko 1–5% puli, a różnica na nowych ziarnach wynosi 0,07 [0,00; 0,23] (9/10 zer). Prawa z małą pulą lub prawie samą prawdą w puli nie mają z czego korzystać. Zastosowanie poza tą populacją to **decyzja przy braku sygnału szkody, nie wynik**, tak jak zapisano w §4.

## 4. Diagnostyka na nowych ziarnach 5250–5259

5 praw × 10 ziaren × 6 ramion. Kontrast prz_sym − heur_przyrostu, pole (bootstrap jak w runnerze, n = 10):

| prawo | ważność | prz_sym − BAZA | wyrocznia − BAZA | wyrocznia − prz_sym | sym_F − BAZA | sym_E − BAZA | koniec | ziarna < 0 |
|---|---|---|---|---|---|---|---|---|
| **rezerwa 2** `((y*y)*(y*x))=(y*((y*z)*z))` | 1,0 | **1,80 [1,10; 2,46]** | 2,09 [1,33; 2,81] | 0,25 [0,11; 0,39] | 1,80 | 1,00 | 0,00 | 0/10 (1 zero) |
| prawo 1 `((x*((z*y)*z))*x)=y` | 0,9 | 0,00 [0; 0] | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 0/10 (10 zer) |
| prawo 9 `(x*((z*x)*x))=((z*x)*x)` | 1,0 | **3,72 [2,91; 4,54]** | 3,99 [3,11; 4,86] | 0,26 [0,13; 0,41] | 3,60 | 1,57 | 0,00 | 0/10 |
| prawo 10 `((x*z)*(x*z))=(((z*x)*z)*x)` | 1,0 | **0,96 [0,56; 1,34]** | 1,22 [0,70; 1,71] | 0,20 [0,03; 0,43] | 0,91 | 0,28 | 0,20 [0; 0,60] | 1/10 (−0,19) |
| prawo 2 (nieważne w walidacji) | 1,0 | 0,07 [0,00; 0,23] | 0,07 | 0,00 | 0,05 | 0,03 | 0,00 | 0/10 (9 zer) |

- **Replikacja** (WYNIK): prawa 9 i 10 dają M1 zgodne co do kierunku i wielkości z walidacją (3,71 i 1,38 wobec 3,72 i 0,96). Prawo 1 zachowuje się jak efekt zerowy.
  Rezerwa 2, której nikt dotąd nie analizował, daje „lepsza” z ułamkiem luki 0,86, czyli 11. niezależne prawo z tym samym kierunkiem. `prawdziwe_obalone_BLAD` = 0 wszędzie.
- **WYNIK NEGATYWNY** (dla interpretacji, nie dla werdyktu): prawo 1 nie wykazuje efektu na nowych ziarnach (0/10 niezerowych). Jego „lepsza” w walidacji nie powinna być cytowana jako niezależne potwierdzenie.
- Ważność prawa 2 jest niestabilna: 0,75 na 40 ziarnach walidacji, 1,0 na 10 nowych, 0,9 w kwalifikacji. Prawo leży na granicy reguły. Nie podważa to zastąpienia, bo reguła działała na ziarnach walidacji.

## 5. Ocena wyniku

**Wynik jest WAŻNY i zgodny z prerejestracją.** WYNIK: prz_sym lepsza od heur_przyrostu w rzędzie 4 na U4S, 10/10 ważnych praw, bramka 10/10, szkody brak. Replikuje się na nowych ziarnach (3/3 praw z efektem w walidacji, plus rezerwa 2).

Zastrzeżenia do treści, nie do integralności:
1. Efekt jest bezwzględnie mały: kilka procent pola, 0–4 krawędzie TR. Dotyczy tylko tempa, a pokrycie końcowe wynosi 0.
2. W połowie praw (małe światy) prz_sym ≈ wyrocznia, bo orbita odtwarza świat. Wielkość efektu jest własnością U4S jako domkniętej małej próbki i nie powinna być ekstrapolowana na M4.
3. Prawo 1 to efekt pomijalny, „lepsza” tylko przez strukturę bootstrapu (do odnotowania w raporcie). Werdykt nie zależy od niego.
4. Efekt niesie głównie odsiew (sym_F). Ê na orbicie dokłada mniej, nieaddytywnie.
5. Kontrola BŁĄD = 0 jest tautologiczna przy zamkniętym U4S. Potwierdza konstrukcję, nie „ostrożność” heurystyki.

## 6. Rekomendacja

**Można zaproponować Michałowi** `prz_sym` (HeurystykaPrzyrostuSym(True, True)) jako domyślną intuicję dla światów na U4S (rząd „4S”). W `petla.domyslna_intuicja` wystarczy dopisać „4S” do gałęzi rzędu 3. Rząd 4 na U4 zostaje przy HeurystykaPrzyrostu(1), bo U4 nie jest zamknięte, a prz_sym rzuca tam ValueError, co jest pożądane.

Zastrzeżenia do docstringu i decyzji:
- Zakres wyniku (B1): zakwalifikowane prawa z klasy większych termów, |W| ≥ 20, |TR| ≥ 15, pula ≥ 90%, słownik „literaly”, S-1b. Dla innych praw na U4S jest to decyzja przy braku sygnału szkody, nie wynik.
- Zysk dotyczy tempa (pole), nie zasięgu, i jest względnie mały (~1–5% pola). W światach z orbitą ≈ światem prz_sym działa jak wyrocznia, więc liczb z U4S nie należy przenosić na M4 ani na większe próbki rzędu 4.
- Założenie a priori: świat zamknięty na izomorfizm. Na U4S jest ono prawdziwe z konstrukcji.
- Przed włączeniem poprawić kruchość Z5: rozpoznawanie uniwersum po jawnym rzędzie lub hashu, nie po liczbie magm. Bez hasha w runnerze nowe uniwersum o liczności |U4S| zostałoby błędnie rozpoznane. `waga_*` nadal obsługują tylko rząd 3; dodać asercję.
- W raporcie końcowym podawać prawo 1 jako efekt pomijalny (35/40 zer, 0/10 na ziarnach recenzji), a efekt opisywać jako „głównie odsiew” (ablacja).
