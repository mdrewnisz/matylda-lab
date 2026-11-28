# Recenzja po wyniku: PRAWDZIWOSC_MALE (replikacja w zakwalifikowanych małych światach rzędu 3)

Niezależny recenzent (hostile review), nie autor testu. Przedmiot recenzji:
- `PREREJESTRACJA_PRAWDZIWOSC_MALE.md` (zamrożona w 89d0c15);
- `matylda_rdzen/prawdziwosc_male_walidacja.py` (korzysta z `prawdziwosc_walidacja.py`), `prawdziwosc.py`, `prawdziwosc_male_wybor_praw.py`;
- `wyniki/prawdziwosc_male_prawa.json`, `wyniki/prawdziwosc_male_walidacja.json` (commit d7a7c4c).

Kontekst: `wyniki/PRAWDZIWOSC_MALE_RECENZJA_PRZED.md`, `wyniki/PRAWDZIWOSC_RAPORT.md`, `wyniki/PRAWDZIWOSC_RECENZJA_PO.md`.

Skrypty i surowe wyjścia leżą poza repo, w `scratchpad/recenzja_male_po/`:
- `replika.py`, `replika.log`, `analiza_replika.json`, `porownanie.out`, `run_walid.pkl`: replikacja walidacji;
- `opis.py`, `opis2.py`, `opis2_walid.out`: liczby opisowe (M1 względne, ziarna zerowe i ujemne, praca snu);
- `kand10101.py`, `kand10101.json`: nowe prawa z generatora 10101;
- `diag.py`, `diag.pkl`, `an_diag.py`, `an_diag.out`, `kon_diag.out`: diagnostyka.

Ziarna i dane:
- Diagnostyka używa **wyłącznie ziaren 5170–5179** (pula recenzji po z §5, od teraz zużyta): 28 praw × 10 ziaren × 8 ramion = 2 240 przebiegów.
- Replikacja używa ziaren 5110–5169. Przebiegi są deterministyczne, więc replikacja tylko sprawdza JSON i nie wnosi nowych danych.
- Nowy generator praw: **10101** (wcześniej nieużywany; 9595, 9696, 9797, 9898 są zużyte).

**Werdykt integralności: czysto.** Między zamrożeniem a wynikiem zmienił się tylko plik wyniku. Hashe się zgadzają, a replikacja odtwarza całą analizę w JSON.

**Werdykt merytoryczny runnera jest poprawny:** „WYNIK: prz_sym lepsza od heur_przyrostu w zakwalifikowanych małych światach (kategoria: lepsza)”.
Kategoria była jednak prawie pewna już przed uruchomieniem (moc ≈ 0,995). Wynik potwierdza kierunek i brak szkody, a nie dużą wielkość zysku.
W wartościach bezwzględnych zysk w małych światach jest mały.

---

## 1. Integralność

| Sprawdzenie | Wynik |
|---|---|
| `git diff --stat 89d0c15 d7a7c4c` | jedyna zmiana to nowy plik `rdzen/wyniki/prawdziwosc_male_walidacja.json` (2712 linii); drzewo czyste (`git status`) |
| Zamrożenie 90e2af3 → 89d0c15 | zmienia tylko linię RUNNER_SHA256 w §9 i wypełnia słownik `SHA` w runnerze |
| Zamrożony kod PRAWDZIWOSC od scalenia (347e3fc → 89d0c15) | 7 plików, wszystkie nowe (prerejestracja, runner, wybór praw, recenzja przed, lista, plik 9797, 8 linii testów); żaden moduł PRAWDZIWOSC niezmieniony |
| `commit` w JSON | `89d0c150…`, czyli uruchomienie na zacommitowanym zamrożeniu |
| `prerejestracja_sha256` w JSON | `466876f5…433c` = sha256 pliku w 89d0c15 i w HEAD |
| `kod_sha256` (26 plików: 25 z `KOD` + runner) | wszystkie zgodne z plikami w HEAD i ze słownikiem `SHA` runnera; 23 hashe PRAWDZIWOSC są identyczne z `prawdziwosc_walidacja.SHA` |
| Runner | sha256 `52ab302b…dc91` = RUNNER_SHA256 w §9 = `kod_sha256["prawdziwosc_male_walidacja.py"]` |
| Lista praw | sha256 `prawdziwosc_male_prawa.json` = `635b1c0f…6733a5` = PRAWA_SHA256 w §2 |
| Status | `Status: **ZAMROŻONA**` od początku wiersza; `status_zamrozona` zwraca True |
| `pytest` | 37 passed, 2 skipped (`matylda_praxis`, `torch` niezainstalowane): razem 39, zgodnie z §6 |
| Replikacja (`V.zbierz` + `M.analiza` z zamrożonego kodu, 12 praw, ziarna 5110–5169) | `kontrasty`, `grupy`, `waznosc`, `roznice_per_ziarno`, `sklad_puli` i `G` identyczne z JSON (porównanie całych struktur po serializacji) |
| Czas | replikacja 247 s na 4 rdzeniach, przy częściowo równoległym innym procesie. Commit zamrożenia 20:18:51, commit wyniku 20:23:02, czyli 4 min 11 s. Zgodne z jednym uruchomieniem |

### Ścieżka werdyktu (sprawdzona ręcznie z JSON wobec §4 i `heur4_walidacja.kategoria`)
- **Ważność (pula 1. snu ≥ 0,9 z 60 ziaren).** Ważne są wszystkie 12 praw, z pulą od 0,95 do 1,00.
  - Obawa Z5 (P(n < 10) ≈ 0,16) się nie spełniła. Najniższe wartości: nr 9 ma 0,967, rezerwa 1 ma 0,95.
  - Analizowane są pierwsze 10. `rezerwy_niewykorzystane` zawiera obie rezerwy, a `prawa_niewazne` jest puste. Etykiety są poprawne.
- **Kategoria.** n = 10, próg 60% n = 6.
  - gorsza: 0/10, więc nie „gorsza”;
  - bramka: 10/10 ≥ 6, więc nie „nieinformatywny”;
  - lepsza: 10/10 ≥ 6, więc **„lepsza”**.
- **Werdykt.** `werdykt("lepsza")` daje dokładnie tekst rzędu „lepsza” z tabeli §4. Zgodne z `G`.
- **Bramka.** W walidacji nie zawiodła w żadnym prawie, choć recenzja przed widziała zawód w 3/20 praw (Z1).
  prz_sym nie przewyższa wyroczni w żadnym prawie: wyrocznia − prz_sym ≥ 0 w 10/10, a CI > 0 w 7/10.
  Ułamek luki mieści się więc w [0, 1].

---

## 2. Tabela wyników

Liczby z JSON i z replikacji. M1 to różnica względem `heur_przyrostu`, z bootstrapowym CI95.

| Nr | Prawo (magmy, TR) | prz_sym M1 | wyrocznia | prawda_TRh_orb | sym_F | sym_E | ułamek luki | M1/TR | M1 / zysk snu BAZY | ziarna = 0 / < 0 (min) | prec. 1. snu: BAZA → TEST (wyr.) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `(xy)((zx)x) = x` (32, 61) | +0,31 [0,22; 0,40] | +0,31 | +0,31 | +0,20 | +0,08 | 1,00 | 0,5% | 0,03 | 32 / 0 | 0,87 → 1,00 (1,00) |
| 2 | `((yz)(zy))x = yx` (193, 73) | +0,46 [0,33; 0,59] | +1,45 | +0,49 | +0,13 | +0,05 | 0,32 | 0,6% | 0,09 | 8 / 4 (−0,71) | 0,44 → 0,80 (0,98) |
| 3 | `((yz)y)z = y(zy)` (196, 78) | +1,20 [0,97; 1,44] | +2,12 | +1,21 | +0,98 | +0,86 | 0,56 | 1,5% | 0,11 | 5 / 2 (−0,33) | 0,52 → 0,81 (0,98) |
| 4 | `((yy)z)(yz) = z` (43, 42) | +0,18 [0,11; 0,24] | +0,26 | +0,12 | **−0,15 [−0,23; −0,09]** | +0,03 | 0,68 | 0,4% | 0,02 | 33 / 1 (−0,38) | 0,93 → 0,99 (1,00) |
| 5 | `(z(yx))x = z(y(yx))` (182, 80) | +0,94 [0,79; 1,10] | +1,21 | +1,17 | +0,90 | +0,74 | 0,78 | 1,2% | 0,16 | 7 / 0 | 0,49 → 0,88 (0,98) |
| 6 | `(yz)z = y(yz)` (235, 79) | +3,32 [3,03; 3,61] | +3,48 | +3,35 | +2,92 | +1,44 | 0,95 | 4,2% | 0,35 | 0 / 0 | 0,35 → 0,98 (1,00) |
| 7 | `z(yy) = (z(xz))y` (107, 73) | +1,11 [0,89; 1,33] | +1,14 | +1,14 | +0,91 | +0,48 | 0,97 | 1,5% | 0,19 | 3 / 0 | 0,54 → 0,99 (1,00) |
| 8 | `y((zy)(xy)) = (yx)y` (146, 79) | +0,45 [0,35; 0,56] | +0,96 | +0,88 | +0,42 | +0,33 | 0,47 | 0,6% | 0,09 | 13 / 0 | 0,55 → 0,78 (0,92) |
| 9 | `y(((xy)z)y) = (zz)y` (100, 60) | +0,45 [0,34; 0,56] | +0,46 | +0,45 | +0,41 | +0,36 | 0,96 | 0,7% | 0,10 | 16 / 0 | 0,65 → 1,00 (1,00) |
| 10 | `(xz)(yy) = (z(yx))y` (187, 69) | +0,71 [0,55; 0,86] | +0,74 | +0,22 | +0,61 | +0,39 | 0,96 | 1,0% | 0,08 | 17 / 0 | 0,64 → 0,86 (0,99) |

Objaśnienia kolumn:
- „M1/TR”: M1 podzielone przez |TR| (M1 to różnica średniego pokrycia na wywołanie, liczonego w krawędziach TR).
- „M1 / zysk snu BAZY”: M1 podzielone przez średni przyrost pokrycia BAZY w tym samym oknie, czyli pole BAZY minus pokrycie w d1.
  Prerejestracja pisze „M1 / M1 BAZY”. M1 jest różnicą, więc to sformułowanie nie jest jednoznaczne; podaję oba odczyty.

Zbiorczo:
- **Ułamek luki** 0,32–1,00, średnio 0,77, mediana 0,87.
  W 5/10 praw prz_sym praktycznie dochodzi do wyroczni (≥ 0,95). W prawie 1 jest z nią identyczna w każdym ziarnie.
- **Ziarna.** 134/600 (22%) ma różnicę dokładnie 0, a 7/600 (1,2%) różnicę ujemną, wszystkie w prawach 2–4, z minimum −0,71.
  W prawach 1 i 4 ponad połowa ziaren (32 i 33 z 60) ma różnicę 0.
- **Pokrycie końcowe** prz_sym − BAZA: CI zawiera 0 we wszystkich 10 prawach (w prawie 5 +0,08 [0,00; 0,25]).
  Na poziomie ziaren pokrycie końcowe jest wyższe w 6 ziarnach, a niższe w 8 (12 praw × 60).
- **Stałe okno** [d1, d1 + 50]: CI > 0 w 10/10.
- **Względem heur_grafu:** prz_sym − heur_grafu wynosi od +1,27 do +6,48, z CI > 0 w 10/10.

---

## 3. Interpretacja: co wolno, a czego nie wolno napisać

### Wolno (WYNIK, prerejestrowany)
- Warunki: rząd 3, prawa **zakwalifikowane** z klasy większych termów, 20–300 magm, generator 9898, reguła wyboru z §2.
  Kwalifikacja: pula 1. snu w ≥ 90% ziaren i mediana pracy snu BAZY ≥ 10 na ziarnach 5090–5099. Protokół S-1b, słownik „literaly”.
- W tych warunkach `prz_sym` jest w M1 lepsza od `heur_przyrostu` w **10/10 praw**. Bramka przeszła 10/10, a żadne prawo nie jest gorsze. Kategoria: lepsza.
- Razem z PRAWDZIWOSC (duże ≥ 500 magm, 5/5, generator 9696) to dwa niezależne, prerejestrowane wyniki w tym samym kierunku, na rozłącznych prawach i ziarnach.

### Wolno (opisowo, z zastrzeżeniem)
- **Wielkość efektu w wartościach bezwzględnych jest mała.**
  - M1 to średnio +0,18…+3,32 krawędzi pokrycia na wywołanie snu, czyli 0,4–4,2% |TR| (mediana ok. 0,85%).
  - Względem przyrostu, który BAZA sama osiąga w śnie, to 2–35% (mediana ok. 10%).
  - Dla porównania: w DUŻYCH M1 wynosiło +0,34…+2,78.
  - Względnie do luki wyroczni efekt jest za to duży: mediana ułamka luki 0,87. Małe światy mają mało do zyskania, a prz_sym zbiera większość tego, co jest.
- **Tempo, nie zasięg.** Pokrycie końcowe jest równe we wszystkich prawach. Prz_sym nie odkrywa więcej, odkrywa to samo szybciej. Zgodne z PRAWDZIWOSC.
- **Precyzja w 1. śnie.** BAZA ma 0,35–0,93, prz_sym 0,78–1,00, wyrocznia 0,92–1,00.
  Udział prawdy w puli po filtrze orbity wynosi 0,82–1,00. Orbita znanych magm obejmuje średnio 55–100% świata, więc w małych światach symetria daje prawie pełną wiedzę.
- **sym_F i sym_E.**
  - sym_F niesie zwykle większość efektu: sym_F / prz_sym = 0,82–0,96 w 7/10 praw.
  - W małych światach jest to mniej jednolite niż w DUŻYCH: w prawie 2 tylko 0,28, w prawie 1 0,65.
  - W prawie 4 **sam filtr jest istotnie gorszy od BAZY** (−0,15 [−0,23; −0,09]), a z Ê na orbicie (prz_sym) jest lepszy (+0,18).
  - sym_E daje od +0,03 do +1,44. Składowe się nie sumują.
  - WYNIK opisowy. Mechanizm prawa 4 to HIPOTEZA: filtr przesuwa obalone na koniec, a bez Ê kolejność wśród pozostałych jest gorsza niż BAZY.
- **prawda_TRh_orb nie jest sufitem.** prz_sym przewyższa ją w prawie 4 (ułamek 1,47) i w prawie 10 (3,18: +0,71 wobec +0,22).
  Potwierdza to zastrzeżenie z PRAWDZIWOSC. Tej miary nie wolno czytać jako odsetka sufitu.
- **Bramka.** W walidacji przeszła 10/10, a w recenzji przed na innych prawach zawiodła w 3/20. To zmienność między prawami, nie sprzeczność.

### Nie wolno
- Pisać „prz_sym lepsza w małych światach rzędu 3” bez słowa „zakwalifikowanych”.
  Populacja to prawa z pracą snu ≥ 10 i niepustą pulą (B1 recenzji przed). Kryterium koreluje z efektem (ρ = 0,40).
  Prawa odrzucone i przedział 300–500 nie są objęte wynikiem. Diagnostyka (§4) nie zmienia tego statusu, bo jest nieprerejestrowana.
- Pisać „prz_sym lepsza w całym rzędzie 3”. Wynik obejmuje zakwalifikowane 20–300 (9898) i duże ≥ 500 (9696). 300–500 nie był testowany.
- Pisać „wyraźna poprawa” albo „duży zysk” w małych światach. Zysk to ułamek procenta do kilku procent |TR| tempa, a w 22% ziaren różnica wynosi zero.
- Pisać „nigdy nie szkodzi”. 7/600 ziaren ma różnicę ujemną (min −0,71), a pokrycie końcowe jest niższe w 8 ziarnach.
  Wolno napisać: „w żadnym prawie średnio gorsza”.
- Pisać „zwiększa pokrycie” albo „odkrywa więcej praw”.
- Pisać „prz_sym rozpoznaje prawdziwość”. Odsiewa fałsz przez symetrię, a w słowniku „baza” nie działa (§1 PRAWDZIWOSC).
- Uogólniać na rząd 4 i na światy niezamknięte na izomorfizm.
- Wyciągać z tego testu wniosków o sym_F jako osobnej intuicji. W prawie 4 sam filtr szkodzi.
- Wykorzystywać 10/10 jako dowód mocy hipotezy. Moc kategorii była ≈ 0,995 (Z2), więc wynik potwierdza kierunek, nie skalę.

---

## 4. Diagnostyka (nieprerejestrowana, wyłącznie ziarna 5170–5179)

Prawa w diagnostyce (28, wszystkie spoza 12 praw listy, 8 ramion):
- **A. 8 kandydatów 9898 odrzuconych w kwalifikacji** (mała praca snu albo pusta pula);
- **B. 10 nowych praw 300–500 magm**: generator 10101, ta sama reguła (|TR| ≥ 15, klasa większych termów, Jaccard < 0,5).
  Lista zakazana: 517 praw z §2 + 40 kandydatów 9898, razem 557;
- **C. 10 nowych praw 20–300 magm bez kwalifikacji**: generator 10101, ta sama reguła. To próba populacji przed zawężeniem (B1).

Grupy B i C nie są wzajemnie filtrowane Jaccardem, bo leżą w rozłącznych przedziałach rozmiaru.

| Grupa | Prawa z CI > 0 / CI < 0 | Ziarna = 0 / < 0 (min) | M1 (zakres) | Ułamek luki | Prec. 1. snu BAZA → TEST | Pokrycie końcowe < 0 / > 0 (ziarna) |
|---|---|---|---|---|---|---|
| A. odrzucone 9898 | 4/8 / 0/8 | 46/80 / 0/80 | 0,00…+0,74 | — | 0,41–1,00 → 0,76–1,00 | 0 / 1 |
| B. 300–500 (10101) | 10/10 / 0/10 | 7/100 / 2/100 (−0,86) | +0,33…+2,89 | 0,33–0,61 | 0,34–0,78 → 0,62–0,89 | 5 / 12 |
| C. 20–300 bez kwal. (10101) | 10/10 / 0/10 | 11/100 / 0/100 | +0,36…+1,66 | 0,58–1,00 | 0,42–0,77 → 0,81–1,00 | 2 / 6 |

Ustalenia:

| Pytanie | Ustalenie | Klasa |
|---|---|---|
| Czy prz_sym szkodzi w prawach odrzuconych w kwalifikacji? | Nie: 0/80 ziaren ujemnych. 4 prawa mają M1 ≈ 0 (0,00–0,03, 9–10/10 ziaren zerowych): dwa z pracą snu 0–6 oraz dwa bardzo małe (27–37 magm), w których BAZA już ma precyzję 0,95–1,00, a wyrocznia też daje ≈ 0. Pozostałe 4 mają +0,37…+0,74 z CI > 0. Razem z recenzją przed (0/80) daje to 0/160 | WYNIK diagnostyczny |
| Czy prz_sym szkodzi w 300–500 magm? | Średnio nie: 10/10 praw z CI > 0, 2/100 ziaren ujemnych (−0,05, −0,86). Wzorzec przypomina DUŻE: ułamek luki 0,33–0,61, precyzja TEST 0,62–0,89, orbita obejmuje 36–47% świata. Pokrycie końcowe waha się w obie strony (do ±9 krawędzi w `(x(yy))x = (xx)(zx)`), bo sen dochodzi do limitu 50 wywołań; bilans 5 ziaren niżej, 12 wyżej | WYNIK diagnostyczny |
| Czy wynik przenosi się na niezawężoną populację 20–300? | Na 10 nowych prawach bez kwalifikacji: 10/10 lepsze, 0/100 ziaren ujemnych. 9 z 10 przeszłoby kwalifikację na tych ziarnach (jedno ma pulę 0,8). W tej próbie zawężenie odcinało mało | WYNIK diagnostyczny |
| Czy kryterium pracy snu ukrywa szkodę? | Nie. Ukrywa prawa, w których żadne ramię nie ma czego poprawiać (M1 ≈ 0 także dla wyroczni) | WNIOSKOWANIE |
| Ryzyko szkody poza populacją | Niskie. Nie znalazłem żadnego prawa z CI < 0 w 28 prawach × 10 ziaren. Szkoda na poziomie ziarna występuje (2/280 ziaren z M1 < 0), ale rzadko i z małą amplitudą w stosunku do zysków. 10 ziaren na prawo nie wykryje jednak szkody rzędu −0,1 w pojedynczym prawie | WNIOSKOWANIE (ograniczona moc) |

---

## 5. Rekomendacja dla Michała

**Pytanie:** czy razem z PRAWDZIWOSC (duże 5/5) przyjąć `HeurystykaPrzyrostuSym(True, True)` jako domyślną intuicję w rzędzie 3?
Zmiana dotyczy `petla.domyslna_intuicja`; rząd 4 zostaje na `HeurystykaPrzyrostu(1)`.

**Rekomenduję: tak**, bo to dokładnie skutek rzędu „lepsza” w §4, przewidziany przed uruchomieniem. Zmianę trzeba wpisać z poniższymi zastrzeżeniami.

### Zastrzeżenia do wpisania (docstring `domyslna_intuicja` i raport)
1. **Zakres pokryty wynikami:**
   - zakwalifikowane prawa małe 20–300 magm (9898, 10/10);
   - prawa duże ≥ 500 magm (9696, 5/5).
   Klasa większych termów, protokół S-1b, słownik „literaly”.
2. **Poza wynikiem:** przedział 300–500 i prawa z małą pracą snu.
   Tam to **decyzja przy braku sygnału szkody**, nie wynik (B1). Diagnostyka 5170–5179 (10/10 lepsze w 300–500, 0/80 ziaren ujemnych w odrzuconych) jest nieprerejestrowana.
3. **Założenie strukturalne:** świat zadany równością i zamknięty na izomorfizm, czyli pełne M3. Sygnał działa tylko przez literały. W słowniku „baza” prz_sym nie wnosi nic.
4. **Charakter efektu:** zysk tempa w oknie snu, nie zasięgu, bo pokrycie końcowe jest równe.
   W małych światach zysk wynosi ułamek procenta do kilku procent |TR|. W 22% ziaren różnica jest zerowa, a w ok. 1% ujemna.
5. **Rząd 4 bez zmian.** Strażnik rzędu 3 w `HeurystykaPrzyrostuSym.ocen` to `assert`.
   - Pod `python -O` `assert` znika, a wtedy prz_sym w U4 policzyłaby orbitę na niepełnym świecie bez błędu.
   - Zalecam przy wdrożeniu zamienić go na jawne `if …: raise ValueError(…)` (zmiana poza zamrożonym kodem testu, więc potrzebny nowy plik albo nowa wersja klasy) i wybierać intuicję w `domyslna_intuicja` po argumencie `rzad`.
   - Zalecam dodać test: `domyslna_intuicja(3)` to prz_sym, `domyslna_intuicja(4)` to `HeurystykaPrzyrostu(1)`, a prz_sym na U4 rzuca wyjątek.
6. **Nazwane linie bazowe:** `HeurystykaPrzyrostu(1)` (poprzednia domyślna w rzędzie 3) i `HeurystykaGrafu(DOMYSLNY_WZOR)`.
   Każdy przyszły test w rzędzie 3 porównuje się z nową domyślną. Gdy pytanie dotyczy ciągłości z wcześniejszymi wynikami, porównuje się także z `heur_przyrostu`.
7. **Nie przyjmować sym_F ani sym_E osobno.** W prawie 4 sam filtr był istotnie gorszy od BAZY.
8. **Luka wobec wyroczni zostaje** w 300–500 i w DUŻYCH (ułamek ok. 0,3–0,6). Kolejny dev powinien celować tam, w szacowanie TR/Ê, a nie w małe światy, gdzie prz_sym jest już blisko wyroczni.

**Kontrargument (uczciwie):** można by poczekać na prerejestrowany test 300–500 przed zmianą domyślnej.
Nie rekomenduję czekania z trzech powodów:
- §4 z góry przewidział zmianę przy „lepsza” z jawnym zastrzeżeniem B1;
- diagnostyka nie pokazuje szkody w 300–500;
- zmiana jest odwracalna jedną linią, a wszystkie stare linie bazowe zostają nazwane.

Jeśli Michał woli ostrożność, alternatywa to prerejestrowany test 300–500 na generatorze 10101 z prawami spoza 10 z tej diagnostyki i ziarnami od 5180.

---

## 6. Klasyfikacja ustaleń

| Ustalenie | Klasa |
|---|---|
| Między 89d0c15 a d7a7c4c zmienił się tylko plik wyniku. Hashe (25 plików `KOD`, runner §9, lista praw, prerejestracja) są zgodne, status ZAMROŻONA, pytest 37 + 2 skipped | WYNIK |
| Replikacja odtwarza kontrasty, grupy, ważność, różnice per ziarno, skład puli i `G` w całości; czas zgodny z jednym uruchomieniem | WYNIK |
| Werdykt „lepsza” wynika z §4 i `kategoria` (n = 10, lepsza 10, bramka 10, gorsza 0) | WYNIK |
| Ważne 12/12 praw; obawa Z5 (n < 10) się nie spełniła | WYNIK |
| prz_sym lepsza w M1 w 10/10 zakwalifikowanych małych praw | WYNIK (prerejestrowany) |
| Ułamek luki 0,32–1,00 (mediana 0,87); prz_sym nigdzie nie przewyższa wyroczni | WYNIK (opisowy) |
| M1 = 0,4–4,2% \|TR\|, 2–35% zysku snu BAZY; 134/600 ziaren zerowych, 7/600 ujemnych (min −0,71) | WYNIK (opisowy) |
| Pokrycie końcowe równe w 10/10; efekt dotyczy tempa | WYNIK (opisowy) |
| Precyzja 1. snu 0,35–0,93 → 0,78–1,00 (wyrocznia 0,92–1,00) | WYNIK (opisowy) |
| sym_F niesie zwykle większość efektu, ale w prawie 4 sam filtr jest istotnie gorszy od BAZY | WYNIK (opisowy) |
| Mechanizm prawa 4: filtr bez Ê psuje kolejność wśród pozostałych | HIPOTEZA |
| prawda_TRh_orb nie jest sufitem (prz_sym wyżej w prawach 4 i 10) | WYNIK (opisowy) |
| „lepsza” była prawie pewna (moc ≈ 0,995); wynik potwierdza kierunek, nie skalę | WNIOSKOWANIE |
| Odrzucone w kwalifikacji: 0/80 ziaren ujemnych, połowa praw z M1 ≈ 0 | WYNIK diagnostyczny (5170–5179) |
| 300–500 magm (10101): 10/10 lepsze, 2/100 ziaren ujemnych, ułamek luki 0,33–0,61 | WYNIK diagnostyczny (5170–5179) |
| 20–300 bez kwalifikacji (10101): 10/10 lepsze, 0/100 ziaren ujemnych | WYNIK diagnostyczny (5170–5179) |
| Kwalifikacja odcina prawa bez pracy snu, nie prawa ze szkodą | WNIOSKOWANIE |
| Ryzyko szkody poza populacją niskie; 10 ziaren nie wykryje małej szkody w pojedynczym prawie | WNIOSKOWANIE |
| prz_sym jako domyślna w 300–500 da zysk tempa podobny do DUŻYCH | HIPOTEZA (diagnostyka zgodna, brak testu) |
| Strażnik `assert` znika pod `python -O` | WYNIK (semantyka Pythona); znaczenie praktyczne: WNIOSKOWANIE |
| Przyjąć prz_sym jako domyślną w rzędzie 3 z zastrzeżeniami §5 | rekomendacja recenzenta (decyzja Michała) |
| Dalszy zysk leży w szacowaniu TR/Ê w światach ≥ 300 magm, nie w małych | SPEKULACJA |

---

## Streszczenie

**Integralność: czysto.**
- Zmienił się tylko plik wyniku.
- Hashe, status, lista praw i 39 testów są zgodne.
- Replikacja z zamrożonego kodu odtwarza analizę w JSON w całości (247 s, zgodnie z odstępem 4 min 11 s między commitami).

**Werdykt merytoryczny: poprawny.**
- „Lepsza” 10/10, bramka 10/10, gorsza 0/10, 12/12 praw ważnych.
- Efekt to zysk tempa (pokrycie końcowe równe). Względnie do luki wyroczni jest duży (mediana 0,87), ale bezwzględnie mały: 0,4–4,2% |TR|, 22% ziaren zerowych, 1,2% ujemnych.
- W prawie 4 sam filtr (sym_F) szkodzi, a pełna prz_sym nie.

**Diagnostyka 5170–5179 (nieprerejestrowana):** brak sygnału szkody poza populacją.
- Prawa odrzucone: 0/80 ziaren ujemnych, M1 ≈ 0 tam, gdzie nie ma snu.
- 300–500 magm: 10/10 lepsze.
- 20–300 bez kwalifikacji: 10/10 lepsze.

**Rekomendacja:** przyjąć prz_sym jako domyślną w rzędzie 3 (rząd 4 bez zmian), z zastrzeżeniami:
- zakres wyników: zakwalifikowane 20–300 i ≥ 500; 300–500 i prawa z małą pracą snu to decyzja przy braku sygnału szkody;
- świat zamknięty na izomorfizm, słownik „literaly”;
- zysk tempa, nie zasięgu;
- strażnik `assert` zamienić na jawny wyjątek i dodać test;
- linie bazowe nazwane;
- bez osobnego sym_F.

**Ziarna i generatory:**
- diagnostyka zużyła **5170–5179** (28 praw, 8 ramion, 2 240 przebiegów);
- replikacja użyła 5110–5169 (deterministyczna, bez nowych danych);
- nowy generator **10101** zużyty w zakresie 20 praw z `kand10101.json` (10 w 300–500, 10 w 20–300). Dalsze prawa z 10101 trzeba filtrować przeciw tym 20;
- wolne od 5180.
