# Recenzja po wyniku: PRAWDZIWOSC (odsiew fałszu przez symetrię, rząd 3)

Niezależny recenzent (hostile review), nie autor testu. Przedmiot: `PREREJESTRACJA_PRAWDZIWOSC.md` (zamrożona w 7c8b3b3), `matylda_rdzen/prawdziwosc_walidacja.py`,
`matylda_rdzen/prawdziwosc.py`, `wyniki/prawdziwosc_walidacja.json` (commit 4f60f2e), `wyniki/prawdziwosc_prawa.json`.
Kontekst: `wyniki/PRAWDZIWOSC_DEV.md`, `wyniki/PRAWDZIWOSC_RECENZJA_PRZED.md`, `wyniki/ROZMIAR3_RECENZJA_PO.md`.

Skrypty i surowe wyjścia leżą poza repo, w `scratchpad/recenzja_prawdziwosc_po/`:
- `replikacja.py` + `replikacja.out`, `replikacja_analiza.json`: replikacja walidacji;
- `diag.py` + `diag.pkl`, `an.py` + `an.out`: diagnostyka.

Diagnostyka używa **wyłącznie ziaren 5080–5089** (pula recenzji po z §5, od teraz zużyta): 14 praw × 10 ziaren × 7 ramion = 980 przebiegów.
Replikacja używa ziaren 5010–5069, ale przebiegi są deterministyczne, więc tylko sprawdza JSON i nie wnosi nowych danych. Ziaren 5070–5079 nie użyto.

**Werdykt integralności: czysto.** Między zamrożeniem a wynikiem zmienił się tylko plik wyniku. Wszystkie hashe się zgadzają, a replikacja odtwarza JSON w całości.

**Werdykt merytoryczny runnera jest poprawny:** „WYNIK CZĘŚCIOWY: prz_sym lepsza w jednym przedziale (małe: nieinformatywny; duże: lepsza)”.
Nieinformatywność MAŁYCH wynika z braku ważnych praw (2 z 7), a nie z zachowania prz_sym. W obu ważnych prawach MAŁYCH prz_sym jest istotnie lepsza i nigdzie nie jest gorsza.

---

## 1. Integralność

| Sprawdzenie | Wynik |
|---|---|
| `git diff --stat 7c8b3b3 4f60f2e` | jedyna zmiana to nowy plik `rdzen/wyniki/prawdziwosc_walidacja.json` (2226 linii); drzewo czyste |
| `commit` w JSON | `7c8b3b3a…`, czyli uruchomienie na zacommitowanym zamrożeniu |
| `prerejestracja_sha256` w JSON | `df0962da…9b2b` = sha256 `PREREJESTRACJA_PRAWDZIWOSC.md` w HEAD (plik niezmieniony od 7c8b3b3) |
| `kod_sha256` (23 pliki z `KOD`) | identyczne z `prawdziwosc_walidacja.SHA` i z sha256 plików w HEAD |
| `kod_sha256["prawdziwosc_walidacja.py"]` | `368fc67e…e7fc` = RUNNER_SHA256 w §9 = sha pliku w HEAD |
| Lista praw | sha256 `wyniki/prawdziwosc_prawa.json` = PRAWA_SHA256 w §2 (`39e6d22d…7e7c`) |
| Status | linia `Status: **ZAMROŻONA**`; `status_zamrozona` zwraca True |
| `pytest` | 36 passed, 2 skipped (`matylda_praxis`, `torch` niezainstalowane): razem 38, zgodnie z §6 |
| Replikacja (`zbierz` + `analiza` z zamrożonego kodu, ziarna 5010–5069) | `kontrasty`, `grupy`, `waznosc`, `roznice_per_ziarno`, `sklad_puli` i `G` identyczne z JSON (porównanie całych struktur po serializacji) |
| Czas | replikacja: 4 min 2 s na 4 rdzeniach; między commitem zamrożenia (19:42:36) a commitem wyniku (19:46:46) minęło 4 min 10 s. Czasy są zgodne z jednym uruchomieniem |

### Ścieżka werdyktu (sprawdzona ręcznie z JSON wobec §4 i `heur4_walidacja.kategoria`)
- **MAŁE.** Ważne są 2 z 7 praw (próg: pula 1. snu w ≥ 90% ziaren).
  - Ważne: `(x(xy))y = x((zz)y)` (0,98) i rezerwa 1 `((yy)(xy))x = x(xy)` (1,00).
  - Nieważne: `(zy)y = y(zz)` (0,85), `((yx)y)x = …` (0,40), `(yy)y = …` (0,85), `(z(xx))y = …` (0,72), rezerwa 2 `((yx)(zy))z = …` (0,77).
  - n = 2 < 4, więc kategoria to **nieinformatywny**, niezależnie od tego, że bramka i „lepsza” wynoszą 2/2, a „gorsza” 0/2.
  - Pole `rezerwy_niewykorzystane` jest puste, co jest poprawne. Usterka etykiety z ROZMIAR3 została naprawiona.
- **DUŻE.** Ważne są wszystkie 7; analizowane pierwsze 5. Bramka 5/5, lepsza 5/5, gorsza 0/5. Kategoria: **lepsza**.
- Rząd tabeli §4: (nieinformatywny, lepsza), czyli WYNIK CZĘŚCIOWY. Skutek: „bez zmiany domyślnej; replikacja słabszego przedziału”. Zgodne z `G`.

### Uwagi (nieblokujące)
1. **Ważność stoi na ostrzu progu.** Dwa prawa MAŁYCH odpadły przy 0,85, czyli 51/60 ziaren wobec wymaganych 54.
   Na ziarnach 5080–5089 ważność tych samych praw wynosi 0,9 / 1,0 / 0,7 / 1,0 / 1,0 / 1,0 / 0,6, więc przy 10 ziarnach „ważnych” byłoby 5 z 7.
   Ważność jest więc w MAŁYCH cechą słabo wyznaczoną. To WNIOSKOWANIE (10 ziaren to mało), ale wskazuje, że wynik „2 z 7” jest w dużej części losowy.
2. **Ryzyko było znane przed zamrożeniem.** ROZMIAR3 miał w MAŁYCH 4 z 7 praw ważnych, a recenzja po (§1, „Kruchość”) ostrzegała, że jedno nieważne prawo więcej da „nieinformatywny”.
   Ta prerejestracja zachowała układ 5 + 2 rezerwy. To błąd projektu, nie wykonania, i nie podważa integralności.
3. **`ulamek_prawdy_orb` = 3,27 w `y(xy) = (xy)(yy)`.** prz_sym (+1,90) wyprzedza tu ramię znające prawdę (`prawda_TRh_orb`, +0,58).
   To potwierdza zastrzeżenie B2 („nie sufit w sensie ścisłym”) i zakazuje czytania tej miary jako odsetka sufitu (§3).

---

## 2. Tabela wyników (z JSON, M1 = różnica względem `heur_przyrostu`, bootstrap CI95)

| Przedział | Prawo (magmy) | prz_sym | wyrocznia | prawda_TRh_orb | sym_F | sym_E | ułamek luki | prec. 1. snu: BAZA → TEST (wyrocznia) |
|---|---|---|---|---|---|---|---|---|
| małe | `(x(xy))y = x((zz)y)` (77) | +0,45 [0,33; 0,59] | +0,47 | +0,47 | +0,44 | +0,40 | 0,96 | 0,78 → 0,97 (0,98) |
| małe | `((yy)(xy))x = x(xy)` (233) | +0,74 [0,62; 0,88] | +0,92 | +0,93 | +0,73 | +0,72 | 0,81 | 0,52 → 0,93 (0,99) |
| duże | `y(xy) = (xy)(yy)` (510) | +1,90 [1,69; 2,12] | +3,04 | +0,58 | +1,57 | +1,52 | 0,63 | 0,35 → 0,57 (1,00) |
| duże | `(xx)((zz)z) = z` (598) | +2,78 [2,51; 3,04] | +3,23 | +2,83 | +2,70 | +1,57 | 0,86 | 0,24 → 0,61 (0,90) |
| duże | `((xy)x)z = (xy)z` (564) | +1,20 [1,02; 1,39] | +1,86 | +1,81 | +1,17 | +0,97 | 0,65 | 0,51 → 0,75 (0,98) |
| duże | `(zz)(y(xx)) = yy` (789) | +1,65 [1,40; 1,91] | +3,91 | +2,29 | +1,64 | +1,19 | 0,42 | 0,18 → 0,60 (0,93) |
| duże | `z((yy)z) = y(z(yz))` (659) | +0,34 [0,16; 0,52] | +2,66 | +1,09 | +0,30 | +0,17 | 0,13 | 0,39 → 0,57 (1,00) |

Pokrycie końcowe prz_sym − BAZA: we wszystkich 7 ważnych prawach CI zawiera 0 (średnie od −0,20 do +0,13 krawędzi).
Stałe okno [d1, d1 + 50]: dodatnie z CI > 0 w 6/7; w `z((yy)z)` +0,16 [−0,04; 0,30].
Na poziomie ziaren: w MAŁYCH 0/120 ziaren z różnicą ujemną. W DUŻYCH 15/300, z czego 13 w `z((yy)z)` (minimum −2,51) i 2 w `(zz)(y(xx))` (minimum −0,18).
prz_sym − heur_grafu: dodatnie z CI > 0 we wszystkich 7.

---

## 3. Interpretacja: co wolno, a czego nie wolno napisać

### Wolno (WYNIK, prerejestrowany)
- W rzędzie 3, na nowych prawach klasy większych termów (generator 9696), przy protokole S-1b i słowniku „literaly”, `prz_sym` jest w M1 lepsza od `heur_przyrostu` w **5/5 dużych praw** (510–789 magm). Bramka przeszła 5/5, a żadne prawo nie jest gorsze.
- W małych światach test jest **nieinformatywny**: tylko 2 z 7 praw ważnych. Oba ważne są lepsze, ale z n = 2 nie wolno wyciągać kategorii.

### Wolno (opisowo, z zastrzeżeniem)
- **Wielkość efektu w DUŻYCH:** ułamek luki 0,13–0,86, średnio 0,54, mediana 0,63. Mieści się w przedziale dev (0,42–0,60). Dev nie był optymistyczny.
- **Charakter efektu: tempo, nie zasięg.** Pokrycie końcowe jest równe we wszystkich 7 prawach.
  Diagnostyka (§4) pokazuje, że wszystkie ramiona, łącznie z wyrocznią, kończą z tym samym pokryciem: koniec wyznacza wyczerpanie puli snu, a nie intuicja.
  Prz_sym nie odkrywa więcej. Odkrywa to samo szybciej.
- **Mechanizm: odsiew fałszu, nie rozpoznawanie prawdy.** Precyzja 10 wybranych w 1. śnie rośnie w DUŻYCH z 0,18–0,51 do 0,57–0,75 (wyrocznia: 0,90–1,00).
  Zgodnie z §1 sygnał wykrywa wyłącznie fałsz. W DUŻYCH po filtrze zostaje 7–39% fałszu w puli (udział prawdy po filtrze 0,61–0,93).
- **sym_F niesie prawie cały efekt.** sym_F / prz_sym = 0,82–0,99 (w 6/7 praw ≥ 0,86). Ê na orbicie (sym_E) samo daje mniej, a dołożone do filtra dodaje wyraźnie tylko w `y(xy)` (+0,33; nietestowane).
  Składowe się nie sumują (F + E > FE), więc to w dużej mierze ten sam zysk dwiema drogami.
- **prawda_TRh_orb (B2).** W 3/5 dużych praw prz_sym osiąga 0,66–0,98 tego, co daje znajomość prawdy przy kolejności z Ê na orbicie.
  W `y(xy)` prz_sym go **przewyższa** (3,27), a w `z((yy)z)` osiąga 0,32.
  Ramię „zna prawdę” nie jest więc sufitem. Jego M1 zależy od tego, jak kolejność z Ê współgra z kolejnymi pulami. Wolno go używać tylko jako punktu odniesienia, nie jako granicy.

### Nie wolno
- Pisać „prz_sym rozpoznaje prawdziwość”. Rozpoznaje część fałszu przez symetrię. W słowniku „baza” działałaby jak `heur_przyrostu` (§1).
- Pisać „lepsza w całym rzędzie 3” ani „lepsza w małych światach”. MAŁE są nieinformatywne. Dwa ważne prawa (77 i 233 magm) to anegdota zgodna z dev, nie wynik.
- Pisać „zwiększa pokrycie” albo „odkrywa więcej praw”. Zysk dotyczy tempa w oknie snu.
- Pisać „zamyka lukę do wyroczni” bez rozrzutu. W `z((yy)z)` ułamek wynosi 0,13, a w stałym oknie różnica jest nieistotna.
- Uogólniać na rząd 4 (U4 to próbka, bez zamknięcia na izomorfizm) ani na światy niezadane równością. Założenie strukturalne (Z1) trzeba podawać przy każdym użyciu wyniku.
- Czytać `ulamek_prawdy_orb` jako odsetek sufitu.

### Dlaczego MAŁE są w większości nieważne (WYNIK diagnostyczny na 5080–5089 i WNIOSKOWANIE)
- **Sen w małych światach ma bardzo mało pracy.** Po dniu 1 wszystkie ramiona zużywają średnio tylko **3–16 z 50** wywołań snu (`wyw − d1`), a potem pula snu jest pusta i pętla się kończy.
  W DUŻYCH zużywają 22–38.
- **Pula pustoszeje z dwóch powodów:**
  - dzień 1 rozwiązuje prawie wszystko: w `((yx)y)x = …` (48 magm) pokrycie po dniu 1 wynosi średnio 0,95, a w 3/10 ziaren 1,00;
    w przebiegach z pustą pulą w `((yx)(zy))z = …` pokrycie wynosi 0,90–0,96;
  - generator puli przestaje proponować brakujące krawędzie: w `(zy)y = y(zz)` przebiegi kończą się przy pokryciu 0,52, identycznym we wszystkich ramionach, łącznie z wyrocznią.
  Hipoteza „dzień 1 wyczerpuje pulę” jest więc prawdziwa **częściowo**. Wyczerpuje ją dzień 1 albo ograniczenie generatora snu, a nie intuicja.
- **Orbita znanych magm pokrywa w małych światach prawie cały świat.** Przy 1. śnie obejmuje 62–100% W_H (w DUŻYCH 11–30%), a Ê na orbicie ma precyzję 1,00.
  Dlatego w MAŁYCH prz_sym zachowuje się **jak wyrocznia**. W 5/7 praw skład puli prz_sym i wyroczni jest w walidacji identyczny, a w `(x(xy))y` wyrocznia − prz_sym = +0,02 [0,00; 0,05].
- **Co to znaczy dla zakresu wyniku (WNIOSKOWANIE).**
  - W małych światach rzędu 3 symetria daje badaczowi praktycznie pełną wiedzę o świecie. Pytanie „czy prz_sym pomaga” jest tam prawie trywialne: pomaga do sufitu tam, gdzie jest sen, a stawka to kilkanaście wywołań.
  - Nieważność nie jest szumem przeciw prz_sym. Wynika z tego, że protokół S-1b w małych światach rzadko w ogóle dochodzi do snu, który można porównać.
  - Wynik dotyczy światów ≥ 500 magm. Dla 20–300 nie ma prerejestrowanego wniosku, ale nie ma też sygnału szkody.

---

## 4. Diagnostyka (nieprerejestrowana, wyłącznie ziarna 5080–5089, wszystkie 14 praw)

| Pytanie | Ustalenie | Klasa |
|---|---|---|
| Czy w małych światach prz_sym szkodzi? | Nie. We wszystkich 7 prawach MAŁYCH (także nieważnych) 0/70 ziaren z M1 < 0. Średnie +0,06…+0,49; 0–8 ziaren na prawo z różnicą 0 (sen pusty albo trywialny). | WYNIK diagnostyczny |
| Czy pomaga w prawach nieważnych, gdy sen się odbywa? | Tak, zwykle do poziomu wyroczni: prz_sym = wyrocznia w 5/7 praw MAŁYCH (w `(yy)y` 0,32 wobec 0,45, w `((yy)(xy))x` 0,48 wobec 0,63); precyzja 1. snu 0,85–1,00 wobec 0,30–0,71 BAZY. | WYNIK diagnostyczny |
| Ile snu zostaje po dniu 1? | MAŁE: 3–16 z 50 wywołań; DUŻE: 22–38. Pokrycie końcowe identyczne we wszystkich ramionach w każdym prawie. | WYNIK diagnostyczny |
| Mechanizm zysku w DUŻYCH | Filtr orbity podnosi precyzję 1. snu z 0,07–0,45 do 0,38–0,67. sym_F = prz_sym w 3/7 dużych praw, w pozostałych 0,78–0,93 efektu. Liczba kontrprzykładów na końcu jest podobna (prz_sym zwykle o 0,1–2 mniej), więc zysk nie bierze się z większej liczby nowych magm, tylko z mniejszej liczby straconych wywołań. | WYNIK diagnostyczny / WNIOSKOWANIE |
| Replikacja wyniku DUŻYCH | Na 10 ziarnach prz_sym > BAZA średnio we wszystkich 7 dużych prawach (+0,56…+2,54), w tym w obu rezerwach (+0,61, +2,14). W 3 prawach po 1 ziarnie ujemnym. | WYNIK diagnostyczny |
| Anomalia `y(xy)`: prz_sym > prawda_TRh_orb | Replikuje się mocniej: prawda_TRh_orb −0,24 (4/10 ziaren ujemnych), prz_sym +1,95. prawda_TRh_orb wykonuje w śnie więcej wywołań (35 wobec 30) i więcej cykli (5,1 wobec 4,6), przy podobnej trafności sprawdzeń. Wybiera więc prawdziwe, ale o małym przyroście pokrycia. | WYNIK diagnostyczny (zjawisko); mechanizm: HIPOTEZA |
| Gdzie zostaje luka (`z((yy)z)`, ułamek 0,13) | Orbita obala tu mało: średnio 8 z 37 kandydatur, a udział prawdy po filtrze to tylko 0,73. Precyzja 1. snu 0,47 wobec 1,00 u wyroczni. Nawet ramię znające prawdę zamyka tylko 41% luki (1,09 z 2,66), więc ok. 60% luki to **kolejność** (Ê), nie prawda. Podobnie `(zz)(y(xx))`: prawda daje 59% luki. W `(x((zx)x))z` precyzja Ê na samych znanych magmach spada pod koniec do 0,61. | WYNIK diagnostyczny / WNIOSKOWANIE |

Wniosek z diagnostyki (WNIOSKOWANIE): w DUŻYCH luka po prz_sym ma dwie składowe.
- Resztkowy fałsz, którego orbita nie obala: średnio ok. 7–39% puli po filtrze.
- Kolejność, czyli błąd Ê/TRh. W 2–3 z 5 praw to ona dominuje.

Dalszy zysk z samego „rozpoznawania prawdy” jest więc ograniczony. W `z((yy)z)` i `(zz)(y(xx))` nawet doskonałe rozpoznanie prawdy zostawiłoby ponad 40% luki.

---

## 5. Rekomendacja dla Michała

**Werdykt §4 (WYNIK CZĘŚCIOWY) daje skutek: bez zmiany domyślnej; replikacja słabszego przedziału.** Rekomenduję **utrzymać ten skutek**.

**Argument za inną decyzją istnieje i trzeba go przedstawić uczciwie:** we wszystkich danych (walidacja + diagnostyka) prz_sym nigdzie nie szkodzi w MAŁYCH (0/190 ziaren ujemnych), a w małych światach zachowuje się jak wyrocznia.
Można by więc przyjąć prz_sym jako domyślną w rzędzie 3 już teraz, z argumentem „niegorsza i zwykle lepsza”, tak jak przy ROZMIAR3.
Nie rekomenduję tego z trzech powodów:
1. §4 przewidział dokładnie ten przypadek, a decyzja wbrew tabeli osłabiłaby dyscyplinę prerejestracji przy pierwszym niewygodnym wyniku.
2. Koszt czekania jest mały. W MAŁYCH stawka to kilkanaście wywołań snu, a w DUŻYCH, gdzie zysk jest realny, zmiana domyślnej i tak wymaga obu przedziałów.
3. Dane o „nieszkodliwości” w MAŁYCH pochodzą głównie z praw nieważnych i z diagnostyki (nieprerejestrowane).

Reguły zależnej od rozmiaru (prz_sym tylko ≥ 500 magm) **nie** rekomenduję: §4 jej nie przewiduje, a ROZMIAR3 pokazał, że rozmiar to słabe proxy.

**Następny krok: replikacja MAŁYCH ze zmienionym doborem praw. Powtórzenie tego samego układu nie wystarczy.**
Przy zaobserwowanej ważności (2/7 tu, 4/7 w ROZMIAR3) powtórzenie 5 + 2 z dużym prawdopodobieństwem da znowu „nieinformatywny”. Proponuję:
1. **Wstępną kwalifikację ważności przed zamrożeniem.** Ważność zależy wyłącznie od wspólnego dnia 1, który nie zależy od żadnego ramienia.
   Można więc policzyć pulę 1. snu dla kandydatów na prawa jeszcze przed zamrożeniem i przypiąć do listy tylko prawa ważne.
   Najczyściej zrobić to na osobnej puli ziaren. Na ziarnach walidacji jest to też dopuszczalne, bo dzień 1 nie zawiera informacji o kontraście, ale trzeba to ujawnić.
2. **Więcej praw:** np. 10 ważnych z analizą pierwszych 8, żeby kategoria nie stała na n = 4.
3. **Jawne wykluczenie lub raport praw, w których sen zużywa < 10 wywołań.** Tam M1 jest blisko zera dla każdego ramienia, więc mierzy sufit, a nie intuicję.
   Rozważyć prerejestrowanie M1 względnej (do |TR| albo do luki wyroczni).
4. Bez zmian kodu heurystyki (zamrożony `prawdziwosc.py`). Nowe ziarna od 5090 i nowy generator praw.

Na kolejny dev (SPEKULACJA / HIPOTEZA): w DUŻYCH luka jest w dużej części luką kolejności (Ê), nie prawdy. Następny sygnał powinien poprawiać szacowanie TR/Ê, a nie tylko odsiew.
Warto też zbadać anomalię `y(xy)` (prawda_TRh_orb gorsza od prz_sym), bo mówi coś o tym, jak `zachlanny_przyrost` wybiera między prawdziwymi kandydaturami.

---

## 6. Klasyfikacja ustaleń

| Ustalenie | Klasa |
|---|---|
| Między 7c8b3b3 a 4f60f2e zmienił się tylko plik wyniku; hashe (23 pliki KOD, runner §9, lista praw, prerejestracja) zgodne; pytest 36 + 2 skipped | WYNIK |
| Replikacja odtwarza kontrasty, grupy, ważność, różnice per ziarno, skład puli i `G` w całości | WYNIK |
| Werdykt „WYNIK CZĘŚCIOWY (małe: nieinformatywny; duże: lepsza)” wynika z tabeli §4 i `kategoria` | WYNIK |
| DUŻE: lepsza 5/5, bramka 5/5, gorsza 0/5 | WYNIK (prerejestrowany) |
| MAŁE: 2/7 praw ważnych, n < 4, więc nieinformatywne; oba ważne lepsze | WYNIK (prerejestrowany: kategoria; opisowo: kontrasty) |
| Dwa prawa MAŁYCH nieważne przy 0,85 (próg 0,9); na 5080–5089 ważne byłoby 5/7 | WYNIK diagnostyczny / WNIOSKOWANIE (ważność słabo wyznaczona) |
| Kruchość MAŁYCH była przewidziana w recenzji po ROZMIAR3, a układ 5 + 2 nie został zmieniony | WNIOSKOWANIE (usterka projektu) |
| Ułamek luki w DUŻYCH 0,13–0,86 (mediana 0,63), zgodny z dev | WYNIK (opisowy) |
| Pokrycie końcowe równe we wszystkich ważnych prawach; efekt dotyczy tempa | WYNIK (opisowy) + WYNIK diagnostyczny |
| Precyzja 1. snu: DUŻE 0,18–0,51 → 0,57–0,75; MAŁE → 0,93–0,97 | WYNIK (opisowy) |
| sym_F niesie 82–99% efektu; sym_E mniej; składowe się nie sumują | WYNIK (opisowy) |
| prawda_TRh_orb nie jest sufitem: w `y(xy)` prz_sym go przewyższa (walidacja 3,27×; diagnostyka: prawda_TRh_orb < BAZA) | WYNIK (opisowy) + WYNIK diagnostyczny |
| W małych światach sen zużywa 3–16 z 50 wywołań; pula pustoszeje przez dzień 1 lub generator snu, nie przez intuicję | WYNIK diagnostyczny |
| W małych światach orbita obejmuje 62–100% świata, a prz_sym ≈ wyrocznia | WYNIK diagnostyczny + WYNIK (skład puli w walidacji) |
| prz_sym nie szkodzi w małych światach (0/70 ziaren diagnostyki, 0/120 walidacji) | WYNIK diagnostyczny (nieprerejestrowany) |
| W DUŻYCH 40–60% luki w 2 prawach to kolejność (Ê), nie prawda | WNIOSKOWANIE (z ramion kalibracyjnych) |
| prawda_TRh_orb w `y(xy)` wybiera prawdziwe kandydatury o małym przyroście, stąd przegrywa | HIPOTEZA |
| Replikacja MAŁYCH z kwalifikacją ważności na dniu 1 da kategorię „lepsza” | HIPOTEZA |
| Kolejny sygnał powinien poprawiać Ê/TRh, a nie odsiew | SPEKULACJA |
| Utrzymać skutek §4: bez zmiany domyślnej; replikacja MAŁYCH ze zmienionym doborem praw | rekomendacja recenzenta (decyzja Michała) |

---

## Streszczenie

**Integralność: czysto.** Hashe, status, lista praw i testy są zgodne. Replikacja odtwarza JSON w całości (4 min, zgodnie z odstępem między commitami).

**Werdykt merytoryczny: poprawny.** W DUŻYCH prz_sym jest lepsza w 5/5 praw. Ułamek luki ma medianę 0,63 i jest to zysk tempa (pokrycie końcowe równe), uzyskany prawie w całości przez filtr orbity (sym_F).
MAŁE są nieinformatywne, bo tylko 2/7 praw było ważnych. Mechanizm: w małych światach sen ma po dniu 1 bardzo mało pracy (3–16 z 50 wywołań), a orbita znanych magm pokrywa prawie cały świat, więc prz_sym ≈ wyrocznia.
Szkody nie widać nigdzie w MAŁYCH.

**Rekomendacja:** utrzymać skutek §4, czyli bez zmiany domyślnej, i powtórzyć MAŁE ze zmienionym doborem praw: kwalifikacja ważności na dniu 1 przed zamrożeniem i więcej praw. Powtórzenie układu 5 + 2 grozi kolejnym „nieinformatywnym”.

**Ziarna:** diagnostyka zużyła 5080–5089; replikacja 5010–5069 (deterministyczna, bez nowych danych). Wolne od 5090.
