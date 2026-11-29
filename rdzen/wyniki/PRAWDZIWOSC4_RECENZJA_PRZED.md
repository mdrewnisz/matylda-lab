# Recenzja przed zamrożeniem: PRAWDZIWOSC4 (odsiew orbitą w rzędzie 4, U4S)

Niezależny recenzent (wrogi), nie autor. Przedmiot: `PREREJESTRACJA_PRAWDZIWOSC4.md` (SZKIC, commit b4fcae4), `uniwersum4s.py`, zmiany w `swiat.py` i `prawdziwosc.py`,
`prawdziwosc4_{dev,wybor_praw,walidacja}.py`, `tests/test_u4s.py`, `wyniki/prawdziwosc4_{dev,prawa}.json`.
Przebiegi pętli: **tylko ziarna 5200–5202 i 5200–5209**, **tylko 10 zakwalifikowanych kandydatów spoza listy 12** (13+ z tabeli `kandydaci`).
Żadnego z 12 praw listy nie uruchomiłem w pętli; generatora 10202 nie użyłem poza odtworzeniem listy. Skrypty: scratchpad (`s1.py`, `s3.py`, `moc.py`, `an.py`, `proba.py`, `det.py`).

## Co sprawdziłem (WYNIK)

- **U4S zamknięte:** 119 247 magm, bez powtórzeń, hash zgodny, każda z 24 kolumn `obrazy()` to permutacja U4S, U4 ⊂ U4S, orbita(U4) = U4S (5 088 orbit).
- **W_H(U4S) = orbita(W_H(U4))**: równość zbiorów na 23 prawach (12 listy, 20 pierwszych kandydatów, łączność, przemienność, idempotentność) — tylko maski, bez pętli.
- **Rząd 3 bez zmian:** 12 przebiegów (3 prawa × 2 ziarna × prz_sym i prawda_TRh_orb) daje identyczne krzywe w kodzie z origin/main i w obecnym. Zmiana w rzędzie 3 sprowadza się do `_uniwersum → (_obrazy(), PERMS)`.
- **Odsiew nie obala prawdy:** logicznie znane magmy to obserwacje z `sw.world` i kontrprzykłady weryfikatora, świat jest zamknięty na izomorfizm, więc orbita ⊂ świat i obalenie przez nią jest prawdziwym obaleniem. Empirycznie: BŁĄD = 0 w dev (12 światów) i w 400 przebiegach recenzji.
- **Determinizm:** identyczne wyjście `_komorka` przy PYTHONHASHSEED 1 i 777.
- **Lista:** PRAWA_SHA256 zgodny; tabela §2 zgodna z JSON co do każdej liczby; `kandydaci()` odtwarza 40 kandydatów (napis, magmy, TR, Jaccard), odrzucenia i 549 zakazanych bit w bit (bez kwalifikacji); żaden napis z 12 nie występuje poza prerejestracją i JSON.
- **Rozłączność:** `swiaty_dev(12)` (generator 4444) jest prefiksem `swiaty_dev(120)` na liście zakazanej; maks. Jaccard walidacja–dev 0,41, para walidacyjna 0,37.
- **Czas/pamięć:** 400 przebiegów (10 praw × 10 ziaren × 4 ramiona) w 155 s na 3 procesach; proces ~2,1 GB RSS. Walidacja 1 920 przebiegów ≈ 12–20 min, ~7 GB. Bez ryzyka.
- **Próba generalna `analiza`** (bez `main()`): 2 prawa × ziarna 5200–5202 → „nieinformatywny” (n < 4), JSON serializuje się; 10 praw z 2 sztucznie unieważnionymi i `NA_ANALIZE=6` → rezerwy wchodzą poprawnie; wszystkie nieważne → „nieinformatywny”.

## Moc (ziarna 5200–5209, 10 zakwalifikowanych kandydatów spoza listy)

Kategoria z runnera na 10 ziarnach: **lepsza** (6/10 lepsza, 7/10 bramka, 0 gorsza). Bootstrap 40 ziaren z 10: P(„lepsza”) ≈ 1,00 (400/400), bramka ≥ 6/10 we wszystkich losowaniach.
Margines jest jednak wąski: 3 z 10 praw mają różnicę zerową w ≥ 9/10 ziaren (np. `((y*x)*(x*(z*z)))=z`: M1 = 0, orbita obala 0% puli), więc ani „lepsza”, ani bramka. Różnica pokrycia końcowego wyszła 0 — efekt to tempo.

---

## B — blokujące

**B1. Skutek „lepsza” wychodzi poza badaną populację i poza to, co mierzy M1.** (§4, tabela; §1)
§4 proponuje „prz_sym domyślna dla światów rzędu 4 na U4S”. Test obejmuje prawa z klasy większych termów (generator 10202), |W| ≥ 20, |TR| ≥ 15, zakwalifikowane (pula ≥ 90%, mediana snu BAZY ≥ 10). To ten sam problem, co B1 w recenzji przed MALE.
Scenariusz: wynik „lepsza” zostaje użyty jako uzasadnienie domyślnej dla praw odrzuconych kwalifikacją albo małych termów, bez danych.
Do tego M1 mierzy tempo przy równym budżecie, a nie zasięg (koniec = 0 w próbie). Poprawka (tekst): w skutku dopisać populację i „przewaga tempa (pole), nie pokrycia końcowego”. Rozszerzenie poza populację nazwać decyzją, nie wynikiem.

**B2. `KOD` jest niekompletny.** (`prawdziwosc4_walidacja.KOD`)
W przebiegu ładują się `heurystyki4.py` (import w `heur4_walidacja`) i `heur4_dev.py` (import w `prawdziwosc4_dev`). Nie ma ich w `KOD`, nie ma też `__init__.py`.
Scenariusz: zmiana jednego z nich po zamrożeniu (efekt uboczny importu, podmiana nazwy) przechodzi kontrolę hashy. Poprawka: dopisać trzy pliki do `KOD`, odświeżyć `SHA`.

## Z — zalecenia

**Z1. Rozłączność MAGM jest słabsza, niż sugeruje §2.** Reguła „bez zawierania świata” dotyczy tylko praw testowanych, nie światów dev. Prawa 4, 6, 7 i 9 zawierają cały świat jakiegoś prawa dev. Magmy prawa 4 leżą w 100% w sumie światów dev, prawa 6 w 92%, pozostałych w 32–67%.
Heurystyka nie ma parametrów dopasowanych na dev, więc ryzyko jest małe, ale §2 ma to podać liczbowo. Opcja: rozszerzyć regułę nadzbioru na dev i wziąć kandydatów 13+ (kwalifikacja jest ślepa na prz_sym, więc to nie jest wybór po wyniku).

**Z2. Dev raportowany bez reguły ważności.** 4 z 12 światów dev mają pulę 0,8 (< 0,9). Podać „lepsza” na ważnych (x/8) obok 10/12.

**Z3. Atrybucja.** prz_sym to odsiew i Ê liczone na orbicie (24 razy więcej „znanych” magm). Zdanie „sygnał odsiewa wyłącznie fałsz” dotyczy filtra, a Ê zmienia też ranking. Bez ramienia ablacyjnego wynik nie rozdziela tych dwóch składników; napisać to wprost.

**Z4. Prawa zdegenerowane i ważność.** Prawo 2 ma w kwalifikacji pulę dokładnie 0,9, więc może wypaść i wejdzie rezerwa. Prawa z M1 ≡ 0 obniżają n-procent dla „lepsza” i bramki; w raporcie podać ich liczbę. Przypomnieć w §4, że bramka może nie przejść przy dużym M1, a ułamek luki bywa ≈ 1 (prz_sym ≈ wyrocznia).

**Z5. Kod.** `_uniwersum` rozpoznaje uniwersum po liczbie magm. Lepiej po jawnym rzędzie albo po hashu (kruche przy nowym uniwersum o tej samej liczności).
`waga_sym`, `waga_kalibrowana` i `waga_fB` nadal używają rzędu 3 (PERMS, `orbita` z domyślnym nm). Na U4S dają błędne wyniki. W runnerze ich nie ma, ale warto dodać asercję.
Test `test_u4s_zawiera_u4_i_swiat_to_orbita` sprawdza tylko `orbita(world[:50]) ⊆ W`; dodać pełną równość W_H(U4S) = orbita(W_H(U4)).

**Z6. §9/§6.** Opisać kolejność zamrożenia: najpierw `SHA` w runnerze, potem RUNNER_SHA256 w prerejestracji, potem commit. Raport recenzji w `rdzen/wyniki/` musi być zacommitowany przed startem, bo inaczej runner odmówi startu (brudne drzewo).

## Werdykt

**ZAMRAŻAĆ PO POPRAWKACH** (B1 to tekst, B2 to dwie linie). Konstrukcja U4S, orbita, rząd 3, integralność i analiza są poprawne. Moc dla „lepsza” jest wysoka (≈ 1 w symulacji), choć margines bramki to 1 prawo na 10 kandydatów recenzji.
