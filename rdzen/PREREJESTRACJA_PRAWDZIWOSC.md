# Prerejestracja: rozpoznawanie prawdziwości w puli snu przez symetrię (rząd 3)

Status: **ZAMROŻONA** (28.11) po recenzji przed zamrożeniem (`wyniki/PRAWDZIWOSC_RECENZJA_PRZED.md`); wprowadzone B1, B2 oraz Z1–Z8. Zgoda Michała na kierunek: 28.11 („tak” na rozwój rozpoznawania prawdziwości w puli snu).
Zamrożenie = commit tego pliku ze statusem „ZAMROŻONA”, z wypełnionym `prawdziwosc_walidacja.SHA` (pliki z `KOD`) i z linią RUNNER_SHA256 (§9)
przed pierwszym `python -m matylda_rdzen.prawdziwosc_walidacja`. Runner sprawdza przed startem własny hash, hashe `KOD`, hash listy praw i linię statusu.

## 1. Pytanie i hipoteza

Recenzja po ROZMIAR3 (`wyniki/ROZMIAR3_RECENZJA_PO.md` §3–4) wskazała, że brakuje składowej „prawda”: w prawach, w których `heur_przyrostu`
nie bije `heur_grafu`, pula snu ma 31–34% prawdziwych kandydatur, a sama wiedza o prawdzie daje ok. 90% przewagi wyroczni.
Dev (`wyniki/PRAWDZIWOSC_DEV.md`) pokazał, że proste cechy statystyczne puli nie rozpoznają prawdy (AUC 0,46–0,51),
natomiast **orbita izomorfizmów znanych magm** obala za darmo ok. 20% puli (same fałszywe) i podnosi udział prawdy z ok. 0,65 do ok. 0,81.

Założenie strukturalne (jawne, Z1): **wiedza a priori o symetrii klasy światów**. Świat jest zadany równością, więc w rzędzie 3 jest zamknięty
na przenumerowanie elementów (6 permutacji). Badacz nie dostaje nowych magm ze świata; dostaje obrazy magm, które już zna.
Pojęcia bazowe i ⊤ są niezmiennicze, literały przechodzą σa·σb=σc (recenzja sprawdziła wszystkie 52 nazwy).
Sygnał wykrywa wyłącznie FAŁSZ (odsiew), a nie prawdę, i działa tylko przez literały: w słowniku „baza” prz_sym nie różni się od heur_przyrostu.
Wynik dotyczy więc „odsiewu fałszu przez symetrię”, nie ogólnego rozpoznawania prawdziwości.

**H_P:** w rzędzie 3 `HeurystykaPrzyrostuSym(filtr=True, ehat=True)` („prz_sym”) jest w M1 lepsza od obecnej domyślnej
`HeurystykaPrzyrostu(1)` („heur_przyrostu”) na światach małych (20–300 magm) i dużych (≥ 500 magm).
Status: HIPOTEZA z dev (20/24 i 19/24 światów istotnie lepsza, 0 gorsza); ten test jest pierwszym prerejestrowanym sprawdzeniem.

Kod heurystyki zamrożony po dev (`matylda_rdzen/prawdziwosc.py`), bez dalszego dewelopmentu. Wagi P̂ odrzucone w dev (nie wchodzą).

## 2. Prawa (nowe)

`prawdziwosc_wybor_praw.py`: reguła jak w ROZMIAR3 (klasa większych termów, |TR| ≥ 15, MAŁE [20, 300], DUŻE [500, ∞)), generator ziarno 9696 (jedyne użyte).
Wykluczenia: Jaccard ≥ 0,5 (świat lub transpozycja) z dowolnym zużytym światem rzędu 3 oraz zawieranie świata prawa testowanego.
Lista zakazana: lista ROZMIAR3 + 14 praw ROZMIAR3 + 48 światów dev tego testu (generator 9595); razem 491 praw.
7 praw na przedział (5 + 2 rezerwowe); do analizy wchodzi pierwszych 5 **ważnych** praw przedziału w kolejności generatora
(ważność: niepusta pula 1. snu w ≥ 90% ziaren; zależy tylko od wspólnego dnia 1).
Lista: `wyniki/prawdziwosc_prawa.json`, PRAWA_SHA256: 39e6d22d9cd68a246e7e31c4fbf63a1168bfb523a99b861047358582eee55e7c

| Przedział | Prawo | Magmy | TR | maks. Jaccard |
|---|---|---|---|---|
| małe | (x(xy))y = x((zz)y) | 77 | 81 | 0,396 |
| małe | (zy)y = y(zz) | 119 | 60 | 0,410 |
| małe | ((yx)y)x = x((xy)z) | 48 | 44 | 0,400 |
| małe | (yy)y = (xz)(xx) | 147 | 45 | 0,491 |
| małe | (z(xx))y = z(z(xz)) | 64 | 54 | 0,484 |
| małe (rezerwa 1) | ((yy)(xy))x = x(xy) | 233 | 57 | 0,395 |
| małe (rezerwa 2) | ((yx)(zy))z = z(yx) | 74 | 50 | 0,420 |
| duże | y(xy) = (xy)(yy) | 510 | 80 | 0,491 |
| duże | (xx)((zz)z) = z | 598 | 64 | 0,498 |
| duże | ((xy)x)z = (xy)z | 564 | 87 | 0,414 |
| duże | (zz)(y(xx)) = yy | 789 | 44 | 0,432 |
| duże | z((yy)z) = y(z(yz)) | 659 | 76 | 0,476 |
| duże (rezerwa 1) | (x((zx)x))z = z(xz) | 800 | 73 | 0,451 |
| duże (rezerwa 2) | (zz)(x(zz)) = zz | 1603 | 75 | 0,487 |

Lista jest przypięta hashem (wyżej), więc zależności wyboru praw spoza `KOD` (np. `lmm_intuicja`, `uniwersum4`, `uniwersum4t`, pliki `dane/`)
nie wpływają na integralność; recenzja odtworzyła listę bit w bit (Z4).
**Ujawnienie (B1):** przed recenzją test jednostkowy uruchamiał prz_sym na prawie walidacyjnym `(zy)y = y(zz)` (ziarno 1), a recenzent przez nieuwagę
na ziarnach 5070–5071 (widział tylko liczbę wywołań, bez M1). Test przeniesiony na świat dev; ziarna walidacji 5010–5069 nietknięte.
Odrzucenia: 122 rozmiar lub luka 301–499, 44 Jaccard lub nadzbiór, 10 na liście zakazanej. Izomorfizm między światami różnych praw nie jest sprawdzany;
Jaccard < 0,5 ogranicza, ale nie wyklucza, podobieństwa do światów dev (heurystyka nie ma parametrów uczonych na dev, poza wyborem wariantu FE).

## 3. Przebieg

Świat T1 (rząd 3), protokół S-1b (dzień 1 do 300, sen 50, słownik „literaly”, cex_cap 1), **ziarna 5010–5069** (60, nowe).
Ramiona: heur_grafu (linia bazowa), heur_przyrostu (obecna domyślna, BAZA), prz_sym (TEST), wyrocznia_przyrostu (bramka),
prawda_TRh i prawda_TRh_orb (ramiona kalibracyjne: znają prawdę kandydatur, kolejność z Ê liczonego na znanych magmach albo na ich orbicie;
rozbicie bramki na „prawdę” i „kolejność”; B2: punktem odniesienia dla prz_sym jest prawda_TRh_orb, i to NIE jest sufit w sensie ścisłym),
sym_F i sym_E (opisowo, Z6: sam filtr i samo Ê na orbicie).
14 praw × 60 ziaren × 8 ramion = 6 720 przebiegów, jedno uruchomienie. Żadne ramię opisowe nie wchodzi do werdyktu.
Runner zapisuje skład puli w każdym śnie dla BAZY i TESTU (rozmiar, prawdziwe, obalone przez orbitę, prawdziwe po filtrze, prawdziwe wśród wybranych 10,
liczba znanych magm, rozmiar orbity) oraz rozdziela prawa nieważne od rezerw niewykorzystanych (uwagi recenzji ROZMIAR3 i Codex do PR #4).

## 4. Kryteria (rozstrzygające)

M1 = średnie pokrycie TR na wywołanie w [d1, b], b = min wywołań PARY porównywanych ramion w ziarnie (Z3; dev liczył minimum po wszystkich ramionach); bootstrap sparowany po ziarnach (10 000 prób, ziarno 12345, s0.ci95).
Kontrast główny: prz_sym − heur_przyrostu. Bramka prawa: wyrocznia_przyrostu − heur_przyrostu, dolna granica CI > 0.
W każdym przedziale osobno (n = liczba analizowanych ważnych praw, próg 60% n; `heur4_walidacja.kategoria`):
nieinformatywny (n < 4 lub bramka < 60% n) / gorsza (≥ 60% n z CI < 0, niezależnie od bramki) / lepsza (≥ 60% n z CI > 0) / nierozstrzygnięta.

| MAŁE | DUŻE | Werdykt | Skutek (propozycja do decyzji Michała) |
|---|---|---|---|
| gorsza | dowolne | WYNIK NEGATYWNY | bez zmian |
| dowolne | gorsza | WYNIK NEGATYWNY | bez zmian |
| lepsza | lepsza | WYNIK: prz_sym lepsza w obu | prz_sym domyślną intuicją w rzędzie 3 (rząd 4 bez zmian) |
| lepsza | nierozstrz. / nieinf. | WYNIK CZĘŚCIOWY | bez zmiany domyślnej; replikacja słabszego przedziału |
| nierozstrz. / nieinf. | lepsza | WYNIK CZĘŚCIOWY | jw. |
| nieinf. | nieinf. | NIEINFORMATYWNY | bez zmian |
| pozostałe | | H_P NIEPOTWIERDZONA (z dopiskiem, jeśli jeden przedział nieinformatywny; Z5) | bez zmian |

Skutek „domyślna w rzędzie 3” obowiązuje wyłącznie dla światów zamkniętych na izomorfizm (pełne M3); kod ma strażnik rzędu 3 (Z1).

Zawsze raportujemy (opisowo): stałe okno [d1, d1 + 50], pokrycie końcowe, prz_sym − heur_grafu, heur_przyrostu − heur_grafu,
wyrocznia − prz_sym, prawda_TRh(_orb) − heur_przyrostu, sym_F i sym_E − heur_przyrostu, ułamek luki = (TEST − BAZA) / (wyrocznia − BAZA),
ułamek prawdy na orbicie = (TEST − BAZA) / (prawda_TRh_orb − BAZA), skład puli i precyzję 10 wybranych w 1. śnie (pula 1. snu wspólna dla ramion; Z2).
Precyzja zsumowana po snach nie jest porównywalna między ramionami (szybsze ramiona wcześniej opróżniają pule z prawdy).

## 5. Ziarna

Zużyte w tym teście: 2090–2099 (dev), 5000–5009 (potwierdzenie dev), 2090–2095 (próba runnera na światach dev), **5010–5069 (walidacja)**.
Recenzja przed: 5070–5079 (tylko światy dev lub nowe prawa spoza listy). Recenzja po: 5080–5089. Wolne od 5090.
Od teraz pule 2000–3999 zostawiamy benchmarkowi GSI (dev zużył jeszcze 2090–2099; inny kod, inne światy, ale bez kolizji opisów; Z8).

## 6. Kontrola jakości

`pytest` (38 testów, w tym niezmienniczość pojęć przy izomorfizmie, zamknięcie świata na orbitę, filtr prz_sym, tabela werdyktu).
Test „bez dostępu do świata” (Z7) sprawdza, że oceny prz_sym się nie zmieniają, gdy maski pojęć poza orbitą znanych magm zastąpi się szumem.
Runner odmawia przy brudnym drzewie `rdzen/`, istniejącym wyniku, linii statusu innej niż „Status: **ZAMROŻONA**”, niezgodnym hashu runnera (§9),
listy praw lub dowolnego pliku z `KOD`. Zapisuje `kod_sha256` w wyniku. Niezależny recenzent przed zamrożeniem i po wyniku.

## 7. Zakres i ograniczenia

- Tylko rząd 3 (pełne M3, zamknięte na izomorfizm). Rząd 4 (U4) to próbka i nie spełnia założenia; tam bez zmian.
- Zmienia się wyłącznie intuicja (kolejność budzenia). Sen, pula i weryfikator jak w ROZMIAR3, więc porównanie jest przy tym samym protokole.
- Filtr nie dodaje badaczowi magm świata spoza orbity znanych; korzysta z założenia o klasie światów, które należy podać przy każdym użyciu wyniku.

## 9. Hash runnera

RUNNER_SHA256: `368fc67e0cb1c2216b5d592f4c9009d2717fa26aebb0dce602195dd1ff3ae7fc`
