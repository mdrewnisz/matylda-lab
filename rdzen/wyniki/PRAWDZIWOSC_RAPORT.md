# Odsiew fałszu w puli snu przez symetrię (rząd 3): raport (28.11)

Prerejestracja: `PREREJESTRACJA_PRAWDZIWOSC.md`, zamrożona w 7c8b3b3. Wynik: `wyniki/prawdziwosc_walidacja.json`, commit 4f60f2e, jedno uruchomienie.
Dev: `wyniki/PRAWDZIWOSC_DEV.md`. Recenzje: `wyniki/PRAWDZIWOSC_RECENZJA_PRZED.md`, `wyniki/PRAWDZIWOSC_RECENZJA_PO.md`.
Integralność potwierdził niezależny recenzent: kod bez zmian, hashe zgodne, replikacja odtwarza wynik w całości.

## Werdykt (wg tabeli §4)

**WYNIK CZĘŚCIOWY: `prz_sym` jest lepsza od `heur_przyrostu` w dużych światach rzędu 3 (5/5 praw), a małe światy są nieinformatywne (ważne 2 z 7 praw).**
Skutek wg §4: bez zmiany domyślnej intuicji, replikacja słabszego przedziału.

| Przedział | Ważne prawa | Bramka | Lepsza | Gorsza | Kategoria |
|---|---|---|---|---|---|
| MAŁE (48–233 magm) | 2 z 7 | 2/2 | 2/2 | 0/2 | nieinformatywny (n < 4) |
| DUŻE (510–789 magm, analizowane) | 5 z 7 (wszystkie ważne) | 5/5 | **5/5** | 0/5 | lepsza |

## M1: prz_sym − heur_przyrostu (średnia, 95% CI)

| Przedział | Prawo | M1 | Wyrocznia − baza | Ułamek luki | Sam filtr (sym_F) | Samo Ê na orbicie (sym_E) | Precyzja 10 wybranych w 1. śnie: baza → prz_sym (wyrocznia) |
|---|---|---|---|---|---|---|---|
| małe | (x(xy))y = x((zz)y) | +0,45 [0,33; 0,59] | +0,47 | 0,96 | +0,44 | +0,40 | 0,78 → 0,97 (0,98) |
| małe | ((yy)(xy))x = x(xy) | +0,74 [0,62; 0,88] | +0,92 | 0,81 | +0,73 | +0,72 | 0,52 → 0,93 (0,99) |
| duże | y(xy) = (xy)(yy) | +1,90 [1,69; 2,12] | +3,04 | 0,63 | +1,57 | +1,52 | 0,35 → 0,57 (1,00) |
| duże | (xx)((zz)z) = z | +2,78 [2,51; 3,04] | +3,23 | 0,86 | +2,70 | +1,57 | 0,24 → 0,61 (0,90) |
| duże | ((xy)x)z = (xy)z | +1,20 [1,02; 1,39] | +1,85 | 0,65 | +1,17 | +0,97 | 0,51 → 0,75 (0,98) |
| duże | (zz)(y(xx)) = yy | +1,65 [1,40; 1,91] | +3,91 | 0,42 | +1,64 | +1,19 | 0,18 → 0,60 (0,93) |
| duże | z((yy)z) = y(z(yz)) | +0,34 [0,16; 0,51] | +2,66 | 0,13 | +0,30 | +0,17 | 0,39 → 0,57 (1,00) |

Pokrycie końcowe jest równe we wszystkich prawach (CI obejmuje 0): to zysk **tempa**, nie zasięgu, tak samo jak u wyroczni.

## Ustalenia

| Ustalenie | Status |
|---|---|
| DUŻE: prz_sym lepsza od heur_przyrostu 5/5, nigdzie gorsza; ułamek luki 0,13–0,86 (mediana 0,63) | **WYNIK** (prerejestrowany) |
| MAŁE: 2/2 ważne prawa lepsze, ale przedział nieinformatywny (n = 2 < 4) | WYNIK (nieinformatywny); 0/120 ziaren ujemnych to opis, nie test |
| Mechanizm: odsiew fałszu. Precyzja wybranych w 1. śnie rośnie w DUŻYCH z 0,18–0,51 do 0,57–0,75; sam filtr daje 82–99% efektu | WYNIK opisowy |
| Zysk tylko w tempie; pokrycie końcowe równe | WYNIK |
| prawda_TRh_orb nie jest sufitem (w y(xy) prz_sym go przewyższa) | WYNIK (ostrzeżenie interpretacyjne) |
| Małe światy są nieważne, bo sen ma mało pracy (3–16 z 50 wywołań): dzień 1 domyka prawie wszystko albo generator snu nie proponuje brakujących krawędzi | WYNIK diagnostyczny recenzji (ziarna 5080–5089) |
| Pozostała luka w dużych (np. z((yy)z), 0,13) to głównie błąd kolejności Ê, nie brak prawdy | WNIOSKOWANIE |
| Następny zysk: lepsze szacowanie porządku (Ê/TR̂), nie dalszy odsiew | SPEKULACJA |

Czego **nie** wolno pisać: że intuicja „rozpoznaje prawdziwość” (odsiewa tylko fałsz, tylko przez literały), że jest „lepsza w małych” albo „w całym rzędzie 3”,
że „zwiększa pokrycie”. Wynik zależy od jawnego założenia: świat zadany równością, czyli zamknięty na izomorfizm (pełne M3, rząd 3; nie U4).

## Rekomendacja (do decyzji Michała)

Wg §4 i recenzji po: **bez zmiany domyślnej teraz**. Następny krok: replikacja MAŁYCH ze zmienionym doborem praw
(kwalifikacja ważności przed zamrożeniem na osobnych ziarnach, ok. 10 ważnych praw, raport praw z małą pracą snu), kod heurystyki bez zmian, ziarna od 5090.
Alternatywa: przyjąć prz_sym jako domyślną w rzędzie 3 już teraz („niegorsza i zwykle lepsza”); recenzent jej odradza, bo §4 przewidział ten przypadek,
a dane o nieszkodliwości w małych są w dużej części nieprerejestrowane.

## Zużyte ziarna

2090–2099 (dev), 2090–2095 (próba runnera), 5000–5009 (potw. dev), 5010–5069 (walidacja), 5070–5079 (recenzja przed), 5080–5089 (recenzja po). Wolne od 5090.
Generatory praw zużyte: 9595 (dev), 9696 (walidacja), 9797 (moc w recenzji przed).
