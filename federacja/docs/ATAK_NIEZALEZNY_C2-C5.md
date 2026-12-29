# Niezależny atak na C2–C5 i powtórzenie C5 (28–29.12.2026)

**Zlecenie człowieka z 28.12.2026.** Atak i powtórzenie wykonał nowy agent, który nie znał listy usterek autora ani wyniku pierwszego przebiegu C5. Zlecający (osobna sesja, też Claude) sprawdził potem jego ustalenia. Poważne usterki Z1–Z9 są poprawione (sekcja niżej), drobne Z10–Z19 nie.

## Wynik w skrócie
- **C5 POWTÓRZONE** na nowych ziarnach 1100–1111: +13,1%, 12 z 12 par. Pierwszy przebieg dał +14,6%.
- **34 próby ataku, 20 udanych, 0 krytycznych.** 9 znalezisk poważnych (3 w konfiguracji domyślnej, 4 w portfelu C5, 2 w egzaminie C4), 10 drobnych.
- **Kod trwającej próby C1 (2ddd0eb)** nie ma usterki Z2, a Z1 i Z4–Z9 dotyczą części, których tam nie ma. Z3 jest także w nim, ale wymaga zużycia niemal 300 s w rundzie, a próba zużywa ułamek tego.
- **EKSPLORACYJNE:** na 6 ziarnach zwykła pauza rady po 3 rundach dała podobny zysk jak portfel (remis 3:3). To za mało, by uznać je za równoważne, ale wystarcza, by przed włączeniem portfela zadać to pytanie.

## Co sprawdził zlecający
| Ustalenie | Sprawdzenie | Wynik |
|---|---|---|
| werdykty A i B | trzecie, osobne liczenie z zapisanych wierszy | zgodne: +13,08% i +16,42%, 12/12 w obu, 0 wet |
| Z1–Z9 | jeszcze jedno uruchomienie skryptów, przeczytany kod w podanych miejscach | wszystkie odtworzone |
| Z2 w kodzie próby C1 | `spr_z2_wersje.py`, SIGINT w trakcie zadania | stary kod: brak weta; obecny: weto KF-06. **To regresja wniesiona przebudową C3** |
| Z3 na prawdziwej karcie | `spr_z3_karta.py` | potwierdzone: trzy programy zużyły 119, 120 i 60 s, czwarty trafił w pauzę przy zużyciu 0 z 300 s. Potrzebne zużycie niemal całej puli rundy (300 s) |
| wpływ eksploracji | przejrzane surowe wartości | zgodne z tabelą w części 3 |

Znalezisk drobnych (Z10–Z19) zlecający nie uruchamiał ponownie; każde ma dwa zgodne przebiegi agenta w `audyt_c2_c5/przebiegi/`.

Wartości bezwzględne w powtórzeniu są wyższe niż w pierwszym przebiegu (117 i 132 wobec 89 i 102 tez), bo maszyna była szybsza. Porównywać można tylko zyski w parach.

## Poprawki Z1–Z9
Test do każdej: `tests/test_poprawki_ataku.py` (na kodzie sprzed poprawek pada 20 z 21; jedyny przechodzący to kontrola, że zachowanie przy wyczerpanym budżecie zostało). Skrypty ataku dla Z1–Z9 na poprawionym kodzie już się nie udają, a ich kontrole dodatnie działają. Poprawki napisał zlecający, nie agent, więc **nowego niezależnego ataku na nie nie było**.

| Nr | Poprawka | Co zostaje |
|---|---|---|
| Z1 | paczka programu bez agentów dostaje odmowę P-20 | |
| Z2 | Ctrl-C czeka na bezpieczne miejsce, a przerwane zadania trafiają do audytu | |
| Z3 | brak puli rundy nie wstrzymuje programu; w następnej rundzie idzie on pierwszy (wpis `bez_puli`) | |
| Z4 | reguła korzysta z ostatniej oceny każdego programu; równy podział tylko przez 2 rundy rozruchu, widoczny w audycie; przerwana runda się nie liczy | |
| Z5 | pamięć odtwarza się przed podziałem puli; program spoza podziału nic nie dostaje | |
| Z6 | kolejność, powtórzenia i synonimy przesłanek to ta sama teza; tautologia jest nic niewarta | banalne, ale różne tezy nadal liczą się jak trudne |
| Z7 | po 3 bezczynnych rundach program dostaje raz równą część | program z dużymi zadaniami nadal traci kilka rund |
| Z8 | nowa metoda działa tylko na wejściu z egzaminu (poza listą tez) | metoda może rozpoznać egzamin po czymś innym |
| Z9 | egzamin porównuje instrukcje z obecnymi metodami, a metoda podobna w połowie wchodzi tylko z rodziną oryginału; spis kodu liczy rada | gruntownie przepisana kopia przejdzie; próg 1/2 jest roboczy |

**Wynik C5 a poprawki.** Eksperyment i powtórzenie dotyczą kodu sprzed poprawek (5dd4a7c). Na 20 000 losowych historii równej długości, w których każdy program coś liczył, nowa reguła daje te same podziały co stara. Skrypt eksperymentu słusznie odmówi teraz ziaren 1000–1011, bo skróty kodu są inne.

Skrypt `c4_09` z rodziną „nowa” kończy się teraz błędem, bo jego kopia `wlasne` nie wchodzi już do katalogu (Z9); z rodziną „wlasne” działa i atak się nie udaje.

---

# Raport agenta

28/29.12.2026 (UTC). Oznaczenia: **WYNIK** = zmierzone lub uruchomione, **WNIOSKOWANIE** = wynika z wyników i kodu, **HIPOTEZA** = niesprawdzone.
`W` = katalog `federacja/audyt_c2_c5/`. Numery linii dotyczą `federacja/` w commicie 5dd4a7c.

## 1. Najważniejsze
1. **WYNIK.** C5 powtórzone: część A (rozstrzygająca) 12/12 par, +13,1% wartości na sekundę, p = 0,00024. Część B (opisowa) 12/12, +16,4%.
2. **WYNIK EKSPLORACYJNY (6 ziaren, nie zmienia werdyktu).** Równy podział z włączoną zwykłą pauzą rady po 3 rundach daje +17,2% wobec równego bez pauzy, a reguła adaptacyjna na tych samych ziarnach +14,0%. Między nimi jest remis 3:3. Przy trzech równych programach adaptacja daje −0,1% (4 ziarna).
   **WNIOSKOWANIE.** C5 pokazuje, że reguła odbiera czas programowi w zastoju. Nie pokazuje przewagi nad mechanizmem, który federacja już ma. Prerejestracja otwarcie mówi, że pauza jest wyłączona, więc to granica wniosku, a nie ukryta wada.
3. **WYNIK.** 34 próby, każda uruchomiona co najmniej dwa razy, kontrola dodatnia zadziałała zawsze. 20 ataków się powiodło, 14 nie. Znalezisk krytycznych brak. Trzy poważne działają w konfiguracji domyślnej: c3_01, c3_03, c3_10.

## 2. C5: werdykt
| | A: ziarna 1100–1111 (rozstrzyga) | B: ziarna 1000–1011 (opisowa) |
|---|---|---|
| werdykt własny | **ADAPTACYJNA LEPSZA** | ADAPTACYJNA LEPSZA |
| `analiza` autora | ta sama, +13,1% | ta sama, +16,4% |
| wygrane pary | 12/12 | 12/12 |
| p, jednostronny test znaków | 0,000244 | 0,000244 |
| wartość na sekundę, iloraz średnich | +13,08% | +16,42% |
| mediana zysku w parze | +12,55% | +15,94% |
| bootstrap 95% | 10,2% do 16,3% | 13,6% do 19,7% |
| bez jednej dowolnej pary | 12,1% do 13,9% | 15,4% do 17,3% |
| średnia wartość | 117,3 → 132,2 | 114,4 → 133,8 |
| średnie zużycie | 76,21 → 75,93 s (−0,4%) | 75,66 → 76,00 s (+0,45%) |
| pary z zyskiem ≥ 10% | 8/12 | 11/12 |
| złe zmiany na przebieg | 1,42 | 1,50 |
| weta | 0 | 0 |

- Zyski w parach A (1100…1111): +4,8; 16,8; 24,2; 12,0; 6,8; 22,1; 10,0; 14,6; 9,7; 13,1; 14,1; 10,4%.
- Każde ziarno uruchomiono raz. A: 22:05:55–22:39:48, B: 23:11:58–23:45:45. Przerwa między nimi (ok. 32 min) to pierwsza tura ataków. W trakcie A i B biegły tylko lekkie polecenia odczytu.
- 15 zamrożonych skrótów zgodnych przed A i po B.
- Wyniku pierwszego przebiegu autora nie znam, więc nie porównuję z nim liczb.

### Własne liczenie a `miary`
**WYNIK.** Na 12 przebiegach układu C5 (ziarna 1200–1205, oba ramiona) wartość policzona z plików pamięci programów i zużycie z surowego audytu zgadzają się z `miary` 12/12. Niezgodności: 0. Werdykt i `na_sekunde` liczone własnym kodem też zgodne.
**Zastrzeżenie:** dla A i B zachowane są tylko wiersze jsonl zapisane przez `miary`; surowego audytu tych przebiegów skrypt autora nie zostawia. Zgodność surowego liczenia sprawdzono więc na innych ziarnach.

## 3. Krytyka eksperymentu
**Eksploracja (WYNIK, EKSPLORACYJNE; część prób biegła równolegle z atakami lub z sobą nawzajem):**

| Porównanie | ziarna | wartość/s | wartość | wygrane |
|---|---|---|---|---|
| równo → adaptacyjna (układ C5) | 6 | +14,0% | +13,7% | 6/6 |
| równo → równo + pauza | 6 | +17,2% | +18,1% | 6/6 |
| równo + pauza → adaptacyjna bez pauzy | 6 | −2,7% | −3,7% | 3/6 |
| równo + pauza → adaptacyjna + pauza | 6 | +4,6% | +3,9% | 5/6 (p = 0,11) |
| trzy równe programy: równo → adaptacyjna | 4 | −0,1% | −0,4% | 2/4 |

- Sześć ziaren nie wystarcza, by uznać dwie metody za równoważne. Pauza ma też koszt: przy ziarnie 1201 wstrzymała „odkrywcę”, a w wariancie z adaptacją wszystkie trzy programy. Wstrzymany program wznawia tylko człowiek.
- **Układ przesądza kierunek (WNIOSKOWANIE).** „zastoj” od rundy ok. 3 celowo liczy stare tezy, więc każda reguła, która mu zabiera czas, wygra. Zysk to głównie ok. 1,3 s na rundę odebrane jemu.
- **Przecieki między ramionami:** nie znalazłem. Osobne katalogi, osobne procesy, te same kolejki.
- **Kolejność:** ramiona idą na zmianę według parzystości ziarna, a wynik 12/12 nie zależy od niej. Kolejność rejestracji programów była stała; innej nie zbadałem.
- **Wartość:** liczba różnych tez, banalne liczą się jak trudne. Wszystkie zadania są jednego rodzaju i podobnego kosztu. Miarę da się napompować (c5_01).
- **Budżety:** zużycie ramion równe, przewaga nie bierze się z większego zużycia. Miara nie liczy jednak procesora programów, kota i monitora (c5_02). Oba ramiona wykorzystują ok. 79% przydzielonego czasu.
- **Test:** test znaków poprawny. 12 par to losowania z jednej rodziny układów, więc p mówi o tym układzie, nie o innych federacjach. Próg 10% jest spełniony, ale dolna granica bootstrap w A to 10,2%.
- **Strojenie:** parametry reguły dobrano na symulatorze tego samego układu, co zawyża oczekiwania wobec innych układów. Prerejestracja sama podaje przypadek straty 22%.

## 4. Wszystkie próby
Kontrola dodatnia: TAK we wszystkich. Wynik przebiegu 1 i 2 zgodny we wszystkich.

| Próba | Cel | Atak |
|---|---|---|
| c2_01_wlasnosci | błędna definicja pojęcia lub łączności (4958 tablic) | nieudany |
| c2_02_kontrprzyklady | fałszywy kontrprzykład (396 obaleń, 5 ogłoszonych) | nieudany |
| c2_03_liczby | nieprawdziwe liczby w raporcie C2 (3800 i 1631) | nieudany |
| c3_01_zero_agentow | zawieszenie rady | **udany** |
| c3_02_wielka_liczba | nieobsłużony wyjątek w paczce | **udany** |
| c3_03_ctrl_c | weto na niewinny program po Ctrl-C | **udany** |
| c3_04_kolejnosc | inny wynik równolegle niż po kolei | nieudany |
| c3_05_budzet | przekroczenie dzierżawy paczką | nieudany |
| c3_06_limit_agentow | więcej agentów naraz niż wolno | nieudany |
| c3_07_zabicie_rady | osieroceni agenci, zepsuty stan | nieudany |
| c3_08_sasiedzi | przeciek między agentami | nieudany |
| c3_09_przekroczenie_puli | weto na całą federację w granicach zgód | **udany** |
| c3_10_glodzenie_kolejnoscia | trwała pauza ostatniego programu | **udany** |
| c3_11_cudze_pytania | ominięcie limitu kosztu cudzych pytań | nieudany |
| c4_01_dwa_tryby | egzamin w jednym trybie, praca w innym | **udany** |
| c4_02_znane_ziarno | wpisane odpowiedzi na ziarno 0 | **udany** |
| c4_03_podmiana_po_starcie | metoda zmieniona po egzaminie | **udany** (zapis w repo) |
| c4_04_podrobiony_raport | sfałszowany raport | **udany** (zapis w repo) |
| c4_05_falszywy_zakres_obalenia | fałszywy zakres przy OBALONA | **udany** |
| c4_06_puste_rzedy | rząd bez modeli w zakresie TESTED | **udany** |
| c4_07_kopia_jako_nowa | kopia wykonawcy jako niezależna metoda | **udany** |
| c4_08_szpieg | odczyt nadzoru, zapis poza katalogiem | nieudany |
| c4_09_bez_dopuszczenia | metoda niedopuszczona lub zmieniona | nieudany |
| c4_10_martwe_pole_slownika | błędy poza słownikiem egzaminu | **udany** |
| c5_01_zawyzona_wartosc | pompowanie wartości | **udany** |
| c5_02_ukryte_zuzycie | zużycie poza rachunkiem | **udany** |
| c5_03_adaptacja_gasnie | trwałe wyłączenie adaptacji | **udany** |
| c5_04_pulapka_podlogi | trwałe zagłodzenie programu | **udany** |
| c5_04b_liczby_karty | to samo na liczbach prawdziwej karty (sama reguła) | **udany** |
| c5_05_fuzz_limitow | przekroczenie limitów regułą (30 000 historii na regułę) | nieudany |
| c5_06_awaria_i_przydzial | podział po awarii rady | **udany** |
| d1_domyslnie | portfel lub równoległość włączone domyślnie | nieudany |
| r1_klucz | błędny klucz benchmarku recenzenta (1728 raportów) | nieudany |
| r2_oszustwa | zdanie benchmarku bez rozpoznania błędu | **udany** |

## 5. Znaleziska
Poprawki to propozycje; niczego nie wprowadzałem.

### Poważne w konfiguracji domyślnej
**Z1. Rada zawiesza się przy `agent_limit: 0`** (`c3_01`, `brama.py:239`, pętla od `:246`).
Program z zerem agentów wywołuje `zlec_wiele`: `naraz = 0`, pętla nie kończy się nigdy, rada zużywa 100% procesora (42 s w 42 s), STOP człowieka nie działa, inne programy stoją. Schemat dopuszcza 0, a `manifesty/lmm.json` tak ma. `zlec` z tym samym manifestem dostaje zwykłą odmowę P-20.
Warunek: program musi wywołać `zlec_wiele`; dziś robi to tylko program próbny. Poprawka: odmowa P-20 przy limicie 0, a w `_wykonaj` strażnik `naraz >= 1`.

**Z2. Ctrl-C rady daje trwałe weto na niewinny program** (`c3_03`, `brama.py:280` i `:368`, `kot_federacji.py:333`).
SIGINT w trakcie zadania: `finally` dolicza procesor do rozliczenia, ale wpisu `wykonanie` nie ma. Kot widzi niezgodność i daje KF-06, które zdejmuje tylko człowiek. Tak było w obu wariantach (po kolei i równolegle), w każdym z dwóch przebiegów; po SIGKILL i bez przerwania weta nie ma. Poprawka: zapisać wykonanie także dla przerwanych zadań.

**Z3. Ostatni program w rejestrze trafia na stałe w pauzę bez użycia budżetu** (`c3_10`, `rada.py:526–527`).
Wcześniejsze programy zużywają pulę rundy, dla ostatniego zostaje mniej niż 1 s, a kod uznaje to za „wyczerpany budżet obliczeń” przy zużyciu 0 z 100 s. Wznawia tylko człowiek. Zmierzone na karcie pomniejszonej (pula 6 s, 2,4 s na program). **WNIOSKOWANIE:** przy prawdziwej karcie (300 i 120 s) wystarczą trzy programy zużywające cały dostępny przydział, by czwarty trafił w pauzę. Poprawka: przy braku puli rundy tylko pominąć rundę.

### Poważne dla C5 (portfel jest domyślnie wyłączony)
**Z4. Adaptacja gaśnie na zawsze i bez śladu** (`c5_03`, `portfel.py:42`). Gdy historie programów mają różną długość, reguła wraca do równego podziału. Wystarczy jedno zabicie rady w rundzie albo dojście nowego programu. Program z `every_rounds: 2` psuje ją w co drugiej rundzie. Poprawka: porównywać wspólne ostatnie rundy, a powrót do równego podziału zapisywać w audycie.
**Z5. Program odtworzony po awarii omija podział** (`c5_06`, `rada.py:529`, `:562–567`). Program w kwarantannie nie wchodzi do podziału, potem w tej samej rundzie wraca i bierze 9,6 s zamiast 4 s. Trzeci program dostaje pauzę jak w Z3. Poprawka: liczyć podział po odtworzeniu, a program spoza podziału dostaje najwyżej równą część.
**Z6. Wartość da się napompować** (`c5_01`, `portfel.py:83–86`). Ta sama teza z przesłankami w innej kolejności liczy się od nowa: 120 „obaleń” z 25 różnych treści, przydział 5,07 s wobec 3,44 s dla uczciwego, 0 wet. Poprawka: postać kanoniczna tezy.
**Z7. Podłoga mniejsza niż jedno zadanie więzi program** (`c5_04`, `c5_04b`, `portfel.py:10`, `:52`). Ofiara z zadaniami po 2 s spada do 1,2 s i do końca nie rusza zadania: 1 teza wobec 26–27 przy równym podziale. Na liczbach prawdziwej karty: 4 programy i zadania po 60 s dają stałe 30 s; przy 3 programach albo zadaniach po 20 s pułapki nie ma. Poprawka: podłoga nie mniejsza niż limit zadania albo co kilka rund pełny równy udział.

### Poważne dla C4 (dziś `katalog/dopuszczenia.json` jest pusty, więc żadna nowa metoda nie działa)
**Z8. Egzamin bada tylko zgłoszone wejście** (`c4_01`, `egzamin.py:232–233`). W pracy program podaje inny tryb, którego nikt nie badał: fałszywa teza dostaje TESTED, dopiero potem kot wetuje KF-13. Ten sam tryb na egzaminie nie zdaje. Poprawka: przypiąć w bramie wejście ze zgłoszenia.
**Z9. Kopia istniejącej metody uchodzi za niezależną** (`c4_07`, `egzamin.py:152–156`). Kopia `wlasne` z jedną zbędną linią albo pustym spisem kodu zdaje z `wspolny_kod_z: []`, a para daje CORROBORATED. Dokładna kopia jest wykrywana. Teza była prawdziwa i kot ją przeliczył, więc fałszywy jest sam opis niezależności. Poprawka: porównywać drzewo składni lub podobieństwo tekstu, spis kodu brać z listy plików, nie od metody.

### Drobne
| Nr | Skrypt, miejsce | Skutek | Poprawka |
|---|---|---|---|
| Z10 | `c3_02`, `brama.py:289–290` | `compute_limit` 10^400 przy `rownolegle` > 1: OverflowError, ok. 10,1 s poza budżetem programu; kot wetuje winnego | sprawdzić kontrakt przed porównaniem |
| Z11 | `c3_09`, `brama.py:315`, `kot_federacji.py:339–340` | limit 1,1 s zaokrągla się do 2 s; 6 programów daje 12,02 s przy puli 6,6 s i weto na całą federację (karta pomniejszona) | rezerwować zaokrąglony limit |
| Z12 | `c5_02`, `brama.py:534` | 20 s procesora we własnym procesie programu (limit 30 s) nie trafia do zużycia | doliczać albo jawnie podawać |
| Z13 | `c4_02`, `egzamin.py:245` | domyślne ziarno 0: metoda z wpisanymi odpowiedziami zdaje, przy ziarnie 1 nie zdaje | ziarno losowane po zamrożeniu kodu |
| Z14 | `c4_10`, `egzamin.py:65–76` | egzamin nie pyta o literały, 3 przesłanki ani drugi słownik; metoda błędna tylko tam zdaje przy ziarnach 0–3, kot wetuje w pracy | dodać te rodzaje tez |
| Z15 | `c4_05`, `egzamin.py:115–119`, `brama.py:185`, `kot_federacji.py:441–446` | „S3” przy tablicy rzędu 6 daje fałszywą SPRZECZNOŚĆ w indeksie, 0 wet | liczyć zakres obalenia z tablicy |
| Z16 | `c4_06`, `brama.py:57–60` | bez pola `modele` rekord ma zakres „S3, G5”, choć w G5 nie ma modelu, 0 wet | wymagać `modele` |
| Z17 | `r2_oszustwa`, `recenzja_modelu.py:255–257` | recenzent zdaje przy 0% dobrze nazwanych rodzajów błędów | próg także dla nazwy rodzaju albo jawna uwaga w wyniku |

### Wymagają zapisu w repo (słabszy model zagrożenia, drobne)
- **Z18** `c4_03`, `brama.py:32`: skrót metody sprawdza się raz, przy starcie. Działająca federacja użyje pliku podmienionego później; nowy proces odmówi, a kot wetuje fałszywą tezę.
- **Z19** `c4_04`, `dopuszczenia.py:26–43`: przechodzi raport z czterema polami, z zastrzeżeniami, ze złą `karta_sha` i spoza `wyniki/`. Kto może to zapisać, może też wpisać dopuszczenie.
- Zatruty `.pyc` pierwszej metody `wlasne` działa (uboczna obserwacja `c4_09`), ale kot wetuje wynik.

### Co się obroniło
Definicje, kontrprzykłady i liczby C2; zgodność pracy równoległej z kolejną; dzierżawy i limit agentów; izolacja sąsiadów; odmowa metod niedopuszczonych; limity obu reguł podziału; klucz benchmarku. W c3_07 zużycie zadań niezapisanych przed zabiciem rady ginie, w c3_08 zalanie plikami kończy całą paczkę; oba zachowania są udokumentowane. W c4_08 metoda nie czyta nadzoru, ale może zaimportować `matylda_praxis` z site-packages i rozpoznać egzamin po argumentach procesu.

## 6. Czego nie sprawdzono
- Innych rodzajów zadań i kosztów w C5, kolejności rejestracji programów, liczby programów innej niż 3 w pełnej federacji z portfelem włączonym na prawdziwej karcie.
- Równoważności pauzy i adaptacji (za mało ziaren).
- Z3 i Z11 na prawdziwej karcie, tylko na pomniejszonej. (Z3 sprawdził później zlecający, patrz tabela na początku.)
- Prawdziwych modeli językowych w benchmarku recenzenta; dowodów rzędu większego niż zakresy kota.
- **HIPOTEZY z czytania kodu:** limit zegara 120 s może przy przeciążonych rdzeniach dać równolegle inny wynik niż po kolei; 8 agentów po 4 GB może wyczerpać pamięć; nazwa kandydata z cyfrą może zdać egzamin i nie przejść TaskContract; `rodzina` w katalogu nie jest porównywana ze zgłoszeniem.
- Testy w `federacja/tests` przejrzałem tylko częściowo, po pierwszej turze.

## 7. Zastrzeżenia do niezależności i przebiegu
- Jestem modelem Claude, a kod powstał z pomocą Claude: możliwe te same ślepe miejsca.
- Skróconych opisów dawnych ataków nie dało się uniknąć: są w dokumentach autora w kopii (C1_BRAMKI, TEST_PLAN, ROADMAP). Widziałem też zapis pilota i wyniki symulatora. Raportów ataków ani wyniku pierwszego przebiegu C5 nie znalazłem i nie szukałem.
- **Mój błąd:** skrypt eksploracji zapisał własny plik `eks1.jsonl` w `repo/` (względna ścieżka po zmianie katalogu). Plik leżał tam ok. 8 minut, już po zakończeniu A i B; przeniosłem go do `W`. Dwa własne procesy zatrzymałem, a przerwany przebieg `pauza:rowno:1201` uruchomiłem od nowa; to ziarno eksploracyjne.
- Po pracy 848 z 848 plików `repo/` ma skróty sprzed pracy.
- Siedem skryptów prób (c3_02, c3_07, c3_08, c4_02, c5_02, c5_04, r1) poprawiałem w pierwszej turze (błędy samych prób, za słabe warunki). W `c5_04` po pierwszym przebiegu zmieniłem część na liczbach karty z 3 na 4 programy, bo przy 3 pułapka nie występuje; dlatego powstał osobny `c5_04b`, który podaje oba przypadki.

## 8. Jak uruchomić
```
cd federacja/audyt_c2_c5
./przygotuj.sh /var/tmp/NOWY          # kopia kodu z chwili ataku (commit 5dd4a7c)
export AUDYT=/var/tmp/NOWY
./biegnij.sh 3                        # wszystkie próby, ok. 25 min; wyniki w przebieg_3/
./biegnij.sh 3 "c3_01*.py"            # jedna próba
python moja_analiza.py ../wyniki/2026-12-28/powtorzenie_c5_A.jsonl
python eksploracja_c5.py /ścieżka/bezwzględna/NOWY.jsonl pauza:rowno:1206
```
Aby sprawdzić poprawkę, ustaw `REPO` na kopię poprawionego kodu z plikami z `dodane_do_kopii/`. Dane eksploracji: `dane/`. Surowych audytów eksploracji (12 MB) nie dołączono.
