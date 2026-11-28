# Prerejestracja: replikacja PRAWDZIWOSC w małych światach rzędu 3

Status: **SZKIC** (28.11), przed recenzją przed zamrożeniem. Decyzja Michała (28.11, karta po PRAWDZIWOSC): „Replikacja małych światów”.
Zamrożenie = commit tego pliku ze statusem „ZAMROŻONA”, z wypełnionym `prawdziwosc_male_walidacja.SHA` (pliki z `KOD`) i z linią RUNNER_SHA256 (§9)
przed pierwszym `python -m matylda_rdzen.prawdziwosc_male_walidacja`. Runner sprawdza przed startem własny hash, hashe `KOD`, hash listy praw i linię statusu.

## 1. Pytanie i hipoteza

PRAWDZIWOSC (`wyniki/PRAWDZIWOSC_RAPORT.md`) dał WYNIK CZĘŚCIOWY: `prz_sym` lepsza od `heur_przyrostu` w dużych światach (5/5), a przedział MAŁE był
nieinformatywny, bo ważne były tylko 2 z 7 praw (oba lepsze). Recenzja po (`wyniki/PRAWDZIWOSC_RECENZJA_PO.md`) zaleciła replikację
z kwalifikacją ważności przed zamrożeniem, ok. 10 ważnymi prawami i wykluczeniem praw z małą pracą snu.

**H_P(MAŁE):** w rzędzie 3 na światach 20–300 magm `HeurystykaPrzyrostuSym(True, True)` („prz_sym”) jest w M1 lepsza od `HeurystykaPrzyrostu(1)`.
Status: HIPOTEZA (dev: małe światy w PRAWDZIWOSC_DEV lepsze; walidacja: 2/2, nieinformatywne).

Założenie strukturalne jak w PRAWDZIWOSC: wiedza a priori o symetrii klasy światów (świat zadany równością, zamknięty na izomorfizm). Sygnał odsiewa
wyłącznie fałsz i działa tylko przez literały. Kod heurystyki, ramion, zbierania i analizy bez zmian (moduły PRAWDZIWOSC, zamrożone w 7c8b3b3, scalone w PR #13).

## 2. Prawa (nowe) i kwalifikacja

`prawdziwosc_male_wybor_praw.py`: reguła jak w PRAWDZIWOSC, tylko przedział MAŁE [20, 300], |TR| ≥ 15, generator ziarno 9898 (jedyne użyte).
Lista zakazana: lista PRAWDZIWOSC + 14 praw walidacji PRAWDZIWOSC + 12 praw z recenzji przed (generator 9797, `wyniki/prawdziwosc_recenzja_przed_prawa9797.json`); razem 517.
Pierwszych 40 kandydatów przeszło przez **kwalifikację przed zamrożeniem** na ziarnach **5090–5099** (ramię heur_przyrostu, protokół S-1b):
ważne ⇔ niepusta pula 1. snu w ≥ 90% ziaren ORAZ mediana wywołań snu ≥ 10. Kwalifikacja nie używa prz_sym ani wyroczni.
Zakwalifikowało się 32 z 40 (odpadło 8: 5 na pracy snu < 10, 3 na pustej puli). Wzięte pierwsze 12 w kolejności generatora: 10 do analizy + 2 rezerwy.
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
Kryterium pracy snu działa tylko w kwalifikacji. Izomorfizm między światami różnych praw nie jest sprawdzany, a Jaccard < 0,5 nie wyklucza podobieństwa.

## 3. Przebieg

Świat T1 (rząd 3), protokół S-1b (dzień 1 do 300, sen 50, słownik „literaly”, cex_cap 1), **ziarna 5110–5169** (60, nowe).
Ramiona jak w PRAWDZIWOSC: heur_grafu, heur_przyrostu (BAZA), prz_sym (TEST), wyrocznia_przyrostu (bramka), prawda_TRh, prawda_TRh_orb, sym_F, sym_E (opisowe).
12 praw × 60 ziaren × 8 ramion = 5 760 przebiegów, jedno uruchomienie. Skład puli w każdym śnie jak w PRAWDZIWOSC.

## 4. Kryteria (rozstrzygające)

M1, bootstrap, bramka i `heur4_walidacja.kategoria` jak w PRAWDZIWOSC §4, z n = liczba analizowanych ważnych praw (do 10) i progiem 60% n.

| Kategoria MAŁE | Werdykt | Skutek (propozycja do decyzji Michała) |
|---|---|---|
| lepsza | WYNIK: prz_sym lepsza w małych | razem z PRAWDZIWOSC (duże 5/5): prz_sym domyślną intuicją w rzędzie 3, tylko dla światów zamkniętych na izomorfizm (rząd 4 bez zmian) |
| gorsza | WYNIK NEGATYWNY | bez zmian; ewentualna reguła tylko dla dużych po osobnej walidacji widocznego proxy |
| nierozstrzygnięta | H_P(MAŁE) NIEPOTWIERDZONA | bez zmian domyślnej |
| nieinformatywny | NIEINFORMATYWNY | bez zmian |

Raportujemy opisowo to samo co w PRAWDZIWOSC (stałe okno, pokrycie końcowe, ułamek luki, sym_F/sym_E, prawda_TRh_orb, skład puli, precyzja w 1. śnie).
Moc: w kwalifikacji nie liczyliśmy kontrastów; szacunek recenzji przed PRAWDZIWOSC (12 praw 9797, P(„lepsza”) ≈ 1 w małych) i wynik 2/2 sugerują wysoką moc.

## 5. Ziarna

Zużyte: 5090–5099 (kwalifikacja), **5110–5169 (walidacja)**. Recenzja przed: 5100–5109 (tylko światy spoza listy). Recenzja po: 5170–5179. Wolne od 5180.

## 6. Kontrola jakości

`pytest` (39 testów, w tym tabela werdyktu replikacji). Runner odmawia przy brudnym drzewie `rdzen/`, istniejącym wyniku, linii statusu innej niż
„Status: **ZAMROŻONA**”, niezgodnym hashu runnera (§9), listy praw lub dowolnego pliku z `KOD` (KOD PRAWDZIWOSC + `prawdziwosc_walidacja.py` + `prawdziwosc_male_wybor_praw.py`).
Jedyna zmiana analizy względem PRAWDZIWOSC: `NA_ANALIZE = 10` (ustawiane czasowo w `prawdziwosc_male_walidacja.analiza`). Niezależny recenzent przed zamrożeniem i po wyniku.

## 9. Hash runnera

RUNNER_SHA256: (wypełniane przy zamrożeniu)
