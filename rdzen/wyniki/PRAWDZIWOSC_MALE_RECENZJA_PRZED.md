# Recenzja przed zamrożeniem: PRAWDZIWOSC_MALE (replikacja w małych światach rzędu 3)

Niezależny recenzent (hostile review), nie autor. Przedmiot: `PREREJESTRACJA_PRAWDZIWOSC_MALE.md` (SZKIC, commit 7ae7b12), `matylda_rdzen/prawdziwosc_male_wybor_praw.py`,
`matylda_rdzen/prawdziwosc_male_walidacja.py`, `wyniki/prawdziwosc_male_prawa.json`. Kontekst: `PREREJESTRACJA_PRAWDZIWOSC.md`, `prawdziwosc_walidacja.py`, `prawdziwosc.py`,
`wyniki/PRAWDZIWOSC_RAPORT.md`, `wyniki/PRAWDZIWOSC_RECENZJA_PRZED.md`, `wyniki/PRAWDZIWOSC_RECENZJA_PO.md`, `heur4_walidacja.kategoria`, `s1b.py`, `s0.ci95`.

Skrypty i surowe wyjścia recenzji leżą poza repo, w `scratchpad/recenzja_male_przed/`:
- `deps.py`: statyczne domknięcie importów runnera i wyboru praw wobec `KOD`; `mods.py`: moduły faktycznie ładowane w przebiegu;
- `repro.py`, `prawa_repro.json`: odtworzenie `prawdziwosc_male_prawa.json` (z kwalifikacją, ziarna 5090–5099, zapis tylko do scratchpadu);
- `sim.py`, `sim.pkl`: przebiegi pętli (zamrożony `prawdziwosc_walidacja._komorka`, 8 ramion);
- `an.py`, `an.json`, `an.out`: M1, bramka, praca snu, ważność per prawo; `bias.py`, `bias.out`: obciążenie kwalifikacji;
- `moc.py`, `moc.out`: próba generalna analizy runnera i symulacja mocy.

Przebiegi pętli: **wyłącznie ziarna 5100–5109**, **wyłącznie prawa spoza listy 12**: 28 pozostałych kandydatów z tabeli `kandydaci` (20 zakwalifikowanych + 8 odrzuconych)
oraz 7 praw MAŁYCH walidacji PRAWDZIWOSC (już zużytych). 35 praw × 10 ziaren × 8 ramion = 2 800 przebiegów.
Odtworzenie listy powtórzyło deterministycznie kwalifikację autora (ramię `heur_przyrostu`, ziarna 5090–5099, 40 kandydatów), bez nowych danych.
**Ziaren 5110–5169 nie użyłem. Żadnego z 12 praw listy nie uruchomiłem.**

**Werdykt ogólny:** łańcuch integralności jest szczelny, lista odtwarza się bit w bit, zamrożony kod PRAWDZIWOSC jest niezmieniony,
czasowa podmiana `V.NA_ANALIZE` jest bezpieczna. Moc dla kategorii „lepsza” jest bardzo wysoka (≈ 0,99).
Przed zamrożeniem trzeba poprawić **1 rzecz blokującą**: hipoteza i skutek §4 mówią o „światach 20–300 magm” i „rzędzie 3”, a test dotyczy populacji zawężonej kwalifikacją,
której kryterium koreluje z wielkością efektu. To poprawka tekstu. Najważniejsze zalecenia: Z1 (bramka może zawieść tam, gdzie prz_sym jest wyraźnie lepsza) i Z2 (moc i wielkość efektu).

---

## 1. Blokujące

### B1. Hipoteza i skutek „lepsza” wychodzą poza populację, którą test bada

§1 formułuje H_P(MAŁE) dla „światów 20–300 magm”, a skutek „lepsza” w §4 brzmi: „prz_sym domyślną intuicją w rzędzie 3”. Test bada węższą populację, z trzech powodów.

1. **Kwalifikacja wybiera prawa z większym efektem.** Prawa wchodzą na listę tylko wtedy, gdy pula 1. snu jest niepusta w ≥ 90% ziaren i mediana pracy snu BAZY wynosi ≥ 10.
   Na 28 kandydatach spoza listy (ziarna 5100–5109) praca snu BAZY z kwalifikacji koreluje z M1 prz_sym − BAZA: Spearman ρ = 0,40, p = 0,04.
   Mediana M1 wynosi 0,55 w prawach zakwalifikowanych i 0,19 w odrzuconych (Mann–Whitney p = 0,04). **WYNIK diagnostyczny.**
   To nie jest obciążenie na korzyść TESTU względem BAZY (patrz §3.2), tylko zawężenie populacji do praw z „miejscem na efekt”.
2. **Przedział 300–500 magm nie był badany ani w PRAWDZIWOSC (MAŁE [20, 300], DUŻE [500, ∞)), ani tutaj.**
   Skutek „domyślna w rzędzie 3” obejmowałby go bez danych.
3. **Wynik dotyczy klasy praw z generatora 9898 i tej samej reguły wyboru** (|TR| ≥ 15, klasa większych termów, Jaccard < 0,5 z zużytymi światami).

Poprawka (tekst, tania):
- w §1 dopisać do H_P(MAŁE): „…w prawach zakwalifikowanych (pula 1. snu w ≥ 90% ziaren i mediana pracy snu BAZY ≥ 10 na ziarnach kwalifikacji)”;
- w §4, w skutku „lepsza”, napisać wprost, że wynik obejmuje prawa zakwalifikowane w [20, 300] i prawa DUŻE ≥ 500.
  Rozszerzenie domyślnej na całe M3 opiera się dla praw odrzuconych (mała praca snu) i dla przedziału 300–500 wyłącznie na danych nieprerejestrowanych.
  Jeśli autor chce tego rozszerzenia, ma je nazwać „decyzją przy braku sygnału szkody”, a nie wynikiem;
- dodać zdanie o sygnale szkody w prawach odrzuconych (ta recenzja: 0/80 ziaren z M1 < 0, średnie 0,00…+0,94; recenzja po PRAWDZIWOSC: 0/70). Oba to diagnostyka, nie test.

---

## 2. Zalecenia

**Z1. Bramka (wyrocznia − BAZA) zawodzi w części praw, w których prz_sym jest wyraźnie lepsza.**
Na 20 zakwalifikowanych prawach spoza listy (5100–5109) `wyrocznia_przyrostu` − BAZA ≤ 0 w 3 prawach. Przykład: `(y((xx)z)) = ((yz)x)z` (125 magm) ma −0,71 przy M1 prz_sym +0,85;
`z((zx)(zz)) = z` (79 magm) ma −0,14 przy M1 +1,14. W 4/20 praw prz_sym > wyrocznia.
To samo zjawisko co w B2 recenzji przed PRAWDZIWOSC: zachłanny wybór po prawdziwym przyroście nie jest sufitem (WYNIK diagnostyczny; mechanizm: HIPOTEZA).
Ryzyko dla kategorii jest małe: w symulacji P(„nieinformatywny” przez bramkę) ≈ 0,005.
Ale §4 ma powiedzieć z góry, że:
- bramka może nie przejść w prawach z dużym M1;
- „ułamek luki” może być ujemny albo > 1;
- prawo bez bramki nadal liczy się w „lepsza” i „gorsza” (tak działa `kategoria`).
W raporcie podać liczbę praw z M1 > wyrocznia − BAZA.

**Z2. Moc: zastąpić odwołanie do 9797 własnym szacunkiem i dopisać wielkość efektu.**
Zdanie „szacunek recenzji przed PRAWDZIWOSC (…) i wynik 2/2 sugerują wysoką moc” opiera się na innych prawach. Szacunek tej recenzji (§4): P(„lepsza”) ≈ 0,995, P(„gorsza”) ≈ 0.
Wynika stąd, że „lepsza” jest prawie pewna, także dla praw z M1 rzędu +0,07, gdzie 8–9 z 10 ziaren ma różnicę 0.
Kategoria sprawdza więc głównie **kierunek i brak szkody**, a nie praktyczną wielkość zysku.
Zalecam opisowo (bez zmiany kryterium) raportować per prawo:
- M1 względne (M1 / mediana pracy snu BAZY albo M1 / (wyrocznia − BAZA), gdy > 0);
- liczbę ziaren z różnicą 0 i z różnicą < 0.
Tak zaleciła już recenzja po (pkt 3) i w szkicu tego brak.

**Z3. Licznik odrzuceń w §2 jest nieprecyzyjny.** Tekst: „5 na pracy snu < 10, 3 na pustej puli”. Z JSON wynika:
- 4 prawa odpadły tylko na pracy snu (nr 3, 20, 30, 37);
- 3 prawa odpadły tylko na puli (nr 7, 12, 36);
- 1 prawo odpadło na obu (nr 34: pula 0,0, praca 0).
Napisać „4 na pracy snu, 3 na puli, 1 na obu”.

**Z4. KOD a zależności wyboru praw (powtórzenie Z4 recenzji przed PRAWDZIWOSC, nadal otwarte).**
`prawdziwosc_male_wybor_praw.py` jest w `KOD`, ale jego zależności statyczne `lmm_intuicja`, `lmm_bsd2_models`, `uniwersum4`, `uniwersum4t` już nie.
Nie są też przypięte pliki danych, które czyta: `dane/swiaty_v3.json`, `wyniki/przyrost_pilot_prawa.json`, `rozmiar3_prawa.json`, `prawdziwosc_prawa.json`, `prawdziwosc_recenzja_przed_prawa9797.json`.
Runner w przebiegu nie ładuje niczego spoza `KOD` (sprawdzone na `sys.modules`). Lista jest przypięta `PRAWA_SHA256`, więc to luka audytowa, a nie luka integralności.
Wystarczy jedno zdanie w §6 albo dopisanie tych plików do `KOD`.

**Z5. Ważność przy 60 ziarnach może wyciąć 1–2 prawa.**
- Trzy prawa listy mają w kwalifikacji pulę dokładnie 0,9 (nr 5, 9 i rezerwa 1). Próg 9/10 jest łagodniejszy niż 54/60.
- Z 20 zakwalifikowanych praw spoza listy na 5100–5109 nadal kwalifikuje się 16. Wśród 4, które odpadły, 3 mają pulę < 0,9.
- W symulacji P(n < 10) ≈ 0,16. Przy n = 8–9 próg 60% n nadal działa, więc to nie blokuje.
- W §2 dopisać, że n może spaść poniżej 10 i że próg liczy się od faktycznego n (kod tak robi).
- Opcjonalnie: rezerwa 3–4 (prawa 13–14 z tabeli są już zakwalifikowane). Nie wymaga to nowych przebiegów, tylko zmiany `LICZBA` przed zamrożeniem i nowego hasha listy.

**Z6. Test jednostkowy ścieżki `analiza` runnera.** `test_prawdziwosc_male_werdykt` sprawdza tylko tabelę werdyktu i `KOD`.
Dodać test na sztucznym `run` (bez pętli): `V.NA_ANALIZE` wraca do 5, w `grupy` nie ma `duze`, `G` pochodzi z nowej tabeli, a przy 11 ważnych analizowanych jest 10.
Próba generalna tej recenzji (§3.1) to potwierdza, ale ma to być w `pytest`.

**Z7. §5 i zapis zużycia.** Dopisać zużycie tej recenzji (5100–5109 na 35 prawach spoza listy, powtórzenie kwalifikacji na 5090–5099) i dopisek, że recenzja po ma 5170–5179.

---

## 3. Sprawdzenia (pytania 1–4)

### 3.1 Runner (pytanie 1)

| Sprawdzenie | Wynik |
|---|---|
| Własny hash | regex `RUNNER_SHA256: \`?([0-9a-f]{64})` wymaga 64 znaków hex. Dziś w §9 jest „(wypełniane przy zamrożeniu)”, więc runner odmawia. Wzmianka w nagłówku („linią RUNNER_SHA256 (§9)”) nie ma dwukropka i nie łapie się na regex |
| `SHA` / `KOD` | `SHA = {}`, więc `set(SHA) != set(KOD)` i runner odmawia. `KOD` = 23 pliki PRAWDZIWOSC + `prawdziwosc_walidacja.py` + `prawdziwosc_male_wybor_praw.py` |
| Kompletność `KOD` dla przebiegu | statycznie domknięcie runnera = `KOD` + 4 moduły LMM/U4, używane tylko w innych gałęziach; w przebiegu (`sys.modules` po `_komorka`) nic spoza `KOD` |
| Zamrożony kod PRAWDZIWOSC | wszystkie 23 hashe w `prawdziwosc_walidacja.SHA` zgodne z plikami w HEAD; `prawdziwosc_walidacja.py` = `368fc67e…` = RUNNER_SHA256 PRAWDZIWOSC; `git diff 7c8b3b3 HEAD -- matylda_rdzen` = tylko 2 nowe pliki |
| Status, lista, czystość, nadpisanie | `V.status_zamrozona` (od początku wiersza), `PRAWA_SHA256` jako podciąg prerejestracji, `git status --porcelain .` w `rdzen/`, odmowa przy istniejącym `prawdziwosc_male_walidacja.json`: wszystko poprawne |
| Czasowa podmiana `V.NA_ANALIZE` | `V.analiza` czyta globalną zmienną modułu w chwili wywołania (`wazne_all[:NA_ANALIZE]`). Analiza biegnie w procesie głównym po zakończeniu `Pool`, a `try/finally` przywraca 5. Próba generalna na 12 prawach spoza listy (5100–5109) potwierdza: 10 analizowanych, 1 nieważne, 1 rezerwa niewykorzystana, po wywołaniu `V.NA_ANALIZE == 5`, w `grupy` tylko `male`, `G` z tabeli replikacji. Bezpieczne |
| `duze = []` w `V.analiza` | `kategoria([], [], [], [])` zwraca „nieinformatywny”, a `V.werdykt` liczy się i jest nadpisywany. Brak efektów ubocznych |
| Werdykt i skutki §4 | `werdykt` mapuje 4 kategorie 1:1 na tabelę §4; teksty zgodne. Skutek „lepsza” wykracza poza badaną populację (B1) |
| `pytest` | 37 passed, 2 skipped (`matylda_praxis`, `torch`): razem 39, zgodnie z §6 |
| Ważność w walidacji | liczona na `heur_grafu`. Na 350 parach (prawo, ziarno) pula 1. snu i `d1` są identyczne we wszystkich 8 ramionach, więc wybór ramienia nie ma znaczenia |

W próbie generalnej na 10 ziarnach wyszło „nieinformatywny” (bramka 5/10). To artefakt szerokich CI przy 10 ziarnach, nie prognoza. Przy 60 ziarnach patrz §4.

### 3.2 Wybór i kwalifikacja (pytanie 2)

- **Odtwarzalność.** `prawdziwosc_male_wybor_praw.main()` daje plik bit w bit identyczny z repo: sha256 `635b1c0f…6733a5` = PRAWA_SHA256 w §2 (218 s). Tabela §2 zgadza się z JSON. **WYNIK.**
- **Rozłączność.** Lista zakazana (517 unikalnych) obejmuje:
  - listy wszystkich wcześniejszych testów i dev (w tym 48 światów dev 9595);
  - 14 praw walidacji PRAWDZIWOSC (użytych też w diagnostyce recenzji po, 5080–5089);
  - 12 praw 9797 z recenzji przed PRAWDZIWOSC. Plik w repo jest identyczny z `prawa9797.json` z jej scratchpadu.
  Kandydaci są też wzajemnie rozłączni (Jaccard < 0,5), bo każdy przyjęty trafia do `ref`. Żaden z 12 napisów praw nie występuje w repo poza `prawdziwosc_male_prawa.json`, także w `tests/`.
  Najwyższy Jaccard na liście wynosi 0,495 (nr 3), tuż pod progiem; próg jest prerejestrowany. **WYNIK.**
- **Czy kryterium pracy snu BAZY faworyzuje któreś ramię?** W praktyce nie.
  - Na 28 kandydatach spoza listy mediany pracy snu BAZY, prz_sym i wyroczni różnią się najwyżej o 4 wywołania.
  - Klasyfikacja „≥ 10” jest identyczna dla wszystkich trzech ramion (28/28).
  - Kryterium wyznaczone na BAZIE, na TEŚCIE albo na wyroczni dałoby tę samą listę (5100–5109: 19/28 w każdym wariancie).
  - Kwalifikacja biegnie na innych ziarnach niż walidacja, więc nie ma regresji do średniej na poziomie ziaren.
  Kryterium zawęża natomiast populację do praw z większym efektem (B1). **WYNIK diagnostyczny.**
- **Kwalifikacja nie używa prz_sym ani wyroczni.** Potwierdzone w kodzie: `_kwal` uruchamia tylko `HeurystykaPrzyrostu(1)`.

### 3.3 Prawa odrzucone a szkoda

8 odrzuconych kandydatów na 5100–5109: M1 prz_sym − BAZA od 0,00 do +0,94, 0/80 ziaren ujemnych. W prawach zakwalifikowanych są nieliczne ujemne ziarna (6/200), w odrzuconych żadnego.
Wykluczenie nie ukrywa więc szkody, tylko prawa z efektem bliskim zera (np. `z((zx)(zx)) = xz`, 83 magm: praca snu 4, 10/10 ziaren z różnicą 0). **WYNIK diagnostyczny.**

---

## 4. Moc (pytanie 3)

20 zakwalifikowanych kandydatów spoza listy, ziarna 5100–5109. Metoda:
- dla każdego prawa wspólnie losuję ze zwracaniem 60 z 10 trójek (M1, wyrocznia − BAZA, pula);
- liczę `ci95` z repo i ważność ≥ 0,9;
- losuję 12 z 20 praw w losowej kolejności, biorę pierwsze 10 ważnych i stosuję `kategoria` (400 powtórzeń).

| Prawo (magmy) | M1 (10 ziaren) | wyrocznia − BAZA | P(ważne) | P(lepsza) | P(bramka) |
|---|---|---|---|---|---|
| `((yz)z)=(x((xy)(zz)))` (64) | +0,45 | +0,45 | 0,65 | 1,00 | 1,00 |
| `((zy)z)=(x(z(zz)))` (49) | +0,21 | +0,21 | 1,00 | 1,00 | 1,00 |
| `((y(xz))(xy))=y` (32) | +0,07 | +0,17 | 1,00 | 0,86 | 0,70 |
| `(x((yy)y))=(yx)` (149) | +0,17 | +0,26 | 1,00 | 1,00 | 1,00 |
| `(y((xx)z))=(((yz)x)z)` (125) | +0,85 | **−0,71** | 1,00 | 1,00 | **0,00** |
| `(z((y(yx))x))=((xz)x)` (91) | +0,11 | +0,14 | 0,02 | 1,00 | 1,00 |
| `((xx)z)=((zy)((yz)z))` (160) | +1,01 | +0,40 | 1,00 | 1,00 | 0,98 |
| `((z((zy)z))y)=z` (31) | +0,07 | +0,07 | 1,00 | 1,00 | 1,00 |
| `(z(yx))=((x(zx))(yx))` (297) | +0,82 | +1,50 | 1,00 | 1,00 | 1,00 |
| `(((xz)x)z)=(x(z(yz)))` (110) | +1,13 | +1,31 | 1,00 | 1,00 | 1,00 |
| `(z((xy)(yz)))=(zy)` (75) | +0,08 | +0,30 | 1,00 | 0,32 | 0,96 |
| `(z(xx))=((x(x(zx)))x)` (275) | +1,23 | +1,50 | 1,00 | 1,00 | 1,00 |
| `((zx)(x(xx)))=x` (91) | +1,16 | +1,18 | 1,00 | 1,00 | 1,00 |
| `((z(xy))y)=((zz)(xz))` (108) | +0,21 | +0,23 | 0,05 | 0,56 | 0,66 |
| `(z((zx)(zz)))=z` (79) | +1,14 | **−0,14** | 1,00 | 1,00 | **0,00** |
| `((yz)z)=(z(y(x(zx))))` (96) | +0,29 | **−0,08** | 1,00 | 1,00 | **0,01** |
| `((yy)y)=((y(yy))z)` (150) | +0,54 | +1,37 | 0,53 | 1,00 | 1,00 |
| `((zx)(yz))=(((yz)x)z)` (199) | +0,74 | +1,79 | 1,00 | 1,00 | 1,00 |
| `((xz)((xx)z))=(x(zx))` (225) | +1,58 | +2,01 | 1,00 | 1,00 | 1,00 |
| `((yx)x)=((x(xy))y)` (219) | +0,56 | +0,76 | 1,00 | 1,00 | 1,00 |

Wynik: **P(„lepsza”) ≈ 0,995, P(„nieinformatywny”) ≈ 0,005, P(„gorsza”) ≈ 0**, P(n < 10) ≈ 0,16 (śr. n = 9,8). P(„gorsza” per prawo) = 0 we wszystkich 20.
Zastrzeżenie: losowanie z 10 obserwacji zawyża pewność dla praw 10/10 (pula, znak). Liczby traktować jako górny szacunek. To WYNIK diagnostyczny, nieprerejestrowany.
Ryzyka: bramka (Z1) i spadek n (Z5). Moc wobec szumu ziaren nie jest problemem.

---

## 5. Czy różnica ważności PRAWDZIWOSC (5/7 nieważnych) a kwalifikacja (32/40 ważnych) coś sygnalizuje? (pytanie 4)

- **Porównanie na tych samych ziarnach i według tej samej reguły (5100–5109).** 7 praw MAŁYCH PRAWDZIWOSC: pula ≥ 0,9 w 4/7, pełna reguła (pula i praca snu ≥ 10) w 3/7.
  28 kandydatów 9898 spoza listy: 19/28. Na liczbach z kwalifikacji (3/7 wobec 32/40) Fisher daje p = 0,06, a dla samej puli (5/7 na 5080–5089 wobec 37/40) p = 0,15.
  To słaby sygnał, zgodny ze zmiennością próby 7 praw. **WNIOSKOWANIE.**
- **Główna część różnicy to skala ziaren, nie generator.**
  - „5/7 nieważnych” liczono na 60 ziarnach (≥ 54/60), a „32/40 ważnych” na 10 ziarnach (≥ 9/10).
  - Te same 7 praw na 10 ziarnach (5080–5089) dało 5/7 ważnych.
  - Prawo o prawdziwej częstości 0,85 przechodzi próg 9/10 z P ≈ 0,54, a próg 54/60 z P ≈ 0,2.
  - W danych widać spadek: z 20 zakwalifikowanych na 5090–5099 na 5100–5109 trzyma się 16.
  **WYNIK** (liczby) + **WNIOSKOWANIE** (wyjaśnienie).
- **Konsekwencja:** walidacja na 60 ziarnach odetnie część praw o puli 0,9 (Z5). Kryterium pracy snu nie jest powtarzane w walidacji, ale na 5100–5109 przetrwało w 16/20.
  Nie widzę sygnału, że lista 9898 jest „inna” niż klasa. Rozmiary 27–297 magm wobec 48–233, a rozkład M1 jest zbliżony do praw PRAWDZIWOSC na tych samych ziarnach (+0,06…+0,70).

---

## 6. Klasyfikacja ustaleń

| Ustalenie | Klasa |
|---|---|
| `prawdziwosc_male_prawa.json` odtwarza się bit w bit (sha 635b1c0f…) | WYNIK |
| Zamrożony kod PRAWDZIWOSC (23 pliki + runner PRAWDZIWOSC) niezmieniony od 7c8b3b3 | WYNIK |
| Runner odmawia dziś (hash, SHA, status); kontrole kompletne; w przebiegu nic spoza `KOD` | WYNIK |
| Czasowa podmiana `V.NA_ANALIZE` jest bezpieczna (próba generalna na prawach spoza listy) | WYNIK |
| Zależności wyboru praw (4 moduły, 5 plików danych) poza `KOD`; lista przypięta hashem | WYNIK; luka audytowa (WNIOSKOWANIE) |
| Pula 1. snu i d1 identyczne we wszystkich ramionach (350/350) | WYNIK |
| Lista rozłączna z wszystkimi zużytymi światami, także z 14 prawami PRAWDZIWOSC i 12 prawami 9797 | WYNIK |
| Kryterium pracy snu daje tę samą klasyfikację na BAZIE, TEŚCIE i wyroczni (28/28) | WYNIK diagnostyczny |
| Praca snu BAZY koreluje z M1 (ρ = 0,40); zakwalifikowane mają większe M1 (0,55 wobec 0,19) | WYNIK diagnostyczny |
| H_P i skutek „lepsza” wykraczają poza badaną populację (kwalifikacja, luka 300–500) | WNIOSKOWANIE (B1) |
| Prawa odrzucone: 0/80 ziaren z M1 < 0 | WYNIK diagnostyczny |
| wyrocznia − BAZA ≤ 0 w 3/20 zakwalifikowanych praw; prz_sym > wyrocznia w 4/20 | WYNIK diagnostyczny |
| Zachłanny wybór po prawdziwym przyroście nie jest sufitem w małych światach | HIPOTEZA (mechanizm) |
| P(„lepsza”) ≈ 0,995, P(„gorsza”) ≈ 0, P(n < 10) ≈ 0,16 | WYNIK diagnostyczny (symulacja, górny szacunek) |
| „lepsza” jest prawie pewna także przy M1 ≈ +0,07; kategoria testuje kierunek, nie wielkość | WNIOSKOWANIE |
| Różnica 5/7 a 32/40 wynika głównie z 10 wobec 60 ziaren i z próby 7 praw | WNIOSKOWANIE |
| Licznik odrzuceń w §2 nieprecyzyjny (4 + 3 + 1, nie 5 + 3) | WYNIK |
| Prz_sym jako domyślna w przedziale 300–500 magm byłaby nieszkodliwa | SPEKULACJA (brak danych) |

---

## Streszczenie

**Werdykt:** można zamrozić po poprawieniu B1, czyli samego tekstu §1 i §4.
Integralność, odtwarzalność listy, rozłączność, runner i podmiana `NA_ANALIZE` są w porządku. Moc dla „lepsza” jest ≈ 0,99.

**Blokujące:**
- **B1.** H_P(MAŁE) i skutek „lepsza” mówią o „20–300 magm” i „rzędzie 3”, a test bada prawa zakwalifikowane przez pracę snu. To kryterium koreluje z efektem (ρ = 0,40).
  Przedział 300–500 nie był badany nigdzie. Hipoteza i skutek muszą nazwać tę populację, a rozszerzenie domyślnej poza nią trzeba nazwać decyzją przy braku sygnału szkody, a nie wynikiem.

**Zalecane:**
- Z1: bramka zawodzi w części praw z dużym M1 (wyrocznia < BAZA w 3/20); opisać z góry.
- Z2: własny szacunek mocy i opisowe M1 względne oraz liczba ziaren zerowych i ujemnych.
- Z3: poprawić licznik odrzuceń.
- Z4: zależności wyboru praw w `KOD` albo zdanie w §6.
- Z5: n może spaść poniżej 10 (P ≈ 0,16); opcjonalnie więcej rezerw.
- Z6: test jednostkowy ścieżki `analiza`.
- Z7: zapis zużycia.

**Zużyte przez recenzję:**
- ziarna **5100–5109**: 35 praw spoza listy (28 kandydatów 9898 spoza pierwszych 12 i 7 praw MAŁYCH PRAWDZIWOSC), 8 ramion, 2 800 przebiegów;
- ziarna **5090–5099**: deterministyczne powtórzenie kwalifikacji autora (BAZA, 40 kandydatów), bez nowych danych;
- generator **9898** tylko w zakresie 40 kandydatów z tabeli; nowego generatora nie użyłem;
- **ziarna 5110–5169 i 12 praw listy nietknięte.** Wolne dla recenzji po: 5170–5179.
