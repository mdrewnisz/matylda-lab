# PRAWDZIWOSC4: odsiew fałszu w rzędzie 4 (U4S) – raport

Prerejestracja: `PREREJESTRACJA_PRAWDZIWOSC4.md`, zamrożona w f6ef1f3. Wynik: `wyniki/prawdziwosc4_walidacja.json` i `.log` (5e9fb84).
Recenzja przed: `wyniki/PRAWDZIWOSC4_RECENZJA_PRZED.md`. Recenzja po: `wyniki/PRAWDZIWOSC4_RECENZJA_PO.md`.

## Werdykt

**WYNIK:** prz_sym (odsiew kandydatur obalonych przez izomorficzne obrazy znanych magm + Ê na orbicie) jest lepsza od heur_przyrostu
w rzędzie 4 na uniwersum U4S. Kategoria „lepsza”: 10/10 ważnych praw, gorsza 0/10, bramka (wyrocznia przyrostu) 10/10.
Prawo 2 nie spełniło progu ważności (pula 1. snu 0,75) i zostało zastąpione pierwszą rezerwą zgodnie z §2.
Recenzja po potwierdza integralność: hashe 23 plików kodu, runnera, prerejestracji, U4S i listy praw zgodne; commit wyniku zawiera tylko wyniki;
prz_sym nie ma dostępu do świata; licznik prawdziwych kandydatur odrzuconych przez odsiew = 0 wszędzie; budżet równy.

## Wielkość efektu (M1 = pole pod krzywą pokrycia TR po dniu 1, różnica do heur_przyrostu, ci95 bootstrap)

| prawo | prz_sym | wyrocznia przyrostu | sym_F (sam odsiew) | sym_E (samo Ê) |
|---|---|---|---|---|
| L:((x*((z*y)*z))*x)=y | 0,03 [0,01; 0,07] | 0,03 | −0,04 | −0,01 |
| L:(((y*x)*(y*x))*y)=y | 1,90 [1,65; 2,16] | 1,90 | 0,98 | 0,18 |
| L:((z*(z*x))*(y*y))=(z*y) | 2,74 [2,28; 3,24] | 2,74 | 2,75 | 1,97 |
| L:(z*(z*((z*z)*y)))=y | 0,42 [0,27; 0,60] | 0,49 | 0,37 | 0,23 |
| L:((x*z)*(z*y))=(x*y) | 1,39 [1,08; 1,75] | 1,39 | 1,14 | 0,46 |
| L:((x*(x*y))*x)=((z*z)*(y*x)) | 0,94 [0,74; 1,16] | 0,88 | 0,81 | 0,38 |
| L:(x*(y*(y*y)))=(y*x) | 1,52 [1,29; 1,77] | 1,78 | 1,09 | 0,23 |
| L:(x*((z*x)*x))=((z*x)*x) | 3,71 [3,31; 4,11] | 3,92 | 3,64 | 1,56 |
| L:((x*z)*(x*z))=(((z*x)*z)*x) | 1,38 [1,04; 1,77] | 1,60 | 1,01 | 0,23 |
| L:((z*x)*z)=((z*(z*y))*x) (rezerwa) | 1,65 [1,30; 2,02] | 2,16 | 1,61 | 0,51 |

## Interpretacja i zastrzeżenia

- **WYNIK:** przewaga dotyczy tempa (pole przy równym budżecie), nie pokrycia końcowego (różnica pokrycia końcowego ≈ 0). Bezwzględnie efekt jest mały, ok. 1–5% pola.
- **WYNIK:** w 5 najmniejszych światach orbita znanych magm obejmuje 96–100% świata, więc prz_sym praktycznie równa się wyroczni (ułamek luki ≈ 1).
  **WNIOSKOWANIE:** to własność U4S jako małej, domkniętej próbki rzędu 4. Wielkości efektu nie wolno przenosić na pełne M4.
- **WYNIK:** prawo 1 ma „lepsza” tylko formalnie: 35/40 ziaren daje różnicę zero, a na nowych ziarnach recenzji (5250–5259) jest 0/10 niezerowych. Werdykt od niego nie zależy (bez niego 9/9).
- **WYNIK (ablacja opisowa):** efekt niesie głównie sam odsiew fałszu (sym_F bliskie prz_sym w 9/10 praw). Samo Ê na orbicie daje mniej, ale jest dodatnie w 9/10.
- Zero odrzuconych prawdziwych kandydatur to konieczność przy zamkniętym U4S (obraz izomorficzny magmy ze świata też jest w świecie), a nie dowód ostrożności heurystyki.
- **WYNIK (diagnostyka recenzji po, ziarna 5250–5259):** prawa 9 i 10 się replikują; druga rezerwa L:((y*y)*(y*x))=(y*((y*z)*z)) daje 1,80 [1,10; 2,46]; prawo 1 daje dokładnie 0.
- Zakres (B1): wynik obejmuje zakwalifikowane prawa z klasy większych termów (generator 10202, |W| ≥ 20, |TR| ≥ 15, pula ≥ 90%, mediana snu ≥ 10). Dla innych praw na U4S rozszerzenie jest decyzją przy braku sygnału szkody, nie wynikiem.
- Kruchość (Z5): `prawdziwosc._uniwersum` rozpoznaje uniwersum po liczbie magm. Przed włączeniem domyślnej trzeba to utwardzić.

## Rekomendacja (do decyzji Michała)

Dopisać „4S” w `petla.domyslna_intuicja` → prz_sym; U4 (niezamknięte) zostaje przy HeurystykaPrzyrostu(1). Razem z tym utwardzić rozpoznawanie uniwersum (Z5).

## Ziarna i generatory

Zużyte: 5180–5189 dev, 5190–5199 kwalifikacja, 5200–5209 recenzja przed, 5210–5249 walidacja, 5250–5259 recenzja po. Wolne od 5260. Generatory 4444 (dev) i 10202 (prawa) zużyte.
