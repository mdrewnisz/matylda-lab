# Prerejestracja: niezależne powtórzenie C5

**Status: ZAMROŻONA 28.12.2026, przed pierwszym przebiegiem.** Zlecenie człowieka z 28.12.2026, 21:58 UTC.

Wykonuje nowy agent, który nie zna wyniku pierwszego przebiegu ani listy usterek znalezionych przez autora. Zlecający zna oba. Agent jest z tej samej rodziny modeli co autor, więc to niezależność osoby i danych, a nie rodziny.

## Co jest powtarzane
Kod, układ, miary, progi i reguła rozstrzygania są takie jak w `PREREJESTRACJA_C5.md`, ze skrótami plików z jej tabeli.

| Część | Ziarna | Rola |
|---|---|---|
| A. Powtórzenie na nowych danych | 1100–1111, każde raz, oba ramiona | **rozstrzyga** |
| B. Odtworzenie na starych danych | 1000–1011, każde raz, oba ramiona | opisowa; nie jest nowym dowodem. Czas procesora nie jest deterministyczny, więc liczby nie muszą się zgadzać co do sztuki |

## Rozstrzygnięcie części A
- **Powtórzone:** werdykt „ADAPTACYJNA LEPSZA” według tej samej reguły: co najmniej 10 z 12 par i średni zysk co najmniej 10%, zużycie różne najwyżej o 5%, zero wet.
- **Powtórzone tylko co do kierunku:** co najmniej 10 z 12 par, ale zysk poniżej 10%.
- **Niepowtórzone:** każdy inny ważny wynik.
- Bez dokładania par i bez łączenia części A i B. Awaria techniczna jak w pierwotnej prerejestracji.

## Niezależna kontrola
Agent pisze własny kod liczący wartość, zużycie i werdykt, bez użycia `miary` i `analiza`, i porównuje go z oryginałem. Rozbieżność trafia do raportu.

## Poza rozstrzygnięciem
Dodatkowe układy (np. równe programy, szybko zmienna wydajność) oraz inne definicje miary są **eksploracyjne**. Używają ziaren od 1200 i nie zmieniają werdyktu.
