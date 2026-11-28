# Replikacja PRAWDZIWOSC w małych światach rzędu 3: raport (28.11)

Prerejestracja: `PREREJESTRACJA_PRAWDZIWOSC_MALE.md`, zamrożona w 89d0c15. Wynik: `wyniki/prawdziwosc_male_walidacja.json`, commit d7a7c4c, jedno uruchomienie.
Recenzje: `wyniki/PRAWDZIWOSC_MALE_RECENZJA_PRZED.md`, `wyniki/PRAWDZIWOSC_MALE_RECENZJA_PO.md`. Integralność potwierdził niezależny recenzent:
hashe są zgodne, a replikacja z zamrożonego kodu odtwarza wynik w całości.

## Werdykt (wg §4)

**WYNIK: `prz_sym` jest lepsza od `heur_przyrostu` w zakwalifikowanych małych światach rzędu 3: 10/10 praw, bramka 10/10, gorsza 0/10.**
Ważnych było 12/12 praw, analizowano pierwsze 10.

| Prawo | Magmy | M1 prz_sym − baza | Wyrocznia − baza | Ułamek luki | Precyzja w 1. śnie: baza → prz_sym | Ziarna z różnicą = 0 / < 0 (z 60) |
|---|---|---|---|---|---|---|
| (xy)((zx)x) = x | 32 | +0,31 [0,22; 0,40] | +0,31 | 1,00 | 0,87 → 1,00 | 32 / 0 |
| ((yz)(zy))x = yx | 193 | +0,46 [0,33; 0,59] | +1,45 | 0,32 | 0,44 → 0,80 | 8 / 4 |
| ((yz)y)z = y(zy) | 196 | +1,20 [0,97; 1,44] | +2,12 | 0,56 | 0,52 → 0,81 | 5 / 2 |
| ((yy)z)(yz) = z | 43 | +0,18 [0,11; 0,24] | +0,26 | 0,68 | 0,93 → 0,99 | 33 / 1 |
| (z(yx))x = z(y(yx)) | 182 | +0,94 [0,79; 1,10] | +1,21 | 0,78 | 0,49 → 0,88 | 7 / 0 |
| (yz)z = y(yz) | 235 | +3,32 [3,03; 3,61] | +3,48 | 0,95 | 0,35 → 0,98 | 0 / 0 |
| z(yy) = (z(xz))y | 107 | +1,11 [0,89; 1,33] | +1,14 | 0,97 | 0,54 → 0,99 | 3 / 0 |
| y((zy)(xy)) = (yx)y | 146 | +0,45 [0,35; 0,56] | +0,96 | 0,47 | 0,55 → 0,78 | 13 / 0 |
| y(((xy)z)y) = (zz)y | 100 | +0,45 [0,34; 0,56] | +0,46 | 0,96 | 0,65 → 1,00 | 16 / 0 |
| (xz)(yy) = (z(yx))y | 187 | +0,71 [0,55; 0,86] | +0,74 | 0,96 | 0,64 → 0,86 | 17 / 0 |

Pokrycie końcowe jest równe w 10/10 praw, więc zysk dotyczy tempa. Bezwzględnie zysk jest mały: 0,4–4,2% |TR|.

## Ustalenia

| Ustalenie | Status |
|---|---|
| Zakwalifikowane małe (20–300 magm, generator 9898, praca snu ≥ 10): prz_sym lepsza 10/10, ułamek luki 0,32–1,00 (mediana 0,87) | **WYNIK** (prerejestrowany) |
| Razem z PRAWDZIWOSC (duże ≥ 500, 5/5): przewaga w obu prerejestrowanych przedziałach | WYNIK (dwa testy) |
| Zysk tempa, nie zasięgu; w małych światach bezwzględnie mały; 7/600 ziaren ujemnych (min −0,71) | WYNIK opisowy |
| Mechanizm: odsiew fałszu przez symetrię; precyzja w 1. śnie rośnie z 0,35–0,93 do 0,78–1,00 | WYNIK opisowy |
| Sam filtr (sym_F) daje zwykle 82–96% efektu, ale w ((yy)z)(yz) = z jest istotnie gorszy od bazy; pełna prz_sym nie | WYNIK opisowy (nie przyjmować sym_F osobno) |
| Poza populacją (diagnostyka, ziarna 5170–5179): 8 praw odrzuconych w kwalifikacji 0/80 ziaren ujemnych; 10 praw 300–500 magm 10/10 lepsze; 10 małych bez kwalifikacji 10/10 lepsze | WYNIK diagnostyczny (nieprerejestrowany, 10 ziaren na prawo) |
| Ryzyko szkody poza populacją niskie | WNIOSKOWANIE |

Nie wolno pisać: „lepsza w małych światach” bez słowa „zakwalifikowanych”, „w całym rzędzie 3” (300–500 magm są tylko w diagnostyce), „duży zysk”,
„nigdy nie szkodzi”, „zwiększa pokrycie”, „rozpoznaje prawdziwość”. O rzędzie 4 nie wolno pisać niczego.

## Rekomendacja (do decyzji Michała)

Wg §4 i recenzji po: **prz_sym jako domyślna intuicja w rzędzie 3, rząd 4 bez zmian (HeurystykaPrzyrostu(1))**, z zastrzeżeniami:
1. Wynikami pokryte są zakwalifikowane małe (9898) i duże ≥ 500 (9696). Dla 300–500 magm i praw z małą pracą snu to decyzja przy braku sygnału szkody, nie wynik.
2. Założenie: świat zamknięty na izomorfizm (pełne M3). W słowniku „baza” prz_sym nic nie wnosi.
3. Zysk dotyczy tempa, nie zasięgu; w małych światach jest mały.
4. Wdrożenie: strażnik rzędu jako jawny wyjątek zamiast `assert`, wybór w `petla.domyslna_intuicja` po `rzad`, test. Linie bazowe: HeurystykaPrzyrostu(1), HeurystykaGrafu.

Ostrożniejsza alternatywa: prerejestrowany test 300–500 magm (generator 10101 bez 20 praw z diagnostyki, ziarna od 5180).

## Zużyte ziarna i generatory

5090–5099 (kwalifikacja), 5100–5109 (recenzja przed), 5110–5169 (walidacja), 5170–5179 (recenzja po). Wolne od 5180.
Generatory: 9898 zużyty (40 kandydatów); 10101 częściowo (20 praw z diagnostyki, `wyniki/prawdziwosc_male_recenzja_po_prawa10101.json`; dalsze prawa z niego filtrować przeciw nim).
