# Kot kontrolny: plan testu

Status: **ZAMROŻONY** przed pierwszym uruchomieniem kota (23.12.2026). Zmiany po tej dacie tylko w sekcji „Odstępstwa”.

## Pytanie
Czy mały, deterministyczny kot, czytający surowy stan nocnego cyklu, wykrywa usterki, które przechodzą przez obecne zabezpieczenia,
i czy nie blokuje przy tym poprawnych nocy? Jeśli nie, kot zostaje maskotką i nie dostaje prawa weta.

## Ramiona
- **Strażnik (linia bazowa):** to, co działa dziś. Po wstrzyknięciu usterki uruchamiana jest prawdziwa następna noc (`matylda_rdzen.nocny.noc`).
  Wykrycie = wyjątek dowolnego rodzaju (integralność, zniknięte rekordy, obce kanały, odmowa kodeka Praxis).
- **Kot:** patrol po commitach (`kot.patrol`). Wykrycie = co najmniej jedno WETO albo UWAGA. WETO liczone osobno.
Oba ramiona dostają ten sam zmutowany stan. Usterka siedzi w ostatnim commicie historii (noc albo zapis decyzji).

## Zbiory
- **A. Losowe mutacje (główny):** losowy plik stanu, losowa ścieżka JSON (w magazynie: losowy rekord i pole), losowa zmiana typu
  (liczba ±, tekst podmieniony na inną wartość tej samej ścieżki albo zmieniony znak, element usunięty lub powielony). Autor kota nie wybiera miejsc. Bez doboru po wyniku.
- **B. Usterki nazwane:** użyte ziarno, zmieniony hash, przekroczony budżet, dryf świata, sfałszowany werdykt, podrobiona decyzja,
  ominięty hamulec, przepisana historia itd. Opisowo, bo tę listę układa autor kota.
- **C. Uważny przeciwnik:** usterki pisane PO zamrożeniu kota, spójne w wielu plikach naraz. Kot nie jest po nich zmieniany; to spis luk.
- **D. Czyste historie:** kilkudniowe przebiegi z różnym zachowaniem człowieka (zgoda na wszystko, część, inna decyzja, brak odpowiedzi,
  pominięty dzień). Każdy alarm tutaj jest fałszywy.
- **E. Prawdziwa historia** matylda-stan od 21.12 (opisowo).

## Podział
Dewelopment: ziarno losowania 1. Walidacja: ziarno 2, uruchamiana raz, po commicie z zamrożonym kotem. Zbiory A i D w walidacji są nowe.

## Kryteria (walidacja)
1. D: zero WETO; UWAGA w najwyżej 5% commitów.
2. A: kot wykrywa co najmniej 80% mutacji i o co najmniej 20 punktów procentowych więcej niż strażnik (te same mutacje, test McNemara p < 0,01).
Oba spełnione = WYNIK „kot pomaga”. Tylko pierwsze = „nieszkodliwy, bez wykazanej korzyści”. Niespełnione pierwsze = kot nie dostaje weta.

## Znane ograniczenia
- Świat testu to H = łączna, rząd 3; jeden rdzeń i jeden układ plików.
- Autor kota, usterek nazwanych i testu jest ten sam (Claude). Zbiór A ma to osłabić, ale nie zastępuje niezależnej recenzji.
- Losowe mutacje nie są modelem prawdziwych awarii; mierzą zasięg wzroku, nie prawdopodobieństwo wypadku.

## Odstępstwa
1. **Walidacja v1 (ziarno 2) przeszła kryteria, ale nie wystarczyła.** Czyste historie miały najwyżej 5 nocy. Sprawdzenie 18 nocy z rzędu
   pokazało fałszywe UWAGI: kot uznawał zwykłe „śmiałe” tezy późniejszych nocy za nieznane zdania. Kryterium 1 nie objęło więc realnego użycia.
   Poprawka (v2): oba rodzaje snu i wszystkie stany pamięci są w szablonach równoważne. Wynik v1 zostaje w `wyniki/walidacja_v1.json`.
2. **Walidacja v2 (ziarno 5)** ma te same kryteria i nowe mutacje, a do zbioru D dochodzą historie po 12–18 nocy.
3. Dla mutacji, których reguły nie widzą, próba uruchamia powtórkę nocy (`powtorka.py`). Liczona osobno, nie wchodzi do kryteriów.
4. Po walidacji v2 (uwaga z recenzji Codex w PR 31): `powtorka.py` rozpakowuje kod także w Pythonie 3.11.0–3.11.3.
   Reguły kota są bez zmian, ale hash v2 obejmuje ten plik, więc nie zgadza się już z bieżącym kodem. Walidacji nie powtarzano.

## Zamrożenie v1 (przed walidacją)
KOT_SHA256: `bc31ca63f72b8b7b2d446a3390e0fae9a8bc8df900fd2ec582c646615527223c`
Obejmuje reguły, politykę, szablony i samą próbę; walidacja (ziarno 2) odmawia startu przy innym hashu.
Rozmiar walidacji: 400 mutacji losowych, 40 czystych historii, 3 próby każdej usterki nazwanej.
Dewelopment: v0 wykryła 175/200 mutacji, v1 po poprawkach 200/200 na tych samych mutacjach (liczba dopasowana, nie wynik).

## Zamrożenie v2 (przed walidacją, ziarno 5)
KOT_SHA256: `93693f443dfaad52e72d60a719508d0b0af0de3db35e3050d69d89f81fae0bec`
Rozmiar: 400 mutacji, 30 krótkich i 10 długich czystych historii, 2 próby każdej usterki nazwanej.
