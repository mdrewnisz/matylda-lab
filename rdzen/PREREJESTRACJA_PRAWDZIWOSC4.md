# Prerejestracja: odsiew fałszu przez orbitę izomorfizmów w rzędzie 4 (U4S)

Status: **ZAMROŻONA** (29.11) po recenzji przed zamrożeniem (`wyniki/PRAWDZIWOSC4_RECENZJA_PRZED.md`, werdykt „zamrażać po poprawkach”); wprowadzone B1, B2 i Z1–Z4, Z6 (Z5 opisane w §6). Decyzja Michała (29.11, karta po zamknięciu P1): „Rdzeń: odsiew fałszu w rzędzie 4”.
Zamrożenie = commit tego pliku ze statusem „ZAMROŻONA”, z wypełnionym `prawdziwosc4_walidacja.SHA` (pliki z `KOD`) i z linią RUNNER_SHA256 (§9)
przed pierwszym `python -m matylda_rdzen.prawdziwosc4_walidacja`. Runner sprawdza przed startem własny hash, hashe `KOD`, hash listy praw, hash U4S i linię statusu.

## 1. Pytanie i hipoteza

W rzędzie 3 `prz_sym` (HeurystykaPrzyrostuSym(True, True): odsiew kandydatur obalonych przez obrazy izomorficzne znanych magm + porządek Ê na orbicie)
jest lepsza od `heur_przyrostu` (PRAWDZIWOSC: duże 5/5; PRAWDZIWOSC_MALE: 10/10) i jest domyślna (decyzja 28.11). W rzędzie 4 nie dało się jej użyć:
uniwersum U4 (`dane/u4.npy`, 7 000 magm) nie jest zamknięte na izomorfizm (WYNIK kontroli 29.11: mediana 1 obraz z 24 leży w U4).

Nowe uniwersum **U4S** (`uniwersum4s.py`): U4 domknięte na wszystkie 24 przenumerowania, 119 247 magm, deterministyczne,
U4S_SHA256: aa5ccbed41b9640574f975907f04321f0c743f2b9e5a261cbf0cc56fd289af17
Prawo równościowe jest niezmiennicze, więc W_H(U4S) = orbita(W_H(U4)). Zastrzeżenie: U4S to nadal próbka magm rzędu 4 (domknięta), nie M4.

**H_P4:** w rzędzie 4 na U4S, na zakwalifikowanych prawach z klasy większych termów (§2), `prz_sym` jest w M1 lepsza od `HeurystykaPrzyrostu(1)` (obecna domyślna w rzędzie 4).
Status: HIPOTEZA. Dev (`wyniki/prawdziwosc4_dev.json`, 12 światów z generatora 4444 na U4S, ziarna 5180–5189): lepsza 10/12, gorsza 0/12; na 8 światach ważnych wg reguły §2 (pula 1. snu ≥ 90%) lepsza 8/8 (Z2); ułamek luki 0,61–1,0;
orbita obala 20–73% puli snu; żadna kandydatura prawdziwa nie została obalona (zgodnie z logiką: obraz magmy świata leży w świecie).

Założenie strukturalne (jak w rzędzie 3): wiedza a priori, że świat jest zamknięty na izomorfizm. W U4S jest ono prawdziwe z konstrukcji.
Filtr odsiewa wyłącznie fałsz i działa tylko przez literały; drugi składnik, Ê liczone na orbicie (do 24 razy więcej „znanych” magm), zmienia też ranking. Rozdziela je tylko opisowa ablacja sym_F / sym_E (Z3). Kod heurystyki poza rozpoznaniem uniwersum bez zmian; rząd 3 daje identyczne przebiegi (sprawdzone na prototypie).

## 2. Prawa (nowe) i kwalifikacja

`prawdziwosc4_wybor_praw.py`: klasa większych termów (`losuj_prawa_duze`), generator **ziarno 10202** (jedyne użyte), |W_H| ≥ 20 i |TR| ≥ 15 w U4S,
Jaccard < 0,5 (świat i transpozycja) ze światem każdego zużytego prawa liczonym w U4S i bez zawierania świata prawa testowanego.
Lista zakazana: lista PRAWDZIWOSC_MALE + 12 praw walidacji MALE + 20 praw diagnostycznych recenzji po (generator 10101); razem 549 praw.
Odrzucenia przed kwalifikacją: jaccard_lub_nadzbior 1512, na_liscie 30, rozmiar 510. Pierwszych 40 kandydatów przeszło **kwalifikację przed zamrożeniem** na ziarnach **5190–5199**
(ramię heur_przyrostu, protokół S-1b): ważne ⇔ niepusta pula 1. snu w ≥ 90% ziaren ORAZ mediana wywołań snu ≥ 10. Zakwalifikowało się 22 z 40.
Kwalifikacja nie używa prz_sym ani wyroczni. Wzięte pierwsze 12 w kolejności generatora: 10 do analizy + 2 rezerwy.
Lista z tabelą wszystkich 40 kandydatów: `wyniki/prawdziwosc4_prawa.json`, PRAWA_SHA256: e56e83705395a39a48e47bdc0533e6d460a008338f3a7d444648bc85a50b897c

| Nr | Prawo | Magmy (U4S) | TR | maks. Jaccard | Pula 1. snu (kwal.) | Mediana wywołań snu (kwal.) |
|---|---|---|---|---|---|---|
| 1 | `L:((x*((z*y)*z))*x)=y` | 48 | 79 | 0,385 | 1,0 | 14,0 |
| 2 | `L:((x*y)*((x*x)*x))=y` | 42 | 63 | 0,429 | 0,9 | 14,0 |
| 3 | `L:(((y*x)*(y*x))*y)=y` | 82 | 98 | 0,488 | 1,0 | 20,5 |
| 4 | `L:((z*(z*x))*(y*y))=(z*y)` | 158 | 82 | 0,418 | 1,0 | 30,0 |
| 5 | `L:(z*(z*((z*z)*y)))=y` | 66 | 89 | 0,359 | 1,0 | 16,0 |
| 6 | `L:((x*z)*(z*y))=(x*y)` | 142 | 76 | 0,467 | 1,0 | 15,5 |
| 7 | `L:((x*(x*y))*x)=((z*z)*(y*x))` | 1460 | 84 | 0,451 | 1,0 | 14,0 |
| 8 | `L:(x*(y*(y*y)))=(y*x)` | 1344 | 59 | 0,398 | 1,0 | 18,5 |
| 9 | `L:(x*((z*x)*x))=((z*x)*x)` | 4336 | 86 | 0,488 | 1,0 | 24,5 |
| 10 | `L:((x*z)*(x*z))=(((z*x)*z)*x)` | 3896 | 91 | 0,465 | 1,0 | 21,0 |
| rezerwa 1 | `L:((z*x)*z)=((z*(z*y))*x)` | 918 | 89 | 0,433 | 1,0 | 13,0 |
| rezerwa 2 | `L:((y*y)*(y*x))=(y*((y*z)*z))` | 1236 | 86 | 0,456 | 1,0 | 17,5 |

W walidacji ważność liczona jest ponownie (pula 1. snu w ≥ 90% z 40 ziaren); prawo nieważne zastępuje rezerwa w kolejności.
Izomorfizm między światami różnych praw nie jest sprawdzany, a Jaccard < 0,5 nie wyklucza podobieństwa.
Rozłączność MAGM jest słabsza niż rozłączność praw (Z1): reguła „bez zawierania” dotyczy tylko praw testowanych, nie światów dev. Prawa 4, 6, 7 i 9 zawierają
cały świat któregoś prawa dev; magmy prawa 4 leżą w 100% w sumie światów dev (prawa 6 w 92%, pozostałych 32–67%). Heurystyka nie ma parametrów uczonych na dev
(dev służył wyborowi wariantu FE już w rzędzie 3), więc to ograniczenie niezależności światów, nie przeciek treningowy.

## 3. Przebieg

Uniwersum U4S (rząd „4S”), protokół S-1b (dzień 1 do 300, sen 50, słownik „literaly”, cex_cap 1), **ziarna 5210–5249** (40, nowe).
Ramiona: heur_przyrostu (BAZA), prz_sym (TEST), wyrocznia_przyrostu (bramka), prawda_TRh_orb (opisowe: zna prawdę puli, porządek Ê na orbicie),
sym_F i sym_E (opisowa ablacja: sam odsiew / samo Ê na orbicie; Z3).
12 praw × 40 ziaren × 6 ramion = 2 880 przebiegów, jedno uruchomienie. Skład puli w każdym śnie (pula, prawdziwe, obalone przez orbitę,
prawdziwe obalone = błąd, znane magmy, orbita).

## 4. Kryteria (rozstrzygające)

M1 = różnica pola pod krzywą pokrycia TR po dniu 1 przy równym budżecie (`s1b.roznice`), średnia po 40 ziarnach, bootstrap 95% (`s0.ci95`).
Per prawo: lepsza ⇔ dolna granica > 0; gorsza ⇔ górna < 0; bramka ⇔ dolna granica (wyrocznia − BAZA) > 0.
Kategoria: `heur4_walidacja.kategoria` (n = liczba analizowanych ważnych praw, do 10; próg 60% n; n < 4 → nieinformatywny; szkoda rozpoznawana niezależnie od bramki).

| Kategoria | Werdykt | Skutek (propozycja do decyzji Michała) |
|---|---|---|
| lepsza | WYNIK: prz_sym lepsza w rzędzie 4 na U4S (przewaga tempa, czyli pola przy równym budżecie, nie pokrycia końcowego) | propozycja do decyzji: prz_sym domyślna dla światów na U4S. Wynik pokrywa tylko zakwalifikowane prawa z klasy większych termów (generator 10202, \|W\| ≥ 20, \|TR\| ≥ 15, pula ≥ 90%, mediana snu BAZY ≥ 10); dla innych praw na U4S to **decyzja przy braku sygnału szkody, nie wynik** (B1). U4 (S-0b, stare testy) bez zmian, bo nie jest zamknięte |
| gorsza | WYNIK NEGATYWNY | bez zmian; diagnoza rozjazdu z rzędem 3 |
| nierozstrzygnięta | H_P4 NIEPOTWIERDZONA | bez zmian |
| nieinformatywny | NIEINFORMATYWNY | bez zmian |

Opisowo: stałe okno, pokrycie końcowe, ułamek luki ((TEST − BAZA)/(wyrocznia − BAZA); wyrocznia jest zachłanna, nie jest sufitem, ułamek może być < 0 lub > 1),
prawda_TRh_orb, sym_F/sym_E, skład puli, liczba ziaren z różnicą zerową i ujemną oraz liczba praw z M1 ≡ 0 (Z4). Uwaga z dev: w małych światach obie heurystyki często dochodzą do pełnego TR, więc zysk
dotyczy tempa, nie zasięgu. Prawa z M1 ≡ 0 obniżają udział „lepsza” i bramki; bramka może nie przejść przy dużym M1, a ułamek luki bywa ≈ 1
(prz_sym ≈ wyrocznia). Prawo 2 ma w kwalifikacji pulę dokładnie 0,9 i może zostać zastąpione rezerwą (Z4).
Moc (recenzja przed, 10 zakwalifikowanych kandydatów spoza listy, ziarna 5200–5209): P(„lepsza”) ≈ 1 w bootstrapie; margines bramki wąski (7/10 przy progu 6).

## 5. Ziarna i generatory

Zużyte: 5180–5189 (dev), 5190–5199 (kwalifikacja), 5200–5209 (recenzja przed), **5210–5249 (walidacja)**, 5250–5259 (recenzja po). Wolne od 5260.
Generator 10202 zużyty (40 kandydatów). Bloki 2000–3999 należą do benchmarku GSI.

## 6. Kontrola jakości

`pytest` (w tym `tests/test_u4s.py`: zamknięcie U4S, hash, świat = orbita, odmowa prz_sym na U4). Runner odmawia przy brudnym drzewie `rdzen/`, istniejącym wyniku,
linii statusu innej niż „Status: **ZAMROŻONA**”, niezgodnym hashu runnera (§9), listy praw, U4S lub dowolnego pliku z `KOD`.
Kruchość (Z5): `prawdziwosc._uniwersum` rozpoznaje uniwersum po liczbie magm (3^9 albo |U4S|); nowe uniwersum o tej samej liczności byłoby rozpoznane błędnie.
W tym teście uniwersum jest przypięte hashem U4S w runnerze. Wagi `waga_*` (nieużywane tu) obsługują tylko rząd 3.
Kolejność zamrożenia (Z6): `SHA` w runnerze (`--hashe`), potem RUNNER_SHA256 tutaj, potem commit tego pliku razem z raportem recenzji przed; dopiero wtedy runner.
Niezależny recenzent przed zamrożeniem i po wyniku.

## 9. Hash runnera

RUNNER_SHA256: `0cba47a34ca1333acf010c741790c953c49d261c8c06d50bf38f3df59116800e`
