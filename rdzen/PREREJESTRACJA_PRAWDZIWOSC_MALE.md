# Prerejestracja: replikacja PRAWDZIWOSC w małych światach rzędu 3

Status: **ZAMROŻONA** (28.11) po recenzji przed zamrożeniem (`wyniki/PRAWDZIWOSC_MALE_RECENZJA_PRZED.md`); wprowadzone B1 i Z1–Z5, Z7 (Z6 pominięte: próbę generalną `analiza` wykonał recenzent). Decyzja Michała (28.11, karta po PRAWDZIWOSC): „Replikacja małych światów”.
Zamrożenie = commit tego pliku ze statusem „ZAMROŻONA”, z wypełnionym `prawdziwosc_male_walidacja.SHA` (pliki z `KOD`) i z linią RUNNER_SHA256 (§9)
przed pierwszym `python -m matylda_rdzen.prawdziwosc_male_walidacja`. Runner sprawdza przed startem własny hash, hashe `KOD`, hash listy praw i linię statusu.

## 1. Pytanie i hipoteza

PRAWDZIWOSC (`wyniki/PRAWDZIWOSC_RAPORT.md`) dał WYNIK CZĘŚCIOWY: `prz_sym` lepsza od `heur_przyrostu` w dużych światach (5/5), a przedział MAŁE był
nieinformatywny, bo ważne były tylko 2 z 7 praw (oba lepsze). Recenzja po (`wyniki/PRAWDZIWOSC_RECENZJA_PO.md`) zaleciła replikację
z kwalifikacją ważności przed zamrożeniem, ok. 10 ważnymi prawami i wykluczeniem praw z małą pracą snu.

**H_P(MAŁE):** w rzędzie 3, na **zakwalifikowanych** prawach małych (20–300 magm, klasa większych termów, generator 9898, reguła wyboru z §2,
pula 1. snu niepusta i mediana pracy snu ≥ 10 wywołań), `HeurystykaPrzyrostuSym(True, True)` („prz_sym”) jest w M1 lepsza od `HeurystykaPrzyrostu(1)`.
Populacja jest węższa niż „małe światy” (B1): kwalifikacja odcina prawa z małą pracą snu, a praca snu koreluje z M1 (recenzja: ρ = 0,40).
Status: HIPOTEZA (dev: małe światy w PRAWDZIWOSC_DEV lepsze; walidacja: 2/2, nieinformatywne).

Założenie strukturalne jak w PRAWDZIWOSC: wiedza a priori o symetrii klasy światów (świat zadany równością, zamknięty na izomorfizm). Sygnał odsiewa
wyłącznie fałsz i działa tylko przez literały. Kod heurystyki, ramion, zbierania i analizy bez zmian (moduły PRAWDZIWOSC, zamrożone w 7c8b3b3, scalone w PR #13).

## 2. Prawa (nowe) i kwalifikacja

`prawdziwosc_male_wybor_praw.py`: reguła jak w PRAWDZIWOSC, tylko przedział MAŁE [20, 300], |TR| ≥ 15, generator ziarno 9898 (jedyne użyte).
Lista zakazana: lista PRAWDZIWOSC + 14 praw walidacji PRAWDZIWOSC + 12 praw z recenzji przed (generator 9797, `wyniki/prawdziwosc_recenzja_przed_prawa9797.json`); razem 517.
Pierwszych 40 kandydatów przeszło przez **kwalifikację przed zamrożeniem** na ziarnach **5090–5099** (ramię heur_przyrostu, protokół S-1b):
ważne ⇔ niepusta pula 1. snu w ≥ 90% ziaren ORAZ mediana wywołań snu ≥ 10. Kwalifikacja nie używa prz_sym ani wyroczni.
Zakwalifikowało się 32 z 40 (odpadło 8: 4 tylko na pracy snu < 10, 3 tylko na puli, 1 na obu; Z3).
Kryterium pracy snu daje tę samą klasyfikację dla BAZY, prz_sym i wyroczni (recenzja: 28/28), więc nie faworyzuje ramienia. Wzięte pierwsze 12 w kolejności generatora: 10 do analizy + 2 rezerwy.
Lista z tabelą wszystkich 40 kandydatów: `wyniki/prawdziwosc_male_prawa.json`, PRAWA_SHA256: 635b1c0fb93fe2317444f1c0ea98563166f16cb785543b5c55f76e08146733a5

| Nr | Prawo | Magmy | TR | maks. Jaccard | Pula 1. snu (kwal.) | Mediana wywołań snu (kwal.) |
|---|---|---|---|---|---|---|
| 1 | (xy)((zx)x) = x | 32 | 61 | 0,140 | 1,0 | 31,5 |
| 2 | ((yz)(zy))x = yx | 193 | 73 | 0,415 | 1,0 | 24,5 |
| 3 | ((yz)y)z = y(zy) | 196 | 78 | 0,495 | 1,0 | 32,5 |
| 4 | ((yy)z)(yz) = z | 43 | 42 | 0,410 | 1,0 | 30,0 |
| 5 | (z(yx))x = z(y(yx)) | 182 | 80 | 0,378 | 0,9 | 21,0 |
| 6 | (yz)z = y(yz) | 235 | 79 | 0,458 | 1,0 | 41,0 |
| 7 | z(yy) = (z(xz))y | 107 | 73 | 0,438 | 1,0 | 17,5 |
| 8 | y((zy)(xy)) = (yx)y | 146 | 79 | 0,301 | 1,0 | 14,0 |
| 9 | y(((xy)z)y) = (zz)y | 100 | 60 | 0,442 | 0,9 | 13,0 |
| 10 | (xz)(yy) = (z(yx))y | 187 | 69 | 0,434 | 1,0 | 25,5 |
| rezerwa 1 | y(z(zy)) = (xz)y | 55 | 61 | 0,471 | 0,9 | 11,5 |
| rezerwa 2 | (yz)(zx) = y(zx) | 247 | 83 | 0,440 | 1,0 | 18,0 |

W walidacji ważność liczona jest ponownie (pula 1. snu w ≥ 90% z 60 ziaren, jak w PRAWDZIWOSC); prawo nieważne zastępuje rezerwa w kolejności.
Kryterium pracy snu działa tylko w kwalifikacji. Trzy prawa mają w kwalifikacji pulę dokładnie 0,9, więc n może spaść poniżej 10 (recenzja: P ≈ 0,16); próg kategorii liczony jest wtedy od faktycznego n (Z5). Izomorfizm między światami różnych praw nie jest sprawdzany, a Jaccard < 0,5 nie wyklucza podobieństwa.

## 3. Przebieg

Świat T1 (rząd 3), protokół S-1b (dzień 1 do 300, sen 50, słownik „literaly”, cex_cap 1), **ziarna 5110–5169** (60, nowe).
Ramiona jak w PRAWDZIWOSC: heur_grafu, heur_przyrostu (BAZA), prz_sym (TEST), wyrocznia_przyrostu (bramka), prawda_TRh, prawda_TRh_orb, sym_F, sym_E (opisowe).
12 praw × 60 ziaren × 8 ramion = 5 760 przebiegów, jedno uruchomienie. Skład puli w każdym śnie jak w PRAWDZIWOSC.

## 4. Kryteria (rozstrzygające)

M1, bootstrap, bramka i `heur4_walidacja.kategoria` jak w PRAWDZIWOSC §4, z n = liczba analizowanych ważnych praw (do 10) i progiem 60% n.

| Kategoria MAŁE | Werdykt | Skutek (propozycja do decyzji Michała) |
|---|---|---|
| lepsza | WYNIK: prz_sym lepsza w zakwalifikowanych małych | razem z PRAWDZIWOSC (duże 5/5): propozycja prz_sym jako domyślnej w rzędzie 3 (światy zamknięte na izomorfizm; rząd 4 bez zmian). Pokryte wynikami są tylko zakwalifikowane małe i duże ≥ 500; dla praw z małą pracą snu i dla 300–500 magm to **decyzja przy braku sygnału szkody**, nie wynik (B1) |
| gorsza | WYNIK NEGATYWNY | bez zmian; ewentualna reguła tylko dla dużych po osobnej walidacji widocznego proxy |
| nierozstrzygnięta | H_P(MAŁE) NIEPOTWIERDZONA | bez zmian domyślnej |
| nieinformatywny | NIEINFORMATYWNY | bez zmian |

Raportujemy opisowo to samo co w PRAWDZIWOSC (stałe okno, pokrycie końcowe, ułamek luki, sym_F/sym_E, prawda_TRh_orb, skład puli, precyzja w 1. śnie).
Dodatkowo opisowo: M1 względne (M1 / M1 BAZY) i liczba ziaren z różnicą zerową i ujemną, bo „lepsza” jest prawie pewna nawet przy M1 ≈ +0,07 (Z2).
Moc: szacunek recenzji przed na 20 zakwalifikowanych prawach spoza listy i ziarnach 5100–5109: P(„lepsza”) ≈ 0,995 (górny szacunek; Z2).
Bramka (wyrocznia − BAZA) może zawieść w części praw (recenzja: 3/20), także tam, gdzie prz_sym jest wyraźnie lepsza, a prz_sym może przewyższyć wyrocznię
(4/20): wyrocznia przyrostu jest zachłanna, nie jest sufitem. Ułamek luki może więc wyjść < 0 lub > 1 (Z1).

## 5. Ziarna

Zużyte: 5090–5099 (kwalifikacja; recenzja przed powtórzyła ją deterministycznie), 5100–5109 (recenzja przed: 28 kandydatów 9898 spoza pierwszych 12
i 7 praw MAŁYCH walidacji PRAWDZIWOSC, 8 ramion), **5110–5169 (walidacja)**, 5170–5179 (recenzja po). Wolne od 5180 (Z7). Generator 9898 zużyty (40 kandydatów).

## 6. Kontrola jakości

`pytest` (39 testów, w tym tabela werdyktu replikacji). Runner odmawia przy brudnym drzewie `rdzen/`, istniejącym wyniku, linii statusu innej niż
„Status: **ZAMROŻONA**”, niezgodnym hashu runnera (§9), listy praw lub dowolnego pliku z `KOD` (KOD PRAWDZIWOSC + `prawdziwosc_walidacja.py` + `prawdziwosc_male_wybor_praw.py`).
Zależności wyboru praw spoza `KOD` (moduły LMM/U4, pliki `dane/`) nie wpływają na integralność, bo lista jest przypięta hashem (Z4).
Jedyna zmiana analizy względem PRAWDZIWOSC: `NA_ANALIZE = 10` (ustawiane czasowo w `prawdziwosc_male_walidacja.analiza`). Niezależny recenzent przed zamrożeniem i po wyniku.

## 9. Hash runnera

RUNNER_SHA256: `52ab302b34f1a8c455340c04eb01ae96e866e8662cfe1435972fa00bbaf1dc91`
