# Recenzja przed zamrożeniem: PRAWDZIWOSC (sygnał symetrii w puli snu, rząd 3)

Niezależny recenzent (hostile review), nie autor. Przedmiot: `PREREJESTRACJA_PRAWDZIWOSC.md` (SZKIC, commit ecc7406), `matylda_rdzen/prawdziwosc.py`,
`matylda_rdzen/prawdziwosc_walidacja.py`, `prawdziwosc_wybor_praw.py`, `prawdziwosc_dev.py`, `wyniki/PRAWDZIWOSC_DEV.md`, `wyniki/prawdziwosc_dev*.json(.gz)`,
`wyniki/prawdziwosc_prawa.json`. Kontekst: `wyniki/ROZMIAR3_RAPORT.md`, `wyniki/ROZMIAR3_RECENZJA_PO.md`, `PREREJESTRACJA_ROZMIAR3.md`, `rozmiar3_walidacja.py`,
`heurystyki_przyrostu.py`, `wyrocznie.py`, `fazy.py`, `petla.py`, `pamiec.py`, `swiat.py`, `s1b.py`, `heur4_walidacja.py`.

Skrypty i surowe wyjścia recenzji leżą poza repo, w `scratchpad/recenzja_prawdziwosc_przed/`:
- `deps.py`: domknięcie importów (statyczne) a `KOD`;
- `niezm.py`: niezmienniczość wszystkich 52 pojęć słownika „literaly” i zamknięcie światów na orbitę;
- `prawa_repro.json`, `repro.log`: odtworzenie `prawdziwosc_prawa.json`;
- `zakaz.py`: kompletność listy zakazanej względem napisów praw w repo;
- `wybor9797.py`, `prawa9797.json`: 12 NOWYCH praw do symulacji (generator 9797, ta sama reguła, lista zakazana + 14 praw walidacji);
- `moc.py`, `moc_run.pkl`, `analiza_moc.py`, `mech.py`: symulacja mocy i diagnostyka mechanizmu (zamrożony kod z repo, bez zmian).

Przebiegi pętli: **ziarna 5070–5079**, 12 nowych praw z generatora 9797 (6 małych, 6 dużych), 8 ramion (5 ramion runnera + `prawda_TRh_orb`, `sym_F`, `sym_E`) = 960 przebiegów
(plus 10 + 10 przebiegów diagnostycznych `heur_przyrostu` na 1–2 z tych praw). **Ziaren 5010–5069 nie użyłem.**
Na 14 prawach walidacji liczyłem tylko maskę świata (zamknięcie na orbitę) i odtworzenie wyboru, bez pętli, z jednym wyjątkiem, który ujawniam w B1.

**Werdykt ogólny:** test jest dobrze postawiony, łańcuch integralności (runner → SHA → KOD, PRAWA_SHA256, status, czyste drzewo, brak nadpisania) jest szczelny,
lista praw odtwarza się bit w bit, a filtr orbity nie ma przecieku prawdy poza jawnym założeniem o klasie światów.
Moc jest bardzo wysoka (P(„lepsza” w obu przedziałach) ≈ 1 w symulacji na nowych prawach). Przed zamrożeniem trzeba poprawić **2 rzeczy blokujące**:
prawo walidacyjne użyte w testach jednostkowych oraz błędną definicję i nazwę „sufitu prawdy”.
Najważniejsze zalecenie (Z1): opis założenia o izomorfizmie musi powiedzieć wprost, skąd bierze się efekt (wyłącznie z literałów) i czego nie wolno z wyniku wnosić.

---

## 1. Blokujące

### B1. Prawo walidacyjne jest użyte w testach jednostkowych, z przebiegiem `prz_sym`

`tests/test_rdzen.py` (linie 348 i 366) używa prawa `L:((z*y)*y)=(y*(z*z))`, czyli **drugiego prawa MAŁYCH z listy walidacyjnej** (119 magm).
`test_prz_sym_nie_widzi_swiata_i_filtruje_obalone_przez_orbite` uruchamia na nim pełną pętlę z `HeurystykaPrzyrostuSym` (ziarno 1) przy każdym `pytest`.
Prawo weszło do testu w tym samym commicie co lista (`git log -S`), więc nie jest to prawo „zużyte wcześniej, którego zabrakło na liście zakazanej”, tylko prawo walidacyjne użyte przed walidacją.

Szkoda merytoryczna jest mała: test nie liczy M1 ani kontrastu, a ziarno 1 nie należy do 5010–5069. Ale reguła „prawa nowe, nietknięte przed walidacją” jest formalna,
a prerejestracja (§6) chwali się tym testem jako kontrolą jakości. Poprawka:
- w obu testach zamienić prawo na świat dev (np. pierwszy z `prawdziwosc_dev.swiaty_dev(24)`);
- w §2 albo §5 dopisać jednym zdaniem, że prawo było użyte w teście (ziarno 1, bez M1) do commitu poprawki.

**Ujawnienie recenzenta.** Przy sprawdzaniu, które moduły ładuje runner, i przy pomiarze czasu przebiegu uruchomiłem przez nieuwagę to samo prawo
(to z testu, które uznałem za przykładowe) w 5 ramionach runnera na ziarnach **5070** i **5071**. Widziałem tylko liczbę wywołań (55 we wszystkich ramionach, d1 = 36) i listę modułów,
bez M1 i bez kontrastów. Ziarna 5010–5069 nietknięte. Uważam to za nieistotne dla wyniku, ale ma trafić do zapisu zużycia.

### B2. „Sufit prawdy” nie jest sufitem, a wzór w tekście nie zgadza się z kodem

Prerejestracja (§3, §4) nazywa `prawda_TRh` „rozbiciem bramki na »prawdę« i »kolejność«”, a raportuje „ułamek sufitu prawdy (M1 testu / M1 prawda_TRh)”.
- **Kod liczy co innego:** `(TEST − BAZA) / (prawda_TRh − BAZA)` (`analiza`, klucz `ulamek_sufitu_prawdy`). Tekst i kod muszą się zgadzać przed zamrożeniem.
- **To nie jest sufit dla TESTU.** `prawda_TRh` zna prawdę, ale porządek Ê bierze ze ZNANYCH magm. `prz_sym` liczy Ê na ORBICIE, czyli ma składową, której `prawda_TRh` nie ma.
  Dev potw.: śr. M1 `prz_sym[FE]` +0,98, `prawda_TRh` +0,97, czyli „ułamek sufitu” ≈ 1. Na nowych prawach (ziarna 5070–5079):
  `(((xy)y)(xy))=y` `prz_sym` +1,06, `prawda_TRh` −0,21; `((x(yy))(yx))=x(yy)` +1,92 wobec +0,84. Ułamek wyjdzie > 1 albo ujemny i będzie mylący.
- **Znajomość prawdy może szkodzić.** `prawda_TRh` < BAZA (−0,21) w prawie, w którym fałszywe kandydatury dają przydatne kontrprzykłady (cex_cap 1), a `prawda_TRh` odkłada je na koniec.
  „Rozbicie” `wyrocznia − BAZA = (prawda_TRh − BAZA) + (wyrocznia − prawda_TRh)` jest tożsamością arytmetyczną, ale składniki nie są nieujemnymi „udziałami”.
- Drobna niespójność: `prawda_TRh` traktuje duplikaty po deduplikacji (`g ≤ −1e5`) jako fałszywe i spycha je pod fałsz; `wyrocznia_przyrostu` tego nie robi.

Poprawka (wystarczy jedna z dwóch dróg, obie są tanie):
- (a) dodać ramię `prawda_TRh_orb = WyroczniaPrawdyTRh(sw, True)` (już jest w kodzie; dev: +1,08 / +1,02) i liczyć ułamek względem niego;
- (b) albo zmienić nazwę na „punkt odniesienia: prawda przy porządku Ê(znane)”, usunąć słowo „sufit” i podać wzór zgodny z kodem.

W obu wariantach tekst ma zaznaczyć, że to miara opisowa, która może przekroczyć 1.

---

## 2. Zalecane

**Z1. Opis założenia o izomorfizmie (pytanie 1).** Sprawdziłem, że założenie jest **prawdziwe** dla wszystkich praw tego testu i że pojęcia są niezmiennicze:
- wszystkie 14 światów walidacji i 3 000 praw z generatora 9797 jest zamkniętych na orbitę (`niezm.py`);
- dla każdej z 52 nazw słownika „literaly” (24 pojęcia bazowe, 27 literałów, ⊤) i każdej σ zachodzi `c[σ(n)][σ(m)] = c[n][m]` na całym M3;
- `_obrazy` buduje σ(m) poprawnie (`U[σa, σb] = σ(T[a, b])`, sprawdzone na 200 magmach), każdy wiersz J jest permutacją M3, J[id] = id.

Filtr nie ma więc przecieku prawdy: obalenie przez σ(m) jest prawdziwym obaleniem, bo σ(m) ∈ W_H. Jest to jednak **wiedza a priori o klasie światów**, której BAZA nie dostaje, a nie „rozpoznawanie prawdziwości z puli”. Proponuję opis:
- „Badacz wie, że klasa światów jest niezmiennicza na przenumerowanie elementów (prawda dla każdej klasy zadanej równością lub inną własnością abstrakcyjną).
  Filtr = kontrprzykłady wywnioskowane z tej symetrii. Jest równoważny sprawdzaniu σ⁻¹A ⇒ σ⁻¹B na znanych magmach, więc nie wymaga oceniania pojęć na magmach niewidzianych”.
  To ostatnie ważne, bo `Pamiec` deklaruje „pojęcia tylko na magmach zaobserwowanych”, a kod formalnie ocenia maski na σ(m);
- „Sygnał wykrywa wyłącznie FAŁSZ, nigdy nie certyfikuje prawdy”. Tytuł „rozpoznawanie prawdziwości” jest za mocny; lepiej „odsiew fałszu przez symetrię”;
- **„Działa tylko przez literały”** (WNIOSKOWANIE z kodu, potwierdzone: 443/443 obalonych przez orbitę kandydatur w 10 przebiegach zawiera literał).
  Pojęcia bazowe są niezmiennicze, więc dla par bazowych orbita nic nie zmienia, a w słowniku „baza” `prz_sym` ≡ `heur_przyrostu`. Wynik dotyczy rzędu 3 ze słownikiem literałów;
- w skutku tabeli §4 („prz_sym domyślną w rzędzie 3”) dopisać warunek: tylko dla światów zamkniętych na izomorfizm.
  Dziś każdy świat rzędu 3 w kodzie taki jest, łącznie z 3T, bo wykluczane prawa też są niezmiennicze. Zalecam jednak strażnik w kodzie: `_obrazy` indeksuje globalne `T` rzędu 3,
  a `HeurystykaPrzyrostuSym` użyta w rzędzie 4 dałaby po cichu błędne indeksy, i nic jej tego nie zabrania. Wystarczy assert na długość masek = 3⁹. Zmiana `prawdziwosc.py` wymaga ponownego hasha, więc robić to przed zamrożeniem albo w kodzie domyślnej intuicji po wyniku.

**Z2. „Precyzja wybranych” sumowana po snach jest miarą zakłóconą (pytanie 6).** Wyjaśnienie obserwacji z dev („precyzja 10 wybranych nie rośnie, M1 rośnie”), z `mech.py`, 12 nowych praw, ziarna 5070–5079:

| Ramię | sen 1 (ta sama pula): precyzja top-10 | wszystkie sny: precyzja top-10 | wszystkie sny: udział prawdy w puli | sprawdzone ze snu: precyzja (dziennik) |
|---|---|---|---|---|
| heur_przyrostu | 0,500 | 0,636 | 0,645 | 0,759 |
| prz_sym | **0,755** | 0,646 | 0,543 | 0,786 |
| sym_F | 0,750 | 0,648 | 0,545 | 0,787 |
| wyrocznia_przyrostu | **0,990** | **0,597** | 0,410 | 0,774 |

Mechanizm (WYNIK diagnostyczny):
- **Na tej samej puli (sen 1) precyzja rośnie** z 0,50 do 0,755: średnio 7,4 zamiast 4,9 prawdziwych w 10, przy ok. 21 kandydaturach obalonych przez orbitę na pulę > 10.
- **Po snach znika ona przez selekcję trajektorii.** Ramię, które szybciej potwierdza prawdziwe krawędzie, opróżnia kolejne pule z prawdy, bo konsolidacja usuwa to, co już wynika.
  Udział prawdy w puli spada 0,645 → 0,543 (`prz_sym`) → 0,410 (wyrocznia). Nawet wyrocznia, która zawsze wybiera prawdziwe, ma sumaryczną precyzję 0,60, niższą niż BAZA.
- **Precyzja sprawdzonych z dziennika** (0,74–0,80 dla wszystkich ramion w dev, także dla wyroczni) jest jeszcze słabsza.
  Sen budzi zawsze 10 kandydatur: gdy prawdziwych jest mniej, fałszywe i tak są sprawdzane (na końcu paczki), a część jest pomijana w czuwaniu.
- M1 rośnie przez **kolejność** (prawdziwe i o dużym zysku sprawdzane wcześniej) i przez lepsze Ê, a nie przez liczbę prawdziwych sprawdzeń.

Zalecenie: w `sklad` raportować precyzję top-10 **sparowaną w 1. śnie** (pula identyczna w ramionach) jako diagnostykę główną, a sumę po snach tylko z tym zastrzeżeniem.
Drobne: `top` w `_SkladPuli` liczony jest stabilnym `argsort`, a sen rozstrzyga remisy losowo (`tie`). Różnica dotyczy tylko remisów na granicy 10, gdy wyborów zachłannych jest mniej niż 10.

**Z3. Definicja b w M1.** Tekst §4: „b = min wywołań ramion w ziarnie”. Kod (`s1b.roznice`): minimum **pary** kontrastu. Dev (`prawdziwosc_dev._ramiona`): minimum po **wszystkich** ramionach.
Konwencja programu (PRZYROST, S-1b) to para, więc kod jest dobry, ale tekst trzeba ujednolicić na „min wywołań pary”.
W raporcie dev dopisać, że liczby 20/24 i 19/24 liczono z b po wszystkich ramionach (różnica zapewne mała, ale definicja jest inna).

**Z4. `KOD` a zależności (pytanie 3).** Runner w czasie przebiegu ładuje 17 modułów i wszystkie są w `KOD` (sprawdzone na `sys.modules`).
Wybór praw ładuje dodatkowo `lmm_intuicja`, `uniwersum4`, `uniwersum4t` (statycznie także `lmm_bsd2_models`) i czyta pliki `dane/swiaty_v3.json`, `wyniki/przyrost_pilot_prawa.json`, `wyniki/rozmiar3_prawa.json`.
To luka audytowa, a nie luka integralności, bo wynik wyboru jest przypięty `PRAWA_SHA256`. Zalecam dopisać te moduły do `KOD` albo zdanie, że lista jest przypięta hashem i odtwarzalna.
Odtworzyłem ją bit w bit: sha `39e6d22d…` zgodne z prerejestracją.

**Z5. Werdykt przy (nierozstrzygnięta, nieinformatywny).** Daje „H_P NIEPOTWIERDZONA”, zgodnie z tabelą i z kodem. Dopuszczalne, ale warto dopisać w tekście, że jeden przedział był nieinformatywny, bo kod i tak podaje obie kategorie w etykiecie.
Pozostałe kombinacje: kod `werdykt()` zgadza się z tabelą §4 we wszystkich 16 przypadkach (przejrzane ręcznie; test pokrywa 5).

**Z6. Ramiona opisowe.** `sym_F` i `sym_E` są tanie i rozdzielają filtr od Ê na orbicie, czego dev nie rozdziela addytywnie (F +0,76, E +0,55, FE +0,83).
Na nowych prawach w dużych światach F ≈ FE, a E jest wyraźnie mniejsze. Opcjonalne, nierozstrzygające.

**Z7. Test „bez dostępu do świata”.** Test sprawdza tylko, że obalone przez orbitę idą na koniec. Brak dostępu do świata wynika ze struktury kodu
(`HeurystykaPrzyrostuSym` nie dostaje `Swiat`, a `Pamiec` trzyma maski na M3, nie W_H), co sprawdziłem, ale test tego nie dowodzi.
Prosty test: ta sama pamięć i ten sam kontekst z dwoma różnymi światami dają identyczne oceny. Albo zmienić opis w §6.

**Z8. Pule ziaren.** §5 mówi „pule 2000–3999 zostawiamy GSI”, a dev tego testu zużył 2090–2099. Wystarczy dopisać „od teraz”.

---

## 3. Uwagi (sprawdzone, bez zastrzeżeń)

- **Filtr i kolejność (pytanie 2).** Obalone przez orbitę są wyłączone z wyboru zachłannego (`dozw`) i dostają karę `2·WYSOKO·12`.
  Wybór zachłanny nie widzi prawdy, a remisy rozstrzyga `HeurystykaGrafu`, która nie ma świata. Jedyny wpływ prawdy na kolejność to założenie z Z1.
  Obalone przez orbitę mogą być budzone, gdy dozwolonych jest mniej niż 10. Kosztuje to wywołania, ale nie przecieka.
- **Runner (pytanie 3).** Sprawdza własny hash względem linii `RUNNER_SHA256:` (regex wymaga 64 znaków hex, więc dziś odmawia), `set(SHA) == set(KOD)`, hashe plików, `PRAWA_SHA256`, linię statusu od początku wiersza.
  Szkic zawiera „ZAMROŻONA” tylko w środku zdań, więc kontrola nie jest pusta. Odmawia też przy brudnym `rdzen/` i przy istniejącym wyniku. `kod_sha256` w wyniku zawiera runner.
  Kolejność zamrażania (SHA w runnerze → hash runnera → prerejestracja) jest wykonalna.
- **Ważność na `heur_grafu`.** Pula 1. snu powstaje przed `intuicja.ocen` z pamięci po wspólnym dniu 1, a strumień `rng_sen` przed oceną jest identyczny. Pula jest więc ta sama we wszystkich ramionach i ważność na `heur_grafu` jest równoważna `s1b.waznosc` (WNIOSKOWANIE z kodu; w symulacji pule 1. snu BAZA i TEST identyczne we wszystkich 118 przypadkach).
- **Prawa nieważne a rezerwy.** `prawa_niewazne` = nieważne spośród 7, `rezerwy_niewykorzystane` = ważne poza pierwszymi 5, `prawa_wazne_analizowane` = pierwsze 5 ważnych w kolejności generatora. Poprawne.
  Pola składu puli (`POLA_PULI`) odpowiadają zapisowi w `_SkladPuli`, a `udzial_prawdziwych_po_filtrze` ma poprawny mianownik (pula − obalone).
- **Wybór praw (pytanie 4).** Jaccard < 0,5 (świat i transpozycja) względem 491 zużytych, łącznie z 48 światami dev 9595; wybrane są też wzajemnie rozłączne. Napisy praw w repo spoza listy zakazanej i walidacji to tylko 3 przykłady (`prawa_losowe.py`, 2 w testach), z maks. Jaccardem 0,36 wobec walidacji.
  Nie znalazłem w `wyniki/` żadnego przebiegu na prawach walidacji (poza B1). Dev nie podgląda walidacji: lista 9696 powstała po dev i wyklucza światy dev.
- `pytest`: 36 przechodzi, 2 pominięte (torch, praxis).

---

## 4. Moc (pytanie 5)

12 nowych praw (generator 9797, ta sama reguła, Jaccard < 0,5 także z 14 prawami walidacji), ziarna 5070–5079, zamrożony kod.
Przybliżenie normalne: P(dolna CI > 0 przy 60 ziarnach) = Φ(m/(sd/√60) − 1,96).

| Przedział | Prawo (magmy) | TEST − BAZA (m ± sd) | P60 | wyrocznia − BAZA | prawda_TRh − BAZA |
|---|---|---|---|---|---|
| małe | `(((xy)y)(xy))=y` (179) | +1,06 ± 0,78 | 1,00 | +4,30 | −0,21 |
| małe | `((zz)((zx)y))=z` (25) | 0,00 ± 0,00 | 0 (sufit, brak luki) | 0,00 | 0,00 |
| małe | `((zz)z)=((x(zz))(xz))` (199) | +0,87 ± 0,50 | 1,00 | +0,86 | +0,84 |
| małe | `((x(xz))(zz))=z` (165) | +0,85 ± 0,55 | 1,00 | +1,80 | +1,08 |
| małe | `((z((xz)y))z)=x(zy)` (84) | +0,22 ± 0,42 | 0,98 | +0,39 | +0,38 |
| małe | `((xz)(xz))=x((yx)z)` (130) | +0,55 ± 0,26 | 1,00 | +0,99 | +0,65 |
| duże | `y(yz)=z(y(z(yz)))` (720) | +0,73 ± 0,53 | 1,00 | +2,57 | +2,49 |
| duże | `((x(yy))(yx))=x(yy)` (790) | +1,92 ± 1,24 | 1,00 | +2,42 | +0,84 |
| duże | `((z(yz))z)=(((zz)z)y)` (573) | +0,82 ± 0,83 | 1,00 | +3,77 | +0,89 |
| duże | `((z(zy))(zy))=z(yy)` (1058) | +0,93 ± 0,49 | 1,00 | +2,50 | +2,46 |
| duże | `z(z((yy)z))=(yz)z` (617) | +1,01 ± 0,80 | 1,00 | +2,10 | +2,10 |
| duże | `x((xy)y)=y((xy)y)` (523) | +1,27 ± 1,03 | 1,00 | +2,32 | +2,34 |

Losowanie 5 z 6 praw w przedziale, z prawdopodobieństwami per prawo dla „lepsza”, „gorsza” i bramki: **P(kategoria lepsza) ≈ 1,00 w obu przedziałach, P(gorsza) ≈ 0**.
Ryzykiem nie jest moc, tylko prawo bez luki (jak 25-magmowe), ale lista walidacji ma małe światy 48–233 magm.
Moc dotyczy klasy praw, nie tych 14 praw. Przy efektach tej wielkości test jest w praktyce sprawdzeniem uogólnienia na nowe prawa, a nie walką z szumem ziaren.

**Wybór BAZY.** Porównanie z `heur_przyrostu`, a nie z `heur_grafu`, jest właściwe, bo decyzja dotyczy zmiany obecnej domyślnej. `heur_grafu` słusznie zostaje kontrastem opisowym.
Bramka `wyrocznia − heur_przyrostu` jest właściwa (zapas nad BAZĄ). `prawda_TRh` jako „rozbicie”: patrz B2.

---

## 5. Interpretacja raportu dev (pytanie 6)

- „Filtr orbity osiąga ok. 60–80% sufitu prawdy”: z tabeli dev wychodzi 0,56–0,85 dla ułamków luki i 0,81–1,01 dla średnich M1, a „sufit” nim nie jest (B2). **Przeszacowane jako interpretacja** („sufit”), niedoszacowane liczbowo.
- „Rozpoznawanie prawdziwości”: sygnał wykrywa wyłącznie fałsz i tylko przez literały (Z1). Tytuł i §2 raportu przeszacowują ogólność.
- „Proste cechy nie rozpoznają prawdy (AUC 0,46–0,51)” i „obala 20% puli, same fałszywe”: zgodne z moimi liczbami (obalone 20,6% puli we wszystkich snach BAZY, orbita/znane 3,9–4,0).
- „20/24 i 19/24, nigdzie gorsza”: odtworzone z `prawdziwosc_dev*.json` (z b po wszystkich ramionach, Z3).
- „Wagi P̂ nic nie dodają”: WYNIK NEGATYWNY (dev) jest uczciwie opisany; nie sprawdzałem.

---

## 6. Klasyfikacja ustaleń

| Ustalenie | Klasa |
|---|---|
| Prawo walidacyjne `L:((z*y)*y)=(y*(z*z))` jest uruchamiane z `prz_sym` w `pytest` (ziarno 1) | WYNIK (z kodu i `git log -S`) |
| Wszystkie 14 światów walidacji i 3 000 praw 9797 są zamknięte na orbitę; 52 pojęcia słownika są niezmiennicze (⊤, bazowe, literały σa·σb=σc) | WYNIK |
| Filtr nie ma przecieku prawdy poza jawnym założeniem o klasie światów (kolejność, remisy, Ê bez świata) | WNIOSKOWANIE (z kodu) |
| Orbita obala tylko kandydatury z literałem; w słowniku „baza” prz_sym ≡ heur_przyrostu | WNIOSKOWANIE (z kodu) + WYNIK (443/443) |
| `prawda_TRh` nie jest sufitem dla prz_sym (prz_sym > prawda_TRh w 2/12 nowych praw; dev potw. średnio równe); znajomość prawdy może dać M1 < BAZA | WYNIK diagnostyczny (ziarna 5070–5079) |
| Wzór „ułamka sufitu prawdy” w tekście ≠ wzór w kodzie | WYNIK (z kodu) |
| Runner: kontrole hashy, statusu, listy, czystości kompletne; KOD obejmuje wszystkie moduły ładowane przez runner | WYNIK |
| KOD nie obejmuje zależności wyboru praw (lmm_intuicja, uniwersum4/4t, pliki danych); lista przypięta hashem | WYNIK; luka audytowa (WNIOSKOWANIE) |
| `prawdziwosc_prawa.json` odtwarza się bit w bit (sha 39e6d22d…) | WYNIK |
| Lista zakazana kompletna względem napisów praw w repo | WYNIK |
| Werdykt w kodzie = tabela §4; waznosc na heur_grafu ≡ s1b.waznosc | WYNIK (z kodu) / WNIOSKOWANIE |
| P(„lepsza”) ≈ 1 w obu przedziałach, P(„gorsza”) ≈ 0 | WYNIK diagnostyczny (symulacja, 12 nowych praw, 10 ziaren; nieprerejestrowany) |
| Precyzja top-10 rośnie na tej samej puli (0,50 → 0,755), a znika po snach przez selekcję trajektorii; M1 rośnie przez kolejność i Ê | WYNIK diagnostyczny (mechanizm: WNIOSKOWANIE) |
| prz_sym w światach niezamkniętych na izomorfizm (np. próbka U4) obalałaby prawdziwe krawędzie | WNIOSKOWANIE |
| Ten sam filtr w samym śnie dałby zysk innym ramionom | SPEKULACJA (nie sprawdzałem; jak w raporcie dev) |

---

## Streszczenie

**Werdykt:** można zamrozić po poprawieniu B1 i B2. Obie poprawki są tanie (test na świecie dev; tekst albo jedno ramię).
Z1 (opis założenia: wiedza a priori o symetrii klasy, tylko fałsz, tylko literały, warunek w skutku) zalecam włączyć do tekstu przed zamrożeniem.
Konstrukcja testu, integralność i wybór praw są poprawne. Moc jest bliska 1.

**Blokujące:**
- **B1.** Prawo walidacyjne `L:((z*y)*y)=(y*(z*z))` jest użyte w `tests/test_rdzen.py` z przebiegiem `prz_sym`. Trzeba je zamienić na świat dev i ujawnić w prerejestracji, łącznie z przypadkowym użyciem przez recenzenta (ziarna 5070–5071, bez M1).
- **B2.** `prawda_TRh` nie jest „sufitem prawdy” dla prz_sym (Ê na orbicie), a wzór ułamka w tekście ≠ kod. Trzeba dodać `prawda_TRh_orb` albo zmienić nazwę i wzór; to miara opisowa, może być > 1 lub < 0.

**Zalecane:** Z1 opis założenia i strażnik rzędu w kodzie; Z2 precyzja sparowana w 1. śnie zamiast sumy po snach; Z3 „b = min pary” w tekście i uwaga o dev;
Z4 KOD/zależności wyboru praw; Z5 dopisek o nieinformatywnym przedziale w „niepotwierdzonej”; Z6 opcjonalne ramiona `sym_F`/`sym_E`; Z7 test „bez świata” lub zmiana opisu; Z8 dopisek o pulach ziaren.

**Zużyte przez recenzję:**
- ziarna **5070–5079** (na 12 nowych prawach z generatora **9797**, pierwsze 6 małych i 6 dużych przyjętych regułą);
- generator **9797** (tylko te 12 praw);
- ziarna **5070 i 5071** przypadkowo na prawie walidacyjnym `L:((z*y)*y)=(y*(z*z))` (5 ramion, bez M1; patrz B1);
- na pozostałych 13 prawach walidacji tylko maski świata, bez pętli;
- ziarna **5010–5069 nietknięte**. Wolne dla recenzji po: 5080–5089.
